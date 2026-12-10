"""KnowledgeService: the only way knowledge enters, changes status, or is retrieved."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from pydantic import BaseModel, Field

from archon.core.contracts.embeddings import EmbeddingProvider
from archon.core.contracts.knowledge import (
    AccessLevel,
    Actor,
    Category,
    KnowledgeChunk,
    KnowledgeFilters,
    KnowledgeHit,
    KnowledgeItem,
    KnowledgeRepository,
    KnowledgeSource,
    KnowledgeVerification,
    KnowledgeVersion,
    SourceType,
    TrustStatus,
    utcnow,
)
from archon.modules.knowledge.chunking import chunk_text
from archon.modules.knowledge.config import KnowledgeConfig
from archon.modules.knowledge.search import reciprocal_rank_fusion
from archon.modules.knowledge.trust import (
    ANSWER_STATUSES,
    InvalidTransition,
    initial_status,
    is_authoritative,
    next_status,
)


class KnowledgeError(Exception):
    """Base error; `status` is a hint for the HTTP layer."""

    status = 400


class KnowledgeNotFound(KnowledgeError):
    status = 404


class NewKnowledge(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)
    category: Category
    source_type: SourceType = "user"
    source_uri: str | None = None
    file_hash: str | None = None
    access_level: AccessLevel = "Normal"
    project_id: str | None = None
    verified: bool = False  # system results only: the verification engine confirmed it


class KnowledgeService:
    def __init__(
        self,
        repo: KnowledgeRepository,
        embedder: EmbeddingProvider,
        config: KnowledgeConfig,
        *,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self.repo = repo
        self.embedder = embedder
        self.config = config
        self.clock = clock

    # --- write path --------------------------------------------------------------------------

    def add(self, data: NewKnowledge, *, actor: Actor = "user") -> KnowledgeItem:
        source_type: SourceType = "ai" if actor == "ai" else data.source_type
        authoritative = source_type == "document" and is_authoritative(
            data.source_uri, self.config.authoritative_sources
        )
        source = self.repo.add_source(
            KnowledgeSource(
                type=source_type,
                uri=data.source_uri,
                file_hash=data.file_hash,
                authoritative=authoritative,
            )
        )
        status = initial_status(source_type, authoritative=authoritative, verified=data.verified)
        now = self.clock()
        item = KnowledgeItem(
            source_id=source.id,
            category=data.category,
            title=data.title,
            trust_status=status,
            access_level=data.access_level,
            project_id=data.project_id,
            created_at=now,
            updated_at=now,
        )
        if status == "Trusted":
            item.last_verified_at = now
            item.revalidate_after = self._revalidate_after(item.category, now)
        version = KnowledgeVersion(
            item_id=item.id, version_no=1, content=data.content, changed_by=actor, created_at=now
        )
        chunks = self._chunks(item.id, version)

        conflict = self._find_conflict(chunks, exclude_item=item.id)
        evidence: dict[str, object] = {"source_type": source_type, "authoritative": authoritative}
        if conflict and status in ("Trusted", "User-provided"):
            item.trust_status = "Pending"
            item.conflict_with = conflict.item_id
            item.last_verified_at = item.revalidate_after = None
            evidence |= {"conflict_with": conflict.item_id, "similarity": conflict.score}

        self.repo.add_item(item, version, chunks)
        self._record(item, actor, "initial", None, item.trust_status, evidence)
        return item

    def edit(
        self,
        item_id: str,
        *,
        content: str | None = None,
        title: str | None = None,
        category: Category | None = None,
        access_level: AccessLevel | None = None,
        reason: str | None = None,
        actor: Actor = "user",
    ) -> KnowledgeItem:
        """Edits never overwrite: new content creates a new version. AI edits go to Pending."""
        item = self.get(item_id)
        old_status = item.trust_status
        if title is not None:
            item.title = title
        if category is not None:
            item.category = category
        if access_level is not None:
            item.access_level = access_level
        item.updated_at = self.clock()
        if actor == "ai":
            item.trust_status = "Pending"

        if content is not None:
            latest = self.repo.versions(item_id)[-1]
            if content != latest.content:
                version = KnowledgeVersion(
                    item_id=item.id,
                    version_no=item.current_version + 1,
                    content=content,
                    changed_by=actor,
                    change_reason=reason,
                    created_at=item.updated_at,
                )
                item.current_version = version.version_no
                item = self.repo.add_version(item, version, self._chunks(item.id, version))
                self._record(
                    item,
                    actor,
                    "edit",
                    old_status,
                    item.trust_status,
                    {"version": version.version_no, "reason": reason},
                )
                return item
        item = self.repo.update_item(item)
        if item.trust_status != old_status:
            self._record(item, actor, "edit", old_status, item.trust_status, {"reason": reason})
        return item

    def transition(
        self,
        item_id: str,
        action: str,
        *,
        actor: Actor = "user",
        note: str | None = None,
    ) -> KnowledgeItem:
        """approve, reject, archive, revalidate, restore. AI can never approve or revalidate."""
        if actor == "ai" and action in ("approve", "revalidate"):
            raise KnowledgeError("AI cannot make knowledge Trusted")
        item = self.get(item_id)
        old = item.trust_status
        try:
            item.trust_status = next_status(action, old)
        except InvalidTransition as exc:
            raise KnowledgeError(str(exc)) from exc
        now = self.clock()
        item.updated_at = now
        if item.trust_status == "Trusted":
            item.last_verified_at = now
            item.revalidate_after = self._revalidate_after(item.category, now)
            item.conflict_with = None
        item = self.repo.update_item(item)
        self._record(item, actor, action, old, item.trust_status, {"note": note} if note else {})
        return item

    def expire_due(self) -> list[KnowledgeItem]:
        """Mark records past their revalidation date as Outdated."""
        expired = []
        now = self.clock()
        for item in self.repo.due_for_revalidation(now):
            old = item.trust_status
            item.trust_status = next_status("expire", old)
            item.updated_at = now
            expired.append(self.repo.update_item(item))
            self._record(
                item,
                "system",
                "expired",
                old,
                item.trust_status,
                {
                    "revalidate_after": item.revalidate_after.isoformat()
                    if item.revalidate_after
                    else None
                },
            )
        return expired

    # --- read path ---------------------------------------------------------------------------

    def get(self, item_id: str) -> KnowledgeItem:
        item = self.repo.get_item(item_id)
        if item is None:
            raise KnowledgeNotFound(f"knowledge item '{item_id}' not found")
        return item

    def detail(self, item_id: str) -> dict[str, object]:
        item = self.get(item_id)
        versions = self.repo.versions(item_id)
        return {
            "item": item,
            "source": self.repo.get_source(item.source_id),
            "content": versions[-1].content if versions else "",
        }

    def versions(self, item_id: str) -> list[KnowledgeVersion]:
        self.get(item_id)
        return self.repo.versions(item_id)

    def verifications(self, item_id: str) -> list[KnowledgeVerification]:
        self.get(item_id)
        return self.repo.verifications(item_id)

    def list_items(
        self,
        filters: KnowledgeFilters,
        *,
        text: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeItem]:
        return self.repo.list_items(filters, text=text, limit=limit, offset=offset)

    def review_queue(self) -> list[KnowledgeItem]:
        return self.repo.list_items(KnowledgeFilters(trust=["Pending"], include_restricted=True))

    def search(
        self,
        query: str,
        filters: KnowledgeFilters | None = None,
        *,
        limit: int | None = None,
    ) -> list[KnowledgeHit]:
        """Hybrid search. Defaults: Trusted + User-provided only, Restricted excluded."""
        filters = filters or KnowledgeFilters()
        if filters.trust is None:
            filters = filters.model_copy(update={"trust": list(ANSWER_STATUSES)})
        cfg = self.config.retrieval
        limit = limit or cfg.default_limit
        if not query.strip():
            return []
        embedding = self.embedder.embed([query])[0]
        vector_hits = [
            h
            for h in self.repo.vector_search(embedding, filters, cfg.candidates)
            if h.score >= cfg.min_similarity
        ]
        keyword_hits = self.repo.keyword_search(query, filters, cfg.candidates)
        return reciprocal_rank_fusion([vector_hits, keyword_hits], k=cfg.rrf_k, limit=limit)

    def context_for(self, query: str) -> list[KnowledgeHit]:
        """Knowledge to put in front of a model: trusted enough, never Restricted."""
        limit = self.config.retrieval.context_limit
        if limit == 0:
            return []
        # Nothing to find: do not load the embedding model, which costs time and over 1 GB.
        usable = KnowledgeFilters(include_restricted=False, trust=list(ANSWER_STATUSES))
        if not self.repo.list_items(usable, limit=1):
            return []
        return self.search(query, KnowledgeFilters(include_restricted=False), limit=limit)

    # --- helpers -----------------------------------------------------------------------------

    def _chunks(self, item_id: str, version: KnowledgeVersion) -> list[KnowledgeChunk]:
        cfg = self.config.chunking
        pieces = chunk_text(version.content, cfg.max_tokens, cfg.overlap_tokens)
        vectors = self.embedder.embed(pieces) if pieces else []
        return [
            KnowledgeChunk(
                item_id=item_id,
                version_id=version.id,
                chunk_index=i,
                content=piece,
                embedding=vector,
                embed_model=self.embedder.model_id,
            )
            for i, (piece, vector) in enumerate(zip(pieces, vectors, strict=True))
        ]

    def _find_conflict(
        self, chunks: list[KnowledgeChunk], *, exclude_item: str
    ) -> KnowledgeHit | None:
        """A near-duplicate of a Trusted record with different text may contradict it."""
        threshold = self.config.retrieval.conflict_similarity
        trusted = KnowledgeFilters(trust=["Trusted"], include_restricted=True)
        for chunk in chunks:
            for hit in self.repo.vector_search(chunk.embedding, trusted, 3):
                same_text = hit.content.strip() == chunk.content.strip()
                if hit.item_id != exclude_item and hit.score >= threshold and not same_text:
                    return hit
        return None

    def _revalidate_after(self, category: str, now: datetime) -> datetime | None:
        days = self.config.revalidation_days.get(category)
        return now + timedelta(days=days) if days else None

    def _record(
        self,
        item: KnowledgeItem,
        actor: Actor,
        method: str,
        old: TrustStatus | None,
        new: TrustStatus,
        evidence: dict[str, object],
    ) -> None:
        self.repo.add_verification(
            KnowledgeVerification(
                item_id=item.id,
                actor=actor,
                method=method,
                evidence=evidence,
                old_status=old,
                new_status=new,
                created_at=self.clock(),
            )
        )
