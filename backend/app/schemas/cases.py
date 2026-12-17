"""Case management Pydantic request and response contracts."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field

CaseStatus = Literal[
    "new", "investigating", "awaiting_review", "confirmed", "false_positive", "resolved", "closed"
]
CaseSeverity = Literal["low", "medium", "high", "critical"]
CasePriority = Literal["p1", "p2", "p3", "p4"]


class CreateCaseRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(default="", max_length=4000)
    severity: CaseSeverity = "medium"
    priority: CasePriority = "p2"
    assigned_to: uuid.UUID | None = None
    investigation_ids: list[uuid.UUID] = Field(default_factory=list)


class UpdateCaseRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=4000)
    status: CaseStatus | None = None
    severity: CaseSeverity | None = None
    priority: CasePriority | None = None
    assigned_to: uuid.UUID | None = None
    hypotheses: list[str] | None = None
    analyst_findings: list[str] | None = None
    remediation_notes: str | None = None
    resolution_summary: str | None = None


class AttachEvidenceRequest(BaseModel):
    evidence_type: str = Field(min_length=2, max_length=48)
    reference_id: str | None = Field(default=None, max_length=128)
    summary: str = Field(min_length=3, max_length=2000)
    details: dict[str, Any] = Field(default_factory=dict)


class AttachInvestigationRequest(BaseModel):
    investigation_id: uuid.UUID


class EvidenceItemResponse(BaseModel):
    id: uuid.UUID
    evidence_type: str
    reference_id: str | None = None
    summary: str
    details: dict[str, Any]
    created_at: datetime


class CaseDetailResponse(BaseModel):
    id: uuid.UUID
    case_number: str
    title: str
    description: str
    status: str
    severity: str
    priority: str
    assigned_to: uuid.UUID | None = None
    assigned_username: str | None = None
    hypotheses: list[str]
    analyst_findings: list[str]
    remediation_notes: str | None = None
    resolution_summary: str | None = None
    attached_investigations: list[dict[str, Any]] = Field(default_factory=list)
    evidence_items: list[EvidenceItemResponse] = Field(default_factory=list)
    audit_history: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None
