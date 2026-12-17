"""Case management REST endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.schemas.cases import (
    AttachEvidenceRequest,
    AttachInvestigationRequest,
    CaseDetailResponse,
    CreateCaseRequest,
    UpdateCaseRequest,
)
from app.services.cases import (
    attach_evidence_to_case,
    attach_investigation_to_case,
    create_case,
    get_case_detail,
    list_cases,
    update_case,
)

router = APIRouter(prefix="/cases", tags=["Cases"])


@router.get("", response_model=list[CaseDetailResponse])
async def get_cases(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> list[CaseDetailResponse]:
    """List SOC cases."""
    return await list_cases(db, status_filter=status_filter, limit=limit, offset=offset)


@router.post("", response_model=CaseDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_new_case(
    payload: CreateCaseRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CaseDetailResponse:
    """Create a new SOC case."""
    return await create_case(
        db, payload=payload, actor=current_user, ip_address=extract_client_ip(request)
    )


@router.get("/{case_id}", response_model=CaseDetailResponse)
async def get_case(
    case_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CaseDetailResponse:
    """Fetch complete case details and audit history."""
    return await get_case_detail(db, case_id=case_id)


@router.patch("/{case_id}", response_model=CaseDetailResponse)
async def patch_case(
    case_id: uuid.UUID,
    payload: UpdateCaseRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CaseDetailResponse:
    """Update case status, severity, hypotheses, findings, or resolution."""
    return await update_case(
        db,
        case_id=case_id,
        payload=payload,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )


@router.post("/{case_id}/investigations", response_model=CaseDetailResponse)
async def attach_investigation(
    case_id: uuid.UUID,
    payload: AttachInvestigationRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CaseDetailResponse:
    """Attach an investigation to a case."""
    return await attach_investigation_to_case(
        db,
        case_id=case_id,
        investigation_id=payload.investigation_id,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )


@router.post("/{case_id}/evidence", response_model=CaseDetailResponse)
async def attach_evidence(
    case_id: uuid.UUID,
    payload: AttachEvidenceRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> CaseDetailResponse:
    """Attach evidence or analyst note to a case."""
    return await attach_evidence_to_case(
        db,
        case_id=case_id,
        payload=payload,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
