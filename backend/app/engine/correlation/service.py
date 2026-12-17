"""Correlation persistence, incident cluster detection, and graph query service."""

from collections import defaultdict, deque
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.alerts import Alert
from app.db.models.auth import User
from app.db.models.correlation import IncidentRelationship
from app.db.models.events import Account, SecurityEvent
from app.engine.correlation.builder import build_relationships
from app.schemas.correlation import (
    AccountCorrelationSummary,
    CorrelationRunResponse,
    GraphEdge,
    GraphNode,
    IncidentCluster,
    RelationshipItem,
    ThreatGraphResponse,
)
from app.services.audit import record_audit_event

CROSS_ACCOUNT_TYPES = {
    "shared_ip",
    "shared_device",
    "shared_resource_access",
    "repeated_suspicious_sequence",
}


def to_relationship_item(rel: IncidentRelationship) -> RelationshipItem:
    """Serialize ORM IncidentRelationship to API contract."""
    return RelationshipItem(
        id=rel.id,
        source_type=rel.source_type,
        source_id=rel.source_id,
        source_label=rel.source_label,
        target_type=rel.target_type,
        target_id=rel.target_id,
        target_label=rel.target_label,
        relationship_type=rel.relationship_type,
        evidence_type=rel.evidence_type,
        evidence_event_ids=rel.evidence_event_ids,
        evidence_alert_ids=rel.evidence_alert_ids,
        confidence=rel.confidence,
        description=rel.description,
        first_seen_at=rel.first_seen_at,
        last_seen_at=rel.last_seen_at,
    )


def compute_incident_clusters(
    relationships: list[IncidentRelationship],
    alerts: list[Alert],
) -> list[IncidentCluster]:
    """Group connected accounts sharing suspicious infrastructure into incident clusters."""
    adj: dict[str, set[str]] = defaultdict(set)
    labels: dict[str, str] = {}
    pair_rels: dict[tuple[str, str], list[IncidentRelationship]] = defaultdict(list)

    for rel in relationships:
        if (
            rel.source_type == "account"
            and rel.target_type == "account"
            and rel.relationship_type in CROSS_ACCOUNT_TYPES
        ):
            adj[rel.source_id].add(rel.target_id)
            adj[rel.target_id].add(rel.source_id)
            labels[rel.source_id] = rel.source_label
            labels[rel.target_id] = rel.target_label
            pair = tuple(sorted((rel.source_id, rel.target_id)))
            pair_rels[pair].append(rel)

    acc_max_risk: dict[str, int] = defaultdict(int)
    for al in alerts:
        aid = str(al.account_id)
        acc_max_risk[aid] = max(acc_max_risk[aid], al.risk_score)

    visited: set[str] = set()
    clusters: list[IncidentCluster] = []
    cluster_idx = 1

    for start_node in sorted(adj.keys()):
        if start_node in visited:
            continue
        component: list[str] = []
        queue = deque([start_node])
        visited.add(start_node)
        while queue:
            curr = queue.popleft()
            component.append(curr)
            for nxt in adj[curr]:
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)

        if len(component) < 2:
            continue

        usernames = sorted(labels[aid] for aid in component)
        indicators: set[str] = set()
        rel_count = 0
        for i, a in enumerate(component):
            for b in component[i + 1 :]:
                pair = tuple(sorted((a, b)))
                for r in pair_rels.get(pair, []):
                    rel_count += 1
                    indicators.add(r.relationship_type)

        max_risk = max((acc_max_risk[aid] for aid in component), default=0)
        clusters.append(
            IncidentCluster(
                cluster_id=f"CLUSTER-{cluster_idx:03d}",
                accounts=usernames,
                shared_indicators=sorted(indicators),
                max_risk_score=max_risk,
                relationship_count=rel_count,
                summary=(
                    f"Correlated campaign cluster linking {', '.join(usernames)} via "
                    f"{', '.join(sorted(indicators))}."
                ),
            )
        )
        cluster_idx += 1

    return clusters


async def run_correlation_engine(
    db: AsyncSession,
    *,
    actor: User,
    ip_address: str | None = None,
) -> CorrelationRunResponse:
    """Compute and persist evidence-backed entity and cross-incident relationships."""
    events = list((await db.execute(select(SecurityEvent))).scalars().all())
    alerts = list((await db.execute(select(Alert))).scalars().all())

    candidates = build_relationships(events, alerts)

    existing_fps: set[str] = set()
    if candidates:
        fps = [c.relationship_fingerprint for c in candidates]
        for start in range(0, len(fps), 500):
            chunk = fps[start : start + 500]
            rows = (
                await db.execute(
                    select(IncidentRelationship.relationship_fingerprint).where(
                        IncidentRelationship.relationship_fingerprint.in_(chunk)
                    )
                )
            ).scalars().all()
            existing_fps.update(rows)

    created_count = 0
    for c in candidates:
        if c.relationship_fingerprint in existing_fps:
            continue
        existing_fps.add(c.relationship_fingerprint)
        rel = IncidentRelationship(
            relationship_fingerprint=c.relationship_fingerprint,
            source_type=c.source_type,
            source_id=c.source_id,
            source_label=c.source_label,
            target_type=c.target_type,
            target_id=c.target_id,
            target_label=c.target_label,
            relationship_type=c.relationship_type,
            evidence_type=c.evidence_type,
            evidence_event_ids=c.evidence_event_ids,
            evidence_alert_ids=c.evidence_alert_ids,
            confidence=c.confidence,
            description=c.description,
            first_seen_at=c.first_seen_at,
            last_seen_at=c.last_seen_at,
        )
        db.add(rel)
        created_count += 1

    await db.flush()
    all_rels = list((await db.execute(select(IncidentRelationship))).scalars().all())
    clusters = compute_incident_clusters(all_rels, alerts)

    await record_audit_event(
        db,
        action="correlation.run",
        target_type="incident_relationships",
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "events_analyzed": len(events),
            "alerts_analyzed": len(alerts),
            "new_relationships_created": created_count,
            "clusters_detected": len(clusters),
        },
    )
    await db.commit()

    return CorrelationRunResponse(
        events_analyzed=len(events),
        alerts_analyzed=len(alerts),
        total_relationships=len(all_rels),
        new_relationships_created=created_count,
        clusters_detected=len(clusters),
    )


