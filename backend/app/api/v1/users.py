"""Administrator-only user and role management endpoints."""

import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, require_role
from app.db.models.auth import User
from app.db.session import get_db_session
from app.schemas.auth import CreateUserRequest, UpdateUserRequest, UserPublic
from app.services.auth import (
    create_user_by_admin,
    list_users,
    to_user_public,
    update_user_by_admin,
)

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=list[UserPublic])
async def get_users(
    _admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> list[UserPublic]:
    """List all platform users (Administrator only)."""
    users = await list_users(db)
    return [to_user_public(u) for u in users]


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: CreateUserRequest,
    request: Request,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> UserPublic:
    """Create a new analyst or administrator account (Administrator only)."""
    created = await create_user_by_admin(
        db,
        actor=admin,
        payload=payload,
        ip_address=extract_client_ip(request),
    )
    return to_user_public(created)


@router.patch("/{user_id}", response_model=UserPublic)
async def patch_user(
    user_id: uuid.UUID,
    payload: UpdateUserRequest,
    request: Request,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> UserPublic:
    """Update a user's role, status, or display name (Administrator only)."""
    updated = await update_user_by_admin(
        db,
        actor=admin,
        target_user_id=user_id,
        payload=payload,
        ip_address=extract_client_ip(request),
    )
    return to_user_public(updated)
