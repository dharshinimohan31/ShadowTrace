"""Abstract provider-independent LLM adapter interface and error hierarchy."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


class LLMError(Exception):
    """Base error raised by LLM adapters."""

    def __init__(self, message: str, status_label: str = "unavailable") -> None:
        super().__init__(message)
        self.status_label = status_label


class LLMUnconfiguredError(LLMError):
    def __init__(self, message: str = "LLM provider is not configured.") -> None:
        super().__init__(message, status_label="unconfigured")


class LLMTimeoutError(LLMError):
    def __init__(self, message: str = "LLM provider timed out.") -> None:
        super().__init__(message, status_label="timeout")


class LLMRateLimitError(LLMError):
    def __init__(self, message: str = "LLM provider rate limit exceeded.") -> None:
        super().__init__(message, status_label="rate_limited")


class LLMUnavailableError(LLMError):
    def __init__(self, message: str = "LLM provider unreachable.") -> None:
        super().__init__(message, status_label="unavailable")


class LLMInvalidOutputError(LLMError):
    def __init__(self, message: str = "LLM returned invalid or non-conforming JSON.") -> None:
        super().__init__(message, status_label="invalid_output")


@dataclass(frozen=True)
class LLMCompletionResult:
    """Raw completion response and token usage returned by an LLM provider."""

    content: str
    provider: str
    model: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class LLMHealthResult:
    """Live provider health probe outcome."""

    provider: str
    model: str
    status: str  # healthy | unconfigured | unavailable
    latency_ms: float | None
    detail: str


class CyberLLMAdapter(ABC):
    """Provider-independent interface for cybersecurity reasoning models."""

    provider_name: str
    model_name: str

    @abstractmethod
    async def health_check(self) -> LLMHealthResult:
        """Check live connectivity and model availability."""

    @abstractmethod
    async def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1200,
    ) -> LLMCompletionResult:
        """Execute a chat completion expecting a JSON object response."""
