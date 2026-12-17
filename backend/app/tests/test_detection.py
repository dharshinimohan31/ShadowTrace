"""Unit and PostgreSQL integration tests for deterministic detection and risk scoring."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.detection.rules import haversine_km
from app.engine.scoring.calculator import ScoringInputs, compute_risk_and_confidence
from app.main import app

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "data" / "sample"


def test_haversine_distance_london_paris_and_hyderabad_moscow() -> None:
    # London (51.5074, -0.1278) -> Paris (48.8566, 2.3522) ~ 344 km
    lon_par = haversine_km(51.5074, -0.1278, 48.8566, 2.3522)
    assert 330 <= lon_par <= 360

    # Hyderabad (17.385, 78.4867) -> Moscow (55.7558, 37.6173) ~ 5300+ km
    hyd_mow = haversine_km(17.385, 78.4867, 55.7558, 37.6173)
    assert hyd_mow > 4500


def test_single_weak_signal_is_capped_below_high_severity() -> None:
    result = compute_risk_and_confidence(
        ScoringInputs(
            base_severity_points=25,
            event_frequency=1,
            novelty_signals=1,
            account_sensitivity_score=85,
            corroborating_signals=0,
            telemetry_completeness=0.75,
            is_single_weak_signal=True,
        )
    )
    assert result.risk_score <= 48
    assert result.severity in {"low", "medium"}
    assert result.evidence_confidence <= 0.58


@pytest.mark.asyncio
async def test_detection_rules_normal_vs_attack_and_thresholds(
    db_session: AsyncSession,
) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Setup admin + analyst
        await client.post(
            "/api/v1/auth/bootstrap",
            json={
                "email": "admin@shadowtrace.local",
                "username": "soc_admin",
                "full_name": "SOC Admin",
                "password": "StrongAdminPassword!123",
            },
        )
        admin_login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "soc_admin", "password": "StrongAdminPassword!123"},
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        await client.post(
            "/api/v1/users",
            headers=admin_headers,
            json={
                "email": "analyst@shadowtrace.local",
                "username": "tier1_analyst",
                "full_name": "Tier 1 Analyst",
                "password": "AnalystPassword!456",
                "role": "analyst",
            },
        )
        analyst_login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "tier1_analyst", "password": "AnalystPassword!456"},
        )
        analyst_headers = {"Authorization": f"Bearer {analyst_login.json()['access_token']}"}

        # Load Wave 1 synthetic dataset
        load_resp = await client.post(
            "/api/v1/events/sample-dataset/wave1/load", headers=analyst_headers
        )
        assert load_resp.status_code == 200

        # Run deterministic detection
        run1 = await client.post("/api/v1/detection/run", headers=analyst_headers)
        assert run1.status_code == 200
        r1_data = run1.json()
        assert r1_data["events_evaluated"] == 18
        assert r1_data["new_alerts_created"] >= 5
        assert r1_data["duplicate_alerts_skipped"] == 0

        # Re-run detection -> deduplication prevents duplicate alert creation
        run2 = await client.post("/api/v1/detection/run", headers=analyst_headers)
        assert run2.status_code == 200
        assert run2.json()["new_alerts_created"] == 0
        assert run2.json()["duplicate_alerts_skipped"] == r1_data["rules_triggered"]

        # Query alerts and verify normal vs attack behavior
        alerts_resp = await client.get("/api/v1/alerts?limit=100", headers=analyst_headers)
        assert alerts_resp.status_code == 200
        alerts = alerts_resp.json()["items"]

        by_user: dict[str, list[dict]] = {}
        for a in alerts:
            by_user.setdefault(a["username"], []).append(a)

        # Benign baseline users should not trigger alerts
        assert "alice.chen" not in by_user
        assert "david.patel" not in by_user

        # elena.k traveled London -> Paris in 4h40m (~74 km/h): must NOT trigger impossible travel
        elena_rules = {a["rule_id"] for a in by_user.get("elena.k", [])}
        assert "RULE_IMPOSSIBLE_TRAVEL" not in elena_rules

        # maya.sharma: brute force + compromise + unfamiliar device + MFA tampering
        maya_rules = {a["rule_id"] for a in by_user.get("maya.sharma", [])}
        assert "RULE_REPEATED_FAILED_LOGINS" in maya_rules
        assert "RULE_UNFAMILIAR_DEVICE" in maya_rules
        assert "RULE_UNUSUAL_RESOURCE_ACCESS" in maya_rules

        # rahul.verma: Hyderabad -> Moscow in 18 minutes = impossible travel + vault access
        rahul_rules = {a["rule_id"] for a in by_user.get("rahul.verma", [])}
        assert "RULE_IMPOSSIBLE_TRAVEL" in rahul_rules
        assert "RULE_UNUSUAL_RESOURCE_ACCESS" in rahul_rules

        # Verify explainable score breakdown and separate verdict update
        sample_alert = by_user["rahul.verma"][0]
        assert "final_risk_score" in sample_alert["score_breakdown"]
        original_score = sample_alert["risk_score"]

        verdict_resp = await client.patch(
            f"/api/v1/alerts/{sample_alert['id']}/verdict",
            headers=analyst_headers,
            json={"analyst_verdict": "confirmed_malicious", "status": "investigating"},
        )
        assert verdict_resp.status_code == 200
        assert verdict_resp.json()["analyst_verdict"] == "confirmed_malicious"
        assert verdict_resp.json()["status"] == "investigating"
        assert verdict_resp.json()["risk_score"] == original_score

        # Configurable thresholds: analyst cannot update (403), admin can (200)
        analyst_thresh = await client.put(
            "/api/v1/detection/thresholds",
            headers=analyst_headers,
            json={"failed_login_threshold": 4},
        )
        assert analyst_thresh.status_code == 403

        admin_thresh = await client.put(
            "/api/v1/detection/thresholds",
            headers=admin_headers,
            json={"failed_login_threshold": 4},
        )
        assert admin_thresh.status_code == 200
        assert admin_thresh.json()["failed_login_threshold"] == 4
