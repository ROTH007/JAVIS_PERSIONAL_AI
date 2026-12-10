"""Personal memory (separate from the Knowledge Base). Not implemented yet."""

from archon.core.contracts.repositories import MemoryItem


class MemoryService:
    """Recall of past interactions."""

    def recall(self, query: str) -> list[MemoryItem]:
        raise NotImplementedError
