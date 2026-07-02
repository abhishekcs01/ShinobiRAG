"""Unit tests for retriever with built index from seeds."""

from pathlib import Path

import pytest

from shinobirag.core.config import Settings
from shinobirag.pipeline.orchestrator import IngestionPipeline
from shinobirag.retrieval.retriever import RetrieverService
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore


@pytest.fixture
def indexed_retriever(tmp_path: Path):
    settings = Settings(
        faiss_index_path=tmp_path / "index.faiss",
        metadata_path=tmp_path / "metadata.jsonl",
        bm25_index_path=tmp_path / "bm25.pkl",
        bm25_corpus_path=tmp_path / "corpus.jsonl",
        chunks_path=tmp_path / "chunks.jsonl",
        seeds_path=Path(__file__).resolve().parents[3] / "knowledge" / "source" / "seeds",
        markdown_path=Path(__file__).resolve().parents[3] / "knowledge" / "source" / "markdown",
        processed_path=tmp_path / "processed",
        sqlite_path=tmp_path / "db.sqlite",
        recall_k=20,
        rerank_k=20,
        final_k=6,
        enable_reranker=False,
        enable_hybrid_search=True,
    )
    settings.ensure_data_dirs()

    embeddings = EmbeddingService(settings)
    store = FaissVectorStore(settings)
    bm25 = BM25Store(settings)
    pipeline = IngestionPipeline(settings, embeddings, store, bm25)
    pipeline.run_full_pipeline(include_seeds=True, scrape_source="none", run_validation=False)

    retriever = RetrieverService(settings, embeddings, store, bm25)
    return retriever, settings


def test_retrieve_itachi(indexed_retriever):
    retriever, _ = indexed_retriever
    results = retriever.retrieve("Who is Itachi Uchiha?")
    assert len(results) > 0
    titles = [r.metadata.title.lower() for r in results]
    assert any("itachi" in t for t in titles)


def test_retrieve_akatsuki(indexed_retriever):
    retriever, _ = indexed_retriever
    results = retriever.retrieve("What is the Akatsuki organization?")
    assert len(results) > 0
    assert retriever.max_score(results) > 0.0


def test_retrieve_pervy_sage(indexed_retriever):
    retriever, _ = indexed_retriever
    results = retriever.retrieve("Who is the Pervy Sage?")
    assert len(results) > 0
    texts = " ".join(r.text.lower() for r in results)
    assert "jiraiya" in texts or any("jiraiya" in r.metadata.title.lower() for r in results)


def test_retrieve_multi_source_query(indexed_retriever):
    retriever, _ = indexed_retriever
    results = retriever.retrieve("Why did Itachi kill the Uchiha Clan?")
    assert len(results) >= 1


def test_retrieval_diagnostics(indexed_retriever):
    retriever, _ = indexed_retriever
    retriever.retrieve("Explain Sage Mode")
    diag = retriever.last_diagnostics
    assert diag.recall_count > 0
    assert diag.final_count > 0
    assert diag.latency_ms >= 0
    assert len(diag.expanded_queries) > 0
