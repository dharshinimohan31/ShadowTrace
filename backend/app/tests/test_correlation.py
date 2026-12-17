"""Tests for evidence-backed cross-incident correlation and cluster generation."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.events import Account
from app.main import app


@pytest.mark.asyncio
async def test_cross_incident_correlation_across_wave1_and_wave2(
    db_session: AsyncSession,
) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/bootstrap",
            json={
                "email": "admin@shadowtrace.local",
                "username": "soc_admin",
                "full_name": "SOC Admin",
                "password": "StrongAdminPassword!123",
            },
        )
        login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "soc_admin", "password": "StrongAdminPassword!123"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Load Wave 1 + Wave 2 synthetic datasets and run detection
        assert (
            await client.post("/api/v1/events/sample-dataset/wave1/load", headers=headers)
        ).status_code == 200
        assert (
            await client.post("/api/v1/events/sample-dataset/wave2/load", headers=headers)
        ).status_code == 200
        assert (await client.post("/api/v1/detection/run", headers=headers)).status_code == 200

        # Run correlation engine
        corr_run = await client.post("/api/v1/correlation/run", headers=headers)
        assert corr_run.status_code == 200
        run_data = corr_run.json()
        assert run_data["events_analyzed"] == 26
        assert run_data["new_relationships_created"] > 0
        assert run_data["clusters_detected"] >= 1

        # Idempotent re-run creates 0 duplicates
        corr_rerun = await client.post("/api/v1/correlation/run", headers=headers)
        assert corr_rerun.status_code == 200
        assert corr_rerun.json()["new_relationships_created"] == 0

        # Graph endpoint verifies evidence-backed edges & campaign cluster
        graph_resp = await client.get("/api/v1/correlation/graph", headers=headers)
        assert graph_resp.status_code == 200
        graph = graph_resp.json()
        assert len(graph["nodes"]) > 0
        assert len(graph["edges"]) == run_data["total_relationships"]

        for edge in graph["edges"]:
            assert edge["evidence_event_ids"] or edge["evidence_alert_ids"]

        # Verify maya.sharma, rahul.verma, vikram.rao are clustered while benign alice.chen is not
        clusters = graph["clusters"]
        assert len(clusters) >= 1
        clustered_accounts = set(clusters[0]["accounts"])
        assert {"maya.sharma", "rahul.verma", "vikram.rao"}.issubset(clustered_accounts)
        assert "alice.chen" not in clustered_accounts
        assert "david.patel" not in clustered_accounts

        # Account correlation lookup for vikram.rao shows shared IP & device links
        vikram = (
            await db_session.execute(select(Account).where(Account.username == "vikram.rao"))
        ).scalar_one()
        acc_corr = await client.get(f"/api/v1/correlation/account/{vikram.id}", headers=headers)
        assert acc_corr.status_code == 200
        acc_data = acc_corr.json()
        assert "maya.sharma" in acc_data["related_accounts"]
        assert "rahul.verma" in acc_data["related_accounts"]
        assert any("185.220.101.42" in item for item in acc_data["shared_infrastructure"])
        assert any("dev-unknown-404" in item for item in acc_data["shared_infrastructure"])
