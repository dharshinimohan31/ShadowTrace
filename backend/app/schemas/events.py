"""Pydantic schemas for security events, normalized entities, and dataset imports."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field


class InvalidRowSample(BaseModel):
    """Describes a single rejected row during dataset ingestion."""

    row_number: int
    reason: str
    raw_preview: str


class DatasetImportResponse(BaseModel):
    """Summary returned after uploading and processing a CSV or JSON dataset."""

    dataset_id: uuid.UUID
    filename: str
    file_format: str
    file_sha256: str
    total_rows: int
    inserted_rows: int
    duplicate_rows: int
    invalid_rows: int
    is_synthetic: bool
    invalid_row_samples: list[InvalidRowSample] = Field(default_factory=list)
    created_at: datetime


class AccountBrief(BaseModel):
    id: uuid.UUID
    username: str
    department: str | None = None
    privilege_tier: str
    sensitivity_score: int


class DeviceBrief(BaseModel):
    id: uuid.UUID
    fingerprint: str
    os_name: str | None = None
    browser: str | None = None
    is_managed: bool


class IPBrief(BaseModel):
    id: uuid.UUID
    ip: str
    country: str | None = None
    city: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    is_vpn_or_tor: bool


class ResourceBrief(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    sensitivity_level: str


class SecurityEventItem(BaseModel):
    """Normalized security event with linked entities."""

    id: uuid.UUID
    dataset_id: uuid.UUID | None = None
    event_timestamp: datetime
    event_type: str
    outcome: str
    source_system: str
    is_synthetic: bool
    account: AccountBrief
    device: DeviceBrief | None = None
    ip_address: IPBrief | None = None
    resource: ResourceBrief | None = None
    normalized_details: dict[str, Any] = Field(default_factory=dict)


class PaginatedSecurityEvents(BaseModel):
    """Paginated event explorer response."""

    items: list[SecurityEventItem]
    total: int
    limit: int
    offset: int


class ImportHistoryItem(BaseModel):
    """Dataset import audit record."""

    id: uuid.UUID
    filename: str
    file_format: str
    total_rows: int
    inserted_rows: int
    duplicate_rows: int
    invalid_rows: int
    is_synthetic: bool
    created_at: datetime
