"""Chat API schemas."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Incoming chat message."""

    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None
    top_k: int | None = Field(
        default=None,
        ge=5,
        le=8,
        description="Final context chunks after rerank",
    )
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)


class SourceAttribution(BaseModel):
    """A retrieved source cited in the response."""

    chunk_id: str
    title: str
    score: float
    url: str | None = None
    excerpt: str = ""
    category: str = ""


class RetrievalDiagnosticsResponse(BaseModel):
    """Retrieval pipeline diagnostics."""

    normalized_query: str = ""
    recall_count: int = 0
    dedup_removed: int = 0
    reranker_used: bool = False
    final_count: int = 0
    retrieval_latency_ms: float = 0.0
    scores: list[float] = Field(default_factory=list)


class ChatMetadata(BaseModel):
    """Metadata returned after chat completion."""

    session_id: str
    confidence: float
    confidence_level: str = "Low"
    latency_ms: float
    refused: bool = False
    sources: list[SourceAttribution] = Field(default_factory=list)
    diagnostics: RetrievalDiagnosticsResponse = Field(default_factory=RetrievalDiagnosticsResponse)
