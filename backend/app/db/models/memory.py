"""Hindsight memory provenance and pending retention queue ORM model."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class MemoryReference(Base, TimestampMixin):
    """Tracks provenance, category, retrieval context, and sync status of Hindsight memories."""

    __tablename__ = "memory_references"
    __table_args__ = (
        Index("ix_memory_refs_bank_category", "hindsight_bank_id", "memory_category"),
        Index("ix_memory_refs_status", "retention_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    hindsight_bank_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    hindsight_fact_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    memory_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    memory_type: Mapped[str] = mapped_column(String(32), default="experience", nullable=False)
    direction: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    context_label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    entities: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    occurred_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    occurred_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    influence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    retention_status: Mapped[str] = mapped_column(String(32), default="synced", nullable=False)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    superseded_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
