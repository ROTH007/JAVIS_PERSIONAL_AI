from __future__ import annotations

import pytest

from archon.modules.knowledge.chunking import chunk_text
from archon.modules.knowledge.trust import (
    InvalidTransition,
    initial_status,
    is_authoritative,
    next_status,
)


@pytest.mark.parametrize(
    ("source", "kwargs", "expected"),
    [
        ("user", {}, "User-provided"),
        ("document", {}, "Pending"),
        ("document", {"authoritative": True}, "Trusted"),
        ("project", {}, "Trusted"),
        ("system", {}, "Pending"),
        ("system", {"verified": True}, "Trusted"),
        ("conversation", {}, "User-provided"),
        ("ai", {}, "Pending"),
        ("ai", {"authoritative": True, "verified": True}, "Pending"),
    ],
)
def test_initial_status(source: str, kwargs: dict[str, bool], expected: str) -> None:
    assert initial_status(source, **kwargs) == expected  # type: ignore[arg-type]


def test_transitions() -> None:
    assert next_status("approve", "Pending") == "Trusted"
    assert next_status("reject", "Pending") == "Rejected"
    assert next_status("archive", "Trusted") == "Archived"
    assert next_status("revalidate", "Outdated") == "Trusted"
    assert next_status("expire", "User-provided") == "Outdated"
    assert next_status("restore", "Rejected") == "Pending"
    with pytest.raises(InvalidTransition, match="cannot approve a record that is Archived"):
        next_status("approve", "Archived")
    with pytest.raises(InvalidTransition, match="unknown action"):
        next_status("promote", "Pending")


def test_authoritative_prefixes() -> None:
    assert is_authoritative("https://docs.python.org/3/x", ["https://docs.python.org/"])
    assert not is_authoritative(
        "https://evil.example/docs.python.org/", ["https://docs.python.org/"]
    )
    assert not is_authoritative(None, ["https://docs.python.org/"])
    assert not is_authoritative("anything", [""])


def test_chunking() -> None:
    assert chunk_text("   ") == []
    assert chunk_text("hello world") == ["hello world"]
    paragraphs = "\n\n".join(" ".join(f"p{i}w{j}" for j in range(100)) for i in range(5))
    chunks = chunk_text(paragraphs, max_tokens=200, overlap_tokens=20)
    assert all(len(c.split()) <= 150 for c in chunks)
    assert "p4w99" in chunks[-1]
    long = " ".join(f"w{j}" for j in range(1000))
    chunks = chunk_text(long, max_tokens=200, overlap_tokens=20)
    assert chunks[1].split()[0] == "w135"  # 15-word overlap carried over
    assert " ".join(chunks).count("w999") == 1
    no_overlap = chunk_text(long, max_tokens=200, overlap_tokens=0)
    assert sum(len(c.split()) for c in no_overlap) == 1000
