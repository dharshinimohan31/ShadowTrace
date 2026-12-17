"""SOC Dashboard overview API endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.schemas.dashboard import DashboardOverviewResponse
from app.services.dashboard import build_dashboard_overview

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
async def get_dashboard_overview(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DashboardOverviewResponse:
    """Return real PostgreSQL-backed SOC KPIs, trends, risk distribution, and recent activity."""
    return await build_dashboard_overview(db)
