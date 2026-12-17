"""Smoke and integration tests for health and configuration endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.logging import redact_sensitive_fields
from app.main import app


@pytest.mark.asyncio
async def test_root_endpoint() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "ShadowTrace"
    assert data["health"] == "/api/v1/health"


@pytest.mark.asyncio
async def test_health_endpoint_reports_real_subsystems() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "ShadowTrace"
    assert data["status"] in {"healthy", "degraded", "unhealthy"}
    assert set(data["subsystems"].keys()) == {"backend", "postgresql", "hindsight", "llm"}
    assert data["subsystems"]["backend"]["status"] == "healthy"


def test_secret_redaction_filter() -> None:
    payload = {
        "event": "startup",
        "api_key": "secret-123",
        "database_url": "postgresql://user:pass@localhost/db",
        "safe_field": "ok",
    }
    redacted = redact_sensitive_fields(None, "info", payload)
    assert redacted["api_key"] == "[REDACTED]"
    assert redacted["database_url"] == "[REDACTED]"
    assert redacted["safe_field"] == "ok"
