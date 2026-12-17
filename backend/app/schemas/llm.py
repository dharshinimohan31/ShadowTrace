"""Pydantic schemas for Cyber LLM analysis, status, and execution records."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field


class CyberAnalysisOutput(BaseModel):
    """Structured cybersecurity reasoning output separating facts from hypotheses."""

    investigation_summary: str
    observed_facts: list[str] = Field(default_factory=list)
    suspicious_indicators: list[str] = Field(default_factory=list)
    historical_context: list[str] = Field(default_factory=list)
    related_incidents: list[str] = Field(default_factory=list)
    possible_explanations: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
    evidence_references: list[str] = Field(default_factory=list)


class EvidencePacketRequest(BaseModel):
    """Compact structured packet sent to the Cyber LLM reasoner."""

    investigation_id: uuid.UUID | None = None
    target_account: str = Field(min_length=1, max_length=128)
    deterministic_alerts: list[dict[str, Any]] = Field(default_factory=list)
    normalized_events: list[dict[str, Any]] = Field(default_factory=list)
    recalled_memories: list[dict[str, Any]] = Field(default_factory=list)
    correlations: list[dict[str, Any]] = Field(default_factory=list)
    analyst_question: str | None = Field(default=None, max_length=1000)


class CyberAnalysisResponse(BaseModel):
    """Response from Cyber LLM analysis including availability & execution metadata."""

    llm_available: bool
    status: Literal[
        "success", "unconfigured", "unavailable", "timeout", "rate_limited", "invalid_output"
    ]
    provider: str
    model: str
    latency_ms: float | None = None
    execution_id: uuid.UUID | None = None
    analysis: CyberAnalysisOutput | None = None
    stripped_unverified_refs: list[str] = Field(default_factory=list)
    error_detail: str | None = None


class LLMProviderStatusResponse(BaseModel):
    """Live LLM provider status and recent execution telemetry."""

    provider: str
    model: str
    status: Literal["healthy", "unconfigured", "unavailable"]
    latency_ms: float | None = None
    detail: str
    recent_executions: list[dict[str, Any]] = Field(default_factory=list)
