"""Case management service with lifecycle tracking, evidence attachment, and audit trail."""

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.auth import AuditLog, User
from app.db.models.investigations import (
    Case,
    CaseInvestigation,
    EvidenceItem,
    Investigation,
)
from app.schemas.cases import (
    AttachEvidenceRequest,
    CaseDetailResponse,
    CreateCaseRequest,
    EvidenceItemResponse,
    UpdateCaseRequest,
)
from app.services.audit import record_audit_event


async def _next_case_number(db: AsyncSession) -> str:
    count = int((await db.execute(select(func.count(Case.id)))).scalar_one())
    year = datetime.now(timezone.utc).year
    return f"CASE-{year}-{count + 1:04d}"


async def create_case(
    db: AsyncSession,
    *,
    payload: CreateCaseRequest,
    actor: User,
    ip_address: str | None = None,
) -> CaseDetailResponse:
    """Create a new SOC case and optionally attach initial investigations."""
    case_number = await _next_case_number(db)
    case_obj = Case(
        case_number=case_number,
        title=payload.title.strip(),
        description=payload.description.strip(),
        status="new",
        severity=payload.severity,
        priority=payload.priority,
        assigned_to=payload.assigned_to or actor.id,
        created_by=actor.id,
    )
    db.add(case_obj)
    await db.flush()

    for inv_id in payload.investigation_ids:
        inv = (
            await db.execute(select(Investigation).where(Investigation.id == inv_id))
        ).scalar_one_or_none()
        if inv is None:
            raise HTTPException(status_code=404, detail=f"Investigation {inv_id} not found.")
        db.add(CaseInvestigation(case_id=case_obj.id, investigation_id=inv_id))

    await record_audit_event(
        db,
        action="cases.create",
        target_type="case",
        target_id=str(case_obj.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "case_number": case_number,
            "severity": payload.severity,
            "priority": payload.priority,
        },
    )
    await db.commit()
    return await get_case_detail(db, case_id=case_obj.id)


