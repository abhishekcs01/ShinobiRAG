"""Ingestion API routes."""

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks

from shinobirag.api.deps import PipelineDep
from shinobirag.core.exceptions import IngestionError
from shinobirag.core.logging import get_logger
from shinobirag.domain.schemas.ingest import IngestRequest, IngestResponse, JobStatusResponse
from shinobirag.pipeline.orchestrator import IngestionPipeline

router = APIRouter(tags=["ingest"])
logger = get_logger(__name__)

_job_status: dict[str, dict[str, Any]] = {}


def _run_ingest(job_id: str, pipeline: IngestionPipeline, request: IngestRequest) -> None:
    _job_status[job_id]["status"] = "running"
    try:
        stats = pipeline.run_full_pipeline(
            include_seeds=request.include_seeds,
            include_markdown=request.include_markdown,
            scrape_source=request.scrape_source,
            categories=request.categories,
            pages_per_category=request.pages_per_category,
            tier=request.tier,
            include_movies=request.include_movies,
            run_validation=request.run_validation,
        )
        _job_status[job_id].update(
            {"status": "completed", "message": "Ingestion completed", "stats": stats}
        )
    except Exception as exc:
        logger.exception("Ingestion job %s failed", job_id)
        _job_status[job_id].update({"status": "failed", "message": str(exc)})


def _run_rebuild(job_id: str, pipeline: IngestionPipeline) -> None:
    _job_status[job_id]["status"] = "running"
    try:
        count = pipeline.rebuild_index_only()
        _job_status[job_id].update(
            {
                "status": "completed",
                "message": "Index rebuilt",
                "stats": {"indexed": count},
            }
        )
    except Exception as exc:
        logger.exception("Rebuild job %s failed", job_id)
        _job_status[job_id].update({"status": "failed", "message": str(exc)})


@router.post("/ingest", response_model=IngestResponse)
async def ingest(
    request: IngestRequest,
    background_tasks: BackgroundTasks,
    pipeline: IngestionPipeline = PipelineDep,
) -> IngestResponse:
    """Trigger ingestion pipeline as a background task."""
    job_id = str(uuid.uuid4())
    _job_status[job_id] = {"status": "pending", "message": "Queued", "stats": {}}
    background_tasks.add_task(_run_ingest, job_id, pipeline, request)
    return IngestResponse(
        status="accepted",
        message="Ingestion job queued",
        job_id=job_id,
    )


@router.post("/rebuild-index", response_model=IngestResponse)
async def rebuild_index(
    background_tasks: BackgroundTasks,
    pipeline: IngestionPipeline = PipelineDep,
) -> IngestResponse:
    """Rebuild FAISS index from existing chunks."""
    if not pipeline.load_chunks():
        raise IngestionError("No chunks found. Run ingestion first.")

    job_id = str(uuid.uuid4())
    _job_status[job_id] = {"status": "pending", "message": "Queued", "stats": {}}
    background_tasks.add_task(_run_rebuild, job_id, pipeline)
    return IngestResponse(
        status="accepted",
        message="Rebuild job queued",
        job_id=job_id,
    )


@router.get("/ingest/status/{job_id}", response_model=JobStatusResponse)
async def ingest_status(job_id: str) -> JobStatusResponse:
    """Check status of an ingestion or rebuild job."""
    job = _job_status.get(job_id)
    if not job:
        return JobStatusResponse(job_id=job_id, status="failed", message="Job not found")
    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        message=job.get("message", ""),
        stats=job.get("stats", {}),
    )
