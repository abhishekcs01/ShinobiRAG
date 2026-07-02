"""Shared service factories for API, CLI, and tests."""

from __future__ import annotations

from functools import lru_cache

from shinobirag.core.config import Settings, get_settings
from shinobirag.pipeline.orchestrator import IngestionPipeline
from shinobirag.llm.base import LLMProvider
from shinobirag.llm.factory import create_llm_provider
from shinobirag.retrieval.orchestrator import RAGOrchestrator
from shinobirag.retrieval.retriever import RetrieverService
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.memory.sqlite_store import SQLiteConversationStore
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore


def build_embedding_service(settings: Settings | None = None) -> EmbeddingService:
    return EmbeddingService(settings or get_settings())


def build_vector_store(settings: Settings | None = None) -> FaissVectorStore:
    return FaissVectorStore(settings or get_settings())


def build_bm25_store(settings: Settings | None = None) -> BM25Store:
    return BM25Store(settings or get_settings())


def build_ingestion_pipeline(settings: Settings | None = None) -> IngestionPipeline:
    settings = settings or get_settings()
    return IngestionPipeline(
        settings=settings,
        embedding_service=build_embedding_service(settings),
        vector_store=build_vector_store(settings),
        bm25_store=build_bm25_store(settings),
    )


def build_scrape_pipeline(settings: Settings | None = None) -> IngestionPipeline:
    """Pipeline for scrape-only workflows (no embedding/index dependencies)."""
    settings = settings or get_settings()
    return IngestionPipeline(settings=settings)


def build_retriever(settings: Settings | None = None) -> RetrieverService:
    settings = settings or get_settings()
    return RetrieverService(
        settings=settings,
        embedding_service=build_embedding_service(settings),
        vector_store=build_vector_store(settings),
        bm25_store=build_bm25_store(settings),
    )


def build_memory_store(settings: Settings | None = None) -> SQLiteConversationStore:
    settings = settings or get_settings()
    return SQLiteConversationStore(settings.sqlite_path)


def build_orchestrator(settings: Settings | None = None) -> RAGOrchestrator:
    settings = settings or get_settings()
    return RAGOrchestrator(
        settings=settings,
        retriever=build_retriever(settings),
        memory_store=build_memory_store(settings),
    )


def build_llm_provider(settings: Settings | None = None) -> LLMProvider:
    return create_llm_provider(settings or get_settings())


@lru_cache
def get_cached_embedding_service() -> EmbeddingService:
    return build_embedding_service()


@lru_cache
def get_cached_vector_store() -> FaissVectorStore:
    return build_vector_store()


@lru_cache
def get_cached_bm25_store() -> BM25Store:
    return build_bm25_store()


@lru_cache
def get_cached_retriever() -> RetrieverService:
    return build_retriever()


@lru_cache
def get_cached_memory_store() -> SQLiteConversationStore:
    return build_memory_store()


@lru_cache
def get_cached_ingestion_pipeline() -> IngestionPipeline:
    return build_ingestion_pipeline()


@lru_cache
def get_cached_orchestrator() -> RAGOrchestrator:
    return build_orchestrator()
