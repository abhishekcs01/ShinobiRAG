"""Documents and sources API routes."""

from fastapi import APIRouter, Query

from shinobirag.api.deps import VectorStoreDep
from shinobirag.core.exceptions import IndexNotFoundError
from shinobirag.domain.schemas.documents import DocumentsResponse, SourcesResponse
from shinobirag.storage.vector.faiss_store import FaissVectorStore

router = APIRouter(tags=["documents"])


@router.get("/sources", response_model=SourcesResponse)
async def list_sources(store: FaissVectorStore = VectorStoreDep) -> SourcesResponse:
    """List unique metadata values available in the vector index."""
    try:
        store.ensure_loaded()
    except IndexNotFoundError:
        return SourcesResponse()

    return SourcesResponse(
        categories=store.unique_values("category"),
        villages=store.unique_values("village"),
        characters=store.unique_values("character"),
        clans=store.unique_values("clan"),
        organizations=store.unique_values("organization"),
        sources=store.unique_values("source"),
        chunk_count=store.chunk_count,
    )


@router.get("/documents", response_model=DocumentsResponse)
async def list_documents(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    store: FaissVectorStore = VectorStoreDep,
) -> DocumentsResponse:
    """Browse indexed chunks with pagination."""
    try:
        store.ensure_loaded()
    except IndexNotFoundError:
        return DocumentsResponse(items=[], total=0, offset=offset, limit=limit)

    items, total = store.paginate(offset=offset, limit=limit)
    return DocumentsResponse(items=items, total=total, offset=offset, limit=limit)
