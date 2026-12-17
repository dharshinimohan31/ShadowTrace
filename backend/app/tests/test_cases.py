"""Integration tests for Case Management lifecycle, attachments, and audit history."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app


@pytest.mark.asyncio
async def test_case_management_lifecycle_and_audit_history(db_session: AsyncSession) -> None:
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

        # Load Wave 1 & start an investigation
        assert (
            await client.post("/api/v1/events/sample-dataset/wave1/load", headers=headers)
        ).status_code == 200
        inv = await client.post(
            "/api/v1/investigations/start",
            headers=headers,
            json={"username": "rahul.verma"},
        )
        assert inv.status_code == 201
        inv_id = inv.json()["id"]

        # Create case and attach investigation
        case_resp = await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Impossible Travel & Vault Access: rahul.verma",
                "description": "Investigating Hyderabad -> Moscow jump and vault access.",
                "severity": "critical",
                "priority": "p1",
                "investigation_ids": [inv_id],
            },
        )
        assert case_resp.status_code == 201
        case_data = case_resp.json()
        case_id = case_data["id"]
        assert case_data["case_number"].startswith("CASE-")
        assert case_data["status"] == "new"
        assert len(case_data["attached_investigations"]) == 1

        # Attach evidence item
        ev_resp = await client.post(
            f"/api/v1/cases/{case_id}/evidence",
            headers=headers,
            json={
                "evidence_type": "ip_indicator",
                "reference_id": "91.219.236.77",
                "summary": "Unmanaged curl/8.5 client accessed vault-prod-secrets from Moscow.",
            },
        )
        assert ev_resp.status_code == 200
        assert len(ev_resp.json()["evidence_items"]) == 1

        # Update hypotheses, findings, remediation, and resolve case
        upd_resp = await client.patch(
            f"/api/v1/cases/{case_id}",
            headers=headers,
            json={
                "status": "resolved",
                "hypotheses": ["Credential compromise via leaked SSH/API token"],
                "analyst_findings": ["Confirmed unauthorized Moscow VPN session on vault-prod-secrets"],
                "remediation_notes": "Revoked active sessions and rotated vault tokens.",
                "resolution_summary": "Account secured; Hindsight memory updated.",
            },
        )
        assert upd_resp.status_code == 200
        upd_data = upd_resp.json()
        assert upd_data["status"] == "resolved"
        assert upd_data["resolved_at"] is not None
        actions = {a["action"] for a in upd_data["audit_history"]}
        assert {"cases.create", "cases.attach_evidence", "cases.update"}.issubset(actions)
