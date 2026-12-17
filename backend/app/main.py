"""ShadowTrace FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import RateLimitAndSecurityHeadersMiddleware
from app.db.session import dispose_engine

settings = get_settings()
configure_logging(debug=settings.APP_DEBUG)
logger = get_logger("shadowtrace.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage startup and shutdown lifecycle cleanly."""
    logger.info(
        "shadowtrace_starting",
        env=settings.APP_ENV,
        version=settings.APP_VERSION,
        hindsight_mode=settings.HINDSIGHT_MODE,
        llm_provider=settings.LLM_PROVIDER,
    )
    yield
    await dispose_engine()
    logger.info("shadowtrace_stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-Powered Cybersecurity Investigation & Persistent Memory Platform",
        lifespan=lifespan,
    )

    app.add_middleware(RateLimitAndSecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(api_v1_router)

    @app.get("/", tags=["Root"])
    async def root() -> dict[str, str]:
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()
