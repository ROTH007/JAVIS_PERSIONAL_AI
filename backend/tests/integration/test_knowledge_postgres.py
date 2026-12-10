"""Runs the Knowledge Base against real PostgreSQL + pgvector.

Skipped unless ARCHON_TEST_DATABASE_URL points at a migrated database (alembic upgrade head),
e.g. postgresql+psycopg://archon:archon@127.0.0.1:5432/archon. Tables are emptied first.
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import text

from archon.adapters.db.knowledge_repo import PostgresKnowledgeRepository
from archon.adapters.db.session import make_engine, make_session_factory
from archon.core.contracts.knowledge import KnowledgeFilters
from archon.modules.knowledge import KnowledgeService, NewKnowledge
from tests.knowledge_helpers import BagOfWordsEmbedder, Clock, config

URL = os.environ.get("ARCHON_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="ARCHON_TEST_DATABASE_URL not set")


@pytest.fixture
def svc() -> KnowledgeService:
    engine = make_engine(URL or "")
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE knowledge_sources, knowledge_items CASCADE"))
    clock = Clock()
    repo = PostgresKnowledgeRepository(make_session_factory(engine))
    return KnowledgeService(repo, BagOfWordsEmbedder(), config(), clock=clock)


def _new(title: str, content: str, **kw: object) -> NewKnowledge:
    return NewKnowledge.model_validate(
        {"title": title, "content": content, "category": "Technical", **kw}
    )


def test_full_lifecycle_on_postgres(svc: KnowledgeService) -> None:
    trusted = svc.add(_new("Flask", "Flask blueprints group related routes", source_type="project"))
    pending = svc.add(_new("Blog", "Flask blueprints are slow says a blog", source_type="document"))
    secret = svc.add(
        _new(
            "Key",
            "Flask secret key lives in the keyring",
            access_level="Restricted",
            source_type="project",
        )
    )

    titles = [h.title for h in svc.search("flask blueprints routes")]
    assert titles[0] == "Flask" and "Blog" not in titles and "Key" not in titles
    keyword = svc.repo.keyword_search("keyring", KnowledgeFilters(include_restricted=True), 5)
    assert [h.title for h in keyword] == ["Key"]

    svc.edit(trusted.id, content="Flask blueprints group related routes and templates")
    assert [v.version_no for v in svc.versions(trusted.id)] == [1, 2]
    assert svc.get(trusted.id).current_version == 2
    assert [i.id for i in svc.list_items(KnowledgeFilters(), text="templates")] == [trusted.id]

    assert [i.id for i in svc.review_queue()] == [pending.id]
    approved = svc.transition(pending.id, "approve")
    assert approved.trust_status == "Trusted" and approved.revalidate_after is not None
    assert [v.method for v in svc.verifications(pending.id)] == ["initial", "approve"]

    svc.clock.advance(days=181)  # type: ignore[attr-defined]
    expired = {i.id for i in svc.expire_due()}
    assert expired == {trusted.id, pending.id, secret.id}
    assert svc.get(secret.id).trust_status == "Outdated"
    assert svc.repo.get_source(secret.id) is None
    assert svc.repo.get_source(secret.source_id).type == "project"  # type: ignore[union-attr]


def test_conflict_detection_on_postgres(svc: KnowledgeService) -> None:
    original = svc.add(_new("Port", "the archon api port is 5000", source_type="project"))
    clash = svc.add(_new("Port", "the archon api port is 8080"))
    assert clash.trust_status == "Pending" and clash.conflict_with == original.id
    assert svc.get(clash.id).conflict_with == original.id
