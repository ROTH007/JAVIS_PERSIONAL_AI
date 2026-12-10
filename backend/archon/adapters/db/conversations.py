"""Conversation storage in PostgreSQL."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import delete, exists, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from archon.adapters.db.models import ChatMessageRow, ConversationRow
from archon.core.contracts.conversations import ConversationSummary
from archon.core.contracts.errors import StorageUnavailable
from archon.core.contracts.llm import Message


def _summary(row: ConversationRow) -> ConversationSummary:
    return ConversationSummary(
        id=row.id, title=row.title, created_at=row.created_at, updated_at=row.updated_at
    )


class SqlConversationRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    @contextmanager
    def _transaction(self) -> Iterator[Session]:
        try:
            with self._sessions.begin() as session:
                yield session
        except SQLAlchemyError as exc:
            # The cause is chained for logs; the message stays free of connection details.
            raise StorageUnavailable(
                "the database is not available (is it running and migrated?)"
            ) from exc

    def create(self, title: str) -> ConversationSummary:
        now = datetime.now(UTC)
        row = ConversationRow(id=uuid.uuid4().hex, title=title, created_at=now, updated_at=now)
        with self._transaction() as session:
            session.add(row)
        return _summary(row)

    def exists(self, conversation_id: str) -> bool:
        with self._transaction() as session:
            return session.get(ConversationRow, conversation_id) is not None

    def recent(self, *, limit: int = 50) -> list[ConversationSummary]:
        query = (
            select(ConversationRow)
            .where(exists().where(ChatMessageRow.conversation_id == ConversationRow.id))
            .order_by(ConversationRow.updated_at.desc())
            .limit(limit)
        )
        with self._transaction() as session:
            return [_summary(row) for row in session.scalars(query)]

    def messages(self, conversation_id: str) -> list[Message]:
        query = (
            select(ChatMessageRow)
            .where(ChatMessageRow.conversation_id == conversation_id)
            .order_by(ChatMessageRow.id)
        )
        with self._transaction() as session:
            return [
                Message.model_validate({"role": row.role, "content": row.content})
                for row in session.scalars(query)
            ]

    def append_exchange(self, conversation_id: str, user: str, assistant: str) -> None:
        with self._transaction() as session:
            conversation = session.get(ConversationRow, conversation_id)
            if conversation is None:
                return
            conversation.updated_at = datetime.now(UTC)
            for role, content in (("user", user), ("assistant", assistant)):
                session.add(
                    ChatMessageRow(conversation_id=conversation_id, role=role, content=content)
                )
                session.flush()  # keep ids in speaking order

    def delete(self, conversation_id: str) -> bool:
        with self._transaction() as session:
            conversation = session.get(ConversationRow, conversation_id)
            if conversation is None:
                return False
            session.execute(
                delete(ChatMessageRow).where(ChatMessageRow.conversation_id == conversation_id)
            )
            session.delete(conversation)
            return True
