"""Detection evaluation orchestration, threshold configuration, and alert persistence."""

from collections import defaultdict
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.alerts import Alert
from app.db.models.auth import User
from app.db.models.events import Account, SecurityEvent
from app.db.models.settings import AppSetting
from app.engine.detection.rules import DetectionCandidate, evaluate_account_events
from app.schemas.detection import (
    AlertItem,
    DetectionRunResponse,
    DetectionThresholds,
    UpdateAlertVerdictRequest,
)
from app.services.audit import record_audit_event

THRESHOLDS_KEY = "detection_thresholds"


def to_alert_item(alert: Alert) -> AlertItem:
    """Serialize ORM Alert into API response contract."""
    return AlertItem(
        id=alert.id,
        rule_id=alert.rule_id,
        rule_name=alert.rule_name,
        severity=alert.severity,
        risk_score=alert.risk_score,
        evidence_confidence=alert.evidence_confidence,
        score_breakdown=alert.score_breakdown,
        risk_indicators=alert.risk_indicators,
        triggering_event_ids=alert.triggering_event_ids,
        account_id=alert.account_id,
        username=alert.account.username if alert.account else "unknown",
        privilege_tier=alert.account.privilege_tier if alert.account else "standard",
        reason=alert.reason,
        status=alert.status,
        analyst_verdict=alert.analyst_verdict,
        detected_at=alert.detected_at,
    )


async def get_detection_thresholds(db: AsyncSession) -> DetectionThresholds:
    """Load detection thresholds from PostgreSQL or return defaults."""
    row = (
        await db.execute(select(AppSetting).where(AppSetting.key == THRESHOLDS_KEY))
    ).scalar_one_or_none()
    if row is None:
        return DetectionThresholds()
    return DetectionThresholds(**row.value)


async def save_detection_thresholds(
    db: AsyncSession,
    *,
    actor: User,
    thresholds: DetectionThresholds,
    ip_address: str | None = None,
) -> DetectionThresholds:
    """Persist updated detection thresholds and record audit entry."""
    row = (
        await db.execute(select(AppSetting).where(AppSetting.key == THRESHOLDS_KEY))
    ).scalar_one_or_none()
    if row is None:
        row = AppSetting(
            key=THRESHOLDS_KEY,
            value=thresholds.model_dump(),
            description="Configurable deterministic identity detection thresholds.",
        )
        db.add(row)
    else:
        row.value = thresholds.model_dump()

    await record_audit_event(
        db,
        action="detection.update_thresholds",
        target_type="app_setting",
        target_id=THRESHOLDS_KEY,
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details=thresholds.model_dump(),
    )
    await db.commit()
    return thresholds


async def run_detection_engine(
    db: AsyncSession,
    *,
    actor: User,
    dataset_id: uuid.UUID | None = None,
    ip_address: str | None = None,
) -> DetectionRunResponse:
    """Run deterministic rules across stored security events and persist deduplicated alerts."""
    thresholds = await get_detection_thresholds(db)

    stmt = select(SecurityEvent).order_by(SecurityEvent.event_timestamp.asc())
    if dataset_id is not None:
        stmt = stmt.where(SecurityEvent.dataset_id == dataset_id)
    events = list((await db.execute(stmt)).scalars().all())

    grouped: dict[uuid.UUID, list[SecurityEvent]] = defaultdict(list)
    for ev in events:
        grouped[ev.account_id].append(ev)

    candidates: list[DetectionCandidate] = []
    for account_events in grouped.values():
        candidates.extend(evaluate_account_events(account_events, thresholds))

    existing_fps: set[str] = set()
    if candidates:
        fps = [c.alert_fingerprint for c in candidates]
        for start in range(0, len(fps), 500):
            chunk = fps[start : start + 500]
            rows = (
                await db.execute(
                    select(Alert.alert_fingerprint).where(Alert.alert_fingerprint.in_(chunk))
                )
            ).scalars().all()
            existing_fps.update(rows)

    created_alerts: list[Alert] = []
    skipped = 0
    for c in candidates:
        if c.alert_fingerprint in existing_fps:
            skipped += 1
            continue
        existing_fps.add(c.alert_fingerprint)
        alert = Alert(
            alert_fingerprint=c.alert_fingerprint,
            rule_id=c.rule_id,
            rule_name=c.rule_name,
            severity=c.severity,
            risk_score=c.risk_score,
            evidence_confidence=c.evidence_confidence,
            score_breakdown=c.score_breakdown,
            risk_indicators=c.risk_indicators,
            triggering_event_ids=c.triggering_event_ids,
            account_id=uuid.UUID(c.account_id),
            reason=c.reason,
            status="open",
            analyst_verdict="pending",
            detected_at=c.detected_at,
        )
        db.add(alert)
        created_alerts.append(alert)

    await db.flush()
    for alert in created_alerts:
        await db.refresh(alert)

    await record_audit_event(
        db,
        action="detection.run",
        target_type="security_events",
        target_id=str(dataset_id) if dataset_id else "all",
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "events_evaluated": len(events),
            "accounts_evaluated": len(grouped),
            "rules_triggered": len(candidates),
            "new_alerts_created": len(created_alerts),
            "duplicate_alerts_skipped": skipped,
        },
    )
    await db.commit()

    return DetectionRunResponse(
        events_evaluated=len(events),
        accounts_evaluated=len(grouped),
        rules_triggered=len(candidates),
        new_alerts_created=len(created_alerts),
        duplicate_alerts_skipped=skipped,
        alerts=[to_alert_item(a) for a in created_alerts],
    )


async def list_alerts(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
    severity: str | None = None,
    status_filter: str | None = None,
    search: str | None = None,
) -> tuple[list[Alert], int]:
    """Query alerts ordered by highest risk score and newest detection time."""
    stmt = select(Alert).join(Account, Alert.account_id == Account.id)
    count_stmt = select(func.count(Alert.id)).join(Account, Alert.account_id == Account.id)

    if severity and severity.strip():
        sev = severity.strip().lower()
        stmt = stmt.where(Alert.severity == sev)
        count_stmt = count_stmt.where(Alert.severity == sev)

    if status_filter and status_filter.strip():
        st = status_filter.strip().lower()
        stmt = stmt.where(Alert.status == st)
        count_stmt = count_stmt.where(Alert.status == st)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        clause = Account.username.ilike(pattern) | Alert.rule_name.ilike(pattern) | Alert.reason.ilike(pattern)
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)

    stmt = (
        stmt.order_by(Alert.risk_score.desc(), Alert.detected_at.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list((await db.execute(stmt)).scalars().all())
    total = int((await db.execute(count_stmt)).scalar_one())
    return items, total


async def update_alert_verdict(
    db: AsyncSession,
    *,
    alert_id: uuid.UUID,
    payload: UpdateAlertVerdictRequest,
    actor: User,
    ip_address: str | None = None,
) -> Alert:
    """Record analyst verdict and optional status update on an alert."""
    alert = (await db.execute(select(Alert).where(Alert.id == alert_id))).scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")

    alert.analyst_verdict = payload.analyst_verdict
    if payload.status is not None:
        alert.status = payload.status

    await record_audit_event(
        db,
        action="alerts.verdict_updated",
        target_type="alert",
        target_id=str(alert.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "analyst_verdict": alert.analyst_verdict,
            "status": alert.status,
            "rule_id": alert.rule_id,
        },
    )
    await db.commit()
    await db.refresh(alert)
    return alert
