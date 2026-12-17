"""Authentication and user account management service."""

from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.db.models.auth import Role, User, UserSession
from app.schemas.auth import (
    BootstrapAdminRequest,
    CreateUserRequest,
    LoginRequest,
    LoginResponse,
    UpdateUserRequest,
    UserPublic,
)
from app.services.audit import record_audit_event

DEFAULT_ROLES = {
    "analyst": "SOC Analyst: investigates alerts, manages cases, and records feedback.",
    "admin": "Administrator: manages users, roles, system settings, and audit logs.",
}


def to_user_public(user: User) -> UserPublic:
    """Convert ORM User into public response schema."""
    return UserPublic(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role.name if user.role else "analyst",
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


async def ensure_default_roles(db: AsyncSession) -> dict[str, Role]:
    """Ensure built-in analyst and admin roles exist."""
    existing = list((await db.execute(select(Role))).scalars().all())
    role_map = {r.name: r for r in existing}

    created = False
    for name, desc in DEFAULT_ROLES.items():
        if name not in role_map:
            role = Role(name=name, description=desc)
            db.add(role)
            role_map[name] = role
            created = True

    if created:
        await db.flush()
    return role_map


async def needs_bootstrap(db: AsyncSession) -> bool:
    """Return True only when zero user accounts exist in the database."""
    count = int((await db.execute(select(func.count(User.id)))).scalar_one())
    return count == 0


async def bootstrap_first_admin(
    db: AsyncSession,
    payload: BootstrapAdminRequest,
    ip_address: str | None = None,
) -> User:
    """Create the initial administrator account when no users exist yet."""
    if not await needs_bootstrap(db):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Initial administrator has already been bootstrapped.",
        )

    roles = await ensure_default_roles(db)
    admin_role = roles["admin"]
    user = User(
        email=payload.email.strip().lower(),
        username=payload.username.strip().lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=admin_role.id,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    await record_audit_event(
        db,
        action="auth.bootstrap_admin",
        target_type="user",
        target_id=str(user.id),
        actor_user_id=user.id,
        actor_username=user.username,
        ip_address=ip_address,
        details={"role": "admin"},
    )
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(
    db: AsyncSession,
    payload: LoginRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> LoginResponse:
    """Verify credentials, persist a tracked session, and issue a JWT."""
    identifier = payload.username_or_email.strip().lower()
    stmt = select(User).where(
        or_(User.username == identifier, User.email == identifier)
    )
    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        await record_audit_event(
            db,
            action="auth.login_failed",
            target_type="auth",
            target_id=identifier,
            outcome="failure",
            ip_address=ip_address,
            details={"reason": "invalid_credentials"},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user.is_active:
        await record_audit_event(
            db,
            action="auth.login_blocked",
            target_type="user",
            target_id=str(user.id),
            actor_user_id=user.id,
            actor_username=user.username,
            outcome="failure",
            ip_address=ip_address,
            details={"reason": "inactive_account"},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    role_name = user.role.name if user.role else "analyst"
    token, jti, expires_at = create_access_token(user.id, user.username, role_name)
    now = datetime.now(timezone.utc)
    user.last_login_at = now

    session_row = UserSession(
        jti=jti,
        user_id=user.id,
        issued_at=now,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent[:255] if user_agent else None,
    )
    db.add(session_row)

    await record_audit_event(
        db,
        action="auth.login_success",
        target_type="user",
        target_id=str(user.id),
        actor_user_id=user.id,
        actor_username=user.username,
        ip_address=ip_address,
        details={"role": role_name},
    )
    await db.commit()
    await db.refresh(user)

    return LoginResponse(
        access_token=token,
        expires_at=expires_at,
        user=to_user_public(user),
    )


async def logout_session(
    db: AsyncSession,
    *,
    user: User,
    jti: str,
    ip_address: str | None = None,
) -> None:
    """Revoke the current JWT session and audit the logout."""
    stmt = select(UserSession).where(UserSession.jti == jti, UserSession.user_id == user.id)
    session_row = (await db.execute(stmt)).scalar_one_or_none()
    if session_row and session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(timezone.utc)

    await record_audit_event(
        db,
        action="auth.logout",
        target_type="user",
        target_id=str(user.id),
        actor_user_id=user.id,
        actor_username=user.username,
        ip_address=ip_address,
    )
    await db.commit()


async def list_users(db: AsyncSession) -> list[User]:
    """Return all users ordered by creation time."""
    stmt = select(User).order_by(User.created_at.asc())
    return list((await db.execute(stmt)).scalars().all())


async def create_user_by_admin(
    db: AsyncSession,
    *,
    actor: User,
    payload: CreateUserRequest,
    ip_address: str | None = None,
) -> User:
    """Create a new analyst or admin user."""
    roles = await ensure_default_roles(db)
    target_role = roles.get(payload.role)
    if target_role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role: {payload.role}",
        )

    email = payload.email.strip().lower()
    username = payload.username.strip().lower()
    dup_stmt = select(User).where(or_(User.email == email, User.username == username))
    if (await db.execute(dup_stmt)).scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email or username already exists.",
        )

    new_user = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=target_role.id,
        is_active=True,
    )
    db.add(new_user)
    await db.flush()

    await record_audit_event(
        db,
        action="users.create",
        target_type="user",
        target_id=str(new_user.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={"username": username, "role": payload.role},
    )
    await db.commit()
    await db.refresh(new_user)
    return new_user


async def update_user_by_admin(
    db: AsyncSession,
    *,
    actor: User,
    target_user_id: uuid.UUID,
    payload: UpdateUserRequest,
    ip_address: str | None = None,
) -> User:
    """Update a user's role, activation status, or full name."""
    stmt = select(User).where(User.id == target_user_id)
    target = (await db.execute(stmt)).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target.id == actor.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )

    changes: dict[str, str | bool] = {}
    if payload.role is not None:
        roles = await ensure_default_roles(db)
        role_obj = roles.get(payload.role)
        if role_obj is None:
            raise HTTPException(status_code=400, detail="Invalid role.")
        target.role_id = role_obj.id
        changes["role"] = payload.role

    if payload.is_active is not None:
        target.is_active = payload.is_active
        changes["is_active"] = payload.is_active

    if payload.full_name is not None:
        target.full_name = payload.full_name.strip()
        changes["full_name"] = target.full_name

    await record_audit_event(
        db,
        action="users.update",
        target_type="user",
        target_id=str(target.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details=changes,
    )
    await db.commit()
    await db.refresh(target)
    return target
