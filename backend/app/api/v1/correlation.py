"""Cross-incident correlation and threat graph API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.engine.correlation.service import (
    build_threat_graph,
    get_account_correlations,
    run_correlation_engine,
)
from app.schemas.correlation import (
    AccountCorrelationSummary,
    CorrelationRunResponse,
    ThreatGraphResponse,
)

router = APIRouter(prefix="/correlation", tags=["Cross-Incident Correlation"])


@router.post("/run", response_model=CorrelationRunResponse)
async def trigger_correlation(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CorrelationRunResponse:
    """Evaluate events and alerts to build evidence-backed correlation edges and clusters."""
    return await run_correlation_engine(
        db,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )


@router.get("/graph", response_model=ThreatGraphResponse)
async def get_threat_graph(
    min_severity: str | None = Query(default=None),
    account: str | None = Query(default=None, max_length=128),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ThreatGraphResponse:
    """Return interactive threat graph nodes, evidence-backed edges, and incident clusters."""
    return await build_threat_graph(
        db,
        min_severity=min_severity,
        account_filter=account,
    )


@router.get("/account/{account_id}", response_model=AccountCorrelationSummary)
async def get_account_correlation(
    account_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> AccountCorrelationSummary:
    """Return correlated accounts, shared infrastructure, and clusters for an account."""
    return await get_account_correlations(db, account_id=account_id)
