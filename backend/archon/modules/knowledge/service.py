"""Curated knowledge base (separate from Memory). Not implemented yet."""

from archon.core.contracts.repositories import KnowledgeItem


class KnowledgeService:
    """Retrieval over trusted knowledge."""

    def search(self, query: str) -> list[KnowledgeItem]:
        raise NotImplementedError
