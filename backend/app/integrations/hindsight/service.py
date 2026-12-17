"""Memory orchestration service managing Hindsight operations and PostgreSQL provenance."""

from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models.auth import User
from app.db.models.memory import MemoryReference
from app.integrations.hindsight.client import (
    BANK_DEFINITIONS,
    HindsightAdapter,
    resolve_bank_id,
)
from app.schemas.memory import (
    MemoryProvenanceItem,
    MemoryRecallRequest,
    MemoryRecallResponse,
    MemoryReflectRequest,
    MemoryReflectResponse,
    MemoryRetainRequest,
    MemoryRetainResponse,
    MemoryStatusResponse,
    RecalledMemoryItem,
    SupersedeMemoryRequest,
)
from app.services.audit import record_audit_event

logger = get_logger("shadowtrace.memory")


def _extract_relevance(scores: Any) -> float | None:
    if isinstance(scores, dict):
        for key in ("combined", "rerank", "score", "similarity"):
            val = scores.get(key)
            if isinstance(val, (int, float)):
                return float(val)
    return None


def _parse_optional_dt(val: Any) -> datetime | None:
    if isinstance(val, datetime):
        return val
    if isinstance(val, str) and val.strip():
        try:
            text = val.strip()
            if text.endswith("Z"):
                text = text[:-1] + "+00:00"
            return datetime.fromisoformat(text)
        except ValueError:
            return None
    return None


def to_provenance_item(row: MemoryReference) -> MemoryProvenanceItem:
    """Serialize ORM MemoryReference to API response contract."""
    return MemoryProvenanceItem(
        id=row.id,
        investigation_id=row.investigation_id,
        account_id=row.account_id,
        hindsight_bank_id=row.hindsight_bank_id,
        hindsight_fact_id=row.hindsight_fact_id,
        memory_category=row.memory_category,
        memory_type=row.memory_type,
        direction=row.direction,
        content_text=row.content_text,
        context_label=row.context_label,
        tags=row.tags,
        entities=row.entities,
        occurred_start=row.occurred_start,
        occurred_end=row.occurred_end,
        relevance_score=row.relevance_score,
        influence_note=row.influence_note,
        retention_status=row.retention_status,
        error_detail=row.error_detail,
        superseded_by_id=row.superseded_by_id,
        created_at=row.created_at,
    )


async def get_memory_status(
    db: AsyncSession,
    adapter: HindsightAdapter,
) -> MemoryStatusResponse:
    """Check live Hindsight connectivity and aggregate PostgreSQL provenance statistics."""
    settings = get_settings()
    conn = await adapter.check_connection()

    status_rows = (
        await db.execute(
            select(MemoryReference.retention_status, func.count(MemoryReference.id)).group_by(
                MemoryReference.retention_status
            )
        )
    ).all()
    cat_rows = (
        await db.execute(
            select(MemoryReference.memory_category, func.count(MemoryReference.id)).group_by(
                MemoryReference.memory_category
            )
        )
    ).all()

    return MemoryStatusResponse(
        mode=settings.HINDSIGHT_MODE,
        base_url=settings.HINDSIGHT_BASE_URL,
        hindsight_available=conn.available,
        version=conn.version,
        error_detail=conn.error,
        banks=[resolve_bank_id(role) for role in BANK_DEFINITIONS],
        provenance_counts={str(k): int(v) for k, v in status_rows},
        category_counts={str(k): int(v) for k, v in cat_rows},
    )


