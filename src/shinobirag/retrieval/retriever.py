"""Semantic + hybrid retrieval pipeline over FAISS and BM25 indexes."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from shinobirag.core.config import Settings
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.retrieval.context_compressor import ContextCompressor
from shinobirag.retrieval.context_merger import ContextMerger
from shinobirag.retrieval.deduplicator import ChunkDeduplicator
from shinobirag.retrieval.entity_boost import apply_entity_boost
from shinobirag.retrieval.hybrid_fusion import reciprocal_rank_fusion
from shinobirag.retrieval.query_expander import QueryExpander
from shinobirag.retrieval.query_normalizer import QueryNormalizer
from shinobirag.retrieval.reranker import RerankerService
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore

logger = get_logger(__name__)


@dataclass
class RetrievalDiagnostics:
    """Diagnostics from a retrieval pipeline run."""

    normalized_query: str = ""
    expanded_queries: list[str] = field(default_factory=list)
    recall_count: int = 0
    bm25_hits: int = 0
    hybrid_used: bool = False
    dedup_removed: int = 0
    reranker_used: bool = False
    final_count: int = 0
    latency_ms: float = 0.0
    scores: list[float] = field(default_factory=list)


class RetrieverService:
    """Embed queries and run the full hybrid retrieval pipeline."""

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_store: FaissVectorStore,
        bm25_store: BM25Store | None = None,
        normalizer: QueryNormalizer | None = None,
        expander: QueryExpander | None = None,
        deduplicator: ChunkDeduplicator | None = None,
        reranker: RerankerService | None = None,
        compressor: ContextCompressor | None = None,
        context_merger: ContextMerger | None = None,
    ) -> None:
        self._settings = settings
        self._embeddings = embedding_service
        self._store = vector_store
        self._bm25_store = bm25_store or BM25Store(settings)
        self._normalizer = normalizer or QueryNormalizer()
        self._expander = expander or QueryExpander()
        self._deduplicator = deduplicator or ChunkDeduplicator()
        self._reranker = reranker or RerankerService(settings)
        self._compressor = compressor or ContextCompressor(settings)
        self._context_merger = context_merger or ContextMerger()
        self._last_diagnostics = RetrievalDiagnostics()

    @property
    def last_diagnostics(self) -> RetrievalDiagnostics:
        return self._last_diagnostics

    def retrieve(
        self,
        query: str,
        final_k: int | None = None,
    ) -> list[RetrievedChunk]:
        """Run full retrieval: expand → hybrid recall → dedup → rerank → merge → compress."""
        start = time.perf_counter()
        k = final_k or self._settings.final_k
        rerank_k = self._settings.rerank_k

        normalized = self._normalizer.normalize(query)
        expanded_queries = self._expander.expand(query)
        query_terms = set(re.findall(r"[a-z0-9]+", query.lower()))

        dense_lists: list[list[RetrievedChunk]] = []
        per_query_k = max(1, self._settings.recall_k // len(expanded_queries))

        for eq in expanded_queries:
            norm_eq = self._normalizer.normalize(eq)
            query_vector = self._embeddings.encode_query(norm_eq)
            results = self._store.search(query_vector, top_k=per_query_k, filters=None)
            dense_lists.append([RetrievedChunk.from_chunk(chunk, score) for chunk, score in results])

        hybrid_used = False
        bm25_hits = 0
        result_lists = dense_lists

        if self._settings.enable_hybrid_search and self._settings.bm25_index_exists:
            try:
                bm25_query = self._expander.expanded_terms(query)
                bm25_results = self._bm25_store.search(bm25_query, top_k=self._settings.recall_k)
                bm25_chunks = [RetrievedChunk.from_chunk(chunk, score) for chunk, score in bm25_results]
                bm25_hits = len(bm25_chunks)
                result_lists = dense_lists + [bm25_chunks]
                hybrid_used = True
            except Exception as exc:
                logger.warning("BM25 search failed, using dense only: %s", exc)

        recalled = reciprocal_rank_fusion(
            result_lists,
            rrf_k=self._settings.rrf_k,
            query_terms=query_terms,
        )[: self._settings.recall_k]

        deduped, removed = self._deduplicator.deduplicate(recalled)

        reranker_used = self._reranker.is_enabled
        boosted_for_rerank = apply_entity_boost(query, deduped)
        to_rerank = boosted_for_rerank[:rerank_k]
        ranked = self._reranker.rerank(query, to_rerank)
        ranked = apply_entity_boost(query, ranked)
        selected = ranked[:k]
        merged = self._context_merger.merge(selected)
        compressed = self._compressor.compress_chunks(query, merged)

        latency_ms = (time.perf_counter() - start) * 1000
        self._last_diagnostics = RetrievalDiagnostics(
            normalized_query=normalized,
            expanded_queries=expanded_queries,
            recall_count=len(recalled),
            bm25_hits=bm25_hits,
            hybrid_used=hybrid_used,
            dedup_removed=removed,
            reranker_used=reranker_used,
            final_count=len(compressed),
            latency_ms=round(latency_ms, 2),
            scores=[c.score for c in compressed],
        )

        logger.info(
            "Retrieval: recall=%d bm25=%d hybrid=%s dedup_removed=%d final=%d rerank=%s latency=%.0fms",
            len(recalled),
            bm25_hits,
            hybrid_used,
            removed,
            len(compressed),
            reranker_used,
            latency_ms,
        )
        return compressed

    def max_score(self, chunks: list[RetrievedChunk]) -> float:
        """Return highest similarity score from retrieved chunks."""
        if not chunks:
            return 0.0
        return max(c.score for c in chunks)
