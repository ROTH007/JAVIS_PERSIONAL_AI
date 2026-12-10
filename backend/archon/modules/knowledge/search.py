"""Hybrid retrieval: merge vector and keyword results with reciprocal rank fusion."""

from __future__ import annotations

from archon.core.contracts.knowledge import KnowledgeHit


def reciprocal_rank_fusion(
    result_lists: list[list[KnowledgeHit]], *, k: int = 60, limit: int = 5
) -> list[KnowledgeHit]:
    """Score each chunk by sum(1 / (k + rank)) across lists; best first."""
    scores: dict[str, float] = {}
    hits: dict[str, KnowledgeHit] = {}
    for results in result_lists:
        for rank, hit in enumerate(results, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            hits.setdefault(hit.chunk_id, hit)
    ordered = sorted(scores, key=lambda cid: scores[cid], reverse=True)[:limit]
    return [hits[cid].model_copy(update={"score": round(scores[cid], 6)}) for cid in ordered]
