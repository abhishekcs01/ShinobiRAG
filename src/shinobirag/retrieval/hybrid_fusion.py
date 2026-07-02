"""Reciprocal rank fusion for hybrid retrieval."""

from __future__ import annotations

import re

from shinobirag.domain.models.document import RetrievedChunk


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievedChunk]],
    rrf_k: int = 60,
    alias_boost: float = 0.05,
    query_terms: set[str] | None = None,
) -> list[RetrievedChunk]:
    """Merge multiple ranked lists using RRF scoring."""
    if not result_lists:
        return []

    scores: dict[str, float] = {}
    best_chunk: dict[str, RetrievedChunk] = {}

    for results in result_lists:
        for rank, chunk in enumerate(results):
            chunk_id = chunk.chunk_id
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank + 1)
            if chunk_id not in best_chunk or chunk.score > best_chunk[chunk_id].score:
                best_chunk[chunk_id] = chunk

    if query_terms:
        for chunk_id, chunk in best_chunk.items():
            alias_terms: set[str] = set()
            for alias in chunk.metadata.aliases:
                alias_terms |= set(re.findall(r"[a-z0-9]+", alias.lower()))
            title_terms = set(re.findall(r"[a-z0-9]+", chunk.metadata.title.lower()))
            if alias_terms & query_terms or title_terms & query_terms:
                scores[chunk_id] = scores.get(chunk_id, 0.0) + alias_boost

    ranked_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)
    fused: list[RetrievedChunk] = []
    for chunk_id in ranked_ids:
        chunk = best_chunk[chunk_id]
        fused.append(chunk.model_copy(update={"score": scores[chunk_id]}))
    return fused
