"""Backend PostgreSQL aggregation service for the SOC Overview Dashboard."""

from collections import defaultdict

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.alerts import Alert
from app.db.models.auth import AuditLog
from app.db.models.events import IPAddress, SecurityEvent
from app.db.models.investigations import Case, Investigation
from app.db.models.memory import MemoryReference
from app.schemas.dashboard import (
    DashboardKPIs,
    DashboardOverviewResponse,
    RiskDistributionPoint,
    TrendPoint,
)


async def build_dashboard_overview(db: AsyncSession) -> DashboardOverviewResponse:
    """Compute genuine SOC metrics, trends, and activity directly from PostgreSQL."""
    total_events = int((await db.execute(select(func.count(SecurityEvent.id)))).scalar_one())

    suspicious_events = int(
        (
            await db.execute(
                select(func.count(SecurityEvent.id))
                .outerjoin(IPAddress, SecurityEvent.ip_id == IPAddress.id)
                .where(
                    or_(
                        SecurityEvent.outcome.in_(["failure", "blocked"]),
                        IPAddress.is_vpn_or_tor.is_(True),
                    )
                )
            )
        ).scalar_one()
    )

    critical_alerts = int(
        (
            await db.execute(select(func.count(Alert.id)).where(Alert.severity == "critical"))
        ).scalar_one()
    )

    high_risk_accounts = int(
        (
            await db.execute(
                select(func.count(func.distinct(Alert.account_id))).where(Alert.risk_score >= 65)
            )
        ).scalar_one()
    )

    open_investigations = int(
        (
            await db.execute(
                select(func.count(Investigation.id)).where(
                    Investigation.status.in_(["open", "investigating", "awaiting_review"])
                )
            )
        ).scalar_one()
    )

    cases_awaiting_review = int(
        (
            await db.execute(
                select(func.count(Case.id)).where(
                    Case.status.in_(["new", "investigating", "awaiting_review"])
                )
            )
        ).scalar_one()
    )

    total_cases = int((await db.execute(select(func.count(Case.id)))).scalar_one())
    mem_count = int((await db.execute(select(func.count(MemoryReference.id)))).scalar_one())

    # Risk distribution across alerts
    sev_rows = (
        await db.execute(select(Alert.severity, func.count(Alert.id)).group_by(Alert.severity))
    ).all()
    sev_map = {str(k): int(v) for k, v in sev_rows}
    risk_distribution = [
        RiskDistributionPoint(severity=sev, count=sev_map.get(sev, 0))
        for sev in ("critical", "high", "medium", "low")
    ]

    # Time-bucketed event and alert trends (grouped by UTC date)
    all_events = list(
        (
            await db.execute(
                select(SecurityEvent)
                .options(selectinload(SecurityEvent.ip_address))
                .order_by(SecurityEvent.event_timestamp.asc())
            )
        )
        .scalars()
        .all()
    )
    all_alerts = list(
        (
            await db.execute(
                select(Alert)
                .options(selectinload(Alert.account))
                .order_by(Alert.risk_score.desc(), Alert.detected_at.desc())
            )
        )
        .scalars()
        .all()
    )

    trend_buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {"events": 0, "suspicious": 0, "alerts": 0}
    )
    for ev in all_events:
        day = ev.event_timestamp.strftime("%Y-%m-%d")
        trend_buckets[day]["events"] += 1
        if ev.outcome in {"failure", "blocked"} or (
            ev.ip_address and ev.ip_address.is_vpn_or_tor
        ):
            trend_buckets[day]["suspicious"] += 1

    for al in all_alerts:
        day = al.detected_at.strftime("%Y-%m-%d")
        trend_buckets[day]["alerts"] += 1

    activity_trends = [
        TrendPoint(
            bucket=day,
            events=vals["events"],
            suspicious=vals["suspicious"],
            alerts=vals["alerts"],
        )
        for day, vals in sorted(trend_buckets.items())
    ]

    # High-priority investigations
    hp_invs = list(
        (
            await db.execute(
                select(Investigation)
                .options(selectinload(Investigation.primary_account))
                .order_by(Investigation.risk_score.desc(), Investigation.created_at.desc())
                .limit(6)
            )
        )
        .scalars()
        .all()
    )
    high_priority_investigations = [
        {
            "id": str(inv.id),
            "title": inv.title,
            "username": inv.primary_account.username,
            "status": inv.status,
            "risk_score": inv.risk_score,
            "analyst_verdict": inv.analyst_verdict,
            "hindsight_available": inv.hindsight_available,
        }
        for inv in hp_invs
    ]

    recent_alerts = [
        {
            "id": str(al.id),
            "username": al.account.username if al.account else "unknown",
            "rule_name": al.rule_name,
            "severity": al.severity,
            "risk_score": al.risk_score,
            "detected_at": al.detected_at.isoformat(),
        }
        for al in all_alerts[:6]
    ]

    mem_rows = list(
        (
            await db.execute(
                select(MemoryReference).order_by(MemoryReference.created_at.desc()).limit(6)
            )
        )
        .scalars()
        .all()
    )
    memory_activity = [
        {
            "id": str(m.id),
            "direction": m.direction,
            "category": m.memory_category,
            "bank": m.hindsight_bank_id,
            "status": m.retention_status,
            "preview": m.content_text[:140],
            "created_at": m.created_at.isoformat(),
        }
        for m in mem_rows
    ]

    audit_rows = list(
        (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(8)))
        .scalars()
        .all()
    )
    recent_analyst_actions = [
        {
            "id": str(a.id),
            "actor": a.actor_username or "system",
            "action": a.action,
            "target_type": a.target_type,
            "outcome": a.outcome,
            "created_at": a.created_at.isoformat(),
        }
        for a in audit_rows
    ]

    return DashboardOverviewResponse(
        kpis=DashboardKPIs(
            total_events=total_events,
            suspicious_events=suspicious_events,
            critical_alerts=critical_alerts,
            high_risk_accounts=high_risk_accounts,
            open_investigations=open_investigations,
            cases_awaiting_review=cases_awaiting_review,
            total_cases=total_cases,
            memory_references_count=mem_count,
        ),
        risk_distribution=risk_distribution,
        activity_trends=activity_trends,
        high_priority_investigations=high_priority_investigations,
        recent_alerts=recent_alerts,
        memory_activity=memory_activity,
        recent_analyst_actions=recent_analyst_actions,
    )
