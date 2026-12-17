"""Authentication endpoints: bootstrap, login, logout, and current session profile."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedContext, extract_client_ip, get_auth_context
from app.db.session import get_db_session
from app.schemas.auth import (
    BootstrapAdminRequest,
    BootstrapStatusResponse,
    LoginRequest,
    LoginResponse,
    UserPublic,
)
from app.services.auth import (
    authenticate_user,
    bootstrap_first_admin,
    logout_session,
    needs_bootstrap,
    to_user_public,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/bootstrap-status", response_model=BootstrapStatusResponse)
async def get_bootstrap_status(
    db: AsyncSession = Depends(get_db_session),
) -> BootstrapStatusResponse:
    """Check whether the platform needs initial administrator creation."""
    return BootstrapStatusResponse(needs_bootstrap=await needs_bootstrap(db))


@router.post(
    "/bootstrap",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
async def bootstrap_admin(
    payload: BootstrapAdminRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> UserPublic:
    """Create the initial administrator when no user accounts exist."""
    user = await bootstrap_first_admin(db, payload, ip_address=extract_client_ip(request))
    return to_user_public(user)


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> LoginResponse:
    """Authenticate with username/email and password."""
    return await authenticate_user(
        db,
        payload,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    ctx: AuthenticatedContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db_session),
) -> None:
    """Revoke the current authentication session."""
    await logout_session(
        db,
        user=ctx.user,
        jti=ctx.jti,
        ip_address=extract_client_ip(request),
    )


@router.get("/me", response_model=UserPublic)
async def get_me(ctx: AuthenticatedContext = Depends(get_auth_context)) -> UserPublic:
    """Return the authenticated user's profile."""
    return to_user_public(ctx.user)
