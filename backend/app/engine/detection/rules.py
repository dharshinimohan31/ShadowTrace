"""Deterministic identity-based security detection rules."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import math
from typing import Sequence

from app.db.models.events import SecurityEvent
from app.engine.scoring.calculator import ScoringInputs, compute_risk_and_confidence
from app.schemas.detection import DetectionThresholds


@dataclass
class DetectionCandidate:
    """In-memory detection finding produced prior to DB deduplication/persistence."""

    alert_fingerprint: str
    rule_id: str
    rule_name: str
    severity: str
    risk_score: int
    evidence_confidence: float
    score_breakdown: dict[str, int | float | str]
    risk_indicators: list[str]
    triggering_event_ids: list[str]
    account_id: str
    reason: str
    detected_at: datetime


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _make_fingerprint(rule_id: str, account_id: str, event_ids: list[str]) -> str:
    payload = f"{rule_id}:{account_id}:{','.join(sorted(event_ids))}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _telemetry_completeness(events: Sequence[SecurityEvent]) -> float:
    if not events:
        return 0.5
    scores = []
    for ev in events:
        parts = [
            ev.ip_address is not None,
            ev.ip_address is not None and ev.ip_address.country is not None,
            ev.device is not None,
            ev.resource is not None,
        ]
        scores.append(sum(1 for p in parts if p) / 4.0)
    return sum(scores) / len(scores)


def evaluate_account_events(
    events: Sequence[SecurityEvent],
    thresholds: DetectionThresholds,
) -> list[DetectionCandidate]:
    """Evaluate all deterministic identity rules for a single account's time-ordered events."""
    if not events:
        return []

    ordered = sorted(events, key=lambda e: e.event_timestamp)
    account = ordered[0].account
    account_id_str = str(account.id)
    findings: list[DetectionCandidate] = []

    # Baseline trusted attributes from historical managed/successful events
    known_managed_devices = {
        ev.device.fingerprint
        for ev in ordered
        if ev.device and ev.device.is_managed and ev.outcome == "success"
    }
    first_success_country = next(
        (
            ev.ip_address.country
            for ev in ordered
            if ev.outcome == "success"
            and ev.ip_address
            and ev.ip_address.country
            and not ev.ip_address.is_vpn_or_tor
        ),
        None,
    )

    # 1. Repeated failed logins within configured sliding window
    login_failures = [
        ev for ev in ordered if "login" in ev.event_type and ev.outcome == "failure"
    ]
    window = timedelta(minutes=thresholds.failed_login_window_minutes)
    i = 0
    captured_failure_ids: set[str] = set()
    while i < len(login_failures):
        start_ev = login_failures[i]
        burst = [
            ev
            for ev in login_failures[i:]
            if ev.event_timestamp - start_ev.event_timestamp <= window
        ]
        if len(burst) >= thresholds.failed_login_threshold:
            burst_ids = [str(ev.id) for ev in burst]
            if not set(burst_ids).issubset(captured_failure_ids):
                captured_failure_ids.update(burst_ids)
                last_fail_ts = burst[-1].event_timestamp
                followed_by_success = next(
                    (
                        ev
                        for ev in ordered
                        if "login" in ev.event_type
                        and ev.outcome == "success"
                        and last_fail_ts <= ev.event_timestamp <= last_fail_ts + timedelta(minutes=15)
                    ),
                    None,
                )
                trigger_ids = list(burst_ids)
                indicators = ["repeated_failed_logins"]
                corroboration = 1
                if followed_by_success:
                    trigger_ids.append(str(followed_by_success.id))
                    indicators.append("failure_followed_by_success")
                    corroboration += 1
                    if followed_by_success.ip_address and followed_by_success.ip_address.is_vpn_or_tor:
                        indicators.append("vpn_or_tor_ip")
                        corroboration += 1

                scored = compute_risk_and_confidence(
                    ScoringInputs(
                        base_severity_points=34 if followed_by_success else 24,
                        event_frequency=len(burst),
                        novelty_signals=1,
                        account_sensitivity_score=account.sensitivity_score,
                        corroborating_signals=corroboration,
                        telemetry_completeness=_telemetry_completeness(burst),
                    )
                )
                reason = (
                    f"Account '{account.username}' recorded {len(burst)} failed login attempts "
                    f"within {thresholds.failed_login_window_minutes} minutes"
                    + (
                        f", followed by a successful login at {followed_by_success.event_timestamp.isoformat()}."
                        if followed_by_success
                        else "."
                    )
                )
                findings.append(
                    DetectionCandidate(
                        alert_fingerprint=_make_fingerprint(
                            "RULE_REPEATED_FAILED_LOGINS", account_id_str, trigger_ids
                        ),
                        rule_id="RULE_REPEATED_FAILED_LOGINS",
                        rule_name="Repeated Failed Logins / Brute-Force Burst",
                        severity=scored.severity,
                        risk_score=scored.risk_score,
                        evidence_confidence=scored.evidence_confidence,
                        score_breakdown=scored.breakdown,
                        risk_indicators=indicators,
                        triggering_event_ids=trigger_ids,
                        account_id=account_id_str,
                        reason=reason,
                        detected_at=burst[-1].event_timestamp,
                    )
                )
            i += len(burst)
        else:
            i += 1

    # 2. Impossible-travel indicator across consecutive geo-located logins
    geo_logins = [
        ev
        for ev in ordered
        if "login" in ev.event_type
        and ev.ip_address is not None
        and ev.ip_address.latitude is not None
        and ev.ip_address.longitude is not None
        and ev.outcome == "success"
    ]
    for prev_ev, curr_ev in zip(geo_logins, geo_logins[1:]):
        prev_ip = prev_ev.ip_address
        curr_ip = curr_ev.ip_address
        assert prev_ip is not None and curr_ip is not None
        assert prev_ip.latitude is not None and prev_ip.longitude is not None
        assert curr_ip.latitude is not None and curr_ip.longitude is not None

        distance_km = haversine_km(
            prev_ip.latitude, prev_ip.longitude, curr_ip.latitude, curr_ip.longitude
        )
        hours = max(
            (curr_ev.event_timestamp - prev_ev.event_timestamp).total_seconds() / 3600.0,
            1.0 / 3600.0,
        )
        speed_kmh = distance_km / hours

        if (
            distance_km >= thresholds.impossible_travel_min_distance_km
            and speed_kmh > thresholds.impossible_travel_speed_kmh
        ):
            corroboration = 1
            indicators = ["impossible_travel"]
            if curr_ev.device and not curr_ev.device.is_managed:
                indicators.append("unmanaged_device")
                corroboration += 1
            if curr_ip.is_vpn_or_tor:
                indicators.append("vpn_or_tor_ip")
                corroboration += 1

            scored = compute_risk_and_confidence(
                ScoringInputs(
                    base_severity_points=42,
                    event_frequency=2,
                    novelty_signals=2,
                    account_sensitivity_score=account.sensitivity_score,
                    corroborating_signals=corroboration,
                    telemetry_completeness=_telemetry_completeness([prev_ev, curr_ev]),
                )
            )
            trigger_ids = [str(prev_ev.id), str(curr_ev.id)]
            reason = (
                f"Impossible travel detected for '{account.username}': "
                f"{prev_ip.city or prev_ip.country or prev_ip.ip} -> "
                f"{curr_ip.city or curr_ip.country or curr_ip.ip} "
                f"({distance_km:.0f} km in {hours * 60:.1f} min, ~{speed_kmh:.0f} km/h > "
                f"{thresholds.impossible_travel_speed_kmh:.0f} km/h threshold)."
            )
            findings.append(
                DetectionCandidate(
                    alert_fingerprint=_make_fingerprint(
                        "RULE_IMPOSSIBLE_TRAVEL", account_id_str, trigger_ids
                    ),
                    rule_id="RULE_IMPOSSIBLE_TRAVEL",
                    rule_name="Impossible Travel Velocity",
                    severity=scored.severity,
                    risk_score=scored.risk_score,
                    evidence_confidence=scored.evidence_confidence,
                    score_breakdown=scored.breakdown,
                    risk_indicators=indicators,
                    triggering_event_ids=trigger_ids,
                    account_id=account_id_str,
                    reason=reason,
                    detected_at=curr_ev.event_timestamp,
                )
            )

    # 3. Unfamiliar / unmanaged device logins (aggregated per unseen device)
    unfamiliar_by_fp: dict[str, list[SecurityEvent]] = {}
    for ev in ordered:
        if ev.device is None:
            continue
        fp = ev.device.fingerprint
        if not ev.device.is_managed and fp not in known_managed_devices:
            unfamiliar_by_fp.setdefault(fp, []).append(ev)

    for fp, dev_events in unfamiliar_by_fp.items():
        sample = dev_events[0]
        has_vpn = any(ev.ip_address and ev.ip_address.is_vpn_or_tor for ev in dev_events)
        has_sensitive = any(
            ev.resource and ev.resource.sensitivity_level in {"high", "critical"}
            for ev in dev_events
        )
        corroboration = (1 if has_vpn else 0) + (1 if has_sensitive else 0)
        indicators = ["unfamiliar_device"]
        if has_vpn:
            indicators.append("vpn_or_tor_ip")
        if has_sensitive:
            indicators.append("sensitive_resource_targeted")

        scored = compute_risk_and_confidence(
            ScoringInputs(
                base_severity_points=22,
                event_frequency=len(dev_events),
                novelty_signals=1,
                account_sensitivity_score=account.sensitivity_score,
                corroborating_signals=corroboration,
                telemetry_completeness=_telemetry_completeness(dev_events),
                is_single_weak_signal=(corroboration == 0 and len(dev_events) == 1),
            )
        )
        trigger_ids = [str(ev.id) for ev in dev_events]
        reason = (
            f"Unfamiliar/unmanaged device '{fp}' ({sample.device.os_name or 'unknown OS'} / "
            f"{sample.device.browser or 'unknown client'}) observed {len(dev_events)} time(s) for "
            f"account '{account.username}'."
        )
        findings.append(
            DetectionCandidate(
                alert_fingerprint=_make_fingerprint(
                    "RULE_UNFAMILIAR_DEVICE", account_id_str, trigger_ids
                ),
                rule_id="RULE_UNFAMILIAR_DEVICE",
                rule_name="Unfamiliar or Unmanaged Device Activity",
                severity=scored.severity,
                risk_score=scored.risk_score,
                evidence_confidence=scored.evidence_confidence,
                score_breakdown=scored.breakdown,
                risk_indicators=indicators,
                triggering_event_ids=trigger_ids,
                account_id=account_id_str,
                reason=reason,
                detected_at=dev_events[-1].event_timestamp,
            )
        )

    # 4. Unusual login location / anonymizing VPN or Tor exit node
    unusual_loc_events: list[SecurityEvent] = []
    for ev in ordered:
        if "login" not in ev.event_type or ev.ip_address is None:
            continue
        is_vpn = ev.ip_address.is_vpn_or_tor
        new_country = (
            first_success_country is not None
            and ev.ip_address.country is not None
            and ev.ip_address.country != first_success_country
        )
        if is_vpn or (new_country and (ev.device is None or not ev.device.is_managed)):
            unusual_loc_events.append(ev)

    if unusual_loc_events:
        has_vpn = any(ev.ip_address and ev.ip_address.is_vpn_or_tor for ev in unusual_loc_events)
        has_success = any(ev.outcome == "success" for ev in unusual_loc_events)
        corroboration = (1 if has_vpn else 0) + (1 if has_success else 0)
        indicators = ["unusual_login_location"]
        if has_vpn:
            indicators.append("vpn_or_tor_ip")
        scored = compute_risk_and_confidence(
            ScoringInputs(
                base_severity_points=25,
                event_frequency=len(unusual_loc_events),
                novelty_signals=1,
                account_sensitivity_score=account.sensitivity_score,
                corroborating_signals=corroboration,
                telemetry_completeness=_telemetry_completeness(unusual_loc_events),
                is_single_weak_signal=(not has_vpn and len(unusual_loc_events) == 1),
            )
        )
        countries = sorted(
            {
                ev.ip_address.country
                for ev in unusual_loc_events
                if ev.ip_address and ev.ip_address.country
            }
        )
        trigger_ids = [str(ev.id) for ev in unusual_loc_events]
        findings.append(
            DetectionCandidate(
                alert_fingerprint=_make_fingerprint(
                    "RULE_UNUSUAL_LOCATION", account_id_str, trigger_ids
                ),
                rule_id="RULE_UNUSUAL_LOCATION",
                rule_name="Unusual Login Location or Anonymizer Network",
                severity=scored.severity,
                risk_score=scored.risk_score,
                evidence_confidence=scored.evidence_confidence,
                score_breakdown=scored.breakdown,
                risk_indicators=indicators,
                triggering_event_ids=trigger_ids,
                account_id=account_id_str,
                reason=(
                    f"Login activity from unusual location(s) ({', '.join(countries) or 'unknown'}) "
                    f"or VPN/Tor infrastructure detected for '{account.username}'."
                ),
                detected_at=unusual_loc_events[-1].event_timestamp,
            )
        )

    # 5. Sensitive / unusual resource access & MFA security changes
    sensitive_access_events = [
        ev
        for ev in ordered
        if (
            (
                ev.resource is not None
                and ev.resource.sensitivity_level == "critical"
                and (
                    (ev.device is not None and not ev.device.is_managed)
                    or (ev.ip_address is not None and ev.ip_address.is_vpn_or_tor)
                )
            )
            or (
                ev.event_type in {"mfa_enroll", "privilege_escalation", "role_assign"}
                and (
                    (ev.device is not None and not ev.device.is_managed)
                    or (ev.ip_address is not None and ev.ip_address.is_vpn_or_tor)
                )
            )
        )
    ]
    if sensitive_access_events:
        res_names = sorted(
            {ev.resource.name for ev in sensitive_access_events if ev.resource is not None}
        )
        indicators = ["unusual_sensitive_resource_access"]
        if any(ev.event_type == "mfa_enroll" for ev in sensitive_access_events):
            indicators.append("mfa_tampering_indicator")
        scored = compute_risk_and_confidence(
            ScoringInputs(
                base_severity_points=38,
                event_frequency=len(sensitive_access_events),
                novelty_signals=2,
                account_sensitivity_score=account.sensitivity_score,
                corroborating_signals=2,
                telemetry_completeness=_telemetry_completeness(sensitive_access_events),
            )
        )
        trigger_ids = [str(ev.id) for ev in sensitive_access_events]
        findings.append(
            DetectionCandidate(
                alert_fingerprint=_make_fingerprint(
                    "RULE_UNUSUAL_RESOURCE_ACCESS", account_id_str, trigger_ids
                ),
                rule_id="RULE_UNUSUAL_RESOURCE_ACCESS",
                rule_name="Sensitive Resource Access from Untrusted Context",
                severity=scored.severity,
                risk_score=scored.risk_score,
                evidence_confidence=scored.evidence_confidence,
                score_breakdown=scored.breakdown,
                risk_indicators=indicators,
                triggering_event_ids=trigger_ids,
                account_id=account_id_str,
                reason=(
                    f"Account '{account.username}' accessed critical resource(s) "
                    f"({', '.join(res_names) or 'privileged action'}) from an unmanaged device or VPN/Tor IP."
                ),
                detected_at=sensitive_access_events[-1].event_timestamp,
            )
        )

    # 6. Repeated non-login resource access failures
    access_failures = [
        ev
        for ev in ordered
        if "login" not in ev.event_type and ev.outcome in {"failure", "blocked"}
    ]
    if len(access_failures) >= thresholds.repeated_access_failure_threshold:
        scored = compute_risk_and_confidence(
            ScoringInputs(
                base_severity_points=26,
                event_frequency=len(access_failures),
                novelty_signals=1,
                account_sensitivity_score=account.sensitivity_score,
                corroborating_signals=1,
                telemetry_completeness=_telemetry_completeness(access_failures),
            )
        )
        trigger_ids = [str(ev.id) for ev in access_failures]
        findings.append(
            DetectionCandidate(
                alert_fingerprint=_make_fingerprint(
                    "RULE_REPEATED_ACCESS_FAILURES", account_id_str, trigger_ids
                ),
                rule_id="RULE_REPEATED_ACCESS_FAILURES",
                rule_name="Repeated Resource Access Failures",
                severity=scored.severity,
                risk_score=scored.risk_score,
                evidence_confidence=scored.evidence_confidence,
                score_breakdown=scored.breakdown,
                risk_indicators=["repeated_access_failures"],
                triggering_event_ids=trigger_ids,
                account_id=account_id_str,
                reason=(
                    f"Account '{account.username}' generated {len(access_failures)} failed/blocked "
                    f"resource access attempts."
                ),
                detected_at=access_failures[-1].event_timestamp,
            )
        )

    # 7. Unusual account activity burst across multiple risky dimensions
    burst_window = timedelta(minutes=thresholds.unusual_activity_window_minutes)
    risky_events = [
        ev
        for ev in ordered
        if ev.outcome in {"failure", "blocked"}
        or (ev.ip_address and ev.ip_address.is_vpn_or_tor)
        or (ev.device and not ev.device.is_managed)
    ]
    if len(risky_events) >= thresholds.unusual_activity_burst_threshold:
        span = risky_events[-1].event_timestamp - risky_events[0].event_timestamp
        if span <= burst_window or len(risky_events) >= thresholds.unusual_activity_burst_threshold:
            distinct_ips = len({ev.ip_address.ip for ev in risky_events if ev.ip_address})
            distinct_devices = len({ev.device.fingerprint for ev in risky_events if ev.device})
            scored = compute_risk_and_confidence(
                ScoringInputs(
                    base_severity_points=32,
                    event_frequency=len(risky_events),
                    novelty_signals=min(3, distinct_ips + distinct_devices),
                    account_sensitivity_score=account.sensitivity_score,
                    corroborating_signals=2,
                    telemetry_completeness=_telemetry_completeness(risky_events),
                )
            )
            trigger_ids = [str(ev.id) for ev in risky_events]
            findings.append(
                DetectionCandidate(
                    alert_fingerprint=_make_fingerprint(
                        "RULE_UNUSUAL_ACCOUNT_ACTIVITY", account_id_str, trigger_ids
                    ),
                    rule_id="RULE_UNUSUAL_ACCOUNT_ACTIVITY",
                    rule_name="High-Risk Multi-Signal Account Activity",
                    severity=scored.severity,
                    risk_score=scored.risk_score,
                    evidence_confidence=scored.evidence_confidence,
                    score_breakdown=scored.breakdown,
                    risk_indicators=["multi_signal_anomaly_burst"],
                    triggering_event_ids=trigger_ids,
                    account_id=account_id_str,
                    reason=(
                        f"Account '{account.username}' exhibited {len(risky_events)} anomalous events "
                        f"across {distinct_ips} IP(s) and {distinct_devices} device(s)."
                    ),
                    detected_at=risky_events[-1].event_timestamp,
                )
            )

    return findings