async def retain_memory_with_provenance(
    db: AsyncSession,
    *,
    adapter: HindsightAdapter,
    payload: MemoryRetainRequest,
    actor: User | None = None,
    ip_address: str | None = None,
) -> MemoryRetainResponse:
    """Retain structured memory into Hindsight and persist provenance/retry record in Postgres."""
    bank_id = resolve_bank_id(payload.bank)
    tags = sorted({*payload.tags, f"category:{payload.category}"})
    metadata = {"category": payload.category}
    if payload.investigation_id:
        metadata["investigation_id"] = str(payload.investigation_id)
    if payload.account_id:
        metadata["account_id"] = str(payload.account_id)

    ref = MemoryReference(
        investigation_id=payload.investigation_id,
        account_id=payload.account_id,
        hindsight_bank_id=bank_id,
        hindsight_fact_id=payload.document_id,
        memory_category=payload.category,
        memory_type="experience",
        direction="retained",
        content_text=payload.content,
        context_label=payload.context,
        tags=tags,
        entities=payload.entities or [],
        occurred_start=payload.occurred_at,
        influence_note=payload.influence_note,
        retention_status="pending_retry",
        created_by=actor.id if actor else None,
    )
    db.add(ref)
    await db.flush()

    settings = get_settings()
    if settings.HINDSIGHT_MODE == "disabled":
        ref.error_detail = "Hindsight mode is disabled; queued locally."
        await db.commit()
        return MemoryRetainResponse(
            hindsight_available=False,
            retention_status="pending_retry",
            bank_id=bank_id,
            provenance_id=ref.id,
            error_detail=ref.error_detail,
        )

    try:
        resp = await adapter.retain(
            bank_role=payload.bank,
            content=payload.content,
            context=payload.context,
            timestamp=payload.occurred_at,
            document_id=payload.document_id or str(ref.id),
            metadata=metadata,
            entities=payload.entities,
            tags=tags,
        )
        op_id = getattr(resp, "operation_id", None)
        items_count = getattr(resp, "items_count", None)
        ref.retention_status = "synced"
        ref.hindsight_fact_id = op_id or payload.document_id or str(ref.id)
        ref.error_detail = None

        if actor:
            await record_audit_event(
                db,
                action="memory.retain",
                target_type="memory_reference",
                target_id=str(ref.id),
                actor_user_id=actor.id,
                actor_username=actor.username,
                ip_address=ip_address,
                details={"bank_id": bank_id, "category": payload.category, "status": "synced"},
            )
        await db.commit()
        return MemoryRetainResponse(
            hindsight_available=True,
            retention_status="synced",
            bank_id=bank_id,
            provenance_id=ref.id,
            hindsight_operation_id=op_id,
            items_count=items_count,
        )
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        logger.warning("hindsight_retain_unavailable", bank_id=bank_id, error=err_msg)
        ref.retention_status = "pending_retry"
        ref.error_detail = err_msg
        await db.commit()
        return MemoryRetainResponse(
            hindsight_available=False,
            retention_status="pending_retry",
            bank_id=bank_id,
            provenance_id=ref.id,
            error_detail=err_msg,
        )


