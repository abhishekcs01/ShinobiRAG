"""Compress retrieved context to fit within a character budget."""

from __future__ import annotations

import re

from shinobirag.core.config import Settings
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import RetrievedChunk

logger = get_logger(__name__)


def _sentence_split(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _keyword_overlap_score(sentence: str, keywords: set[str]) -> int:
    tokens = set(re.findall(r"[a-z0-9]+", sentence.lower()))
    return len(tokens & keywords)


class ContextCompressor:
    """Trim chunk text to the most query-relevant sentences within a budget."""

    def __init__(self, settings: Settings) -> None:
        self._max_chars = settings.context_max_chars

    def compress_chunks(
        self,
        query: str,
        chunks: list[RetrievedChunk],
    ) -> list[RetrievedChunk]:
        """Return chunks with text compressed to fit the total context budget."""
        if not chunks:
            return []

        keywords = set(re.findall(r"[a-z0-9]+", query.lower()))
        budget_per_chunk = max(200, self._max_chars // len(chunks))
        compressed: list[RetrievedChunk] = []
        total_chars = 0

        for chunk in chunks:
            remaining = self._max_chars - total_chars
            if remaining <= 0:
                break

            limit = min(budget_per_chunk, remaining)
            trimmed_text = self._compress_text(chunk.text, keywords, limit)
            total_chars += len(trimmed_text)
            compressed.append(chunk.model_copy(update={"text": trimmed_text}))

        logger.debug(
            "Context compression: %d chunks, %d chars (budget=%d)",
            len(compressed),
            total_chars,
            self._max_chars,
        )
        return compressed

    def _compress_text(self, text: str, keywords: set[str], max_chars: int) -> str:
        cleaned = re.sub(r"\s+", " ", text.strip())
        if len(cleaned) <= max_chars:
            return cleaned

        sentences = _sentence_split(cleaned)
        if not sentences:
            return cleaned[:max_chars]

        scored = sorted(
            sentences,
            key=lambda s: _keyword_overlap_score(s, keywords),
            reverse=True,
        )

        selected: list[str] = []
        length = 0
        for sentence in scored:
            addition = len(sentence) + (1 if selected else 0)
            if length + addition > max_chars:
                continue
            selected.append(sentence)
            length += addition

        if not selected:
            return cleaned[:max_chars]

        return " ".join(selected)
