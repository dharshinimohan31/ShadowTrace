"""End-to-end Investigation Agent orchestrating detection, Hindsight, correlation, and Cyber LLM."""

from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.alerts import Alert
from app.db.models.auth import User
from app.db.models.events import Account, SecurityEvent
from app.db.models.investigations import (
    AnalystFeedback,
    Investigation,
    InvestigationFinding,
)
from app.db.models.memory import MemoryReference
from app.engine.correlation.service import (
    get_account_correlations,
    run_correlation_engine,
)
from app.engine.detection.service import run_detection_engine, to_alert_item
from app.integrations.hindsight.client import HindsightAdapter
from app.integrations.hindsight.service import (
    recall_memories_with_provenance,
    retain_memory_with_provenance,
    to_provenance_item,
)
from app.integrations.llm.base import CyberLLMAdapter
from app.integrations.llm.cyber_reasoner import run_cyber_analysis
from app.schemas.investigations import (
    AIWorkspaceQueryRequest,
    AIWorkspaceQueryResponse,
    AnalystFeedbackItem,
    InvestigationDetail,
    InvestigationFindingItem,
    InvestigationSummaryItem,
    SubmitFeedbackRequest,
)
from app.schemas.llm import EvidencePacketRequest
from app.schemas.memory import MemoryRecallRequest, MemoryRetainRequest
from app.services.audit import record_audit_event


async def _resolve_account(
    db: AsyncSession,
    *,
    account_id: uuid.UUID | None,
    username: str | None,
) -> Account:
    if account_id is not None:
        acc = (await db.execute(select(Account).where(Account.id == account_id))).scalar_one_or_none()
        if acc:
            return acc
    if username and username.strip():
        acc = (
            await db.execute(
                select(Account).where(Account.username == username.strip().lower())
            )
        ).scalar_one_or_none()
        if acc:
            return acc
    raise HTTPException(status_code=404, detail="Target account not found.")


