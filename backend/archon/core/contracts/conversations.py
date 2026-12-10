"""Chat transcripts. Distinct from Memory (what ARCHON chooses to remember long term)."""

from datetime import datetime
from typing import Protocol, runtime_checkable

from pydantic import BaseModel

from archon.core.contracts.llm import Message


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class ConversationRepository(Protocol):
    def create(self, title: str) -> ConversationSummary: ...

    def exists(self, conversation_id: str) -> bool: ...

    def recent(self, *, limit: int = 50) -> list[ConversationSummary]:
        """Conversations that have messages, most recently used first."""
        ...

    def messages(self, conversation_id: str) -> list[Message]: ...

    def append_exchange(self, conversation_id: str, user: str, assistant: str) -> None:
        """Store one turn. A conversation deleted meanwhile stays deleted."""
        ...

    def delete(self, conversation_id: str) -> bool: ...
