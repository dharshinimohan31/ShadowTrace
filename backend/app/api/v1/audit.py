"""Audit log query endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_role
from app.db.models.auth import User
from app.db.session import get_db_session
from app.schemas.auth import AuditLogEntry, PaginatedAuditLogs
from app.services.audit import list_audit_events

router = APIRouter(prefix="/audit-logs", tags=["Audit History"])


@router.get("", response_model=PaginatedAuditLogs)
async def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None, max_length=128),
    _admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> PaginatedAuditLogs:
    """Return paginated audit log history (Administrator only)."""
    items, total = await list_audit_events(
        db, limit=limit, offset=offset, action_filter=action
    )
    return PaginatedAuditLogs(
        items=[
            AuditLogEntry(
                id=entry.id,
                actor_user_id=entry.actor_user_id,
                actor_username=entry.actor_username,
                action=entry.action,
                target_type=entry.target_type,
                target_id=entry.target_id,
                outcome=entry.outcome,
                ip_address=entry.ip_address,
                details=entry.details,
                notes=entry.notes,
                created_at=entry.created_at,
            )
            for entry in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
