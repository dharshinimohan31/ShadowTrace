"""Deterministic evidence-backed cross-incident correlation builder."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import hashlib
from typing import Sequence

from app.db.models.alerts import Alert
from app.db.models.events import SecurityEvent


@dataclass
class RelationshipCandidate:
    """Traceable entity or cross-incident edge derived strictly from observed evidence."""

    relationship_fingerprint: str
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


def _rel_fingerprint(
    src_type: str, src_id: str, tgt_type: str, tgt_id: str, rel_type: str
) -> str:
    raw = f"{src_type}:{src_id}->{tgt_type}:{tgt_id}:{rel_type}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_relationships(
    events: Sequence[SecurityEvent],
    alerts: Sequence[Alert],
) -> list[RelationshipCandidate]:
    """Derive verifiable entity-to-entity and cross-account relationships from events and alerts."""
    if not events and not alerts:
        return []

    candidates: list[RelationshipCandidate] = []

    # 1. Direct observed Account <-> Device / IP / Resource links
    acc_device_evs: dict[tuple[str, str], list[SecurityEvent]] = defaultdict(list)
    acc_ip_evs: dict[tuple[str, str], list[SecurityEvent]] = defaultdict(list)
    acc_res_evs: dict[tuple[str, str], list[SecurityEvent]] = defaultdict(list)
    ip_loc_evs: dict[tuple[str, str], list[SecurityEvent]] = defaultdict(list)

    # Cross-account shared infrastructure maps (restricted to suspicious/untrusted or high-risk entities)
    ip_accounts: dict[str, list[SecurityEvent]] = defaultdict(list)
    device_accounts: dict[str, list[SecurityEvent]] = defaultdict(list)
    critical_res_accounts: dict[str, list[SecurityEvent]] = defaultdict(list)

    for ev in events:
        acc_id = str(ev.account_id)
        if ev.device:
            dev_id = str(ev.device.id)
            acc_device_evs[(acc_id, dev_id)].append(ev)
            if not ev.device.is_managed or ev.outcome in {"failure", "blocked"}:
                device_accounts[dev_id].append(ev)
        if ev.ip_address:
            ip_id = str(ev.ip_address.id)
            acc_ip_evs[(acc_id, ip_id)].append(ev)
            if ev.ip_address.is_vpn_or_tor or ev.outcome in {"failure", "blocked"}:
                ip_accounts[ip_id].append(ev)
            if ev.ip_address.country:
                loc_key = f"{ev.ip_address.city or 'Unknown'}, {ev.ip_address.country}"
                ip_loc_evs[(ip_id, loc_key)].append(ev)
        if ev.resource:
            res_id = str(ev.resource.id)
            acc_res_evs[(acc_id, res_id)].append(ev)
            if ev.resource.sensitivity_level == "critical":
                critical_res_accounts[res_id].append(ev)

    for (acc_id, dev_id), evs in acc_device_evs.items():
        acc = evs[0].account
        dev = evs[0].device
        assert dev is not None
        ev_ids = [str(e.id) for e in evs]
        candidates.append(
            RelationshipCandidate(
                relationship_fingerprint=_rel_fingerprint("account", acc_id, "device", dev_id, "used_device"),
                source_type="account",
                source_id=acc_id,
                source_label=acc.username,
                target_type="device",
                target_id=dev_id,
                target_label=dev.fingerprint,
                relationship_type="used_device",
                evidence_type="observed_evidence",
                evidence_event_ids=ev_ids,
                evidence_alert_ids=[],
                confidence=1.0,
                description=(
                    f"Account '{acc.username}' observed {len(evs)} time(s) on device "
                    f"'{dev.fingerprint}' ({'managed' if dev.is_managed else 'unmanaged'})."
                ),
                first_seen_at=min(e.event_timestamp for e in evs),
                last_seen_at=max(e.event_timestamp for e in evs),
            )
        )

    for (acc_id, ip_id), evs in acc_ip_evs.items():
        acc = evs[0].account
        ip_obj = evs[0].ip_address
        assert ip_obj is not None
        ev_ids = [str(e.id) for e in evs]
        candidates.append(
            RelationshipCandidate(
                relationship_fingerprint=_rel_fingerprint("account", acc_id, "ip", ip_id, "authenticated_from"),
                source_type="account",
                source_id=acc_id,
                source_label=acc.username,
                target_type="ip",
                target_id=ip_id,
                target_label=ip_obj.ip,
                relationship_type="authenticated_from",
                evidence_type="observed_evidence",
                evidence_event_ids=ev_ids,
                evidence_alert_ids=[],
                confidence=1.0,
                description=(
                    f"Account '{acc.username}' connected {len(evs)} time(s) from IP "
                    f"{ip_obj.ip} ({ip_obj.country or 'Unknown'})."
                ),
                first_seen_at=min(e.event_timestamp for e in evs),
                last_seen_at=max(e.event_timestamp for e in evs),
            )
        )

    for (acc_id, res_id), evs in acc_res_evs.items():
        acc = evs[0].account
        res = evs[0].resource
        assert res is not None
        ev_ids = [str(e.id) for e in evs]
        candidates.append(
            RelationshipCandidate(
                relationship_fingerprint=_rel_fingerprint("account", acc_id, "resource", res_id, "accessed_resource"),
                source_type="account",
                source_id=acc_id,
                source_label=acc.username,
                target_type="resource",
                target_id=res_id,
                target_label=res.name,
                relationship_type="accessed_resource",
                evidence_type="observed_evidence",
                evidence_event_ids=ev_ids,
                evidence_alert_ids=[],
                confidence=1.0,
                description=(
                    f"Account '{acc.username}' accessed resource '{res.name}' "
                    f"[{res.sensitivity_level}] ({len(evs)} event(s))."
                ),
                first_seen_at=min(e.event_timestamp for e in evs),
                last_seen_at=max(e.event_timestamp for e in evs),
            )
        )

    for (ip_id, loc_label), evs in ip_loc_evs.items():
        ip_obj = evs[0].ip_address
        assert ip_obj is not None
        candidates.append(
            RelationshipCandidate(
                relationship_fingerprint=_rel_fingerprint("ip", ip_id, "location", loc_label, "located_in"),
                source_type="ip",
                source_id=ip_id,
                source_label=ip_obj.ip,
                target_type="location",
                target_id=loc_label,
                target_label=loc_label,
                relationship_type="located_in",
                evidence_type="observed_evidence",
                evidence_event_ids=[str(e.id) for e in evs],
                evidence_alert_ids=[],
                confidence=0.95,
                description=f"IP {ip_obj.ip} geolocated to {loc_label}.",
                first_seen_at=min(e.event_timestamp for e in evs),
                last_seen_at=max(e.event_timestamp for e in evs),
            )
        )

    # 2. Cross-account shared suspicious IP infrastructure
    for ip_id, evs in ip_accounts.items():
        by_acc: dict[str, list[SecurityEvent]] = defaultdict(list)
        for ev in evs:
            by_acc[str(ev.account_id)].append(ev)
        if len(by_acc) < 2:
            continue
        ip_obj = evs[0].ip_address
        assert ip_obj is not None
        ordered_accs = sorted(by_acc.keys())
        for idx, acc_a in enumerate(ordered_accs):
            for acc_b in ordered_accs[idx + 1 :]:
                evs_pair = by_acc[acc_a] + by_acc[acc_b]
                ua = by_acc[acc_a][0].account.username
                ub = by_acc[acc_b][0].account.username
                candidates.append(
                    RelationshipCandidate(
                        relationship_fingerprint=_rel_fingerprint(
                            "account", acc_a, "account", acc_b, f"shared_ip:{ip_obj.ip}"
                        ),
                        source_type="account",
                        source_id=acc_a,
                        source_label=ua,
                        target_type="account",
                        target_id=acc_b,
                        target_label=ub,
                        relationship_type="shared_ip",
                        evidence_type="observed_evidence",
                        evidence_event_ids=[str(e.id) for e in evs_pair],
                        evidence_alert_ids=[],
                        confidence=0.92 if ip_obj.is_vpn_or_tor else 0.78,
                        description=(
                            f"Accounts '{ua}' and '{ub}' share suspicious/anomalous IP "
                            f"{ip_obj.ip} ({ip_obj.country or 'Unknown'})."
                        ),
                        first_seen_at=min(e.event_timestamp for e in evs_pair),
                        last_seen_at=max(e.event_timestamp for e in evs_pair),
                    )
                )

    # 3. Cross-account shared unmanaged/suspicious device fingerprint
    for dev_id, evs in device_accounts.items():
        by_acc = defaultdict(list)
        for ev in evs:
            by_acc[str(ev.account_id)].append(ev)
        if len(by_acc) < 2:
            continue
        dev = evs[0].device
        assert dev is not None
        ordered_accs = sorted(by_acc.keys())
        for idx, acc_a in enumerate(ordered_accs):
            for acc_b in ordered_accs[idx + 1 :]:
                evs_pair = by_acc[acc_a] + by_acc[acc_b]
                ua = by_acc[acc_a][0].account.username
                ub = by_acc[acc_b][0].account.username
                candidates.append(
                    RelationshipCandidate(
                        relationship_fingerprint=_rel_fingerprint(
                            "account", acc_a, "account", acc_b, f"shared_device:{dev.fingerprint}"
                        ),
                        source_type="account",
                        source_id=acc_a,
                        source_label=ua,
                        target_type="account",
                        target_id=acc_b,
                        target_label=ub,
                        relationship_type="shared_device",
                        evidence_type="observed_evidence",
                        evidence_event_ids=[str(e.id) for e in evs_pair],
                        evidence_alert_ids=[],
                        confidence=0.94,
                        description=(
                            f"Accounts '{ua}' and '{ub}' share unmanaged/suspicious device "
                            f"fingerprint '{dev.fingerprint}'."
                        ),
                        first_seen_at=min(e.event_timestamp for e in evs_pair),
                        last_seen_at=max(e.event_timestamp for e in evs_pair),
                    )
                )

    # 4. Cross-account critical resource targeting from untrusted context
    for res_id, evs in critical_res_accounts.items():
        risky_evs = [
            e
            for e in evs
            if (e.device and not e.device.is_managed)
            or (e.ip_address and e.ip_address.is_vpn_or_tor)
        ]
        by_acc = defaultdict(list)
        for ev in risky_evs:
            by_acc[str(ev.account_id)].append(ev)
        if len(by_acc) < 2:
            continue
        res = risky_evs[0].resource
        assert res is not None
        ordered_accs = sorted(by_acc.keys())
        for idx, acc_a in enumerate(ordered_accs):
            for acc_b in ordered_accs[idx + 1 :]:
                evs_pair = by_acc[acc_a] + by_acc[acc_b]
                ua = by_acc[acc_a][0].account.username
                ub = by_acc[acc_b][0].account.username
                candidates.append(
                    RelationshipCandidate(
                        relationship_fingerprint=_rel_fingerprint(
                            "account", acc_a, "account", acc_b, f"shared_critical_resource:{res.name}"
                        ),
                        source_type="account",
                        source_id=acc_a,
                        source_label=ua,
                        target_type="account",
                        target_id=acc_b,
                        target_label=ub,
                        relationship_type="shared_resource_access",
                        evidence_type="analytical_hypothesis",
                        evidence_event_ids=[str(e.id) for e in evs_pair],
                        evidence_alert_ids=[],
                        confidence=0.82,
                        description=(
                            f"Accounts '{ua}' and '{ub}' both accessed critical resource "
                            f"'{res.name}' from untrusted devices or anonymizer IPs."
                        ),
                        first_seen_at=min(e.event_timestamp for e in evs_pair),
                        last_seen_at=max(e.event_timestamp for e in evs_pair),
                    )
                )

    # 5. Account -> Alert and Repeated Suspicious Sequence across accounts
    rule_to_alerts: dict[str, list[Alert]] = defaultdict(list)
    for alert in alerts:
        acc_id = str(alert.account_id)
        username = alert.account.username if alert.account else acc_id
        candidates.append(
            RelationshipCandidate(
                relationship_fingerprint=_rel_fingerprint(
                    "account", acc_id, "alert", str(alert.id), "triggered_alert"
                ),
                source_type="account",
                source_id=acc_id,
                source_label=username,
                target_type="alert",
                target_id=str(alert.id),
                target_label=f"{alert.rule_id} ({alert.risk_score})",
                relationship_type="triggered_alert",
                evidence_type="observed_evidence",
                evidence_event_ids=alert.triggering_event_ids,
                evidence_alert_ids=[str(alert.id)],
                confidence=alert.evidence_confidence,
                description=alert.reason,
                first_seen_at=alert.detected_at,
                last_seen_at=alert.detected_at,
            )
        )
        if alert.severity in {"high", "critical"}:
            rule_to_alerts[alert.rule_id].append(alert)

    for rule_id, rule_alerts in rule_to_alerts.items():
        by_acc_alert: dict[str, Alert] = {}
        for al in rule_alerts:
            by_acc_alert.setdefault(str(al.account_id), al)
        if len(by_acc_alert) < 2:
            continue
        ordered_accs = sorted(by_acc_alert.keys())
        for idx, acc_a in enumerate(ordered_accs):
            for acc_b in ordered_accs[idx + 1 :]:
                al_a = by_acc_alert[acc_a]
                al_b = by_acc_alert[acc_b]
                ua = al_a.account.username if al_a.account else acc_a
                ub = al_b.account.username if al_b.account else acc_b
                candidates.append(
                    RelationshipCandidate(
                        relationship_fingerprint=_rel_fingerprint(
                            "account", acc_a, "account", acc_b, f"seq:{rule_id}"
                        ),
                        source_type="account",
                        source_id=acc_a,
                        source_label=ua,
                        target_type="account",
                        target_id=acc_b,
                        target_label=ub,
                        relationship_type="repeated_suspicious_sequence",
                        evidence_type="analytical_hypothesis",
                        evidence_event_ids=[*al_a.triggering_event_ids, *al_b.triggering_event_ids],
                        evidence_alert_ids=[str(al_a.id), str(al_b.id)],
                        confidence=0.76,
                        description=(
                            f"Accounts '{ua}' and '{ub}' both triggered high-severity rule "
                            f"{rule_id}."
                        ),
                        first_seen_at=min(al_a.detected_at, al_b.detected_at),
                        last_seen_at=max(al_a.detected_at, al_b.detected_at),
                    )
                )

    return candidates
