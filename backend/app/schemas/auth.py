"""Pydantic contracts for authentication, users, roles, and audit logs."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field


RoleName = Literal["analyst", "admin"]


class UserPublic(BaseModel):
    """Public user profile returned to authenticated clients."""

    id: uuid.UUID
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class LoginRequest(BaseModel):
    """Login credentials payload."""

    username_or_email: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    """Authenticated login response."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserPublic


class BootstrapAdminRequest(BaseModel):
    """First-run administrator bootstrap payload (only valid when zero users exist)."""

    email: str = Field(min_length=5, max_length=255)
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=10, max_length=256)


class BootstrapStatusResponse(BaseModel):
    """Reports whether initial admin bootstrap is required."""

    needs_bootstrap: bool


class CreateUserRequest(BaseModel):
    """Admin-only user creation payload."""

    email: str = Field(min_length=5, max_length=255)
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=10, max_length=256)
    role: RoleName = "analyst"


class UpdateUserRequest(BaseModel):
    """Admin-only user role/activation update payload."""

    role: RoleName | None = None
    is_active: bool | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=128)


class AuditLogEntry(BaseModel):
    """Audit log record contract."""

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    actor_username: str | None = None
    action: str
    target_type: str
    target_id: str | None = None
    outcome: str
    ip_address: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None
    created_at: datetime


class PaginatedAuditLogs(BaseModel):
    """Paginated audit history response."""

    items: list[AuditLogEntry]
    total: int
    limit: int
    offset: int
