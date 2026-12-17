"""Explainable deterministic risk score and evidence confidence calculator."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoringInputs:
    """Deterministic inputs used to compute risk score and evidence confidence."""

    base_severity_points: int
    event_frequency: int
    novelty_signals: int
    account_sensitivity_score: int
    corroborating_signals: int
    telemetry_completeness: float  # 0.0 to 1.0 (presence of IP, geo, device, resource)
    is_single_weak_signal: bool = False


@dataclass(frozen=True)
class ScoringResult:
    """Separated risk score, severity label, confidence, and structured breakdown."""

    risk_score: int
    severity: str
    evidence_confidence: float
    breakdown: dict[str, int | float | str]


def compute_risk_and_confidence(inputs: ScoringInputs) -> ScoringResult:
    """Calculate explainable deterministic risk_score (0-100) and evidence_confidence (0-1).

    Single isolated signals (such as a single unfamiliar device login without failed attempts,
    VPN/Tor, impossible travel, or sensitive resource access) are capped below high/critical
    thresholds so one unusual attribute is never treated as proof of compromise.
    """
    base_pts = max(5, min(45, inputs.base_severity_points))
    freq_pts = min(20, max(0, (inputs.event_frequency - 1) * 4))
    novelty_pts = min(15, max(0, inputs.novelty_signals * 5))
    sensitivity_pts = round(max(0, min(100, inputs.account_sensitivity_score)) * 0.12)
    corroboration_pts = min(20, max(0, inputs.corroborating_signals * 7))

    raw_score = base_pts + freq_pts + novelty_pts + sensitivity_pts + corroboration_pts

    if inputs.is_single_weak_signal and inputs.corroborating_signals == 0:
        # Guardrail: single mild anomaly cannot self-escalate to high/critical alone
        raw_score = min(raw_score, 48)

    risk_score = max(0, min(100, raw_score))

    if risk_score >= 85:
        severity = "critical"
    elif risk_score >= 65:
        severity = "high"
    elif risk_score >= 40:
        severity = "medium"
    else:
        severity = "low"

    # Confidence reflects how much verifiable telemetry & corroboration supports the finding
    completeness = max(0.2, min(1.0, inputs.telemetry_completeness))
    signal_factor = min(0.35, (inputs.corroborating_signals * 0.12) + (min(inputs.event_frequency, 5) * 0.04))
    raw_confidence = 0.35 + (0.35 * completeness) + signal_factor
    if inputs.is_single_weak_signal and inputs.corroborating_signals == 0:
        raw_confidence = min(raw_confidence, 0.58)
    evidence_confidence = round(max(0.15, min(0.98, raw_confidence)), 2)

    explanation = (
        f"Base indicator={base_pts}, frequency={freq_pts}, novelty={novelty_pts}, "
        f"account_sensitivity={sensitivity_pts}, corroboration={corroboration_pts} "
        f"-> risk={risk_score}/100 ({severity}); evidence_confidence={evidence_confidence}."
    )

    return ScoringResult(
        risk_score=risk_score,
        severity=severity,
        evidence_confidence=evidence_confidence,
        breakdown={
            "base_indicator_points": base_pts,
            "frequency_points": freq_pts,
            "novelty_points": novelty_pts,
            "account_sensitivity_points": sensitivity_pts,
            "corroboration_points": corroboration_pts,
            "final_risk_score": risk_score,
            "evidence_confidence": evidence_confidence,
            "explanation": explanation,
        },
    )
