"""Unit and PostgreSQL integration tests for event ingestion and normalization."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.ingestion.parser import parse_event_bytes
from app.main import app

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "data" / "sample"


def test_parser_captures_invalid_rows_and_batch_duplicates() -> None:
    csv_bytes = (
        b"timestamp,username,event_type,outcome,ip\n"
        b"2026-12-10T08:00:00Z,alice,user_login,success,10.0.0.5\n"
        b"2026-12-10T08:00:00Z,alice,user_login,success,10.0.0.5\n"
        b"not-a-date,bob,user_login,failure,10.0.0.6\n"
        b"2026-12-10T08:05:00Z,carol,user_login,failure,999.999.1.1\n"
    )
    res = parse_event_bytes("mixed.csv", csv_bytes)
    assert res.file_format == "csv"
    assert res.total_rows == 4
    assert len(res.valid_rows) == 1
    assert res.batch_duplicate_count == 1
    assert len(res.invalid_rows) == 2
    assert res.invalid_rows[0]["row_number"] == 3
    assert res.invalid_rows[1]["row_number"] == 4


def test_parser_rejects_unsupported_extension() -> None:
    with pytest.raises(ValueError, match="Unsupported file extension"):
        parse_event_bytes("events.xml", b"<events/>")


@pytest.mark.asyncio
async def test_events_upload_deduplication_filter_and_sample_datasets(
    db_session: AsyncSession,
) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Bootstrap and login
        await client.post(
            "/api/v1/auth/bootstrap",
            json={
                "email": "admin@shadowtrace.local",
                "username": "soc_admin",
                "full_name": "SOC Admin",
                "password": "StrongAdminPassword!123",
            },
        )
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "soc_admin", "password": "StrongAdminPassword!123"},
        )
        headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

        # 1. Unauthenticated upload rejected
        unauth = await client.get("/api/v1/events")
        assert unauth.status_code == 401

        # 2. Upload Wave 1 CSV
        wave1_bytes = (SAMPLE_DIR / "synthetic_identity_events_wave1.csv").read_bytes()
        up1 = await client.post(
            "/api/v1/events/upload",
            headers=headers,
            files={"file": ("synthetic_identity_events_wave1.csv", wave1_bytes, "text/csv")},
            data={"is_synthetic": "true"},
        )
        assert up1.status_code == 201
        d1 = up1.json()
        assert d1["total_rows"] == 18
        assert d1["inserted_rows"] == 18
        assert d1["duplicate_rows"] == 0
        assert d1["invalid_rows"] == 0
        assert d1["is_synthetic"] is True

        # 3. Re-uploading Wave 1 detects all 18 rows as duplicates
        up1_dup = await client.post(
            "/api/v1/events/upload",
            headers=headers,
            files={"file": ("synthetic_identity_events_wave1.csv", wave1_bytes, "text/csv")},
            data={"is_synthetic": "true"},
        )
        assert up1_dup.status_code == 201
        assert up1_dup.json()["inserted_rows"] == 0
        assert up1_dup.json()["duplicate_rows"] == 18

        # 4. Load Wave 2 JSON via sample endpoint
        up2 = await client.post("/api/v1/events/sample-dataset/wave2/load", headers=headers)
        assert up2.status_code == 200
        assert up2.json()["inserted_rows"] == 8

        # 5. Query events with filters
        all_events = await client.get("/api/v1/events?limit=100", headers=headers)
        assert all_events.status_code == 200
        assert all_events.json()["total"] == 26

        failures = await client.get(
            "/api/v1/events?search=maya.sharma&outcome=failure", headers=headers
        )
        assert failures.status_code == 200
        assert failures.json()["total"] == 5

        first_id = failures.json()["items"][0]["id"]
        detail = await client.get(f"/api/v1/events/{first_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["account"]["username"] == "maya.sharma"
        assert detail.json()["ip_address"]["ip"] == "185.220.101.42"

        # 6. Import history & downloadable sample
        history = await client.get("/api/v1/events/imports/history", headers=headers)
        assert history.status_code == 200
        assert len(history.json()) == 3

        dl = await client.get("/api/v1/events/sample-dataset/wave1", headers=headers)
        assert dl.status_code == 200
        assert b"maya.sharma" in dl.content
