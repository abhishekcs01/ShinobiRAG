"""Unit tests for KB validator."""

import json
from pathlib import Path

import pytest

from shinobirag.core.config import Settings
from shinobirag.pipeline.orchestrator import IngestionPipeline
from shinobirag.pipeline.validation.kb_validator import KBValidator
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore


@pytest.fixture
def validated_index(tmp_path: Path):
    settings = Settings(
        faiss_index_path=tmp_path / "index.faiss",
        metadata_path=tmp_path / "metadata.jsonl",
        bm25_index_path=tmp_path / "bm25.pkl",
        bm25_corpus_path=tmp_path / "corpus.jsonl",
        chunks_path=tmp_path / "chunks.jsonl",
        seeds_path=Path(__file__).resolve().parents[4] / "knowledge" / "source" / "seeds",
        markdown_path=Path(__file__).resolve().parents[4] / "knowledge" / "source" / "markdown",
        processed_path=tmp_path / "processed",
        sqlite_path=tmp_path / "db.sqlite",
        validation_report_path=tmp_path / "validation.json",
    )
    settings.ensure_data_dirs()

    embeddings = EmbeddingService(settings)
    store = FaissVectorStore(settings)
    bm25 = BM25Store(settings)
    pipeline = IngestionPipeline(settings, embeddings, store, bm25)
    pipeline.run_full_pipeline(include_seeds=True, scrape_source="none", run_validation=True)
    return settings, store


def test_validator_report(validated_index):
    settings, _ = validated_index
    validator = KBValidator(settings)
    report = validator.validate()
    assert report["index_ready"] is True
    assert report["total_chunks"] > 0
    assert "coverage" in report
    assert "characters_indexed" in report


def test_validator_saves_report(validated_index):
    settings, _ = validated_index
    validator = KBValidator(settings)
    report = validator.validate_and_save()
    assert settings.validation_report_path.is_file()
    saved = json.loads(settings.validation_report_path.read_text(encoding="utf-8"))
    assert saved["total_chunks"] == report["total_chunks"]
