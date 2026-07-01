"""Ingestion API schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    """Request to run ingestion pipeline."""

    include_seeds: bool = True
    include_markdown: bool = True
    scrape_source: Literal["none", "fandom", "narutopedia", "all"] = "none"
    tier: Literal["core", "all"] = "core"
    include_movies: bool = False
    categories: list[str] | None = None
    pages_per_category: int = Field(default=20, ge=1, le=100)
    run_validation: bool = True


class IngestResponse(BaseModel):
    """Ingestion job result."""

    status: str
    message: str
    job_id: str | None = None
    stats: dict = Field(default_factory=dict)


class JobStatusResponse(BaseModel):
    """Background job status."""

    job_id: str
    status: Literal["pending", "running", "completed", "failed"]
    message: str = ""
    stats: dict = Field(default_factory=dict)
