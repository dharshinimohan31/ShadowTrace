"""Tests for Hindsight memory integration, provenance tracking, retry queue, and failure handling."""

from types import SimpleNamespace
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory import MemoryReference
from app.integrations.hindsight.client import HindsightAdapter, get_hindsight_adapter
from app.main import app


class _InMemoryHindsightDouble(HindsightAdapter):
    """Test double matching official hindsight_client response attributes for isolated tests."""

    def __init__(self) -> None:
        self.stored: list[dict] = []
        self.available = True

    async def check_connection(self):
        from app.integrations.hindsight.client import HindsightCallStatus

        if not self.available:
            return HindsightCallStatus(available=False, error="Simulated offline daemon")
        return HindsightCallStatus(available=True, version="1.3.2-test")

    async def retain(self, *, bank_role, content, context=None, timestamp=None, document_id=None, metadata=None, entities=None, tags=None):
        if not self.available:
            raise ConnectionError("Simulated offline Hindsight daemon")
        fact_id = f"fact-{len(self.stored) + 1}"
        self.stored.append(
            {
                "id": fact_id,
                "bank_role": bank_role,
                "content": content,
                "context": context,
                "tags": tags or [],
                "entities": entities or [],
                "occurred_start": timestamp,
            }
        )
        return SimpleNamespace(success=True, bank_id=f"shadowtrace-{bank_role}", items_count=1, operation_id=fact_id)

    async def recall(self, *, bank_role, query, tags=None, budget="mid", max_tokens=2048):
        if not self.available:
            raise ConnectionError("Simulated offline Hindsight daemon")
        terms = [t.lower() for t in query.split() if len(t) > 3]
        matched = []
        for item in self.stored:
            if item["bank_role"] != bank_role:
                continue
            text_l = item["content"].lower()
            if any(term in text_l for term in terms):
                matched.append(
                    SimpleNamespace(
                        id=item["id"],
                        text=item["content"],
                        type="experience",
                        context=item["context"],
                        tags=item["tags"],
                        entities=item["entities"],
                        occurred_start=item["occurred_start"],
                        occurred_end=None,
                        scores={"combined": 0.91},
                    )
                )
        return SimpleNamespace(results=matched)

    async def reflect(self, *, bank_role, query, budget="low", context=None, tags=None):
        if not self.available:
            raise ConnectionError("Simulated offline Hindsight daemon")
        relevant = [s["content"] for s in self.stored if s["bank_role"] == bank_role]
        return SimpleNamespace(
            text=f"Synthesized across {len(relevant)} retained memory unit(s) for query: {query}",
            based_on=[s["id"] for s in self.stored if s["bank_role"] == bank_role],
        )


async def _auth_headers(client: AsyncClient) -> dict[str, str]:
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
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_hindsight_unavailable_never_fakes_success_and_queues_retry(
    db_session: AsyncSession,
) -> None:
    double = _InMemoryHindsightDouble()
    double.available = False
    app.dependency_overrides[get_hindsight_adapter] = lambda: double

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await _auth_headers(client)

            # 1. Status honestly reports unavailable
            status_resp = await client.get("/api/v1/memory/status", headers=headers)
            assert status_resp.status_code == 200
            assert status_resp.json()["hindsight_available"] is False

            # 2. Retain fails cleanly and queues pending_retry in PostgreSQL
            ret_resp = await client.post(
                "/api/v1/memory/retain",
                headers=headers,
                json={
                    "bank": "incidents",
                    "category": "incident",
                    "content": "Account maya.sharma compromised from 185.220.101.42 using dev-unknown-404.",
                    "tags": ["ip:185.220.101.42"],
                },
            )
            assert ret_resp.status_code == 200
            body = ret_resp.json()
            assert body["hindsight_available"] is False
            assert body["retention_status"] == "pending_retry"

            # 3. Recall returns unavailable without fabricated results
            rec_resp = await client.post(
                "/api/v1/memory/recall",
                headers=headers,
                json={"bank": "incidents", "query": "185.220.101.42"},
            )
            assert rec_resp.status_code == 200
            assert rec_resp.json()["hindsight_available"] is False
            assert rec_resp.json()["results"] == []

            # 4. When Hindsight comes back online, retry-pending syncs the queued memory
            double.available = True
            retry_resp = await client.post("/api/v1/memory/retry-pending", headers=headers)
            assert retry_resp.status_code == 200
            assert retry_resp.json()["synced"] == 1
            assert retry_resp.json()["still_pending"] == 0

            row = (
                await db_session.execute(
                    select(MemoryReference).where(MemoryReference.id == uuid.UUID(body["provenance_id"]))
                )
            ).scalar_one()
            assert row.retention_status == "synced"
    finally:
        app.dependency_overrides.pop(get_hindsight_adapter, None)


