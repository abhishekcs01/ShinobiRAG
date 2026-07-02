"""Knowledge base statistics schema."""

from pydantic import BaseModel, Field


class KBStatsResponse(BaseModel):
    """Knowledge base statistics for the sidebar."""

    index_ready: bool = False
    chunk_count: int = 0
    embedding_model: str = ""
    resolved_llm_model: str = ""
    categories: dict[str, int] = Field(default_factory=dict)
    document_sources: list[str] = Field(default_factory=list)
    validation_coverage: float | None = None
    missing_entities_count: int | None = None
    characters_indexed: int | None = None
    jutsu_indexed: int | None = None
