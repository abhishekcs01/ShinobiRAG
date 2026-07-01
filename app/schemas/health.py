"""API response schemas."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: str = Field(description="Service status")
    version: str = Field(description="Application version")
    environment: str = Field(description="Deployment environment")
    llm_provider: str = Field(description="Active LLM provider")
    llm_model: str = Field(description="Configured LLM model name")
    resolved_llm_model: str = Field(description="Resolved Ollama model in use")
    ollama_reachable: bool = Field(description="Whether Ollama API is reachable")
    index_ready: bool = Field(description="Whether FAISS index is loaded on disk")
    embedding_model: str = Field(description="Embedding model identifier")
    reranker_enabled: bool = Field(description="Whether reranker is enabled in config")
