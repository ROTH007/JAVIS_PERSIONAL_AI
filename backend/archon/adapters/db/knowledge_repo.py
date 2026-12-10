"""PostgreSQL + pgvector KnowledgeRepository.

Trust, access and category filters run in the same SQL as the vector search, and pgvector's
iterative index scans keep searching when filters remove too many candidates.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

from sqlalchemy import Select, delete, func, or_, select, text
from sqlalchemy.orm import Session, sessionmaker

from archon.adapters.db.models.knowledge import (
    KnowledgeChunkRow,
    KnowledgeItemRow,
    KnowledgeSourceRow,
    KnowledgeVerificationRow,
    KnowledgeVersionRow,
)
from archon.core.contracts.knowledge import (
    KnowledgeChunk,
    KnowledgeFilters,
    KnowledgeHit,
    KnowledgeItem,
    KnowledgeSource,
    KnowledgeVerification,
    KnowledgeVersion,
)

_ITEM_FIELDS = (
    "id",
    "source_id",
    "category",
    "title",
    "trust_status",
    "access_level",
    "project_id",
    "current_version",
    "conflict_with",
    "last_verified_at",
    "revalidate_after",
    "created_at",
    "updated_at",
)


def _item(row: KnowledgeItemRow) -> KnowledgeItem:
    return KnowledgeItem.model_validate({f: getattr(row, f) for f in _ITEM_FIELDS})


def _apply_filters(stmt: Select[Any], f: KnowledgeFilters) -> Select[Any]:
    if f.trust is not None:
        stmt = stmt.where(KnowledgeItemRow.trust_status.in_(f.trust))
    if f.categories is not None:
        stmt = stmt.where(KnowledgeItemRow.category.in_(f.categories))
    if f.source_types is not None:
        stmt = stmt.where(KnowledgeSourceRow.type.in_(f.source_types))
    if f.project_id is not None:
        stmt = stmt.where(KnowledgeItemRow.project_id == f.project_id)
    if not f.include_restricted:
        stmt = stmt.where(KnowledgeItemRow.access_level != "Restricted")
    return stmt


class PostgresKnowledgeRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    @contextmanager
    def _tx(self) -> Iterator[Session]:
        with self._sessions() as session, session.begin():
            yield session

    # --- writes ------------------------------------------------------------------------------

    def add_source(self, source: KnowledgeSource) -> KnowledgeSource:
        with self._tx() as s:
            s.add(KnowledgeSourceRow(**source.model_dump()))
        return source

    def add_item(
        self, item: KnowledgeItem, version: KnowledgeVersion, chunks: list[KnowledgeChunk]
    ) -> KnowledgeItem:
        with self._tx() as s:
            s.add(KnowledgeItemRow(**item.model_dump()))
            s.flush()
            s.add(KnowledgeVersionRow(**version.model_dump()))
            s.flush()
            s.add_all(KnowledgeChunkRow(**c.model_dump()) for c in chunks)
        return item

    def update_item(self, item: KnowledgeItem) -> KnowledgeItem:
        with self._tx() as s:
            row = s.get(KnowledgeItemRow, item.id)
            if row is None:
                raise KeyError(item.id)
            for field, value in item.model_dump(exclude={"id", "created_at"}).items():
                setattr(row, field, value)
        return item

    def add_version(
        self, item: KnowledgeItem, version: KnowledgeVersion, chunks: list[KnowledgeChunk]
    ) -> KnowledgeItem:
        with self._tx() as s:
            s.add(KnowledgeVersionRow(**version.model_dump()))
            s.execute(delete(KnowledgeChunkRow).where(KnowledgeChunkRow.item_id == item.id))
            s.flush()
            s.add_all(KnowledgeChunkRow(**c.model_dump()) for c in chunks)
            row = s.get(KnowledgeItemRow, item.id)
            if row is None:
                raise KeyError(item.id)
            for field, value in item.model_dump(exclude={"id", "created_at"}).items():
                setattr(row, field, value)
        return item

    def add_verification(self, verification: KnowledgeVerification) -> None:
        with self._tx() as s:
            s.add(KnowledgeVerificationRow(**verification.model_dump()))

    # --- reads -------------------------------------------------------------------------------

    def get_source(self, source_id: str) -> KnowledgeSource | None:
        with self._sessions() as s:
            row = s.get(KnowledgeSourceRow, source_id)
            if row is None:
                return None
            return KnowledgeSource(
                id=row.id,
                type=row.type,
                uri=row.uri,
                file_hash=row.file_hash,
                authoritative=row.authoritative,
                created_at=row.created_at,
            )

    def get_item(self, item_id: str) -> KnowledgeItem | None:
        with self._sessions() as s:
            row = s.get(KnowledgeItemRow, item_id)
            return _item(row) if row else None

    def list_items(
        self,
        filters: KnowledgeFilters,
        *,
        text: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeItem]:
        stmt = select(KnowledgeItemRow).join(
            KnowledgeSourceRow, KnowledgeSourceRow.id == KnowledgeItemRow.source_id
        )
        stmt = _apply_filters(stmt, filters)
        if text:
            pattern = f"%{text}%"
            latest = (
                select(KnowledgeVersionRow.item_id)
                .where(KnowledgeVersionRow.content.ilike(pattern))
                .where(KnowledgeVersionRow.version_no == KnowledgeItemRow.current_version)
                .where(KnowledgeVersionRow.item_id == KnowledgeItemRow.id)
                .exists()
            )
            stmt = stmt.where(or_(KnowledgeItemRow.title.ilike(pattern), latest))
        stmt = stmt.order_by(KnowledgeItemRow.updated_at.desc()).limit(limit).offset(offset)
        with self._sessions() as s:
            return [_item(r) for r in s.scalars(stmt)]

    def versions(self, item_id: str) -> list[KnowledgeVersion]:
        stmt = (
            select(KnowledgeVersionRow)
            .where(KnowledgeVersionRow.item_id == item_id)
            .order_by(KnowledgeVersionRow.version_no)
        )
        with self._sessions() as s:
            return [
                KnowledgeVersion(
                    id=r.id,
                    item_id=r.item_id,
                    version_no=r.version_no,
                    content=r.content,
                    changed_by=r.changed_by,
                    change_reason=r.change_reason,
                    created_at=r.created_at,
                )
                for r in s.scalars(stmt)
            ]

    def verifications(self, item_id: str) -> list[KnowledgeVerification]:
        stmt = (
            select(KnowledgeVerificationRow)
            .where(KnowledgeVerificationRow.item_id == item_id)
            .order_by(KnowledgeVerificationRow.seq)
        )
        with self._sessions() as s:
            return [
                KnowledgeVerification.model_validate(
                    {
                        "id": r.id,
                        "item_id": r.item_id,
                        "actor": r.actor,
                        "method": r.method,
                        "evidence": r.evidence,
                        "old_status": r.old_status,
                        "new_status": r.new_status,
                        "created_at": r.created_at,
                    }
                )
                for r in s.scalars(stmt)
            ]

    def _hit_query(self, score: Any) -> Select[Any]:
        return (
            select(
                KnowledgeChunkRow.id.label("chunk_id"),
                KnowledgeChunkRow.content,
                KnowledgeItemRow.id.label("item_id"),
                KnowledgeItemRow.title,
                KnowledgeItemRow.category,
                KnowledgeItemRow.trust_status,
                KnowledgeItemRow.access_level,
                KnowledgeSourceRow.type.label("source_type"),
                KnowledgeSourceRow.uri.label("source_uri"),
                score.label("score"),
            )
            .join(KnowledgeItemRow, KnowledgeItemRow.id == KnowledgeChunkRow.item_id)
            .join(KnowledgeSourceRow, KnowledgeSourceRow.id == KnowledgeItemRow.source_id)
        )

    def vector_search(
        self, embedding: list[float], filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]:
        distance = KnowledgeChunkRow.embedding.cosine_distance(embedding)
        stmt = (
            _apply_filters(self._hit_query(1 - distance), filters).order_by(distance).limit(limit)
        )
        with self._tx() as s:
            # pgvector >= 0.8: keep scanning the HNSW index when filters drop candidates.
            s.execute(text("SET LOCAL hnsw.iterative_scan = 'relaxed_order'"))
            return [KnowledgeHit.model_validate(dict(r._mapping)) for r in s.execute(stmt)]

    def keyword_search(
        self, query: str, filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]:
        # OR the words together so partial matches still rank (plainto_tsquery would AND them).
        words = [w for w in "".join(c if c.isalnum() else " " for c in query).split() if w]
        if not words:
            return []
        tsquery = func.to_tsquery("simple", " | ".join(words))
        rank = func.ts_rank_cd(KnowledgeChunkRow.tsv, tsquery)
        stmt = (
            _apply_filters(self._hit_query(rank), filters)
            .where(KnowledgeChunkRow.tsv.op("@@")(tsquery))
            .order_by(rank.desc())
            .limit(limit)
        )
        with self._sessions() as s:
            return [KnowledgeHit.model_validate(dict(r._mapping)) for r in s.execute(stmt)]

    def due_for_revalidation(self, now: datetime) -> list[KnowledgeItem]:
        stmt = select(KnowledgeItemRow).where(
            KnowledgeItemRow.trust_status.in_(["Trusted", "User-provided"]),
            KnowledgeItemRow.revalidate_after.is_not(None),
            KnowledgeItemRow.revalidate_after <= now,
        )
        with self._sessions() as s:
            return [_item(r) for r in s.scalars(stmt)]