async def recall_memories_with_provenance(
    db: AsyncSession,
    *,
    adapter: HindsightAdapter,
    payload: MemoryRecallRequest,
    actor: User | None = None,
    record_provenance: bool = True,
) -> MemoryRecallResponse:
    """Recall memories from Hindsight via TEMPR and log provenance references."""
    bank_id = resolve_bank_id(payload.bank)
    tags = list(payload.tags)
    if payload.category_filter:
        tags.append(f"category:{payload.category_filter}")

    settings = get_settings()
    if settings.HINDSIGHT_MODE == "disabled":
        return MemoryRecallResponse(
            hindsight_available=False,
            bank_id=bank_id,
            query=payload.query,
            results=[],
            error_detail="Hindsight integration is disabled.",
        )

    try:
        resp = await adapter.recall(
            bank_role=payload.bank,
            query=payload.query,
            tags=tags or None,
            budget=payload.budget,
            max_tokens=payload.max_tokens,
        )
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        logger.warning("hindsight_recall_unavailable", bank_id=bank_id, error=err_msg)
        return MemoryRecallResponse(
            hindsight_available=False,
            bank_id=bank_id,
            query=payload.query,
            results=[],
            error_detail=err_msg,
        )

    recalled_items: list[RecalledMemoryItem] = []
    raw_results = getattr(resp, "results", None) or []

    for item in raw_results:
        fact_id = str(getattr(item, "id", ""))
        text = str(getattr(item, "text", ""))
        mem_type = str(getattr(item, "type", "experience") or "experience")
        context = getattr(item, "context", None)
        item_tags = list(getattr(item, "tags", None) or [])
        entities = list(getattr(item, "entities", None) or [])
        occ_start = getattr(item, "occurred_start", None)
        occ_end = getattr(item, "occurred_end", None)
        relevance = _extract_relevance(getattr(item, "scores", None))

        cat = payload.category_filter or "incident"
        for t in item_tags:
            if isinstance(t, str) and t.startswith("category:"):
                cat = t.split(":", 1)[1]
                break

        prov_id: uuid.UUID | None = None
        if record_provenance:
            ref = MemoryReference(
                investigation_id=payload.investigation_id,
                account_id=payload.account_id,
                hindsight_bank_id=bank_id,
                hindsight_fact_id=fact_id,
                memory_category=cat,
                memory_type=mem_type,
                direction="recalled",
                content_text=text,
                context_label=context,
                tags=item_tags,
                entities=entities,
                occurred_start=_parse_optional_dt(occ_start),
                occurred_end=_parse_optional_dt(occ_end),
                relevance_score=relevance,
                influence_note=f"Recalled for query: {payload.query[:180]}",
                retention_status="synced",
                created_by=actor.id if actor else None,
            )
            db.add(ref)
            await db.flush()
            prov_id = ref.id

        recalled_items.append(
            RecalledMemoryItem(
                fact_id=fact_id,
                text=text,
                memory_type=mem_type,
                context=context,
                tags=item_tags,
                entities=entities,
                occurred_start=str(occ_start) if occ_start else None,
                occurred_end=str(occ_end) if occ_end else None,
                relevance_score=relevance,
                provenance_id=prov_id,
            )
        )

    if record_provenance and recalled_items:
        await db.commit()

    return MemoryRecallResponse(
        hindsight_available=True,
        bank_id=bank_id,
        query=payload.query,
        results=recalled_items,
    )


async def reflect_on_memories(
    adapter: HindsightAdapter,
    payload: MemoryReflectRequest,
) -> MemoryReflectResponse:
    """Run Hindsight reflect() without fabricating insights when unavailable."""
    bank_id = resolve_bank_id(payload.bank)
    if get_settings().HINDSIGHT_MODE == "disabled":
        return MemoryReflectResponse(
            hindsight_available=False,
            bank_id=bank_id,
            error_detail="Hindsight integration is disabled.",
        )

    try:
        resp = await adapter.reflect(
            bank_role=payload.bank,
            query=payload.query,
            budget=payload.budget,
            context=payload.context,
            tags=payload.tags or None,
        )
        return MemoryReflectResponse(
            hindsight_available=True,
            bank_id=bank_id,
            text=getattr(resp, "text", None),
            based_on=getattr(resp, "based_on", None),
        )
    except Exception as exc:
        return MemoryReflectResponse(
            hindsight_available=False,
            bank_id=bank_id,
            error_detail=f"{type(exc).__name__}: {exc}",
        )


