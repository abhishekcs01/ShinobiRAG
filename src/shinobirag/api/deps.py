"""FastAPI dependency injection."""

from functools import lru_cache

from fastapi import Depends

from shinobirag.core.config import Settings, get_settings
from shinobirag.core.factories import (
    build_memory_store,
    build_vector_store,
    get_cached_embedding_service,
    get_cached_ingestion_pipeline,
    get_cached_orchestrator,
    get_cached_retriever,
)
from shinobirag.pipeline.orchestrator import IngestionPipeline
from shinobirag.retrieval.orchestrator import RAGOrchestrator
from shinobirag.retrieval.retriever import RetrieverService
from shinobirag.storage.memory.sqlite_store import SQLiteConversationStore
from shinobirag.storage.vector.faiss_store import FaissVectorStore


@lru_cache
def get_embedding_service():
    return get_cached_embedding_service()


@lru_cache
def get_vector_store() -> FaissVectorStore:
    return build_vector_store()


@lru_cache
def get_retriever_service() -> RetrieverService:
    return get_cached_retriever()


@lru_cache
def get_memory_store() -> SQLiteConversationStore:
    return build_memory_store()


@lru_cache
def get_ingestion_pipeline() -> IngestionPipeline:
    return get_cached_ingestion_pipeline()


@lru_cache
def get_rag_orchestrator() -> RAGOrchestrator:
    return get_cached_orchestrator()


def get_app_settings() -> Settings:
    return get_settings()


SettingsDep = Depends(get_app_settings)
RetrieverDep = Depends(get_retriever_service)
OrchestratorDep = Depends(get_rag_orchestrator)
PipelineDep = Depends(get_ingestion_pipeline)
VectorStoreDep = Depends(get_vector_store)
MemoryDep = Depends(get_memory_store)
