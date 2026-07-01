"""BM25 sparse retrieval index."""

from __future__ import annotations

import json
import pickle
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.core.config import Settings
from app.core.exceptions import IndexNotFoundError
from app.core.logging import get_logger
from app.models.document import Chunk

logger = get_logger(__name__)


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Store:
    """BM25 index backed by chunk_id mapping."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._bm25: BM25Okapi | None = None
        self._chunk_ids: list[str] = []
        self._chunks_by_id: dict[str, Chunk] = {}

    @property
    def is_loaded(self) -> bool:
        return self._bm25 is not None and len(self._chunk_ids) > 0

    @property
    def chunk_count(self) -> int:
        return len(self._chunk_ids)

    def build_index(self, chunks: list[Chunk]) -> None:
        """Build and persist BM25 index from chunks."""
        if not chunks:
            raise ValueError("Cannot build BM25 index from empty chunk list")

        corpus = [tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(corpus)
        self._chunk_ids = [c.chunk_id for c in chunks]
        self._chunks_by_id = {c.chunk_id: c for c in chunks}
        self._persist(chunks)
        logger.info("Built BM25 index with %d chunks", len(chunks))

    def _persist(self, chunks: list[Chunk]) -> None:
        index_dir = self._settings.bm25_index_path.parent
        index_dir.mkdir(parents=True, exist_ok=True)

        with self._settings.bm25_corpus_path.open("w", encoding="utf-8") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk.to_index_record(), ensure_ascii=False) + "\n")

        with self._settings.bm25_index_path.open("wb") as f:
            pickle.dump({"bm25": self._bm25, "chunk_ids": self._chunk_ids}, f)

    def load(self) -> None:
        """Load BM25 index from disk."""
        if not self._settings.bm25_index_path.is_file():
            raise IndexNotFoundError("BM25 index not found")

        with self._settings.bm25_index_path.open("rb") as f:
            data = pickle.load(f)
        self._bm25 = data["bm25"]
        self._chunk_ids = data["chunk_ids"]

        self._chunks_by_id = {}
        if self._settings.bm25_corpus_path.is_file():
            with self._settings.bm25_corpus_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        record = json.loads(line)
                        chunk = Chunk.from_index_record(record)
                        self._chunks_by_id[chunk.chunk_id] = chunk

        logger.info("Loaded BM25 index with %d chunks", len(self._chunk_ids))

    def ensure_loaded(self) -> None:
        if not self.is_loaded:
            if self._settings.bm25_index_exists:
                self.load()
            else:
                raise IndexNotFoundError("BM25 index not found")

    def search(self, query: str, top_k: int) -> list[tuple[Chunk, float]]:
        """Search BM25 index and return (chunk, score) pairs."""
        self.ensure_loaded()
        assert self._bm25 is not None

        tokens = tokenize(query)
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results: list[tuple[Chunk, float]] = []
        for idx in ranked_indices[:top_k]:
            score = float(scores[idx])
            if score <= 0:
                break
            chunk_id = self._chunk_ids[idx]
            chunk = self._chunks_by_id.get(chunk_id)
            if chunk is None:
                continue
            results.append((chunk, score))
        return results

    def get_chunk(self, chunk_id: str) -> Chunk | None:
        return self._chunks_by_id.get(chunk_id)