async def retry_pending_retentions(
    db: AsyncSession,
    *,
    adapter: HindsightAdapter,
    actor: User,
) -> dict[str, int]:
    """Replay locally queued pending_retry memory retentions to Hindsight."""
    pending = list(
        (
            await db.execute(
                select(MemoryReference)
                .where(MemoryReference.retention_status == "pending_retry")
                .order_by(MemoryReference.created_at.asc())
                .limit(50)
            )
        )
        .scalars()
        .all()
    )

    synced = 0
    still_pending = 0
    for row in pending:
        bank_role = row.hindsight_bank_id.rsplit("-", 1)[-1]
        if bank_role not in BANK_DEFINITIONS:
            bank_role = "incidents"
        try:
            resp = await adapter.retain(
                bank_role=bank_role,
                content=row.content_text,
                context=row.context_label,
                timestamp=row.occurred_start,
                document_id=str(row.id),
                tags=row.tags,
            )
            row.retention_status = "synced"
            row.hindsight_fact_id = getattr(resp, "operation_id", None) or str(row.id)
            row.error_detail = None
            synced += 1
        except Exception as exc:
            row.error_detail = f"{type(exc).__name__}: {exc}"
            still_pending += 1

    await record_audit_event(
        db,
        action="memory.retry_pending",
        target_type="memory_reference",
        actor_user_id=actor.id,
        actor_username=actor.username,
        details={"synced": synced, "still_pending": still_pending},
    )
    await db.commit()
    return {"attempted": len(pending), "synced": synced, "still_pending": still_pending}


async def supersede_memory_reference(
    db: AsyncSession,
    *,
    adapter: HindsightAdapter,
    provenance_id: uuid.UUID,
    payload: SupersedeMemoryRequest,
    actor: User,
    ip_address: str | None = None,
) -> MemoryProvenanceItem:
    """Mark an outdated memory finding as superseded and retain analyst correction."""
    old_row = (
        await db.execute(select(MemoryReference).where(MemoryReference.id == provenance_id))
    ).scalar_one_or_none()
    if old_row is None:
        raise HTTPException(status_code=404, detail="Memory provenance record not found.")

    correction_text = (
        f"ANALYST CORRECTION / SUPERSESSION (supersedes record {old_row.id}): "
        f"{payload.correction_note} | Previous finding: {old_row.content_text[:400]}"
    )

    retain_res = await retain_memory_with_provenance(
        db,
        adapter=adapter,
        payload=MemoryRetainRequest(
            bank="feedback",
            category=payload.new_category,
            content=correction_text,
            context=f"supersession_of_{old_row.id}",
            tags=["supersession", payload.new_category],
            investigation_id=old_row.investigation_id,
            account_id=old_row.account_id,
            occurred_at=datetime.now(timezone.utc),
            influence_note=f"Supersedes memory reference {old_row.id}",
        ),
        actor=actor,
        ip_address=ip_address,
    )

    old_row.retention_status = "superseded"
    old_row.superseded_by_id = retain_res.provenance_id

    await record_audit_event(
        db,
        action="memory.supersede",
        target_type="memory_reference",
        target_id=str(old_row.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={"superseded_by": str(retain_res.provenance_id)},
    )
    await db.commit()

    new_row = (
        await db.execute(
            select(MemoryReference).where(MemoryReference.id == retain_res.provenance_id)
        )
    ).scalar_one()
    return to_provenance_item(new_row)


async def list_provenance_records(
    db: AsyncSession,
    *,
    category: str | None = None,
    direction: str | None = None,
    investigation_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[MemoryReference], int]:
    """List tracked memory provenance records ordered newest-first."""
    stmt = select(MemoryReference)
    count_stmt = select(func.count(MemoryReference.id))

    if category:
        stmt = stmt.where(MemoryReference.memory_category == category)
        count_stmt = count_stmt.where(MemoryReference.memory_category == category)
    if direction:
        stmt = stmt.where(MemoryReference.direction == direction)
        count_stmt = count_stmt.where(MemoryReference.direction == direction)
    if investigation_id:
        stmt = stmt.where(MemoryReference.investigation_id == investigation_id)
        count_stmt = count_stmt.where(MemoryReference.investigation_id == investigation_id)

    stmt = stmt.order_by(MemoryReference.created_at.desc()).limit(limit).offset(offset)
    items = list((await db.execute(stmt)).scalars().all())
    total = int((await db.execute(count_stmt)).scalar_one())
    return items, total
