"""Deduplicate retrieved chunks by document and near-duplicate text."""

from __future__ import annotations

import re

from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import RetrievedChunk

logger = get_logger(__name__)


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    intersection = len(a & b)
    union = len(a | b)
    return intersection / union if union else 0.0


class ChunkDeduplicator:
    """Remove duplicate and near-duplicate chunks from retrieval results."""

    def __init__(self, similarity_threshold: float = 0.85) -> None:
        self._similarity_threshold = similarity_threshold

    def deduplicate(self, chunks: list[RetrievedChunk]) -> tuple[list[RetrievedChunk], int]:
        """
        Deduplicate chunks, keeping highest-scoring per document and near-duplicates.

        Returns (deduplicated_chunks, removed_count).
        """
        if not chunks:
            return [], 0

        original_count = len(chunks)
        by_document: dict[str, RetrievedChunk] = {}
        for chunk in chunks:
            existing = by_document.get(chunk.document_id)
            if existing is None or chunk.score > existing.score:
                by_document[chunk.document_id] = chunk

        doc_deduped = sorted(by_document.values(), key=lambda c: c.score, reverse=True)

        unique: list[RetrievedChunk] = []
        token_sets: list[set[str]] = []
        for chunk in doc_deduped:
            tokens = _tokenize(chunk.text)
            is_duplicate = False
            for seen_tokens in token_sets:
                if _jaccard_similarity(tokens, seen_tokens) >= self._similarity_threshold:
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique.append(chunk)
                token_sets.append(tokens)

        removed = original_count - len(unique)
        if removed:
            logger.debug("Deduplication removed %d chunks", removed)
        return unique, removed
