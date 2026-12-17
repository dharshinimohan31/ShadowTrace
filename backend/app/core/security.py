"""Security helpers: Argon2id password hashing, JWT tokens, and RBAC dependencies."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import uuid

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models.auth import User, UserSession
from app.db.session import get_db_session

password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)
JWT_ALGORITHM = "HS256"


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_access_token(
    user_id: uuid.UUID,
    username: str,
    role_name: str,
    expires_minutes: int | None = None,
) -> tuple[str, str, datetime]:
    """Create a signed JWT access token and return (token, jti, expires_at)."""
    settings = get_settings()
    ttl = expires_minutes if expires_minutes is not None else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ttl)
    jti = uuid.uuid4().hex

    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role_name,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token, jti, expires_at


def decode_access_token(token: str) -> dict[str, str | int]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@dataclass
class AuthenticatedContext:
    """Authenticated user and session JTI extracted from the request."""

    user: User
    jti: str


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db_session),
) -> AuthenticatedContext:
    """Authenticate Bearer JWT and verify active DB session + user."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    jti = str(payload.get("jti", ""))
    sub = str(payload.get("sub", ""))
    if not jti or not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        )

    try:
        user_uuid = uuid.UUID(sub)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
        ) from exc

    session_stmt = select(UserSession).where(
        UserSession.jti == jti,
        UserSession.user_id == user_uuid,
    )
    session_row = (await db.execute(session_stmt)).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if (
        session_row is None
        or session_row.revoked_at is not None
        or session_row.expires_at <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or been revoked.",
        )

    user_stmt = select(User).where(User.id == user_uuid)
    user = (await db.execute(user_stmt)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
        )

    return AuthenticatedContext(user=user, jti=jti)


async def get_current_user(
    ctx: AuthenticatedContext = Depends(get_auth_context),
) -> User:
    """Return the authenticated active user."""
    return ctx.user


def require_role(*allowed_roles: str):
    """Dependency factory enforcing RBAC role membership."""

    async def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return current_user

    return _role_guard


def extract_client_ip(request: Request) -> str | None:
    """Extract client IP safely for audit records."""
    if request.client:
        return request.client.host
    return None
