"""Storage contracts. Knowledge and Memory are deliberately separate."""

from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class KnowledgeItem(BaseModel):
    id: str
    category: str
    content: str
    trust_status: str
    access_level: str


class MemoryItem(BaseModel):
    id: str
    content: str
    created_at: datetime


class AuditEntry(BaseModel):
    id: str
    at: datetime
    actor: str
    action: str
    detail: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class KnowledgeRepository(Protocol):
    def add(self, item: KnowledgeItem, embedding: list[float]) -> None: ...

    def get(self, item_id: str) -> KnowledgeItem | None: ...

    def search(self, embedding: list[float], *, limit: int = 5) -> list[KnowledgeItem]: ...


@runtime_checkable
class MemoryRepository(Protocol):
    def add(self, item: MemoryItem, embedding: list[float]) -> None: ...

    def search(self, embedding: list[float], *, limit: int = 5) -> list[MemoryItem]: ...

    def delete(self, item_id: str) -> None: ...


@runtime_checkable
class AuditRepository(Protocol):
    """Append-only: there is intentionally no update or delete."""

    def append(self, entry: AuditEntry) -> None: ...

    def recent(self, *, limit: int = 100) -> list[AuditEntry]: ...
