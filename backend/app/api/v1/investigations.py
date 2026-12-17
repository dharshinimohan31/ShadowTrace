"""Investigation agent and feedback API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import extract_client_ip, get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.engine.investigation.agent import (
    add_investigation_note,
    get_investigation_detail,
    list_investigations,
    start_or_rerun_investigation,
    submit_analyst_feedback,
)
from app.integrations.hindsight.client import HindsightAdapter, get_hindsight_adapter
from app.integrations.llm.base import CyberLLMAdapter
from app.integrations.llm.providers import get_llm_adapter
from app.schemas.investigations import (
    AddInvestigationNoteRequest,
    InvestigationDetail,
    InvestigationSummaryItem,
    StartInvestigationRequest,
    SubmitFeedbackRequest,
)

router = APIRouter(prefix="/investigations", tags=["Investigations"])


@router.get("", response_model=list[InvestigationSummaryItem])
async def get_investigations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status"),
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> list[InvestigationSummaryItem]:
    """List investigations ordered newest-first."""
    return await list_investigations(
        db, limit=limit, offset=offset, status_filter=status_filter
    )


@router.post("/start", response_model=InvestigationDetail, status_code=status.HTTP_201_CREATED)
async def start_investigation(
    payload: StartInvestigationRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    hindsight_adapter: HindsightAdapter = Depends(get_hindsight_adapter),
    llm_adapter: CyberLLMAdapter = Depends(get_llm_adapter),
) -> InvestigationDetail:
    """Start a full hybrid investigation (Detection -> Hindsight Recall -> Correlation -> Cyber LLM)."""
    return await start_or_rerun_investigation(
        db,
        actor=current_user,
        hindsight_adapter=hindsight_adapter,
        llm_adapter=llm_adapter,
        account_id=payload.account_id,
        username=payload.username,
        title=payload.title,
        ip_address=extract_client_ip(request),
    )


@router.get("/{investigation_id}", response_model=InvestigationDetail)
async def get_investigation(
    investigation_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> InvestigationDetail:
    """Fetch complete investigation workspace details."""
    return await get_investigation_detail(db, investigation_id=investigation_id)


@router.post("/{investigation_id}/rerun", response_model=InvestigationDetail)
async def rerun_investigation(
    investigation_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    hindsight_adapter: HindsightAdapter = Depends(get_hindsight_adapter),
    llm_adapter: CyberLLMAdapter = Depends(get_llm_adapter),
) -> InvestigationDetail:
    """Re-run detection, memory recall, correlation, and AI analysis on an investigation."""
    return await start_or_rerun_investigation(
        db,
        actor=current_user,
        hindsight_adapter=hindsight_adapter,
        llm_adapter=llm_adapter,
        existing_investigation_id=investigation_id,
        ip_address=extract_client_ip(request),
    )


@router.post("/{investigation_id}/feedback", response_model=InvestigationDetail)
async def post_feedback(
    investigation_id: uuid.UUID,
    payload: SubmitFeedbackRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    hindsight_adapter: HindsightAdapter = Depends(get_hindsight_adapter),
) -> InvestigationDetail:
    """Submit analyst verdict & notes and retain outcome into Hindsight memory."""
    return await submit_analyst_feedback(
        db,
        investigation_id=investigation_id,
        payload=payload,
        actor=current_user,
        hindsight_adapter=hindsight_adapter,
        ip_address=extract_client_ip(request),
    )


@router.post("/{investigation_id}/notes", response_model=InvestigationDetail)
async def post_note(
    investigation_id: uuid.UUID,
    payload: AddInvestigationNoteRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> InvestigationDetail:
    """Attach an analyst note or evidence reference to an investigation."""
    return await add_investigation_note(
        db,
        investigation_id=investigation_id,
        note=payload.note,
        evidence_refs=payload.evidence_refs,
        actor=current_user,
        ip_address=extract_client_ip(request),
    )
