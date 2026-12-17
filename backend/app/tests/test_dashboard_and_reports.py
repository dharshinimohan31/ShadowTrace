"""Integration tests for PostgreSQL-backed dashboard overview and ReportLab PDF export."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app


@pytest.mark.asyncio
async def test_dashboard_overview_and_pdf_report_generation(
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

        # Load Wave 1, start investigation, and open a case
        assert (
            await client.post("/api/v1/events/sample-dataset/wave1/load", headers=headers)
        ).status_code == 200
        inv_resp = await client.post(
            "/api/v1/investigations/start",
            headers=headers,
            json={"username": "maya.sharma"},
        )
        assert inv_resp.status_code == 201
        inv_id = inv_resp.json()["id"]

        case_resp = await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Maya Sharma Tor Brute-Force Case",
                "severity": "critical",
                "priority": "p1",
                "investigation_ids": [inv_id],
            },
        )
        assert case_resp.status_code == 201
        case_id = case_resp.json()["id"]

        # 1. Dashboard overview reflects genuine Postgres counts
        dash_resp = await client.get("/api/v1/dashboard/overview", headers=headers)
        assert dash_resp.status_code == 200
        dash = dash_resp.json()
        assert dash["kpis"]["total_events"] == 18
        assert dash["kpis"]["suspicious_events"] > 0
        assert dash["kpis"]["open_investigations"] >= 1
        assert dash["kpis"]["total_cases"] == 1
        assert len(dash["activity_trends"]) >= 1
        assert len(dash["high_priority_investigations"]) >= 1
        assert len(dash["recent_analyst_actions"]) >= 1

        # 2. Export Investigation PDF (verify valid %PDF header and non-empty bytes)
        inv_pdf = await client.get(
            f"/api/v1/reports/investigation/{inv_id}/pdf", headers=headers
        )
        assert inv_pdf.status_code == 200
        assert inv_pdf.headers["content-type"] == "application/pdf"
        assert inv_pdf.content.startswith(b"%PDF-")
        assert len(inv_pdf.content) > 1200

        # 3. Export Case PDF
        case_pdf = await client.get(f"/api/v1/reports/case/{case_id}/pdf", headers=headers)
        assert case_pdf.status_code == 200
        assert case_pdf.headers["content-type"] == "application/pdf"
        assert case_pdf.content.startswith(b"%PDF-")
        assert len(case_pdf.content) > 1000
