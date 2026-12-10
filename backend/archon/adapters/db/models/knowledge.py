"""Knowledge Base tables (plan section 8). Every row carries created_at / updated_at."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from archon.adapters.db.models.base import Base

# Fixed by migration 0002. Changing the embedding model's size needs a re-embed migration.
EMBEDDING_DIMENSIONS = 1024

TRUST_VALUES = "('Trusted','User-provided','Pending','Outdated','Rejected','Archived')"


def _uuid_pk() -> Mapped[str]:
    return mapped_column(UUID(as_uuid=False), primary_key=True)


class _Timestamps:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class KnowledgeSourceRow(_Timestamps, Base):
    __tablename__ = "knowledge_sources"
    __table_args__ = (
        CheckConstraint(
            "type IN ('user','document','project','system','conversation','ai')",
            name="ck_knowledge_sources_type",
        ),
    )

    id: Mapped[str] = _uuid_pk()
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    uri: Mapped[str | None] = mapped_column(Text)
    file_hash: Mapped[str | None] = mapped_column(String(128))
    authoritative: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class KnowledgeItemRow(_Timestamps, Base):
    __tablename__ = "knowledge_items"
    __table_args__ = (
        CheckConstraint(f"trust_status IN {TRUST_VALUES}", name="ck_knowledge_items_trust"),
        CheckConstraint(
            "access_level IN ('Normal','Restricted')", name="ck_knowledge_items_access"
        ),
        CheckConstraint(
            "category IN ('User','Project','Technical','System','Operational')",
            name="ck_knowledge_items_category",
        ),
        Index("ix_knowledge_items_trust_status", "trust_status"),
        Index("ix_knowledge_items_category", "category"),
        Index("ix_knowledge_items_project_id", "project_id"),
        Index("ix_knowledge_items_revalidate_after", "revalidate_after"),
    )

    id: Mapped[str] = _uuid_pk()
    source_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("knowledge_sources.id"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    trust_status: Mapped[str] = mapped_column(String(20), nullable=False)
    access_level: Mapped[str] = mapped_column(String(20), nullable=False, default="Normal")
    # No FK yet: the projects table arrives with project registration.
    project_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    conflict_with: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("knowledge_items.id", ondelete="SET NULL")
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revalidate_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KnowledgeVersionRow(_Timestamps, Base):
    __tablename__ = "knowledge_versions"
    __table_args__ = (UniqueConstraint("item_id", "version_no"),)

    id: Mapped[str] = _uuid_pk()
    item_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    changed_by: Mapped[str] = mapped_column(String(20), nullable=False)
    change_reason: Mapped[str | None] = mapped_column(Text)


class KnowledgeChunkRow(_Timestamps, Base):
    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        Index(
            "ix_knowledge_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("ix_knowledge_chunks_tsv", "tsv", postgresql_using="gin"),
        Index("ix_knowledge_chunks_item_id", "item_id"),
    )

    id: Mapped[str] = _uuid_pk()
    item_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("knowledge_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 'simple' keeps words unstemmed, so it works for any language (Khmer included, roughly).
    tsv: Mapped[Any] = mapped_column(
        TSVECTOR, Computed("to_tsvector('simple', content)", persisted=True)
    )
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS), nullable=False)
    embed_model: Mapped[str] = mapped_column(String(200), nullable=False)


class KnowledgeVerificationRow(_Timestamps, Base):
    __tablename__ = "knowledge_verifications"
    __table_args__ = (Index("ix_knowledge_verifications_item_id", "item_id"),)

    id: Mapped[str] = _uuid_pk()
    # Insertion order, so history reads correctly even when timestamps tie.
    seq: Mapped[int] = mapped_column(BigInteger, Identity(), nullable=False, unique=True)
    item_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    actor: Mapped[str] = mapped_column(String(20), nullable=False)
    method: Mapped[str] = mapped_column(String(40), nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    old_status: Mapped[str | None] = mapped_column(String(20))
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
