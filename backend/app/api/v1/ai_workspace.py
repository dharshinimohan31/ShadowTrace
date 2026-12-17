"""AI Investigation Workspace conversational Q&A endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models.auth import User
from app.db.session import get_db_session
from app.engine.investigation.agent import answer_workspace_question
from app.integrations.hindsight.client import HindsightAdapter, get_hindsight_adapter
from app.integrations.llm.base import CyberLLMAdapter
from app.integrations.llm.providers import get_llm_adapter
from app.schemas.investigations import AIWorkspaceQueryRequest, AIWorkspaceQueryResponse

router = APIRouter(prefix="/ai-workspace", tags=["AI Workspace"])


@router.post("/query", response_model=AIWorkspaceQueryResponse)
async def query_ai_workspace(
    payload: AIWorkspaceQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    hindsight_adapter: HindsightAdapter = Depends(get_hindsight_adapter),
    llm_adapter: CyberLLMAdapter = Depends(get_llm_adapter),
) -> AIWorkspaceQueryResponse:
    """Answer an analyst's question grounded in PostgreSQL telemetry and Hindsight memory."""
    return await answer_workspace_question(
        db,
        payload=payload,
        actor=current_user,
        hindsight_adapter=hindsight_adapter,
        llm_adapter=llm_adapter,
    )
