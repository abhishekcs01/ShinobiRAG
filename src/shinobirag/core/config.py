"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for ShinobiRAG."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    app_version: str = "0.1.0"

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chunk_size: int = Field(default=900, ge=100, le=4096)
    chunk_overlap: int = Field(default=150, ge=0, le=512)
    recall_k: int = Field(default=20, ge=1, le=100)
    rerank_k: int = Field(default=20, ge=1, le=100)
    final_k: int = Field(default=6, ge=1, le=50)
    top_k: int = Field(default=6, ge=1, le=50)
    similarity_threshold: float = Field(default=0.30, ge=0.0, le=1.0)
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enable_reranker: bool = True
    enable_hybrid_search: bool = True
    rrf_k: int = Field(default=60, ge=1, le=500)
    context_max_chars: int = Field(default=6000, ge=500, le=50000)

    crawl_rate_limit_seconds: float = Field(default=0.5, ge=0.0, le=10.0)
    crawl_capped_max_pages: int = Field(default=100, ge=1, le=1000)
    crawl_include_movies: bool = False
    crawl_checkpoint_path: Path = Path("knowledge/cache/crawl_state.json")

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = ""

    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=64, le=8192)
    max_history_turns: int = Field(default=6, ge=0, le=50)

    faiss_index_path: Path = Path("knowledge/indexes/faiss/index.faiss")
    metadata_path: Path = Path("knowledge/indexes/faiss/metadata.jsonl")
    bm25_index_path: Path = Path("knowledge/indexes/bm25/index.pkl")
    bm25_corpus_path: Path = Path("knowledge/indexes/bm25/corpus.jsonl")
    sqlite_path: Path = Path("database/conversations.db")
    chunks_path: Path = Path("knowledge/chunks/chunks.jsonl")
    seeds_path: Path = Path("knowledge/source/seeds")
    markdown_path: Path = Path("knowledge/source/markdown")
    processed_path: Path = Path("knowledge/processed")
    raw_path: Path = Path("knowledge/cache/raw")
    validation_report_path: Path = Path("knowledge/reports/kb_validation_latest.json")
    entity_graph_path: Path = Path("src/shinobirag/knowledge/data/naruto_entities.json")
    expected_entities_path: Path = Path("src/shinobirag/knowledge/data/expected_entities.json")

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    streamlit_api_url: str = "http://localhost:8000"

    @field_validator(
        "faiss_index_path",
        "metadata_path",
        "bm25_index_path",
        "bm25_corpus_path",
        "sqlite_path",
        "chunks_path",
        "seeds_path",
        "markdown_path",
        "processed_path",
        "raw_path",
        "crawl_checkpoint_path",
        "validation_report_path",
        "entity_graph_path",
        "expected_entities_path",
        mode="before",
    )
    @classmethod
    def _coerce_path(cls, value: str | Path) -> Path:
        return Path(value)

    def ensure_data_dirs(self) -> None:
        """Create runtime directories if they do not exist."""
        for path in (
            self.faiss_index_path.parent,
            self.bm25_index_path.parent,
            self.sqlite_path.parent,
            self.chunks_path.parent,
            self.processed_path,
            self.raw_path,
            self.crawl_checkpoint_path.parent,
            self.markdown_path,
            self.seeds_path,
            self.validation_report_path.parent,
        ):
            path.mkdir(parents=True, exist_ok=True)

    @property
    def index_exists(self) -> bool:
        """Return True when FAISS index and metadata are present."""
        return self.faiss_index_path.is_file() and self.metadata_path.is_file()

    @property
    def bm25_index_exists(self) -> bool:
        """Return True when BM25 index is present."""
        return self.bm25_index_path.is_file() and self.bm25_corpus_path.is_file()

    @property
    def active_llm_model(self) -> str:
        """Return the configured or auto-resolved Ollama model name."""
        if self.ollama_model.strip():
            return self.ollama_model.strip()
        from shinobirag.llm.model_resolver import MODEL_PRIORITY

        return MODEL_PRIORITY[-1]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    settings = Settings()
    settings.ensure_data_dirs()
    return settings
