"""Cyber LLM status and structured analysis endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models.auth import User
from app.db.models.llm import ModelExecution
from app.db.session import get_db_session
from app.integrations.llm.base import CyberLLMAdapter
from app.integrations.llm.cyber_reasoner import run_cyber_analysis
from app.integrations.llm.providers import get_llm_adapter
from app.schemas.llm import (
    CyberAnalysisResponse,
    EvidencePacketRequest,
    LLMProviderStatusResponse,
)

router = APIRouter(prefix="/llm", tags=["Cyber LLM"])


@router.get("/status", response_model=LLMProviderStatusResponse)
async def get_llm_status(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: CyberLLMAdapter = Depends(get_llm_adapter),
) -> LLMProviderStatusResponse:
    """Run live health check against the configured Cyber LLM provider."""
    health = await adapter.health_check()
    rows = list(
        (
            await db.execute(
                select(ModelExecution).order_by(ModelExecution.created_at.desc()).limit(10)
            )
        )
        .scalars()
        .all()
    )
    recent = [
        {
            "id": str(r.id),
            "provider": r.provider,
            "model": r.model,
            "task_type": r.task_type,
            "status": r.status,
            "latency_ms": r.latency_ms,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
    return LLMProviderStatusResponse(
        provider=health.provider,
        model=health.model,
        status=health.status,  # type: ignore[arg-type]
        latency_ms=health.latency_ms,
        detail=health.detail,
        recent_executions=recent,
    )


@router.post("/analyze-packet", response_model=CyberAnalysisResponse)
async def analyze_evidence_packet(
    payload: EvidencePacketRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    adapter: CyberLLMAdapter = Depends(get_llm_adapter),
) -> CyberAnalysisResponse:
    """Run structured Cyber LLM reasoning on a compact evidence packet."""
    return await run_cyber_analysis(
        db,
        adapter=adapter,
        packet=payload,
        task_type="packet_analysis",
        actor=current_user,
    )
