"""Complete 14-step End-to-End ShadowTrace workflow validation test."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.hindsight.client import HindsightAdapter, HindsightCallStatus, get_hindsight_adapter
from app.integrations.llm.base import CyberLLMAdapter, LLMCompletionResult, LLMHealthResult
from app.integrations.llm.providers import get_llm_adapter
from app.main import app

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "data" / "sample"


class _E2EHindsightMemory(HindsightAdapter):
    def __init__(self) -> None:
        self.records: list[dict] = []

    async def check_connection(self) -> HindsightCallStatus:
        return HindsightCallStatus(available=True, version="1.3.2-e2e")

    async def retain(self, *, bank_role, content, context=None, timestamp=None, document_id=None, metadata=None, entities=None, tags=None):
        fid = f"e2e-fact-{len(self.records) + 1}"
        self.records.append(
            {"id": fid, "bank": bank_role, "content": content, "context": context, "tags": tags or []}
        )
        return SimpleNamespace(success=True, bank_id=f"shadowtrace-{bank_role}", items_count=1, operation_id=fid)

    async def recall(self, *, bank_role, query, tags=None, budget="mid", max_tokens=2048):
        terms = [t.strip(".,").lower() for t in query.split() if len(t) > 4]
        matched = [
            SimpleNamespace(
                id=r["id"],
                text=r["content"],
                type="experience",
                context=r["context"],
                tags=r["tags"],
                entities=[],
                occurred_start=None,
                occurred_end=None,
                scores={"combined": 0.95},
            )
            for r in self.records
            if r["bank"] == bank_role and any(term in r["content"].lower() for term in terms)
        ]
        return SimpleNamespace(results=matched)


class _E2ECyberLLM(CyberLLMAdapter):
    def __init__(self) -> None:
        self.provider_name = "groq"
        self.model_name = "llama-3.3-70b-versatile"

    async def health_check(self) -> LLMHealthResult:
        return LLMHealthResult(self.provider_name, self.model_name, "healthy", 14.2, "OK")

    async def complete_json(self, *, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMCompletionResult:
        wave2_context = "maya.sharma" in user_prompt and "185.220.101.42" in user_prompt
        payload = {
            "investigation_summary": (
                "Wave 2 vikram.rao attack shares attacker Tor IP 185.220.101.42 and device dev-unknown-404 with confirmed maya.sharma incident."
                if wave2_context
                else "Wave 1 brute-force burst followed by Tor login and MFA enrollment on maya.sharma."
            ),
            "observed_facts": ["Verified event telemetry and deterministic rule alerts present."],
            "suspicious_indicators": ["185.220.101.42", "dev-unknown-404"],
            "historical_context": (
                ["Hindsight recalled prior confirmed takeover of maya.sharma."] if wave2_context else []
            ),
            "related_incidents": ["maya.sharma"] if wave2_context else [],
            "possible_explanations": ["Coordinated credential stuffing against privileged accounts."],
            "recommended_next_steps": ["Revoke active tokens and rotate privileged credentials."],
            "uncertainty": ["Host endpoint telemetry not ingested."],
            "evidence_references": [],
        }
        return LLMCompletionResult(
            content=json.dumps(payload),
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=22.0,
            prompt_tokens=300,
            completion_tokens=140,
            total_tokens=440,
        )


@pytest.mark.asyncio
async def test_complete_14_step_shadowtrace_e2e_workflow(db_session: AsyncSession) -> None:
    hs = _E2EHindsightMemory()
    llm = _E2ECyberLLM()
    app.dependency_overrides[get_hindsight_adapter] = lambda: hs
    app.dependency_overrides[get_llm_adapter] = lambda: llm

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Step 1: Bootstrap & Log in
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
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Step 2 & 3: Upload Wave 1 CSV & verify normalized events
            wave1_bytes = (SAMPLE_DIR / "synthetic_identity_events_wave1.csv").read_bytes()
            up1 = await client.post(
                "/api/v1/events/upload",
                headers=headers,
                files={"file": ("synthetic_identity_events_wave1.csv", wave1_bytes, "text/csv")},
                data={"is_synthetic": "true"},
            )
            assert up1.status_code == 201
            assert up1.json()["inserted_rows"] == 18

            events_q = await client.get("/api/v1/events?limit=50", headers=headers)
            assert events_q.json()["total"] == 18

            # Step 4: Generate deterministic alerts
            det = await client.post("/api/v1/detection/run", headers=headers)
            assert det.status_code == 200
            assert det.json()["new_alerts_created"] >= 5

            # Step 5, 6, 7, 8: Open Investigation 1 (maya.sharma) -> recall -> AI analysis -> correlation
            inv1 = await client.post(
                "/api/v1/investigations/start",
                headers=headers,
                json={"username": "maya.sharma"},
            )
            assert inv1.status_code == 201
            inv1_id = inv1.json()["id"]
            assert inv1.json()["ai_available"] is True
            assert inv1.json()["risk_score"] >= 70
            assert len(inv1.json()["recalled_memories"]) == 0

            # Step 9 & 10: Submit analyst feedback -> retain to Hindsight
            fb = await client.post(
                f"/api/v1/investigations/{inv1_id}/feedback",
                headers=headers,
                json={
                    "verdict": "confirmed_malicious",
                    "correction_notes": "Confirmed takeover on maya.sharma via 185.220.101.42 and dev-unknown-404.",
                    "retain_to_hindsight": True,
                },
            )
            assert fb.status_code == 200
            assert fb.json()["feedback_entries"][0]["retention_status"] == "synced"

            # Step 11 & 12: Upload Wave 2 JSON -> Start Investigation 2 (vikram.rao) -> Verify Hindsight recall!
            wave2_bytes = (SAMPLE_DIR / "synthetic_identity_events_wave2.json").read_bytes()
            up2 = await client.post(
                "/api/v1/events/upload",
                headers=headers,
                files={"file": ("synthetic_identity_events_wave2.json", wave2_bytes, "application/json")},
                data={"is_synthetic": "true"},
            )
            assert up2.status_code == 201
            assert up2.json()["inserted_rows"] == 8

            inv2 = await client.post(
                "/api/v1/investigations/start",
                headers=headers,
                json={"username": "vikram.rao"},
            )
            assert inv2.status_code == 201
            inv2_data = inv2.json()
            assert inv2_data["hindsight_available"] is True
            assert any("maya.sharma" in m["content_text"] for m in inv2_data["recalled_memories"])
            assert "Wave 2 vikram.rao attack shares" in inv2_data["summary"]

            # Step 13: Inspect Memory Evolution provenance & Threat Graph clusters
            prov = await client.get("/api/v1/memory/provenance", headers=headers)
            assert prov.status_code == 200
            assert prov.json()["total"] >= 2

            graph = await client.get("/api/v1/correlation/graph", headers=headers)
            assert graph.status_code == 200
            assert len(graph.json()["clusters"]) >= 1
            assert {"maya.sharma", "rahul.verma", "vikram.rao"}.issubset(
                set(graph.json()["clusters"][0]["accounts"])
            )

            # Step 14: Case lifecycle + PDF Report + Dashboard consistency
            case_resp = await client.post(
                "/api/v1/cases",
                headers=headers,
                json={
                    "title": "Coordinated Credential Stuffing Campaign",
                    "severity": "critical",
                    "priority": "p1",
                    "investigation_ids": [inv1_id, inv2_data["id"]],
                },
            )
            assert case_resp.status_code == 201
            case_id = case_resp.json()["id"]
            assert len(case_resp.json()["attached_investigations"]) == 2

            pdf_inv = await client.get(f"/api/v1/reports/investigation/{inv2_data['id']}/pdf", headers=headers)
            assert pdf_inv.status_code == 200
            assert pdf_inv.content.startswith(b"%PDF-")

            pdf_case = await client.get(f"/api/v1/reports/case/{case_id}/pdf", headers=headers)
            assert pdf_case.status_code == 200
            assert pdf_case.content.startswith(b"%PDF-")

            dash = await client.get("/api/v1/dashboard/overview", headers=headers)
            assert dash.status_code == 200
            assert dash.json()["kpis"]["total_events"] == 26
            assert dash.json()["kpis"]["total_cases"] == 1
    finally:
        app.dependency_overrides.pop(get_hindsight_adapter, None)
        app.dependency_overrides.pop(get_llm_adapter, None)
