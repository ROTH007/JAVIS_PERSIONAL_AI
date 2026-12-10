"""Knowledge Base contracts: governed records with a source, a category and a trust status.

Knowledge answers "what is true". It is separate from Memory ("what happened, what the user
likes"), and the two share only the embedder contract.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

TrustStatus = Literal["Trusted", "User-provided", "Pending", "Outdated", "Rejected", "Archived"]
AccessLevel = Literal["Normal", "Restricted"]
Category = Literal["User", "Project", "Technical", "System", "Operational"]
SourceType = Literal["user", "document", "project", "system", "conversation", "ai"]
Actor = Literal["user", "system", "ai"]

TRUST_STATUSES: tuple[TrustStatus, ...] = (
    "Trusted",
    "User-provided",
    "Pending",
    "Outdated",
    "Rejected",
    "Archived",
)


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class KnowledgeSource(BaseModel):
    id: str = Field(default_factory=new_id)
    type: SourceType
    uri: str | None = None
    file_hash: str | None = None
    authoritative: bool = False
    created_at: datetime = Field(default_factory=utcnow)


class KnowledgeItem(BaseModel):
    id: str = Field(default_factory=new_id)
    source_id: str
    category: Category
    title: str
    trust_status: TrustStatus
    access_level: AccessLevel = "Normal"
    project_id: str | None = None
    current_version: int = 1
    conflict_with: str | None = None  # id of a Trusted item this one contradicts
    last_verified_at: datetime | None = None
    revalidate_after: datetime | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class KnowledgeVersion(BaseModel):
    id: str = Field(default_factory=new_id)
    item_id: str
    version_no: int
    content: str
    changed_by: Actor
    change_reason: str | None = None
    created_at: datetime = Field(default_factory=utcnow)


class KnowledgeChunk(BaseModel):
    id: str = Field(default_factory=new_id)
    item_id: str
    version_id: str
    chunk_index: int
    content: str
    embedding: list[float]
    embed_model: str


class KnowledgeVerification(BaseModel):
    id: str = Field(default_factory=new_id)
    item_id: str
    actor: Actor
    method: str  # e.g. initial, approve, reject, revalidate, edit, expired, conflict
    evidence: dict[str, Any] = Field(default_factory=dict)
    old_status: TrustStatus | None = None
    new_status: TrustStatus
    created_at: datetime = Field(default_factory=utcnow)


class KnowledgeFilters(BaseModel):
    """Filters applied inside the same query as the search, never after it."""

    trust: list[TrustStatus] | None = None
    categories: list[Category] | None = None
    source_types: list[SourceType] | None = None
    project_id: str | None = None
    include_restricted: bool = False


class KnowledgeHit(BaseModel):
    item_id: str
    chunk_id: str
    title: str
    content: str
    category: Category
    source_type: SourceType
    source_uri: str | None = None
    trust_status: TrustStatus
    access_level: AccessLevel = "Normal"
    score: float = 0.0


class KnowledgeRepository(Protocol):
    """Storage port for the Knowledge Base. Implementations: PostgreSQL, in-memory."""

    def add_source(self, source: KnowledgeSource) -> KnowledgeSource: ...

    def get_source(self, source_id: str) -> KnowledgeSource | None: ...

    def add_item(
        self,
        item: KnowledgeItem,
        version: KnowledgeVersion,
        chunks: list[KnowledgeChunk],
    ) -> KnowledgeItem: ...

    def get_item(self, item_id: str) -> KnowledgeItem | None: ...

    def update_item(self, item: KnowledgeItem) -> KnowledgeItem: ...

    def add_version(
        self,
        item: KnowledgeItem,
        version: KnowledgeVersion,
        chunks: list[KnowledgeChunk],
    ) -> KnowledgeItem:
        """Store a new version, replace the item's chunks, and update the item."""
        ...

    def list_items(
        self,
        filters: KnowledgeFilters,
        *,
        text: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeItem]: ...

    def versions(self, item_id: str) -> list[KnowledgeVersion]: ...

    def add_verification(self, verification: KnowledgeVerification) -> None: ...

    def verifications(self, item_id: str) -> list[KnowledgeVerification]: ...

    def vector_search(
        self, embedding: list[float], filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]:
        """Nearest chunks by cosine similarity; score is similarity (1 = identical)."""
        ...

    def keyword_search(
        self, query: str, filters: KnowledgeFilters, limit: int
    ) -> list[KnowledgeHit]: ...

    def due_for_revalidation(self, now: datetime) -> list[KnowledgeItem]: ...
