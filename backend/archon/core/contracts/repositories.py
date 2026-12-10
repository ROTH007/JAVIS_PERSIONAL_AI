"""Repository contracts. Knowledge and Memory are deliberately separate stores.

Phase 1: shapes only. Tables and implementations arrive with the Knowledge Base phase.
"""

from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

TrustStatus = Literal["Trusted", "User-provided", "Pending", "Outdated", "Rejected", "Archived"]
AccessLevel = Literal["Normal", "Restricted"]


class KnowledgeHit(BaseModel):
    item_id: str
    chunk_id: str
    content: str
    source: str
    trust_status: TrustStatus
    access_level: AccessLevel = "Normal"
    score: float = 0.0


class MemoryItem(BaseModel):
    id: str
    kind: Literal["preference", "fact", "episode_summary"]
    content: str


class AuditEvent(BaseModel):
    actor: str
    event_type: str
    ref_table: str | None = None
    ref_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class KnowledgeRepository(Protocol):
    def search(
        self,
        query: str,
        *,
        limit: int = 5,
        trust: list[TrustStatus] | None = None,
        include_restricted: bool = False,
    ) -> list[KnowledgeHit]: ...


class MemoryRepository(Protocol):
    def recent(self, conversation_id: str, limit: int = 20) -> list[MemoryItem]: ...

    def remember(self, item: MemoryItem) -> None: ...


class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> None: ...
