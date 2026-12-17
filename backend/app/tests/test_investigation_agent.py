"""End-to-end Investigation Agent and AI Workspace tests demonstrating cross-investigation learning."""

import json
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.hindsight.client import HindsightAdapter, HindsightCallStatus, get_hindsight_adapter
from app.integrations.llm.base import CyberLLMAdapter, LLMCompletionResult, LLMHealthResult
from app.integrations.llm.providers import get_llm_adapter
from app.main import app


class _LearningHindsightDouble(HindsightAdapter):
    """Test double simulating Hindsight retain & TEMPR recall across investigations."""

    def __init__(self) -> None:
        self.items: list[dict] = []

    async def check_connection(self) -> HindsightCallStatus:
        return HindsightCallStatus(available=True, version="1.3.2-test")

    async def retain(self, *, bank_role, content, context=None, timestamp=None, document_id=None, metadata=None, entities=None, tags=None):
        fact_id = f"hs-fact-{len(self.items) + 1}"
        self.items.append(
            {
                "id": fact_id,
                "bank_role": bank_role,
                "content": content,
                "context": context,
                "tags": tags or [],
                "timestamp": timestamp,
            }
        )
        return SimpleNamespace(success=True, bank_id=f"shadowtrace-{bank_role}", items_count=1, operation_id=fact_id)

    async def recall(self, *, bank_role, query, tags=None, budget="mid", max_tokens=2048):
        q_lower = query.lower()
        results = []
        for item in self.items:
            if item["bank_role"] != bank_role:
                continue
            # Match overlapping IPs, devices, or usernames
            tokens = [t.strip(".,").lower() for t in q_lower.split() if len(t) > 4]
            if any(tok in item["content"].lower() for tok in tokens):
                results.append(
                    SimpleNamespace(
                        id=item["id"],
                        text=item["content"],
                        type="experience",
                        context=item["context"],
                        tags=item["tags"],
                        entities=[],
                        occurred_start=item["timestamp"],
                        occurred_end=None,
                        scores={"combined": 0.94},
                    )
                )
        return SimpleNamespace(results=results)


class _RecordingLLMAdapter(CyberLLMAdapter):
    """Captures prompts sent to Cyber LLM to verify recalled memory context is included."""

    def __init__(self) -> None:
        self.provider_name = "groq"
        self.model_name = "llama-3.3-70b-versatile"
        self.captured_prompts: list[str] = []

    async def health_check(self) -> LLMHealthResult:
        return LLMHealthResult(self.provider_name, self.model_name, "healthy", 10.0, "OK")

    async def complete_json(self, *, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMCompletionResult:
        self.captured_prompts.append(user_prompt)
        has_prior_memory = "maya.sharma" in user_prompt and "185.220.101.42" in user_prompt
        payload = {
            "investigation_summary": (
                "Wave 2 incident on vikram.rao matches prior confirmed maya.sharma compromise infrastructure."
                if has_prior_memory
                else "Initial identity compromise indicators observed."
            ),
            "observed_facts": ["Repeated failed logins from 185.220.101.42 followed by vault access from 91.219.236.77."],
            "suspicious_indicators": ["Tor IP 185.220.101.42", "Unmanaged device dev-unknown-404"],
            "historical_context": (
                ["Recalled confirmed compromise on maya.sharma using identical IP 185.220.101.42 and device dev-unknown-404."]
                if has_prior_memory
                else []
            ),
            "related_incidents": ["maya.sharma", "rahul.verma"] if has_prior_memory else [],
            "possible_explanations": ["Coordinated credential stuffing campaign targeting privileged accounts."],
            "recommended_next_steps": ["Revoke active sessions for vikram.rao and rotate vault credentials."],
            "uncertainty": ["Endpoint process tree unavailable in identity logs."],
            "evidence_references": [],
        }
        return LLMCompletionResult(
            content=json.dumps(payload),
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=33.0,
            prompt_tokens=400,
            completion_tokens=160,
            total_tokens=560,
        )


@pytest.mark.asyncio
async def test_investigation_agent_learns_from_wave1_feedback_for_wave2_and_workspace(
    db_session: AsyncSession,
) -> None:
    hs_double = _LearningHindsightDouble()
    llm_double = _RecordingLLMAdapter()
    app.dependency_overrides[get_hindsight_adapter] = lambda: hs_double
    app.dependency_overrides[get_llm_adapter] = lambda: llm_double

    try:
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

            # 1. Load Wave 1 and start investigation on maya.sharma
            assert (
                await client.post("/api/v1/events/sample-dataset/wave1/load", headers=headers)
            ).status_code == 200

            inv1 = await client.post(
                "/api/v1/investigations/start",
                headers=headers,
                json={"username": "maya.sharma"},
            )
            assert inv1.status_code == 201
            inv1_data = inv1.json()
            assert inv1_data["username"] == "maya.sharma"
            assert inv1_data["risk_score"] >= 70
            assert inv1_data["ai_available"] is True
            assert len(inv1_data["triggered_alerts"]) >= 3
            assert len(inv1_data["recalled_memories"]) == 0  # First incident: no prior memories

            # 2. Submit confirmed malicious analyst feedback -> retained into Hindsight
            fb = await client.post(
                f"/api/v1/investigations/{inv1_data['id']}/feedback",
                headers=headers,
                json={
                    "verdict": "confirmed_malicious",
                    "correction_notes": "Confirmed account takeover via Tor 185.220.101.42 and dev-unknown-404.",
                    "retain_to_hindsight": True,
                },
            )
            assert fb.status_code == 200
            assert fb.json()["analyst_verdict"] == "confirmed_malicious"
            assert fb.json()["feedback_entries"][0]["retention_status"] == "synced"

            # 3. Load Wave 2 (new account vikram.rao attacked by same infrastructure)
            assert (
                await client.post("/api/v1/events/sample-dataset/wave2/load", headers=headers)
            ).status_code == 200

            inv2 = await client.post(
                "/api/v1/investigations/start",
                headers=headers,
                json={"username": "vikram.rao"},
            )
            assert inv2.status_code == 201
            inv2_data = inv2.json()
            assert inv2_data["hindsight_available"] is True
            # Verify Wave 2 automatically recalled Wave 1 maya.sharma feedback!
            assert len(inv2_data["recalled_memories"]) >= 1
            assert any("maya.sharma" in m["content_text"] for m in inv2_data["recalled_memories"])
            assert "prior confirmed maya.sharma" in inv2_data["summary"]
            # Verify Cyber LLM prompt actually received recalled memory context
            assert "maya.sharma" in llm_double.captured_prompts[-1]

            # 4. AI Workspace Q&A grounded in evidence & recalled memories
            ws_resp = await client.post(
                "/api/v1/ai-workspace/query",
                headers=headers,
                json={
                    "question": "Have we seen device dev-unknown-404 or IP 185.220.101.42 before?",
                    "account_username": "vikram.rao",
                    "investigation_id": inv2_data["id"],
                },
            )
            assert ws_resp.status_code == 200
            ws_data = ws_resp.json()
            assert ws_data["answer_mode"] == "cyber_llm"
            assert ws_data["hindsight_available"] is True
            assert len(ws_data["memory_context"]) >= 1
            assert any("maya.sharma" in m["text"] for m in ws_data["memory_context"])
    finally:
        app.dependency_overrides.pop(get_hindsight_adapter, None)
        app.dependency_overrides.pop(get_llm_adapter, None)
