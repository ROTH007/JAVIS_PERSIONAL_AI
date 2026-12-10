from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from archon.adapters.db.conversations import SqlConversationRepository
from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.db.models import Base, ChatMessageRow, ConversationRow
from archon.adapters.db.session import make_session_factory
from archon.core.contracts.conversations import ConversationRepository
from archon.core.contracts.errors import StorageUnavailable
from archon.core.contracts.llm import Message
from archon.modules.conversation.history import estimate_tokens, recent_history


@pytest.fixture(params=["memory", "sql"])
def repository(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[ConversationRepository]:
    if request.param == "memory":
        yield InMemoryConversationRepository()
        return
    # SQLite stands in for PostgreSQL so the tests need no server.
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    # Only the conversation tables: knowledge tables need PostgreSQL types (pgvector, tsvector).
    Base.metadata.create_all(
        engine,
        tables=[ConversationRow.__table__, ChatMessageRow.__table__],  # type: ignore[list-item]
    )
    yield SqlConversationRepository(make_session_factory(engine))
    engine.dispose()


def test_round_trip(repository: ConversationRepository) -> None:
    first, second = repository.create("first"), repository.create("second")
    assert repository.exists(first.id)
    assert repository.recent() == []  # nothing said yet

    repository.append_exchange(second.id, "q2", "a2")
    repository.append_exchange(first.id, "q1", "a1")
    repository.append_exchange(first.id, "q3", "ចម្លើយ")
    assert [c.title for c in repository.recent()] == ["first", "second"]
    assert [(m.role, m.content) for m in repository.messages(first.id)] == [
        ("user", "q1"),
        ("assistant", "a1"),
        ("user", "q3"),
        ("assistant", "ចម្លើយ"),
    ]

    assert repository.delete(first.id)
    assert not repository.delete(first.id)
    repository.append_exchange(first.id, "late", "reply")  # must not resurrect it
    assert not repository.exists(first.id)
    assert repository.messages(first.id) == []
    assert len(repository.messages(second.id)) == 2


def test_unusable_database_raises_a_clean_error(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'empty.db'}")  # no tables
    with pytest.raises(StorageUnavailable, match="not available"):
        SqlConversationRepository(make_session_factory(engine)).recent()
    engine.dispose()


def _turns(count: int) -> list[Message]:
    return [
        Message(role=role, content=f"{role} {i}")
        for i in range(count)
        for role in ("user", "assistant")
    ]


def test_history_keeps_the_newest_whole_turns() -> None:
    messages = _turns(10)
    assert recent_history(messages) == messages
    per_turn = sum(estimate_tokens(m.content) for m in messages[-2:])
    assert recent_history(messages, budget=per_turn * 3) == messages[-6:]
    # A budget ending mid-turn never leaves an orphaned assistant reply.
    assert recent_history(messages, budget=per_turn * 3 + 5) == messages[-6:]
    assert recent_history(messages, budget=1) == []
    assert recent_history([]) == []
