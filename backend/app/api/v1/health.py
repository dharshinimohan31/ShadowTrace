"""Live system health check endpoints."""

from datetime import datetime, timezone
import time

import httpx
from fastapi import APIRouter

from app.core.config import get_settings
from app.db.session import check_database_health
from app.integrations.hindsight.client import get_hindsight_adapter
from app.integrations.llm.providers import get_llm_adapter
from app.schemas.health import HealthResponse, ServiceProbe

router = APIRouter(prefix="/health", tags=["Health"])


async def _probe_hindsight(checked_at: datetime) -> ServiceProbe:
    """Probe Hindsight server/daemon availability without inventing success."""
    settings = get_settings()
    if settings.HINDSIGHT_MODE == "disabled":
        return ServiceProbe(
            name="hindsight",
            status="unconfigured",
            checked_at=checked_at,
            detail="Hindsight integration disabled by configuration.",
        )

    start = time.perf_counter()
    headers = {}
    if settings.HINDSIGHT_API_KEY:
        headers["Authorization"] = f"Bearer {settings.HINDSIGHT_API_KEY}"

    try:
        async with httpx.AsyncClient(timeout=min(settings.HINDSIGHT_TIMEOUT_SECONDS, 3.0)) as client:
            resp = await client.get(f"{settings.HINDSIGHT_BASE_URL.rstrip('/')}/health", headers=headers)
            latency = round((time.perf_counter() - start) * 1000, 2)
            if resp.status_code < 400:
                return ServiceProbe(
                    name="hindsight",
                    status="healthy",
                    checked_at=checked_at,
                    latency_ms=latency,
                    detail=f"Connected ({settings.HINDSIGHT_MODE})",
                )
            return ServiceProbe(
                name="hindsight",
                status="unavailable",
                checked_at=checked_at,
                latency_ms=latency,
                detail=f"HTTP {resp.status_code} from Hindsight endpoint.",
            )
    except Exception as exc:
        latency = round((time.perf_counter() - start) * 1000, 2)
        return ServiceProbe(
            name="hindsight",
            status="unavailable",
            checked_at=checked_at,
            latency_ms=latency,
            detail=f"Hindsight endpoint unreachable ({type(exc).__name__}).",
        )


async def _probe_llm(checked_at: datetime) -> ServiceProbe:
    """Execute genuine live LLM adapter health check."""
    adapter = get_llm_adapter()
    result = await adapter.health_check()
    return ServiceProbe(
        name="llm",
        status=result.status,  # type: ignore[arg-type]
        checked_at=checked_at,
        latency_ms=result.latency_ms,
        detail=result.detail,
    )


@router.get("", response_model=HealthResponse, summary="Check platform and dependency health")
async def get_health() -> HealthResponse:
    """Execute genuine connectivity checks for backend, PostgreSQL, Hindsight, and LLM config."""
    settings = get_settings()
    now = datetime.now(timezone.utc)

    db_start = time.perf_counter()
    db_ok, db_error = await check_database_health()
    db_latency = round((time.perf_counter() - db_start) * 1000, 2)

    db_probe = ServiceProbe(
        name="postgresql",
        status="healthy" if db_ok else "unavailable",
        checked_at=now,
        latency_ms=db_latency,
        detail="PostgreSQL connection verified." if db_ok else f"Connection failed: {db_error}",
    )

    hindsight_probe = await _probe_hindsight(now)
    llm_probe = await _probe_llm(now)

    overall_status: str
    if not db_ok:
        overall_status = "unhealthy"
    elif hindsight_probe.status == "unavailable":
        overall_status = "degraded"
    else:
        overall_status = "healthy"

    return HealthResponse(
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        status=overall_status,  # type: ignore[arg-type]
        checked_at=now,
        subsystems={
            "backend": ServiceProbe(
                name="backend",
                status="healthy",
                checked_at=now,
                latency_ms=0.0,
                detail="FastAPI runtime operational.",
            ),
            "postgresql": db_probe,
            "hindsight": hindsight_probe,
            "llm": llm_probe,
        },
    )
