"""Concrete LLM provider adapters: None (deterministic-only), Groq, OpenAI-compatible, Ollama."""

import asyncio
import time

import httpx

from app.core.config import get_settings
from app.integrations.llm.base import (
    CyberLLMAdapter,
    LLMCompletionResult,
    LLMHealthResult,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
    LLMUnconfiguredError,
)


class NoneLLMAdapter(CyberLLMAdapter):
    """Explicit no-op adapter when LLM inference is disabled (deterministic mode)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.provider_name = "none"
        self.model_name = settings.LLM_MODEL

    async def health_check(self) -> LLMHealthResult:
        return LLMHealthResult(
            provider="none",
            model=self.model_name,
            status="unconfigured",
            latency_ms=None,
            detail="No LLM provider configured (deterministic mode active).",
        )

    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1200,
    ) -> LLMCompletionResult:
        raise LLMUnconfiguredError("LLM_PROVIDER=none; deterministic detection remains active.")


class OpenAICompatibleLLMAdapter(CyberLLMAdapter):
    """Adapter for Groq, Ollama (/v1), llama.cpp server, or any OpenAI-compatible endpoint."""

    def __init__(
        self,
        *,
        provider_name: str,
        base_url: str,
        api_key: str,
        model_name: str,
        timeout_seconds: float,
        max_retries: int,
    ) -> None:
        self.provider_name = provider_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def health_check(self) -> LLMHealthResult:
        if self.provider_name == "groq" and not self.api_key:
            return LLMHealthResult(
                provider=self.provider_name,
                model=self.model_name,
                status="unconfigured",
                latency_ms=None,
                detail="Groq selected but LLM_API_KEY is not set.",
            )
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_seconds, 5.0)) as client:
                resp = await client.get(f"{self.base_url}/models", headers=self._headers())
            latency = round((time.perf_counter() - start) * 1000, 2)
            if resp.status_code < 400:
                return LLMHealthResult(
                    provider=self.provider_name,
                    model=self.model_name,
                    status="healthy",
                    latency_ms=latency,
                    detail=f"Connected to {self.provider_name} ({self.model_name}).",
                )
            return LLMHealthResult(
                provider=self.provider_name,
                model=self.model_name,
                status="unavailable",
                latency_ms=latency,
                detail=f"Provider returned HTTP {resp.status_code}.",
            )
        except Exception as exc:
            latency = round((time.perf_counter() - start) * 1000, 2)
            return LLMHealthResult(
                provider=self.provider_name,
                model=self.model_name,
                status="unavailable",
                latency_ms=latency,
                detail=f"Provider unreachable ({type(exc).__name__}).",
            )

    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1200,
    ) -> LLMCompletionResult:
        if self.provider_name == "groq" and not self.api_key:
            raise LLMUnconfiguredError("Groq selected but LLM_API_KEY is missing.")

        payload = {
            "model": self.model_name,
            "temperature": 0.1,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            start = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self._headers(),
                        json=payload,
                    )
                latency = round((time.perf_counter() - start) * 1000, 2)

                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("retry-after", "1.0"))
                    if attempt < self.max_retries:
                        await asyncio.sleep(min(retry_after, 3.0))
                        continue
                    raise LLMRateLimitError(
                        f"{self.provider_name} returned HTTP 429 rate limit after retries."
                    )

                if resp.status_code >= 500:
                    if attempt < self.max_retries:
                        await asyncio.sleep(0.5 * (attempt + 1))
                        continue
                    raise LLMUnavailableError(
                        f"{self.provider_name} returned HTTP {resp.status_code}."
                    )

                if resp.status_code >= 400:
                    raise LLMUnavailableError(
                        f"{self.provider_name} rejected request with HTTP {resp.status_code}."
                    )

                body = resp.json()
                content = body["choices"][0]["message"]["content"]
                usage = body.get("usage") or {}
                return LLMCompletionResult(
                    content=content,
                    provider=self.provider_name,
                    model=self.model_name,
                    latency_ms=latency,
                    prompt_tokens=usage.get("prompt_tokens"),
                    completion_tokens=usage.get("completion_tokens"),
                    total_tokens=usage.get("total_tokens"),
                )
            except httpx.TimeoutException as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.4 * (attempt + 1))
                    continue
                raise LLMTimeoutError(
                    f"{self.provider_name} timed out after {self.timeout_seconds}s."
                ) from exc
            except (LLMRateLimitError, LLMUnavailableError, LLMUnconfiguredError):
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.4 * (attempt + 1))
                    continue
                raise LLMUnavailableError(
                    f"{self.provider_name} request failed ({type(exc).__name__})."
                ) from exc

        raise LLMUnavailableError(f"LLM completion failed: {last_exc}")


def get_llm_adapter() -> CyberLLMAdapter:
    """Instantiate configured Cyber LLM adapter from settings."""
    settings = get_settings()
    provider = settings.LLM_PROVIDER

    if provider == "none":
        return NoneLLMAdapter()
    if provider == "groq":
        return OpenAICompatibleLLMAdapter(
            provider_name="groq",
            base_url=settings.LLM_BASE_URL or "https://api.groq.com/openai/v1",
            api_key=settings.LLM_API_KEY,
            model_name=settings.LLM_MODEL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    if provider == "ollama":
        return OpenAICompatibleLLMAdapter(
            provider_name="ollama",
            base_url=settings.LLM_BASE_URL or "http://localhost:11434/v1",
            api_key=settings.LLM_API_KEY,
            model_name=settings.LLM_MODEL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    if provider == "openai_compatible":
        if not settings.LLM_BASE_URL:
            return NoneLLMAdapter()
        return OpenAICompatibleLLMAdapter(
            provider_name="openai_compatible",
            base_url=settings.LLM_BASE_URL,
            api_key=settings.LLM_API_KEY,
            model_name=settings.LLM_MODEL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    return NoneLLMAdapter()
