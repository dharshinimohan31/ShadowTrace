"""Investigation agent, findings, feedback, and AI Workspace Pydantic contracts."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field

InvestigationStatus = Literal[
    "open", "investigating", "awaiting_review", "confirmed", "false_positive", "resolved", "closed"
]
AnalystVerdict = Literal[
    "pending", "confirmed_malicious", "benign_true_positive", "false_positive"
]


class StartInvestigationRequest(BaseModel):
    """Request to launch an end-to-end hybrid investigation for an account."""

    account_id: uuid.UUID | None = None
    username: str | None = Field(default=None, max_length=128)
    title: str | None = Field(default=None, max_length=255)


class InvestigationFindingItem(BaseModel):
    id: uuid.UUID
    finding_type: str
    title: str
    content: dict[str, Any]
    evidence_refs: list[str]
    created_at: datetime


class AnalystFeedbackItem(BaseModel):
    id: uuid.UUID
    verdict: str
    correction_notes: str
    retain_to_hindsight: bool
    retained_provenance_id: uuid.UUID | None = None
    retention_status: str
    created_at: datetime


class SubmitFeedbackRequest(BaseModel):
    """Analyst feedback and outcome retention request."""

    verdict: Literal["confirmed_malicious", "benign_true_positive", "false_positive"]
    correction_notes: str = Field(min_length=5, max_length=4000)
    retain_to_hindsight: bool = True
    new_status: InvestigationStatus | None = None


class AddInvestigationNoteRequest(BaseModel):
    """Analyst note or manual evidence attached to an investigation."""

    note: str = Field(min_length=3, max_length=4000)
    evidence_refs: list[str] = Field(default_factory=list)


class InvestigationDetail(BaseModel):
    """Full investigation workspace payload."""

    id: uuid.UUID
    title: str
    status: str
    primary_account_id: uuid.UUID
    username: str
    privilege_tier: str
    risk_score: int
    evidence_confidence: float
    analyst_verdict: str
    summary: str
    ai_available: bool
    hindsight_available: bool
    analyst_notes: str | None = None
    associated_devices: list[dict[str, Any]] = Field(default_factory=list)
    associated_ips: list[dict[str, Any]] = Field(default_factory=list)
    event_timeline: list[dict[str, Any]] = Field(default_factory=list)
    triggered_alerts: list[dict[str, Any]] = Field(default_factory=list)
    recalled_memories: list[dict[str, Any]] = Field(default_factory=list)
    related_incidents: list[dict[str, Any]] = Field(default_factory=list)
    findings: list[InvestigationFindingItem] = Field(default_factory=list)
    feedback_entries: list[AnalystFeedbackItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None


class InvestigationSummaryItem(BaseModel):
    """Compact investigation list item."""

    id: uuid.UUID
    title: str
    status: str
    primary_account_id: uuid.UUID
    username: str
    risk_score: int
    evidence_confidence: float
    analyst_verdict: str
    ai_available: bool
    hindsight_available: bool
    created_at: datetime
    updated_at: datetime


class AIWorkspaceQueryRequest(BaseModel):
    """Conversational SOC investigation question."""

    question: str = Field(min_length=3, max_length=1500)
    account_username: str | None = Field(default=None, max_length=128)
    investigation_id: uuid.UUID | None = None


class AIWorkspaceQueryResponse(BaseModel):
    """Evidence-grounded response from the AI Investigation Workspace."""

    question: str
    answer_mode: Literal["cyber_llm", "deterministic_fallback"]
    llm_available: bool
    hindsight_available: bool
    answer_summary: str
    observed_facts: list[str] = Field(default_factory=list)
    memory_context: list[dict[str, Any]] = Field(default_factory=list)
    evidence_references: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
