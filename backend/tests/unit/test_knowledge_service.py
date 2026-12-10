from __future__ import annotations

import pytest

from archon.adapters.db.memory_knowledge import InMemoryKnowledgeRepository
from archon.core.contracts.knowledge import KnowledgeFilters
from archon.modules.knowledge import KnowledgeError, KnowledgeService, NewKnowledge
from archon.modules.knowledge.search import reciprocal_rank_fusion
from tests.knowledge_helpers import BagOfWordsEmbedder, Clock, config


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def svc(clock: Clock) -> KnowledgeService:
    return KnowledgeService(
        InMemoryKnowledgeRepository(), BagOfWordsEmbedder(), config(), clock=clock
    )


def _new(title: str, content: str, **kw: object) -> NewKnowledge:
    return NewKnowledge.model_validate(
        {"title": title, "content": content, "category": "Technical", **kw}
    )


def test_add_sets_status_by_source_and_records_history(svc: KnowledgeService) -> None:
    user = svc.add(_new("Main project", "My main project is in D drive work folder"))
    assert user.trust_status == "User-provided"
    doc = svc.add(_new("Flask notes", "Flask uses blueprints", source_type="document"))
    assert doc.trust_status == "Pending"
    official = svc.add(
        _new(
            "Python docs",
            "Python lists are mutable sequences",
            source_type="document",
            source_uri="https://docs.python.org/3/",
        )
    )
    assert official.trust_status == "Trusted" and official.revalidate_after is not None
    ai = svc.add(_new("Guess", "Maybe use Redis for queues", source_type="user"), actor="ai")
    assert ai.trust_status == "Pending"
    assert svc.repo.get_source(ai.source_id).type == "ai"  # type: ignore[union-attr]
    history = svc.verifications(official.id)
    assert [(v.method, v.new_status) for v in history] == [("initial", "Trusted")]
    assert history[0].evidence["authoritative"] is True


def test_edit_creates_versions_and_ai_edits_go_pending(svc: KnowledgeService) -> None:
    item = svc.add(_new("Editor", "I use VS Code"))
    edited = svc.edit(item.id, content="I use VS Code and Neovim", reason="added Neovim")
    assert edited.current_version == 2
    assert [v.content for v in svc.versions(item.id)] == [
        "I use VS Code",
        "I use VS Code and Neovim",
    ]
    same = svc.edit(item.id, content="I use VS Code and Neovim", title="Editors")
    assert same.current_version == 2 and same.title == "Editors"
    by_ai = svc.edit(item.id, access_level="Restricted", actor="ai")
    assert by_ai.trust_status == "Pending" and by_ai.access_level == "Restricted"
    assert svc.verifications(item.id)[-1].method == "edit"


def test_transitions_and_ai_cannot_trust(svc: KnowledgeService, clock: Clock) -> None:
    item = svc.add(_new("Doc", "Some uploaded notes", source_type="document"))
    with pytest.raises(KnowledgeError, match="AI cannot"):
        svc.transition(item.id, "approve", actor="ai")
    approved = svc.transition(item.id, "approve", note="checked")
    assert approved.trust_status == "Trusted"
    assert approved.last_verified_at == clock.now
    with pytest.raises(KnowledgeError, match="cannot approve"):
        svc.transition(item.id, "approve")
    assert svc.transition(item.id, "archive").trust_status == "Archived"
    assert svc.transition(item.id, "restore").trust_status == "Pending"
    assert [v.method for v in svc.verifications(item.id)] == [
        "initial",
        "approve",
        "archive",
        "restore",
    ]
    with pytest.raises(KnowledgeError) as missing:
        svc.get("nope")
    assert missing.value.status == 404


