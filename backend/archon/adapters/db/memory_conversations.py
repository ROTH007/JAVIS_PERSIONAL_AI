"""Conversation storage that lasts only as long as the process (tests, no database)."""

import uuid
from datetime import UTC, datetime
from threading import Lock

from archon.core.contracts.conversations import ConversationSummary
from archon.core.contracts.llm import Message


class InMemoryConversationRepository:
    def __init__(self) -> None:
        self._items: dict[str, tuple[ConversationSummary, list[Message]]] = {}
        self._lock = Lock()

    def create(self, title: str) -> ConversationSummary:
        now = datetime.now(UTC)
        summary = ConversationSummary(
            id=uuid.uuid4().hex, title=title, created_at=now, updated_at=now
        )
        with self._lock:
            self._items[summary.id] = (summary, [])
        return summary

    def exists(self, conversation_id: str) -> bool:
        return conversation_id in self._items

    def recent(self, *, limit: int = 50) -> list[ConversationSummary]:
        with self._lock:
            used = [summary for summary, messages in self._items.values() if messages]
        return sorted(used, key=lambda s: s.updated_at, reverse=True)[:limit]

    def messages(self, conversation_id: str) -> list[Message]:
        with self._lock:
            item = self._items.get(conversation_id)
            return list(item[1]) if item else []

    def append_exchange(self, conversation_id: str, user: str, assistant: str) -> None:
        with self._lock:
            item = self._items.get(conversation_id)
            if item is None:
                return
            summary, messages = item
            messages += [
                Message(role="user", content=user),
                Message(role="assistant", content=assistant),
            ]
            updated = summary.model_copy(update={"updated_at": datetime.now(UTC)})
            self._items[conversation_id] = (updated, messages)

    def delete(self, conversation_id: str) -> bool:
        with self._lock:
            return self._items.pop(conversation_id, None) is not None
