"""Official hindsight-client wrapper with bank management and resilient error handling."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from hindsight_client import Hindsight

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("shadowtrace.hindsight")

BANK_DEFINITIONS = {
    "incidents": {
        "name": "ShadowTrace Incidents",
        "mission": (
            "Retain verified cybersecurity incident summaries, attack patterns, "
            "compromise indicators, and investigation resolutions across SOC waves."
        ),
    },
    "entities": {
        "name": "ShadowTrace Entities",
        "mission": (
            "Track behavioral baselines and risk context for accounts, devices, "
            "IP addresses, locations, and accessed enterprise resources."
        ),
    },
    "feedback": {
        "name": "ShadowTrace Analyst Feedback",
        "mission": (
            "Retain analyst verdicts, false-positive justifications, legitimate travel "
            "confirmations, and supersessions to improve future SOC investigations."
        ),
    },
}


def resolve_bank_id(bank_role: str) -> str:
    """Resolve full Hindsight bank_id using configured HINDSIGHT_BANK_PREFIX."""
    prefix = get_settings().HINDSIGHT_BANK_PREFIX.strip() or "shadowtrace"
    if bank_role not in BANK_DEFINITIONS:
        raise ValueError(f"Unsupported Hindsight bank role: {bank_role}")
    return f"{prefix}-{bank_role}"


@dataclass
class HindsightCallStatus:
    """Explicit connectivity check outcome."""

    available: bool
    version: str | None = None
    error: str | None = None


class HindsightAdapter:
    """Async adapter around official hindsight_client.Hindsight SDK."""

    def _build_client(self) -> Hindsight:
        settings = get_settings()
        return Hindsight(
            base_url=settings.HINDSIGHT_BASE_URL.rstrip("/"),
            api_key=settings.HINDSIGHT_API_KEY or None,
            timeout=settings.HINDSIGHT_TIMEOUT_SECONDS,
            user_agent="ShadowTrace/0.1.0",
            max_attempts=1,
        )

    async def check_connection(self) -> HindsightCallStatus:
        """Verify live Hindsight connectivity using official aget_version()."""
        settings = get_settings()
        if settings.HINDSIGHT_MODE == "disabled":
            return HindsightCallStatus(available=False, error="Hindsight mode is disabled.")
        client = self._build_client()
        try:
            ver = await client.aget_version()
            version_str = getattr(ver, "api_version", None) or str(ver)
            return HindsightCallStatus(available=True, version=version_str)
        except Exception as exc:
            return HindsightCallStatus(
                available=False,
                error=f"{type(exc).__name__}: {exc}",
            )
        finally:
            await client.aclose()

    async def ensure_bank(self, bank_role: str) -> None:
        """Idempotently create/configure a ShadowTrace bank on Hindsight."""
        bank_id = resolve_bank_id(bank_role)
        defn = BANK_DEFINITIONS[bank_role]
        client = self._build_client()
        try:
            await client.acreate_bank(
                bank_id=bank_id,
                name=defn["name"],
                mission=defn["mission"],
                enable_observations=True,
                enable_text_search=True,
                enable_temporal_retrieval=True,
                enable_graph_retrieval=True,
                enable_reranking=True,
            )
        finally:
            await client.aclose()

    async def retain(
        self,
        *,
        bank_role: str,
        content: str,
        context: str | None = None,
        timestamp: datetime | str | None = None,
        document_id: str | None = None,
        metadata: dict[str, str] | None = None,
        entities: list[dict[str, str]] | None = None,
        tags: list[str] | None = None,
    ) -> Any:
        """Retain memory into Hindsight using official client.aretain()."""
        bank_id = resolve_bank_id(bank_role)
        client = self._build_client()
        try:
            await client.acreate_bank(
                bank_id=bank_id,
                name=BANK_DEFINITIONS[bank_role]["name"],
                mission=BANK_DEFINITIONS[bank_role]["mission"],
            )
            return await client.aretain(
                bank_id=bank_id,
                content=content,
                timestamp=timestamp,
                context=context,
                document_id=document_id,
                metadata=metadata,
                entities=entities,
                tags=tags,
                retain_async=False,
            )
        finally:
            await client.aclose()

    async def recall(
        self,
        *,
        bank_role: str,
        query: str,
        tags: list[str] | None = None,
        budget: str = "mid",
        max_tokens: int = 2048,
    ) -> Any:
        """Recall memories via official client.arecall() (TEMPR multi-strategy retrieval)."""
        bank_id = resolve_bank_id(bank_role)
        client = self._build_client()
        try:
            return await client.arecall(
                bank_id=bank_id,
                query=query,
                max_tokens=max_tokens,
                budget=budget,
                include_entities=True,
                tags=tags or None,
                tags_match="any",
            )
        finally:
            await client.aclose()

    async def reflect(
        self,
        *,
        bank_role: str,
        query: str,
        budget: str = "low",
        context: str | None = None,
        tags: list[str] | None = None,
    ) -> Any:
        """Synthesize insights over stored memories via official client.areflect()."""
        bank_id = resolve_bank_id(bank_role)
        client = self._build_client()
        try:
            return await client.areflect(
                bank_id=bank_id,
                query=query,
                budget=budget,
                context=context,
                tags=tags or None,
                include_facts=True,
            )
        finally:
            await client.aclose()

    async def list_memories(
        self,
        *,
        bank_role: str,
        search_query: str | None = None,
        tags: list[str] | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Any:
        """List stored memory units in a bank via official client.alist_memories()."""
        bank_id = resolve_bank_id(bank_role)
        client = self._build_client()
        try:
            return await client.alist_memories(
                bank_id=bank_id,
                search_query=search_query,
                tags=tags or None,
                limit=limit,
                offset=offset,
                state="valid",
            )
        finally:
            await client.aclose()


def get_hindsight_adapter() -> HindsightAdapter:
    """Factory dependency returning a HindsightAdapter instance."""
    return HindsightAdapter()
