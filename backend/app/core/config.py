"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings for ShadowTrace backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "ShadowTrace"
    APP_VERSION: str = "0.1.0"
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    APP_DEBUG: bool = False
    SECRET_KEY: str = Field(
        default="dev-only-change-before-production-00000000000000000000000000000000",
        min_length=16,
    )
    BACKEND_CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://shadowtrace:shadowtrace_dev@localhost:5432/shadowtrace"
    DATABASE_SYNC_URL: str = "postgresql+psycopg://shadowtrace:shadowtrace_dev@localhost:5432/shadowtrace"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10

    # Hindsight Persistent Memory
    HINDSIGHT_MODE: Literal["embed", "cloud", "disabled"] = "embed"
    HINDSIGHT_BASE_URL: str = "http://localhost:8888"
    HINDSIGHT_API_KEY: str = ""
    HINDSIGHT_TIMEOUT_SECONDS: float = 15.0
    HINDSIGHT_BANK_PREFIX: str = "shadowtrace"

    # Cyber LLM Adapter
    LLM_PROVIDER: Literal["none", "groq", "openai_compatible", "ollama"] = "none"
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    LLM_BASE_URL: str = ""
    LLM_API_KEY: str = ""
    LLM_TIMEOUT_SECONDS: float = 30.0
    LLM_MAX_RETRIES: int = 2

    # Security & Limits
    MAX_UPLOAD_MB: int = 25
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Support comma-separated strings or JSON lists for CORS origins."""
        if isinstance(value, str):
            trimmed = value.strip()
            if trimmed.startswith("["):
                import json

                return [str(item).strip() for item in json.loads(trimmed)]
            return [item.strip() for item in trimmed.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
