"""Documents API schemas."""

from typing import Any

from pydantic import BaseModel, Field


class DocumentsResponse(BaseModel):
    """Paginated document/chunk listing."""

    items: list[dict[str, Any]]
    total: int
    offset: int
    limit: int


class SourcesResponse(BaseModel):
    """Unique metadata values available in the index."""

    categories: list[str] = Field(default_factory=list)
    villages: list[str] = Field(default_factory=list)
    characters: list[str] = Field(default_factory=list)
    clans: list[str] = Field(default_factory=list)
    organizations: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    chunk_count: int = 0