async def list_cases(
    db: AsyncSession,
    *,
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[CaseDetailResponse]:
    """List cases ordered newest-first."""
    stmt = select(Case)
    if status_filter:
        stmt = stmt.where(Case.status == status_filter)
    stmt = stmt.order_by(Case.created_at.desc()).limit(limit).offset(offset)
    cases = list((await db.execute(stmt)).scalars().all())
    return [await get_case_detail(db, case_id=c.id) for c in cases]


async def get_case_detail(db: AsyncSession, *, case_id: uuid.UUID) -> CaseDetailResponse:
    """Fetch complete case details, attached investigations, evidence, and audit history."""
    case_obj = (
        await db.execute(
            select(Case)
            .options(selectinload(Case.evidence_items))
            .execution_options(populate_existing=True)
            .where(Case.id == case_id)
        )
    ).scalar_one_or_none()
    if case_obj is None:
        raise HTTPException(status_code=404, detail="Case not found.")

    assignee_username: str | None = None
    if case_obj.assigned_to:
        assignee = (
            await db.execute(select(User).where(User.id == case_obj.assigned_to))
        ).scalar_one_or_none()
        if assignee:
            assignee_username = assignee.username

    link_rows = list(
        (
            await db.execute(
                select(CaseInvestigation).where(CaseInvestigation.case_id == case_obj.id)
            )
        )
        .scalars()
        .all()
    )
    attached_investigations: list[dict] = []
    if link_rows:
        inv_ids = [r.investigation_id for r in link_rows]
        invs = list(
            (
                await db.execute(
                    select(Investigation)
                    .options(selectinload(Investigation.primary_account))
                    .where(Investigation.id.in_(inv_ids))
                )
            )
            .scalars()
            .all()
        )
        for inv in invs:
            attached_investigations.append(
                {
                    "id": str(inv.id),
                    "title": inv.title,
                    "username": inv.primary_account.username,
                    "status": inv.status,
                    "risk_score": inv.risk_score,
                    "analyst_verdict": inv.analyst_verdict,
                }
            )

    evidence_rows = list(
        (
            await db.execute(
                select(EvidenceItem)
                .where(EvidenceItem.case_id == case_obj.id)
                .order_by(EvidenceItem.created_at.desc())
            )
        )
        .scalars()
        .all()
    )

    audit_rows = list(
        (
            await db.execute(
                select(AuditLog)
                .where(AuditLog.target_type == "case", AuditLog.target_id == str(case_obj.id))
                .order_by(AuditLog.created_at.desc())
                .limit(50)
            )
        )
        .scalars()
        .all()
    )

    return CaseDetailResponse(
        id=case_obj.id,
        case_number=case_obj.case_number,
        title=case_obj.title,
        description=case_obj.description,
        status=case_obj.status,
        severity=case_obj.severity,
        priority=case_obj.priority,
        assigned_to=case_obj.assigned_to,
        assigned_username=assignee_username,
        hypotheses=case_obj.hypotheses,
        analyst_findings=case_obj.analyst_findings,
        remediation_notes=case_obj.remediation_notes,
        resolution_summary=case_obj.resolution_summary,
        attached_investigations=attached_investigations,
        evidence_items=[
            EvidenceItemResponse(
                id=ev.id,
                evidence_type=ev.evidence_type,
                reference_id=ev.reference_id,
                summary=ev.summary,
                details=ev.details,
                created_at=ev.created_at,
            )
            for ev in evidence_rows
        ],
        audit_history=[
            {
                "id": str(a.id),
                "action": a.action,
                "actor_username": a.actor_username,
                "details": a.details,
                "created_at": a.created_at.isoformat(),
            }
            for a in audit_rows
        ],
        created_at=case_obj.created_at,
        updated_at=case_obj.updated_at,
        resolved_at=case_obj.resolved_at,
    )


async def update_case(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    payload: UpdateCaseRequest,
    actor: User,
    ip_address: str | None = None,
) -> CaseDetailResponse:
    """Update case status, assignment, hypotheses, findings, or resolution."""
    case_obj = (await db.execute(select(Case).where(Case.id == case_id))).scalar_one_or_none()
    if case_obj is None:
        raise HTTPException(status_code=404, detail="Case not found.")

    changes: dict[str, object] = {}
    if payload.title is not None:
        case_obj.title = payload.title.strip()
        changes["title"] = case_obj.title
    if payload.description is not None:
        case_obj.description = payload.description.strip()
        changes["description_updated"] = True
    if payload.status is not None:
        case_obj.status = payload.status
        changes["status"] = payload.status
        if payload.status in {"resolved", "closed", "false_positive"}:
            case_obj.resolved_at = datetime.now(timezone.utc)
    if payload.severity is not None:
        case_obj.severity = payload.severity
        changes["severity"] = payload.severity
    if payload.priority is not None:
        case_obj.priority = payload.priority
        changes["priority"] = payload.priority
    if payload.assigned_to is not None:
        assignee = (
            await db.execute(select(User).where(User.id == payload.assigned_to))
        ).scalar_one_or_none()
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assignee user not found.")
        case_obj.assigned_to = payload.assigned_to
        changes["assigned_to"] = assignee.username
    if payload.hypotheses is not None:
        case_obj.hypotheses = payload.hypotheses
        changes["hypotheses_count"] = len(payload.hypotheses)
    if payload.analyst_findings is not None:
        case_obj.analyst_findings = payload.analyst_findings
        changes["findings_count"] = len(payload.analyst_findings)
    if payload.remediation_notes is not None:
        case_obj.remediation_notes = payload.remediation_notes
        changes["remediation_updated"] = True
    if payload.resolution_summary is not None:
        case_obj.resolution_summary = payload.resolution_summary
        changes["resolution_updated"] = True

    await record_audit_event(
        db,
        action="cases.update",
        target_type="case",
        target_id=str(case_obj.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details=changes,
    )
    await db.commit()
    return await get_case_detail(db, case_id=case_obj.id)


async def attach_investigation_to_case(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    investigation_id: uuid.UUID,
    actor: User,
    ip_address: str | None = None,
) -> CaseDetailResponse:
    """Attach an investigation to a case."""
    case_obj = (await db.execute(select(Case).where(Case.id == case_id))).scalar_one_or_none()
    if case_obj is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    inv = (
        await db.execute(select(Investigation).where(Investigation.id == investigation_id))
    ).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    existing = (
        await db.execute(
            select(CaseInvestigation).where(
                CaseInvestigation.case_id == case_id,
                CaseInvestigation.investigation_id == investigation_id,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        db.add(CaseInvestigation(case_id=case_id, investigation_id=investigation_id))
        await record_audit_event(
            db,
            action="cases.attach_investigation",
            target_type="case",
            target_id=str(case_id),
            actor_user_id=actor.id,
            actor_username=actor.username,
            ip_address=ip_address,
            details={"investigation_id": str(investigation_id)},
        )
        await db.commit()
    return await get_case_detail(db, case_id=case_id)


async def attach_evidence_to_case(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    payload: AttachEvidenceRequest,
    actor: User,
    ip_address: str | None = None,
) -> CaseDetailResponse:
    """Attach an evidence item or note to a case."""
    case_obj = (await db.execute(select(Case).where(Case.id == case_id))).scalar_one_or_none()
    if case_obj is None:
        raise HTTPException(status_code=404, detail="Case not found.")

    item = EvidenceItem(
        case_id=case_id,
        evidence_type=payload.evidence_type,
        reference_id=payload.reference_id,
        summary=payload.summary.strip(),
        details=payload.details,
        added_by=actor.id,
    )
    db.add(item)
    await db.flush()

    await record_audit_event(
        db,
        action="cases.attach_evidence",
        target_type="case",
        target_id=str(case_id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={"evidence_id": str(item.id), "evidence_type": payload.evidence_type},
    )
    await db.commit()
    return await get_case_detail(db, case_id=case_id)