async def build_threat_graph(
    db: AsyncSession,
    *,
    min_severity: str | None = None,
    account_filter: str | None = None,
) -> ThreatGraphResponse:
    """Build interactive threat graph nodes, edges, and clusters from PostgreSQL records."""
    rels = list((await db.execute(select(IncidentRelationship))).scalars().all())
    alerts = list((await db.execute(select(Alert))).scalars().all())

    account_risk: dict[str, tuple[int, str]] = {}
    for al in alerts:
        aid = str(al.account_id)
        prev_score, _ = account_risk.get(aid, (0, "info"))
        if al.risk_score >= prev_score:
            account_risk[aid] = (al.risk_score, al.severity)

    severity_rank = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    min_rank = severity_rank.get((min_severity or "").lower(), 0)

    nodes_map: dict[str, GraphNode] = {}
    edges: list[GraphEdge] = []

    for rel in rels:
        if account_filter:
            needle = account_filter.strip().lower()
            if (
                needle not in rel.source_label.lower()
                and needle not in rel.target_label.lower()
            ):
                continue

        src_key = f"{rel.source_type}:{rel.source_id}"
        tgt_key = f"{rel.target_type}:{rel.target_id}"

        src_score, src_sev = (
            account_risk.get(rel.source_id, (0, "info"))
            if rel.source_type == "account"
            else (0, "info")
        )
        tgt_score, tgt_sev = (
            account_risk.get(rel.target_id, (0, "info"))
            if rel.target_type == "account"
            else (0, "info")
        )

        if min_rank > 0:
            if max(severity_rank.get(src_sev, 0), severity_rank.get(tgt_sev, 0)) < min_rank:
                continue

        if src_key not in nodes_map:
            nodes_map[src_key] = GraphNode(
                id=src_key,
                node_type=rel.source_type,
                label=rel.source_label,
                risk_score=src_score,
                severity=src_sev,
            )
        if tgt_key not in nodes_map:
            nodes_map[tgt_key] = GraphNode(
                id=tgt_key,
                node_type=rel.target_type,
                label=rel.target_label,
                risk_score=tgt_score,
                severity=tgt_sev,
            )

        edges.append(
            GraphEdge(
                id=str(rel.id),
                source=src_key,
                target=tgt_key,
                relationship_type=rel.relationship_type,
                evidence_type=rel.evidence_type,
                confidence=rel.confidence,
                description=rel.description,
                evidence_event_ids=rel.evidence_event_ids,
                evidence_alert_ids=rel.evidence_alert_ids,
            )
        )

    clusters = compute_incident_clusters(rels, alerts)
    return ThreatGraphResponse(
        nodes=list(nodes_map.values()),
        edges=edges,
        clusters=clusters,
    )


async def get_account_correlations(
    db: AsyncSession,
    *,
    account_id: uuid.UUID,
) -> AccountCorrelationSummary:
    """Retrieve all evidence-backed relationships and clusters touching a specific account."""
    account = (
        await db.execute(select(Account).where(Account.id == account_id))
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found.")

    aid_str = str(account.id)
    all_rels = list((await db.execute(select(IncidentRelationship))).scalars().all())
    alerts = list((await db.execute(select(Alert))).scalars().all())

    touching = [
        r
        for r in all_rels
        if (r.source_type == "account" and r.source_id == aid_str)
        or (r.target_type == "account" and r.target_id == aid_str)
    ]

    related_accounts: set[str] = set()
    shared_infra: set[str] = set()
    for r in touching:
        if r.source_type == "account" and r.target_type == "account":
            other = r.target_label if r.source_id == aid_str else r.source_label
            related_accounts.add(other)
            shared_infra.add(f"{r.relationship_type}: {r.description}")

    all_clusters = compute_incident_clusters(all_rels, alerts)
    matching_clusters = [c for c in all_clusters if account.username in c.accounts]

    return AccountCorrelationSummary(
        account_id=account.id,
        username=account.username,
        relationships=[to_relationship_item(r) for r in touching],
        related_accounts=sorted(related_accounts),
        shared_infrastructure=sorted(shared_infra),
        clusters=matching_clusters,
    )