@pytest.mark.asyncio
async def test_hindsight_cross_investigation_recall_provenance_and_supersession(
    db_session: AsyncSession,
) -> None:
    double = _InMemoryHindsightDouble()
    app.dependency_overrides[get_hindsight_adapter] = lambda: double

    inv1_id = str(uuid.uuid4())
    inv2_id = str(uuid.uuid4())

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = await _auth_headers(client)

            # Investigation 1 retains confirmed compromise details
            r1 = await client.post(
                "/api/v1/memory/retain",
                headers=headers,
                json={
                    "bank": "incidents",
                    "category": "resolution",
                    "investigation_id": inv1_id,
                    "content": (
                        "Confirmed compromise on maya.sharma: Tor exit IP 185.220.101.42 and "
                        "device dev-unknown-404 performed credential stuffing and MFA enrollment."
                    ),
                    "context": "investigation_1_outcome",
                    "tags": ["185.220.101.42", "dev-unknown-404"],
                },
            )
            assert r1.status_code == 200
            assert r1.json()["retention_status"] == "synced"
            prov1_id = r1.json()["provenance_id"]

            # Investigation 2 recalls memories using the new target indicator
            rec = await client.post(
                "/api/v1/memory/recall",
                headers=headers,
                json={
                    "bank": "incidents",
                    "investigation_id": inv2_id,
                    "query": "Have we seen 185.220.101.42 or dev-unknown-404 before?",
                },
            )
            assert rec.status_code == 200
            rec_data = rec.json()
            assert rec_data["hindsight_available"] is True
            assert len(rec_data["results"]) == 1
            assert "maya.sharma" in rec_data["results"][0]["text"]
            assert rec_data["results"][0]["relevance_score"] == pytest.approx(0.91)

            # Reflect synthesizes insight across stored bank memories
            refl = await client.post(
                "/api/v1/memory/reflect",
                headers=headers,
                json={"bank": "incidents", "query": "Summarize attacker infrastructure patterns"},
            )
            assert refl.status_code == 200
            assert refl.json()["hindsight_available"] is True
            assert "Synthesized" in refl.json()["text"]

            # Analyst supersedes an outdated finding with corrective feedback
            sup = await client.post(
                f"/api/v1/memory/provenance/{prov1_id}/supersede",
                headers=headers,
                json={
                    "correction_note": "IP 185.220.101.42 confirmed part of multi-account campaign.",
                    "new_category": "analyst_feedback",
                },
            )
            assert sup.status_code == 200
            assert sup.json()["memory_category"] == "analyst_feedback"

            # Check provenance listing & status summary
            prov_list = await client.get("/api/v1/memory/provenance", headers=headers)
            assert prov_list.status_code == 200
            assert prov_list.json()["total"] == 3

            old_ref = (
                await db_session.execute(
                    select(MemoryReference).where(MemoryReference.id == uuid.UUID(prov1_id))
                )
            ).scalar_one()
            assert old_ref.retention_status == "superseded"
            assert old_ref.superseded_by_id is not None
    finally:
        app.dependency_overrides.pop(get_hindsight_adapter, None)
