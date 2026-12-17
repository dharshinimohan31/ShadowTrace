"""Shared pytest fixtures targeting isolated shadowtrace_test PostgreSQL database."""

from collections.abc import AsyncGenerator
import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Point settings to shadowtrace_test BEFORE importing app modules if not already set
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://shadowtrace:shadowtrace_dev@localhost:5432/shadowtrace_test",
)
os.environ.setdefault(
    "DATABASE_SYNC_URL",
    "postgresql+psycopg://shadowtrace:shadowtrace_dev@localhost:5432/shadowtrace_test",
)

from app.core.rate_limit import rate_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
import app.db.models  # noqa: E402, F401
from app.db.session import dispose_engine, get_db_session  # noqa: E402
from app.main import app  # noqa: E402

TEST_DB_URL = "postgresql+asyncpg://shadowtrace:shadowtrace_dev@localhost:5432/shadowtrace_test"


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean PostgreSQL schema and session for each integration test."""
    engine = create_async_engine(TEST_DB_URL, pool_pre_ping=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_get_db
    rate_limiter.reset()

    async with session_factory() as session:
        yield session

    app.dependency_overrides.clear()
    await dispose_engine()
    await engine.dispose()
