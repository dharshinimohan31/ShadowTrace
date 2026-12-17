"""Health check response contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ServiceProbe(BaseModel):
    """Status of an individual subsystem or external dependency."""

    name: str
    status: Literal["healthy", "degraded", "unavailable", "unconfigured"]
    checked_at: datetime
    latency_ms: float | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    """Overall platform health response."""

    service: str
    version: str
    environment: str
    status: Literal["healthy", "degraded", "unhealthy"]
    checked_at: datetime
    subsystems: dict[str, ServiceProbe] = Field(default_factory=dict)
