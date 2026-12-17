"""Detection engine execution, threshold configuration, and alerts API endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user, require_role
from app.db.models.alerts import Alert
from app.db.models.auth import User
from app.db.session import get_db_session
from app.engine.detection.service import (
    get_detection_thresholds,
    list_alerts,
    run_detection_engine,
    save_detection_thresholds,
    to_alert_item,
    update_alert_verdict,
)
from app.schemas.detection import (
    AlertItem,
    DetectionRunResponse,
    DetectionThresholds,
    PaginatedAlerts,
    UpdateAlertVerdictRequest,
)

router = APIRouter(tags=["Detection & Alerts"])


@router.post("/detection/run", response_model=DetectionRunResponse)
async def trigger_detection(
    request: Request,
    dataset_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DetectionRunResponse:
    """Run deterministic identity detection rules across normalized security events."""
    return await run_detection_engine(
        db,
        actor=current_user,
        dataset_id=dataset_id,
        ip_address=extract_client_ip(request),
    )


@router.get("/detection/thresholds", response_model=DetectionThresholds)
async def read_thresholds(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> DetectionThresholds:
    """Read active detection rule thresholds."""
    return await get_detection_thresholds(db)


@router.put("/detection/thresholds", response_model=DetectionThresholds)
async def update_thresholds(
    payload: DetectionThresholds,
    request: Request,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> DetectionThresholds:
    """Update detection rule thresholds (Administrator only)."""
    return await save_detection_thresholds(
        db,
        actor=admin,
        thresholds=payload,
        ip_address=extract_client_ip(request),
    )


@router.get("/alerts", response_model=PaginatedAlerts)
async def get_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    severity: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=128),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> PaginatedAlerts:
    """List deterministic alerts with explainable score breakdowns."""
    items, total = await list_alerts(
        db,
        limit=limit,
        offset=offset,
        severity=severity,
        status_filter=status,
        search=search,
    )
    return PaginatedAlerts(
        items=[to_alert_item(a) for a in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/alerts/{alert_id}", response_model=AlertItem)
async def get_alert(
    alert_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> AlertItem:
    """Get full detail and score breakdown for a single alert."""
    alert = (await db.execute(select(Alert).where(Alert.id == alert_id))).scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return to_alert_item(alert)


@router.patch("/alerts/{alert_id}/verdict", response_model=AlertItem)
async def set_alert_verdict(
    alert_id: uuid.UUID,
    payload: UpdateAlertVerdictRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> AlertItem:
    """Record an analyst verdict on an alert without altering deterministic risk score."""
    updated = await update_alert_verdict(
        db,
        alert_id=alert_id,
        payload=payload,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
    return to_alert_item(updated)
