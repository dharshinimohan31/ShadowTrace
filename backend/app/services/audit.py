"""Audit logging service for security and analyst actions."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.auth import AuditLog


async def record_audit_event(
    db: AsyncSession,
    *,
    action: str,
    target_type: str,
    target_id: str | None = None,
    actor_user_id: uuid.UUID | None = None,
    actor_username: str | None = None,
    outcome: str = "success",
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
    notes: str | None = None,
) -> AuditLog:
    """Append an audit log entry to the current database session."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_username=actor_username,
        action=action,
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        ip_address=ip_address,
        details=details or {},
        notes=notes,
    )
    db.add(entry)
    await db.flush()
    return entry


async def list_audit_events(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
    action_filter: str | None = None,
) -> tuple[list[AuditLog], int]:
    """Retrieve paginated audit log entries ordered newest-first."""
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action_filter:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action_filter}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"%{action_filter}%"))

    stmt = stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    items = list((await db.execute(stmt)).scalars().all())
    total = int((await db.execute(count_stmt)).scalar_one())
    return items, total
