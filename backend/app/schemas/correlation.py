"""Pydantic contracts for cross-incident correlation relationships, clusters, and graph data."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field


class RelationshipItem(BaseModel):
    """Single traceable relationship edge."""

    id: uuid.UUID
    source_type: str
    source_id: str
    source_label: str
    target_type: str
    target_id: str
    target_label: str
    relationship_type: str
    evidence_type: str
    evidence_event_ids: list[str]
    evidence_alert_ids: list[str]
    confidence: float
    description: str
    first_seen_at: datetime
    last_seen_at: datetime


class GraphNode(BaseModel):
    """Threat graph node formatted for interactive visualization."""

    id: str
    node_type: str
    label: str
    risk_score: int = 0
    severity: str = "info"
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """Threat graph edge backed by explicit event/alert evidence."""

    id: str
    source: str
    target: str
    relationship_type: str
    evidence_type: str
    confidence: float
    description: str
    evidence_event_ids: list[str]
    evidence_alert_ids: list[str]


class IncidentCluster(BaseModel):
    """Connected cluster of accounts sharing suspicious infrastructure or attack sequences."""

    cluster_id: str
    accounts: list[str]
    shared_indicators: list[str]
    max_risk_score: int
    relationship_count: int
    summary: str


class CorrelationRunResponse(BaseModel):
    """Summary of correlation engine execution."""

    events_analyzed: int
    alerts_analyzed: int
    total_relationships: int
    new_relationships_created: int
    clusters_detected: int


class ThreatGraphResponse(BaseModel):
    """Full threat graph payload returned to React Flow and investigation tools."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    clusters: list[IncidentCluster]


class AccountCorrelationSummary(BaseModel):
    """Correlated entities and cross-incident links for a specific account."""

    account_id: uuid.UUID
    username: str
    relationships: list[RelationshipItem]
    related_accounts: list[str]
    shared_infrastructure: list[str]
    clusters: list[IncidentCluster]