def test_expiry_marks_outdated(svc: KnowledgeService, clock: Clock) -> None:
    sysitem = svc.add(
        _new(
            "Disk",
            "Drive C has 200 GB free",
            category="System",
            source_type="system",
            verified=True,
        )
    )
    assert sysitem.trust_status == "Trusted"
    clock.advance(days=29)
    assert svc.expire_due() == []
    clock.advance(days=2)
    expired = svc.expire_due()
    assert [i.id for i in expired] == [sysitem.id]
    assert svc.get(sysitem.id).trust_status == "Outdated"
    assert svc.transition(sysitem.id, "revalidate").trust_status == "Trusted"


def test_conflicting_knowledge_is_held_pending(svc: KnowledgeService) -> None:
    trusted = svc.add(_new("Port", "the archon api port is 5000", source_type="project"))
    assert trusted.trust_status == "Trusted"
    clash = svc.add(_new("Port", "the archon api port is 8080"))
    assert clash.trust_status == "Pending" and clash.conflict_with == trusted.id
    assert svc.verifications(clash.id)[0].evidence["conflict_with"] == trusted.id
    assert svc.review_queue()[0].id == clash.id
    unrelated = svc.add(_new("Tea", "I prefer green tea in the morning"))
    assert unrelated.trust_status == "User-provided"
    assert svc.transition(clash.id, "approve").conflict_with is None


def test_search_filters_by_trust_and_access(svc: KnowledgeService) -> None:
    svc.add(_new("Trusted fact", "pgvector stores embeddings in postgres", source_type="project"))
    svc.add(_new("Pending doc", "pgvector notes from a random blog", source_type="document"))
    svc.add(_new("Secret", "pgvector password is hunter2", access_level="Restricted"))
    titles = [h.title for h in svc.search("pgvector embeddings")]
    assert titles[0] == "Trusted fact"
    assert "Pending doc" not in titles and "Secret" not in titles
    everything = svc.search(
        "pgvector",
        KnowledgeFilters(trust=["Trusted", "User-provided", "Pending"], include_restricted=True),
        limit=10,
    )
    assert {h.title for h in everything} == {"Trusted fact", "Pending doc", "Secret"}
    assert all(h.access_level != "Restricted" for h in svc.context_for("pgvector password"))
    assert svc.search("   ") == []


def test_list_and_text_filter(svc: KnowledgeService) -> None:
    svc.add(_new("Alpha", "first record"))
    svc.add(_new("Beta", "second record", category="User"))
    assert len(svc.list_items(KnowledgeFilters())) == 2
    assert [i.title for i in svc.list_items(KnowledgeFilters(), text="second")] == ["Beta"]
    assert [i.title for i in svc.list_items(KnowledgeFilters(categories=["User"]))] == ["Beta"]


def test_context_limit_zero_disables(clock: Clock) -> None:
    svc = KnowledgeService(
        InMemoryKnowledgeRepository(), BagOfWordsEmbedder(), config(context_limit=0), clock=clock
    )
    svc.add(_new("Fact", "something useful", source_type="project"))
    assert svc.context_for("something useful") == []


def test_rrf_prefers_items_in_both_lists(svc: KnowledgeService) -> None:
    svc.add(_new("A", "alpha beta", source_type="project"))
    svc.add(_new("B", "gamma delta", source_type="project"))
    hits = svc.repo.vector_search(svc.embedder.embed(["alpha"])[0], KnowledgeFilters(), 5)
    merged = reciprocal_rank_fusion([hits, list(reversed(hits)), hits[:1]], k=60, limit=1)
    assert merged[0].chunk_id == hits[0].chunk_id and merged[0].score > 0


def test_unrelated_vector_matches_are_dropped(svc: KnowledgeService) -> None:
    svc.add(_new("Coffee", "espresso every morning", source_type="project"))
    svc.add(_new("Flask", "blueprints group routes", source_type="project"))
    assert [h.title for h in svc.search("espresso")] == ["Coffee"]
    assert svc.search("completely different words") == []


def test_empty_knowledge_base_never_calls_the_embedder(
    svc: KnowledgeService, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(svc.embedder, "embed", lambda texts: calls.append(texts) or [[0.0] * 1024])
    assert svc.context_for("good evening") == []
    assert calls == []