async def start_or_rerun_investigation(
    db: AsyncSession,
    *,
    actor: User,
    hindsight_adapter: HindsightAdapter,
    llm_adapter: CyberLLMAdapter,
    account_id: uuid.UUID | None = None,
    username: str | None = None,
    title: str | None = None,
    existing_investigation_id: uuid.UUID | None = None,
    ip_address: str | None = None,
) -> InvestigationDetail:
    """Execute the full hybrid intelligence workflow for an account investigation."""
    if existing_investigation_id is not None:
        inv = (
            await db.execute(
                select(Investigation).where(Investigation.id == existing_investigation_id)
            )
        ).scalar_one_or_none()
        if inv is None:
            raise HTTPException(status_code=404, detail="Investigation not found.")
        account = inv.primary_account
    else:
        account = await _resolve_account(db, account_id=account_id, username=username)
        inv = Investigation(
            title=title or f"Identity Investigation: {account.username}",
            status="investigating",
            primary_account_id=account.id,
            created_by=actor.id,
            assigned_to=actor.id,
        )
        db.add(inv)
        await db.flush()

    # 1. Ensure deterministic detection & correlation are up-to-date
    await run_detection_engine(db, actor=actor, ip_address=ip_address)
    await run_correlation_engine(db, actor=actor, ip_address=ip_address)

    events = list(
        (
            await db.execute(
                select(SecurityEvent)
                .where(SecurityEvent.account_id == account.id)
                .order_by(SecurityEvent.event_timestamp.asc())
            )
        )
        .scalars()
        .all()
    )
    alerts = list(
        (
            await db.execute(
                select(Alert)
                .where(Alert.account_id == account.id)
                .order_by(Alert.risk_score.desc(), Alert.detected_at.desc())
            )
        )
        .scalars()
        .all()
    )

    if alerts:
        inv.risk_score = max(a.risk_score for a in alerts)
        inv.evidence_confidence = round(
            sum(a.evidence_confidence for a in alerts) / len(alerts), 2
        )
    else:
        inv.risk_score = 10
        inv.evidence_confidence = 0.65

    # Gather distinctive entity terms for Hindsight recall
    distinct_ips = sorted({ev.ip_address.ip for ev in events if ev.ip_address})
    distinct_devices = sorted({ev.device.fingerprint for ev in events if ev.device})
    suspicious_ips = sorted(
        {
            ev.ip_address.ip
            for ev in events
            if ev.ip_address and (ev.ip_address.is_vpn_or_tor or ev.outcome == "failure")
        }
    )
    unmanaged_devices = sorted(
        {ev.device.fingerprint for ev in events if ev.device and not ev.device.is_managed}
    )

    # 2. Hindsight Memory Recall (across incidents & feedback banks)
    recall_query = (
        f"Security incidents, verdicts, or entity context for account {account.username}, "
        f"IPs {', '.join((suspicious_ips or distinct_ips)[:5])}, "
        f"devices {', '.join((unmanaged_devices or distinct_devices)[:5])}."
    )
    recall_incidents = await recall_memories_with_provenance(
        db,
        adapter=hindsight_adapter,
        payload=MemoryRecallRequest(
            bank="incidents",
            query=recall_query,
            investigation_id=inv.id,
            account_id=account.id,
        ),
        actor=actor,
        record_provenance=True,
    )
    recall_feedback = await recall_memories_with_provenance(
        db,
        adapter=hindsight_adapter,
        payload=MemoryRecallRequest(
            bank="feedback",
            query=recall_query,
            investigation_id=inv.id,
            account_id=account.id,
        ),
        actor=actor,
        record_provenance=True,
    )

    hindsight_ok = recall_incidents.hindsight_available or recall_feedback.hindsight_available
    inv.hindsight_available = hindsight_ok

    combined_recalled = [*recall_incidents.results, *recall_feedback.results]

    # 3. Cross-incident correlation
    corr_summary = await get_account_correlations(db, account_id=account.id)

    # 4. Compact evidence packet for Cyber LLM Reasoning
    packet = EvidencePacketRequest(
        investigation_id=inv.id,
        target_account=account.username,
        deterministic_alerts=[
            {
                "id": str(a.id),
                "rule_id": a.rule_id,
                "severity": a.severity,
                "risk_score": a.risk_score,
                "confidence": a.evidence_confidence,
                "reason": a.reason,
                "indicators": a.risk_indicators,
            }
            for a in alerts
        ],
        normalized_events=[
            {
                "id": str(ev.id),
                "timestamp": ev.event_timestamp.isoformat(),
                "event_type": ev.event_type,
                "outcome": ev.outcome,
                "ip": ev.ip_address.ip if ev.ip_address else None,
                "country": ev.ip_address.country if ev.ip_address else None,
                "is_vpn": ev.ip_address.is_vpn_or_tor if ev.ip_address else False,
                "device": ev.device.fingerprint if ev.device else None,
                "managed_device": ev.device.is_managed if ev.device else None,
                "resource": ev.resource.name if ev.resource else None,
            }
            for ev in events
        ],
        recalled_memories=[
            {
                "fact_id": m.fact_id,
                "text": m.text,
                "type": m.memory_type,
                "context": m.context,
                "tags": m.tags,
            }
            for m in combined_recalled
        ],
        correlations=[
            {
                "relationship_type": r.relationship_type,
                "source": r.source_label,
                "target": r.target_label,
                "description": r.description,
                "evidence_type": r.evidence_type,
            }
            for r in corr_summary.relationships
            if r.source_type == "account" and r.target_type == "account"
        ],
    )

    llm_resp = await run_cyber_analysis(
        db,
        adapter=llm_adapter,
        packet=packet,
        task_type="investigation_analysis",
        actor=actor,
    )
    inv.ai_available = llm_resp.llm_available and llm_resp.status == "success"

    # Replace previous automated findings on re-run while preserving analyst notes
    if existing_investigation_id is not None:
        await db.execute(
            delete(InvestigationFinding).where(
                InvestigationFinding.investigation_id == inv.id,
                InvestigationFinding.finding_type.in_(
                    ["deterministic_rule", "hindsight_recall", "correlation", "ai_hypothesis"]
                ),
            )
        )
        await db.flush()

    # Record deterministic rule findings
    for alert in alerts:
        db.add(
            InvestigationFinding(
                investigation_id=inv.id,
                finding_type="deterministic_rule",
                title=f"{alert.rule_name} (Risk {alert.risk_score})",
                content={
                    "rule_id": alert.rule_id,
                    "severity": alert.severity,
                    "risk_score": alert.risk_score,
                    "evidence_confidence": alert.evidence_confidence,
                    "score_breakdown": alert.score_breakdown,
                    "reason": alert.reason,
                },
                evidence_refs=[str(alert.id), *alert.triggering_event_ids],
                created_by=actor.id,
            )
        )

    # Record recalled memory findings
    for mem in combined_recalled:
        db.add(
            InvestigationFinding(
                investigation_id=inv.id,
                finding_type="hindsight_recall",
                title=f"Recalled Memory ({mem.memory_type})",
                content={
                    "fact_id": mem.fact_id,
                    "text": mem.text,
                    "context": mem.context,
                    "tags": mem.tags,
                    "relevance_score": mem.relevance_score,
                },
                evidence_refs=[mem.fact_id],
                created_by=actor.id,
            )
        )

    # Record cross-account correlation findings
    if corr_summary.related_accounts:
        db.add(
            InvestigationFinding(
                investigation_id=inv.id,
                finding_type="correlation",
                title=f"Correlated Accounts ({len(corr_summary.related_accounts)})",
                content={
                    "related_accounts": corr_summary.related_accounts,
                    "shared_infrastructure": corr_summary.shared_infrastructure,
                    "clusters": [c.model_dump() for c in corr_summary.clusters],
                },
                evidence_refs=[
                    str(r.id)
                    for r in corr_summary.relationships
                    if r.source_type == "account" and r.target_type == "account"
                ],
                created_by=actor.id,
            )
        )

    # Record AI reasoning OR explicit deterministic summary when AI is unavailable
    if llm_resp.analysis is not None:
        inv.summary = llm_resp.analysis.investigation_summary
        db.add(
            InvestigationFinding(
                investigation_id=inv.id,
                finding_type="ai_hypothesis",
                title=f"Cyber LLM Analysis ({llm_resp.provider}/{llm_resp.model})",
                content=llm_resp.analysis.model_dump(),
                evidence_refs=llm_resp.analysis.evidence_references,
                created_by=actor.id,
            )
        )
    else:
        alert_summary = (
            "; ".join(a.reason for a in alerts[:3])
            if alerts
            else f"No deterministic alerts triggered across {len(events)} event(s) for {account.username}."
        )
        mem_note = (
            f" Recalled {len(combined_recalled)} historical Hindsight memor(ies)."
            if combined_recalled
            else ""
        )
        corr_note = (
            f" Linked to related account(s): {', '.join(corr_summary.related_accounts)}."
            if corr_summary.related_accounts
            else ""
        )
        inv.summary = (
            f"[Deterministic Mode — LLM {llm_resp.status}] {alert_summary}{mem_note}{corr_note}"
        )

    await record_audit_event(
        db,
        action="investigation.run",
        target_type="investigation",
        target_id=str(inv.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "account": account.username,
            "risk_score": inv.risk_score,
            "alerts_count": len(alerts),
            "recalled_memories": len(combined_recalled),
            "ai_available": inv.ai_available,
            "hindsight_available": inv.hindsight_available,
        },
    )
    await db.commit()
    return await get_investigation_detail(db, investigation_id=inv.id)


