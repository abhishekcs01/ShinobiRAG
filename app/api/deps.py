"""FastAPI dependency injection."""

from functools import lru_cache

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.embeddings.service import EmbeddingService
from app.services.ingestion.pipeline import IngestionPipeline
from app.services.memory.sqlite_store import SQLiteConversationStore
from app.services.rag.orchestrator import RAGOrchestrator
from app.services.rag.retriever import RetrieverService
from app.services.vectordb.bm25_store import BM25Store
from app.services.vectordb.faiss_store import FaissVectorStore


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(get_settings())


@lru_cache
def get_vector_store() -> FaissVectorStore:
    return FaissVectorStore(get_settings())


@lru_cache
def get_bm25_store() -> BM25Store:
    return BM25Store(get_settings())


@lru_cache
def get_retriever_service() -> RetrieverService:
    settings = get_settings()
    return RetrieverService(
        settings=settings,
        embedding_service=get_embedding_service(),
        vector_store=get_vector_store(),
        bm25_store=get_bm25_store(),
    )


@lru_cache
def get_memory_store() -> SQLiteConversationStore:
    return SQLiteConversationStore(get_settings().sqlite_path)


@lru_cache
def get_ingestion_pipeline() -> IngestionPipeline:
    settings = get_settings()
    return IngestionPipeline(
        settings=settings,
        embedding_service=get_embedding_service(),
        vector_store=get_vector_store(),
        bm25_store=get_bm25_store(),
    )


@lru_cache
def get_rag_orchestrator() -> RAGOrchestrator:
    settings = get_settings()
    return RAGOrchestrator(
        settings=settings,
        retriever=get_retriever_service(),
        memory_store=get_memory_store(),
    )


def get_app_settings() -> Settings:
    return get_settings()


SettingsDep = Depends(get_app_settings)
RetrieverDep = Depends(get_retriever_service)
OrchestratorDep = Depends(get_rag_orchestrator)
PipelineDep = Depends(get_ingestion_pipeline)
VectorStoreDep = Depends(get_vector_store)
MemoryDep = Depends(get_memory_store)
