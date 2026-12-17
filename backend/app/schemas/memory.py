"""Pydantic contracts for Hindsight memory categories, retention, recall, reflect, and provenance."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field

MemoryCategory = Literal[
    "incident",
    "account",
    "device",
    "ip_location",
    "behaviour",
    "investigation",
    "analyst_feedback",
    "resolution",
    "false_positive",
    "relationship",
]

BankRole = Literal["incidents", "entities", "feedback"]


class MemoryRetainRequest(BaseModel):
    """Structured memory retention payload."""

    bank: BankRole = "incidents"
    category: MemoryCategory = "incident"
    content: str = Field(min_length=5, max_length=10000)
    context: str | None = Field(default=None, max_length=255)
    tags: list[str] = Field(default_factory=list)
    entities: list[dict[str, str]] | None = None
    document_id: str | None = Field(default=None, max_length=128)
    investigation_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None
    occurred_at: datetime | None = None
    influence_note: str | None = None


class MemoryRetainResponse(BaseModel):
    """Explicit outcome of Hindsight retention (never fakes success on service failure)."""

    hindsight_available: bool
    retention_status: Literal["synced", "pending_retry", "failed"]
    bank_id: str
    provenance_id: uuid.UUID
    hindsight_operation_id: str | None = None
    items_count: int | None = None
    error_detail: str | None = None


class MemoryRecallRequest(BaseModel):
    """Query payload for Hindsight TEMPR recall."""

    bank: BankRole = "incidents"
    query: str = Field(min_length=2, max_length=2000)
    category_filter: MemoryCategory | None = None
    tags: list[str] = Field(default_factory=list)
    budget: Literal["low", "mid", "high"] = "mid"
    max_tokens: int = Field(default=2048, ge=256, le=8192)
    investigation_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None


class RecalledMemoryItem(BaseModel):
    """Single recalled Hindsight fact mapped from official RecallResult."""

    fact_id: str
    text: str
    memory_type: str
    context: str | None = None
    tags: list[str] = Field(default_factory=list)
    entities: list[Any] = Field(default_factory=list)
    occurred_start: str | None = None
    occurred_end: str | None = None
    relevance_score: float | None = None
    provenance_id: uuid.UUID | None = None


class MemoryRecallResponse(BaseModel):
    """Recall response reporting service availability and recalled facts."""

    hindsight_available: bool
    bank_id: str
    query: str
    results: list[RecalledMemoryItem] = Field(default_factory=list)
    error_detail: str | None = None


class MemoryReflectRequest(BaseModel):
    """Synthesized reflection request across Hindsight memories."""

    bank: BankRole = "incidents"
    query: str = Field(min_length=3, max_length=2000)
    budget: Literal["low", "mid", "high"] = "low"
    tags: list[str] = Field(default_factory=list)
    context: str | None = Field(default=None, max_length=500)


class MemoryReflectResponse(BaseModel):
    """Synthesized insight returned by Hindsight reflect."""

    hindsight_available: bool
    bank_id: str
    text: str | None = None
    based_on: Any = None
    error_detail: str | None = None


class MemoryProvenanceItem(BaseModel):
    """PostgreSQL-tracked memory provenance and sync status item."""

    id: uuid.UUID
    investigation_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None
    hindsight_bank_id: str
    hindsight_fact_id: str | None = None
    memory_category: str
    memory_type: str
    direction: str
    content_text: str
    context_label: str | None = None
    tags: list[str] = Field(default_factory=list)
    entities: list[Any] = Field(default_factory=list)
    occurred_start: datetime | None = None
    occurred_end: datetime | None = None
    relevance_score: float | None = None
    influence_note: str | None = None
    retention_status: str
    error_detail: str | None = None
    superseded_by_id: uuid.UUID | None = None
    created_at: datetime


class SupersedeMemoryRequest(BaseModel):
    """Analyst correction/supersession of an outdated memory provenance item."""

    correction_note: str = Field(min_length=5, max_length=4000)
    new_category: MemoryCategory = "analyst_feedback"


class MemoryStatusResponse(BaseModel):
    """Live Hindsight connectivity and provenance summary."""

    mode: str
    base_url: str
    hindsight_available: bool
    version: str | None = None
    error_detail: str | None = None
    banks: list[str]
    provenance_counts: dict[str, int]
    category_counts: dict[str, int]