async def get_investigation_detail(
    db: AsyncSession,
    *,
    investigation_id: uuid.UUID,
) -> InvestigationDetail:
    """Assemble full investigation detail view from PostgreSQL."""
    inv = (
        await db.execute(
            select(Investigation)
            .options(selectinload(Investigation.primary_account))
            .execution_options(populate_existing=True)
            .where(Investigation.id == investigation_id)
        )
    ).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    findings_rows = list(
        (
            await db.execute(
                select(InvestigationFinding)
                .where(InvestigationFinding.investigation_id == inv.id)
                .order_by(InvestigationFinding.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    feedback_rows = list(
        (
            await db.execute(
                select(AnalystFeedback)
                .where(AnalystFeedback.investigation_id == inv.id)
                .order_by(AnalystFeedback.created_at.desc())
            )
        )
        .scalars()
        .all()
    )

    events = list(
        (
            await db.execute(
                select(SecurityEvent)
                .where(SecurityEvent.account_id == inv.primary_account_id)
                .order_by(SecurityEvent.event_timestamp.asc())
            )
        )
        .scalars()
        .all()
    )
    alerts = list(
        (
            await db.execute(
                select(Alert)
                .where(Alert.account_id == inv.primary_account_id)
                .order_by(Alert.risk_score.desc(), Alert.detected_at.desc())
            )
        )
        .scalars()
        .all()
    )
    mem_refs = list(
        (
            await db.execute(
                select(MemoryReference)
                .where(MemoryReference.investigation_id == inv.id)
                .order_by(MemoryReference.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    corr = await get_account_correlations(db, account_id=inv.primary_account_id)

    devices_map: dict[str, dict[str, Any]] = {}
    ips_map: dict[str, dict[str, Any]] = {}
    timeline: list[dict[str, Any]] = []
    for ev in events:
        if ev.device and ev.device.fingerprint not in devices_map:
            devices_map[ev.device.fingerprint] = {
                "id": str(ev.device.id),
                "fingerprint": ev.device.fingerprint,
                "os_name": ev.device.os_name,
                "browser": ev.device.browser,
                "is_managed": ev.device.is_managed,
            }
        if ev.ip_address and ev.ip_address.ip not in ips_map:
            ips_map[ev.ip_address.ip] = {
                "id": str(ev.ip_address.id),
                "ip": ev.ip_address.ip,
                "country": ev.ip_address.country,
                "city": ev.ip_address.city,
                "is_vpn_or_tor": ev.ip_address.is_vpn_or_tor,
            }
        timeline.append(
            {
                "id": str(ev.id),
                "timestamp": ev.event_timestamp.isoformat(),
                "event_type": ev.event_type,
                "outcome": ev.outcome,
                "ip": ev.ip_address.ip if ev.ip_address else None,
                "country": ev.ip_address.country if ev.ip_address else None,
                "device": ev.device.fingerprint if ev.device else None,
                "resource": ev.resource.name if ev.resource else None,
            }
        )

    related_incidents = [
        {
            "relationship_type": r.relationship_type,
            "source_label": r.source_label,
            "target_label": r.target_label,
            "description": r.description,
            "confidence": r.confidence,
            "evidence_type": r.evidence_type,
        }
        for r in corr.relationships
        if r.source_type == "account" and r.target_type == "account"
    ]

    return InvestigationDetail(
        id=inv.id,
        title=inv.title,
        status=inv.status,
        primary_account_id=inv.primary_account_id,
        username=inv.primary_account.username,
        privilege_tier=inv.primary_account.privilege_tier,
        risk_score=inv.risk_score,
        evidence_confidence=inv.evidence_confidence,
        analyst_verdict=inv.analyst_verdict,
        summary=inv.summary,
        ai_available=inv.ai_available,
        hindsight_available=inv.hindsight_available,
        analyst_notes=inv.analyst_notes,
        associated_devices=list(devices_map.values()),
        associated_ips=list(ips_map.values()),
        event_timeline=timeline,
        triggered_alerts=[to_alert_item(a).model_dump() for a in alerts],
        recalled_memories=[to_provenance_item(m).model_dump() for m in mem_refs],
        related_incidents=related_incidents,
        findings=[
            InvestigationFindingItem(
                id=f.id,
                finding_type=f.finding_type,
                title=f.title,
                content=f.content,
                evidence_refs=f.evidence_refs,
                created_at=f.created_at,
            )
            for f in findings_rows
        ],
        feedback_entries=[
            AnalystFeedbackItem(
                id=fb.id,
                verdict=fb.verdict,
                correction_notes=fb.correction_notes,
                retain_to_hindsight=fb.retain_to_hindsight,
                retained_provenance_id=fb.retained_provenance_id,
                retention_status=fb.retention_status,
                created_at=fb.created_at,
            )
            for fb in feedback_rows
        ],
        created_at=inv.created_at,
        updated_at=inv.updated_at,
        resolved_at=inv.resolved_at,
    )


async def list_investigations(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
    status_filter: str | None = None,
) -> list[InvestigationSummaryItem]:
    """List investigations ordered newest and highest risk first."""
    stmt = select(Investigation)
    if status_filter:
        stmt = stmt.where(Investigation.status == status_filter)
    stmt = stmt.order_by(Investigation.created_at.desc()).limit(limit).offset(offset)
    rows = list((await db.execute(stmt)).scalars().all())
    return [
        InvestigationSummaryItem(
            id=r.id,
            title=r.title,
            status=r.status,
            primary_account_id=r.primary_account_id,
            username=r.primary_account.username,
            risk_score=r.risk_score,
            evidence_confidence=r.evidence_confidence,
            analyst_verdict=r.analyst_verdict,
            ai_available=r.ai_available,
            hindsight_available=r.hindsight_available,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


async def submit_analyst_feedback(
    db: AsyncSession,
    *,
    investigation_id: uuid.UUID,
    payload: SubmitFeedbackRequest,
    actor: User,
    hindsight_adapter: HindsightAdapter,
    ip_address: str | None = None,
) -> InvestigationDetail:
    """Persist analyst verdict and retain distilled lesson into Hindsight memory."""
    inv = (
        await db.execute(select(Investigation).where(Investigation.id == investigation_id))
    ).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    inv.analyst_verdict = payload.verdict
    if payload.new_status is not None:
        inv.status = payload.new_status
    elif payload.verdict == "false_positive":
        inv.status = "false_positive"
    elif payload.verdict == "confirmed_malicious":
        inv.status = "confirmed"
    else:
        inv.status = "resolved"

    if inv.status in {"resolved", "closed", "false_positive"}:
        inv.resolved_at = datetime.now(timezone.utc)

    # Gather context tags for Hindsight retention
    events = list(
        (
            await db.execute(
                select(SecurityEvent).where(SecurityEvent.account_id == inv.primary_account_id)
            )
        )
        .scalars()
        .all()
    )
    ips = sorted({ev.ip_address.ip for ev in events if ev.ip_address})
    devices = sorted({ev.device.fingerprint for ev in events if ev.device})

    prov_id: uuid.UUID | None = None
    retention_status = "skipped"
    if payload.retain_to_hindsight:
        category = "false_positive" if payload.verdict == "false_positive" else "resolution"
        bank = "feedback" if payload.verdict == "false_positive" else "incidents"
        memory_text = (
            f"Investigation '{inv.title}' for account '{inv.primary_account.username}' "
            f"closed with analyst verdict '{payload.verdict}' (risk={inv.risk_score}). "
            f"Analyst notes: {payload.correction_notes}. "
            f"Observed IPs: {', '.join(ips[:6]) or 'none'}. "
            f"Observed devices: {', '.join(devices[:6]) or 'none'}."
        )
        ret = await retain_memory_with_provenance(
            db,
            adapter=hindsight_adapter,
            payload=MemoryRetainRequest(
                bank=bank,  # type: ignore[arg-type]
                category=category,  # type: ignore[arg-type]
                content=memory_text,
                context=f"investigation_verdict_{payload.verdict}",
                tags=[inv.primary_account.username, payload.verdict, *ips[:4], *devices[:4]],
                investigation_id=inv.id,
                account_id=inv.primary_account_id,
                occurred_at=datetime.now(timezone.utc),
                influence_note="Retained from analyst-validated investigation outcome.",
            ),
            actor=actor,
            ip_address=ip_address,
        )
        prov_id = ret.provenance_id
        retention_status = ret.retention_status

    fb = AnalystFeedback(
        investigation_id=inv.id,
        verdict=payload.verdict,
        correction_notes=payload.correction_notes,
        retain_to_hindsight=payload.retain_to_hindsight,
        retained_provenance_id=prov_id,
        retention_status=retention_status,
        created_by=actor.id,
    )
    db.add(fb)

    await record_audit_event(
        db,
        action="investigation.feedback",
        target_type="investigation",
        target_id=str(inv.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "verdict": payload.verdict,
            "status": inv.status,
            "retain_to_hindsight": payload.retain_to_hindsight,
            "retention_status": retention_status,
        },
    )
    await db.commit()
    return await get_investigation_detail(db, investigation_id=inv.id)


async def add_investigation_note(
    db: AsyncSession,
    *,
    investigation_id: uuid.UUID,
    note: str,
    evidence_refs: list[str],
    actor: User,
    ip_address: str | None = None,
) -> InvestigationDetail:
    """Append an analyst note and finding to an investigation."""
    inv = (
        await db.execute(select(Investigation).where(Investigation.id == investigation_id))
    ).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    inv.analyst_notes = f"{inv.analyst_notes}\n{note}".strip() if inv.analyst_notes else note
    db.add(
        InvestigationFinding(
            investigation_id=inv.id,
            finding_type="analyst_note",
            title=f"Analyst Note ({actor.username})",
            content={"note": note},
            evidence_refs=evidence_refs,
            created_by=actor.id,
        )
    )
    await record_audit_event(
        db,
        action="investigation.add_note",
        target_type="investigation",
        target_id=str(inv.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
    )
    await db.commit()
    return await get_investigation_detail(db, investigation_id=inv.id)


async def answer_workspace_question(
    db: AsyncSession,
    *,
    payload: AIWorkspaceQueryRequest,
    actor: User,
    hindsight_adapter: HindsightAdapter,
    llm_adapter: CyberLLMAdapter,
) -> AIWorkspaceQueryResponse:
    """Answer an analyst's question strictly grounded in PostgreSQL evidence and Hindsight memory."""
    target_account = payload.account_username.strip().lower() if payload.account_username else None

    if payload.investigation_id and not target_account:
        inv = (
            await db.execute(
                select(Investigation).where(Investigation.id == payload.investigation_id)
            )
        ).scalar_one_or_none()
        if inv:
            target_account = inv.primary_account.username

    acc_obj = None
    if target_account:
        acc_obj = (
            await db.execute(select(Account).where(Account.username == target_account))
        ).scalar_one_or_none()

    # Load matching events and alerts
    ev_stmt = select(SecurityEvent).order_by(SecurityEvent.event_timestamp.desc()).limit(25)
    al_stmt = select(Alert).order_by(Alert.risk_score.desc(), Alert.detected_at.desc()).limit(15)
    if acc_obj:
        ev_stmt = (
            select(SecurityEvent)
            .where(SecurityEvent.account_id == acc_obj.id)
            .order_by(SecurityEvent.event_timestamp.desc())
            .limit(25)
        )
        al_stmt = (
            select(Alert)
            .where(Alert.account_id == acc_obj.id)
            .order_by(Alert.risk_score.desc(), Alert.detected_at.desc())
            .limit(15)
        )

    events = list((await db.execute(ev_stmt)).scalars().all())
    alerts = list((await db.execute(al_stmt)).scalars().all())

    recall_res = await recall_memories_with_provenance(
        db,
        adapter=hindsight_adapter,
        payload=MemoryRecallRequest(
            bank="incidents",
            query=f"{target_account or ''} {payload.question}".strip(),
            investigation_id=payload.investigation_id,
            account_id=acc_obj.id if acc_obj else None,
        ),
        actor=actor,
        record_provenance=False,
    )
    feedback_res = await recall_memories_with_provenance(
        db,
        adapter=hindsight_adapter,
        payload=MemoryRecallRequest(
            bank="feedback",
            query=f"{target_account or ''} {payload.question}".strip(),
            investigation_id=payload.investigation_id,
            account_id=acc_obj.id if acc_obj else None,
        ),
        actor=actor,
        record_provenance=False,
    )
    recalled = [*recall_res.results, *feedback_res.results]
    hindsight_ok = recall_res.hindsight_available or feedback_res.hindsight_available

    correlations_list: list[dict[str, Any]] = []
    if acc_obj:
        corr = await get_account_correlations(db, account_id=acc_obj.id)
        correlations_list = [
            {
                "relationship_type": r.relationship_type,
                "source": r.source_label,
                "target": r.target_label,
                "description": r.description,
            }
            for r in corr.relationships
            if r.source_type == "account" and r.target_type == "account"
        ]

    packet = EvidencePacketRequest(
        investigation_id=payload.investigation_id,
        target_account=target_account or "soc_global",
        deterministic_alerts=[
            {
                "id": str(a.id),
                "account": a.account.username if a.account else "unknown",
                "rule_id": a.rule_id,
                "risk_score": a.risk_score,
                "reason": a.reason,
            }
            for a in alerts
        ],
        normalized_events=[
            {
                "id": str(e.id),
                "account": e.account.username,
                "timestamp": e.event_timestamp.isoformat(),
                "event_type": e.event_type,
                "outcome": e.outcome,
                "ip": e.ip_address.ip if e.ip_address else None,
                "device": e.device.fingerprint if e.device else None,
                "resource": e.resource.name if e.resource else None,
            }
            for e in events
        ],
        recalled_memories=[
            {"fact_id": m.fact_id, "text": m.text, "type": m.memory_type, "context": m.context}
            for m in recalled
        ],
        correlations=correlations_list,
        analyst_question=payload.question,
    )

    llm_resp = await run_cyber_analysis(
        db,
        adapter=llm_adapter,
        packet=packet,
        task_type="workspace_query",
        actor=actor,
    )

    memory_ctx = [
        {"fact_id": m.fact_id, "text": m.text, "type": m.memory_type, "context": m.context}
        for m in recalled
    ]

    if llm_resp.analysis is not None:
        return AIWorkspaceQueryResponse(
            question=payload.question,
            answer_mode="cyber_llm",
            llm_available=True,
            hindsight_available=hindsight_ok,
            answer_summary=llm_resp.analysis.investigation_summary,
            observed_facts=llm_resp.analysis.observed_facts,
            memory_context=memory_ctx,
            evidence_references=llm_resp.analysis.evidence_references,
            recommended_next_steps=llm_resp.analysis.recommended_next_steps,
            uncertainty=llm_resp.analysis.uncertainty,
        )

    # Honest deterministic fallback when LLM is unconfigured/unavailable
    facts = [
        f"Alert [{a.rule_id}, risk={a.risk_score}]: {a.reason}" for a in alerts[:5]
    ]
    if not facts and events:
        facts = [
            f"Event {e.event_timestamp.isoformat()}: {e.account.username} {e.event_type} ({e.outcome}) from {e.ip_address.ip if e.ip_address else 'no-ip'}"
            for e in events[:5]
        ]
    refs = [str(a.id) for a in alerts[:5]] + [str(e.id) for e in events[:5]]
    summary_parts = [
        f"Deterministic evidence summary ({len(alerts)} alert(s), {len(events)} event(s)"
        + (f", {len(recalled)} recalled Hindsight memor(ies)" if recalled else "")
        + ")."
    ]
    if correlations_list:
        summary_parts.append(
            f"Correlated links: {'; '.join(c['description'] for c in correlations_list[:3])}"
        )

    return AIWorkspaceQueryResponse(
        question=payload.question,
        answer_mode="deterministic_fallback",
        llm_available=False,
        hindsight_available=hindsight_ok,
        answer_summary=" ".join(summary_parts),
        observed_facts=facts or ["No matching alerts or events found for this scope."],
        memory_context=memory_ctx,
        evidence_references=refs,
        recommended_next_steps=[
            "Review triggering events and correlated accounts in the Investigation Workspace.",
            "Configure a Cyber LLM provider (Groq or local Ollama) in .env to enable natural-language synthesis.",
        ],
        uncertainty=[
            f"Cyber LLM unavailable ({llm_resp.status}: {llm_resp.error_detail or 'not configured'}); displaying verified PostgreSQL & Hindsight records only."
        ],
    )
