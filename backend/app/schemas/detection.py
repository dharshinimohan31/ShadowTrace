"""Pydantic schemas for detection thresholds, explainable scoring, and alerts."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field


SeverityLevel = Literal["low", "medium", "high", "critical"]
AlertStatus = Literal["open", "investigating", "resolved", "dismissed"]
AnalystVerdict = Literal["pending", "confirmed_malicious", "benign_true_positive", "false_positive"]


class DetectionThresholds(BaseModel):
    """Configurable thresholds for deterministic identity detection rules."""

    failed_login_threshold: int = Field(default=3, ge=2, le=50)
    failed_login_window_minutes: int = Field(default=15, ge=1, le=1440)
    repeated_access_failure_threshold: int = Field(default=3, ge=2, le=50)
    impossible_travel_speed_kmh: float = Field(default=900.0, ge=300.0, le=5000.0)
    impossible_travel_min_distance_km: float = Field(default=100.0, ge=20.0, le=5000.0)
    unusual_activity_burst_threshold: int = Field(default=5, ge=3, le=100)
    unusual_activity_window_minutes: int = Field(default=20, ge=1, le=1440)


class ScoreBreakdown(BaseModel):
    """Transparent deterministic breakdown of risk score and evidence confidence."""

    base_indicator_points: int
    frequency_points: int
    novelty_points: int
    account_sensitivity_points: int
    corroboration_points: int
    final_risk_score: int
    evidence_confidence: float
    explanation: str


class AlertItem(BaseModel):
    """Alert response payload returned to SOC analysts."""

    id: uuid.UUID
    rule_id: str
    rule_name: str
    severity: str
    risk_score: int
    evidence_confidence: float
    score_breakdown: dict[str, Any]
    risk_indicators: list[str]
    triggering_event_ids: list[str]
    account_id: uuid.UUID
    username: str
    privilege_tier: str
    reason: str
    status: str
    analyst_verdict: str
    detected_at: datetime


class PaginatedAlerts(BaseModel):
    """Paginated alerts response."""

    items: list[AlertItem]
    total: int
    limit: int
    offset: int


class DetectionRunResponse(BaseModel):
    """Summary of a deterministic detection evaluation pass."""

    events_evaluated: int
    accounts_evaluated: int
    rules_triggered: int
    new_alerts_created: int
    duplicate_alerts_skipped: int
    alerts: list[AlertItem] = Field(default_factory=list)


class UpdateAlertVerdictRequest(BaseModel):
    """Analyst feedback/verdict update on an individual alert."""

    status: AlertStatus | None = None
    analyst_verdict: AnalystVerdict
