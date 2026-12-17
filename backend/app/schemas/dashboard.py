"""Pydantic contracts for SOC Dashboard metrics, trends, and activity."""

from typing import Any
from pydantic import BaseModel, Field


class DashboardKPIs(BaseModel):
    total_events: int
    suspicious_events: int
    critical_alerts: int
    high_risk_accounts: int
    open_investigations: int
    cases_awaiting_review: int
    total_cases: int
    memory_references_count: int


class RiskDistributionPoint(BaseModel):
    severity: str
    count: int


class TrendPoint(BaseModel):
    bucket: str
    events: int
    suspicious: int
    alerts: int


class DashboardOverviewResponse(BaseModel):
    kpis: DashboardKPIs
    risk_distribution: list[RiskDistributionPoint] = Field(default_factory=list)
    activity_trends: list[TrendPoint] = Field(default_factory=list)
    high_priority_investigations: list[dict[str, Any]] = Field(default_factory=list)
    recent_alerts: list[dict[str, Any]] = Field(default_factory=list)
    memory_activity: list[dict[str, Any]] = Field(default_factory=list)
    recent_analyst_actions: list[dict[str, Any]] = Field(default_factory=list)
