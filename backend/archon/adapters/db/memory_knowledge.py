"""In-memory KnowledgeRepository. Same behaviour as the PostgreSQL one, minus persistence."""

from __future__ import annotations

import math
import re
from datetime import datetime

from archon.core.contracts.knowledge import (
    KnowledgeChunk,
    KnowledgeFilters,
    KnowledgeHit,
    KnowledgeItem,
    KnowledgeSource,
    KnowledgeVerification,
    KnowledgeVersion,
)

_WORD = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text)}


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class InMemoryKnowledgeRepository:
    def __init__(self) -> None:
        self.sources: dict[str, KnowledgeSource] = {}
        self.items: dict[str, KnowledgeItem] = {}
        self._versions: dict[str, list[KnowledgeVersion]] = {}
        self.chunks: dict[str, list[KnowledgeChunk]] = {}
        self._verifications: dict[str, list[KnowledgeVerification]] = {}

    def add_source(self, source: KnowledgeSource) -> KnowledgeSource:
        self.sources[source.id] = source.model_copy()
        return source

    def get_source(self, source_id: str) -> KnowledgeSource | None:
        return self.sources.get(source_id)

    def add_item(
        self, item: KnowledgeItem, version: KnowledgeVersion, chunks: list[KnowledgeChunk]
    ) -> KnowledgeItem:
        self.items[item.id] = item.model_copy()
        self._versions[item.id] = [version.model_copy()]
        self.chunks[item.id] = [c.model_copy() for c in chunks]
        return item

    def get_item(self, item_id: str) -> KnowledgeItem | None:
        item = self.items.get(item_id)
        return item.model_copy() if item else None

    def update_item(self, item: KnowledgeItem) -> KnowledgeItem:
        self.items[item.id] = item.model_copy()
        return item

    def add_version(
        self, item: KnowledgeItem, version: KnowledgeVersion, chunks: list[KnowledgeChunk]
    ) -> KnowledgeItem:
        self._versions[item.id].append(version.model_copy())
        self.chunks[item.id] = [c.model_copy() for c in chunks]
        return self.update_item(item)

    def _matches(self, item: KnowledgeItem, f: KnowledgeFilters) -> bool:
        source = self.sources[item.source_id]
        return (
            (f.trust is None or item.trust_status in f.trust)
            and (f.categories is None or item.category in f.categories)
            and (f.source_types is None or source.type in f.source_types)
            and (f.project_id is None or item.project_id == f.project_id)
            and (f.include_restricted or item.access_level != "Restricted")
        )

    def list_items(
        self,
        filters: KnowledgeFilters,
        *,
        text: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeItem]:
        needle = (text or "").lower()
        found = [
            i.model_copy()
            for i in self.items.values()
            if self._matches(i, filters)
            and (
                not needle
                or needle in i.title.lower()
                or needle in self._versions[i.id][-1].content.lower()
            )
        ]
        found.sort(key=lambda i: i.updated_at, reverse=True)
        return found[offset : offset + limit]

    def versions(self, item_id: str) -> list[KnowledgeVersion]:
        return [v.model_copy() for v in self._versions.get(item_id, [])]

    def add_verification(self, verification: KnowledgeVerification) -> None:
        self._verifications.setdefault(verification.item_id, []).append(verification)

    def verifications(self, item_id: str) -> list[KnowledgeVerification]:
        return list(self._verifications.get(item_id, []))

    def _hit(self, item: KnowledgeItem, chunk: KnowledgeChunk, score: float) -> KnowledgeHit:
        source = self.sources[item.source_id]
        return KnowledgeHit(
            item_id=item.id,
            chunk_id=chunk.id,
            title=item.title,
            content=chunk.content,
            category=item.category,
            source_type=source.type,
            source_uri=source.uri,
            trust_status=item.trust_status,
            access_level=item.access_level,
            score=score,
        )

    def vector_search(
        self, embedding: list[float], filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]:
        hits = [
            self._hit(item, chunk, _cosine(embedding, chunk.embedding))
            for item in self.items.values()
            if self._matches(item, filters)
            for chunk in self.chunks.get(item.id, [])
        ]
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    def keyword_search(
        self, query: str, filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]:
        terms = _tokens(query)
        if not terms:
            return []
        hits = []
        for item in self.items.values():
            if not self._matches(item, filters):
                continue
            for chunk in self.chunks.get(item.id, []):
                overlap = len(terms & _tokens(chunk.content + " " + item.title))
                if overlap:
                    hits.append(self._hit(item, chunk, overlap / len(terms)))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    def due_for_revalidation(self, now: datetime) -> list[KnowledgeItem]:
        return [
            i.model_copy()
            for i in self.items.values()
            if i.trust_status in ("Trusted", "User-provided")
            and i.revalidate_after is not None
            and i.revalidate_after <= now
        ]
