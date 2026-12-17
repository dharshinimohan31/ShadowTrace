"""Hindsight persistent memory API endpoints: status, retain, recall, reflect, provenance."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.integrations.hindsight.client import HindsightAdapter, get_hindsight_adapter
from app.integrations.hindsight.service import (
    get_memory_status,
    list_provenance_records,
    recall_memories_with_provenance,
    reflect_on_memories,
    retain_memory_with_provenance,
    retry_pending_retentions,
    supersede_memory_reference,
    to_provenance_item,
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
    SupersedeMemoryRequest,
)

router = APIRouter(prefix="/memory", tags=["Hindsight Memory"])


@router.get("/status", response_model=MemoryStatusResponse)
async def memory_status(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> MemoryStatusResponse:
    """Check genuine Hindsight service connectivity and PostgreSQL provenance summary."""
    return await get_memory_status(db, adapter)


@router.post("/retain", response_model=MemoryRetainResponse)
async def retain_memory(
    payload: MemoryRetainRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> MemoryRetainResponse:
    """Retain structured memory into Hindsight and persist provenance tracking."""
    return await retain_memory_with_provenance(
        db,
        adapter=adapter,
        payload=payload,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )


@router.post("/recall", response_model=MemoryRecallResponse)
async def recall_memory(
    payload: MemoryRecallRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> MemoryRecallResponse:
    """Recall memories using Hindsight TEMPR retrieval."""
    return await recall_memories_with_provenance(
        db,
        adapter=adapter,
        payload=payload,
        actor=current_user,
        record_provenance=True,
    )


@router.post("/reflect", response_model=MemoryReflectResponse)
async def reflect_memory(
    payload: MemoryReflectRequest,
    _user: User = Depends(get_current_user),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> MemoryReflectResponse:
    """Synthesize cross-incident reasoning via Hindsight reflect()."""
    return await reflect_on_memories(adapter, payload)


@router.post("/retry-pending")
async def retry_pending(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> dict[str, int]:
    """Replay locally queued memory retentions after Hindsight recovers."""
    return await retry_pending_retentions(db, adapter=adapter, actor=current_user)


@router.get("/provenance")
async def get_provenance(
    category: str | None = Query(default=None),
    direction: str | None = Query(default=None),
    investigation_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    """List tracked Hindsight memory provenance records."""
    items, total = await list_provenance_records(
        db,
        category=category,
        direction=direction,
        investigation_id=investigation_id,
        limit=limit,
        offset=offset,
    )
    return {
        "items": [to_provenance_item(r) for r in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/provenance/{provenance_id}/supersede", response_model=MemoryProvenanceItem)
async def supersede_provenance(
    provenance_id: uuid.UUID,
    payload: SupersedeMemoryRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> MemoryProvenanceItem:
    """Supersede an outdated finding with an analyst correction."""
    return await supersede_memory_reference(
        db,
        adapter=adapter,
        provenance_id=provenance_id,
        payload=payload,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
