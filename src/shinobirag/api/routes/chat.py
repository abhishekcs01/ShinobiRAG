"""Chat API routes with SSE streaming."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from shinobirag.api.deps import MemoryDep, OrchestratorDep
from shinobirag.domain.schemas.chat import (
    ChatMetadata,
    ChatRequest,
    RetrievalDiagnosticsResponse,
    SourceAttribution,
)
from shinobirag.retrieval.orchestrator import RAGOrchestrator
from shinobirag.storage.memory.sqlite_store import SQLiteConversationStore

router = APIRouter(tags=["chat"])


async def _sse_stream(
    request: ChatRequest,
    orchestrator: RAGOrchestrator,
    memory: SQLiteConversationStore,
) -> AsyncIterator[str]:
    session_id = memory.ensure_session(request.session_id)

    yield f"event: session\ndata: {json.dumps({'session_id': session_id})}\n\n"

    async for token, result in orchestrator.chat_stream(
        query=request.message,
        session_id=session_id,
        final_k=request.top_k,
        temperature=request.temperature,
    ):
        if token:
            yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"

        if result is not None:
            diag = result.diagnostics
            metadata = ChatMetadata(
                session_id=session_id,
                confidence=result.confidence,
                confidence_level=result.confidence_level,
                latency_ms=result.latency_ms,
                refused=result.refused,
                sources=[
                    SourceAttribution(
                        chunk_id=s.chunk_id,
                        title=s.metadata.title,
                        score=s.score,
                        url=s.metadata.url,
                        excerpt=s.text[:300],
                        category=s.metadata.category.value,
                    )
                    for s in result.sources
                ],
                diagnostics=RetrievalDiagnosticsResponse(
                    normalized_query=diag.normalized_query,
                    recall_count=diag.recall_count,
                    dedup_removed=diag.dedup_removed,
                    reranker_used=diag.reranker_used,
                    final_count=diag.final_count,
                    retrieval_latency_ms=diag.latency_ms,
                    scores=diag.scores,
                ),
            )
            yield f"event: metadata\ndata: {metadata.model_dump_json()}\n\n"

    yield "event: done\ndata: {}\n\n"


@router.post("/chat")
async def chat(
    request: ChatRequest,
    orchestrator: RAGOrchestrator = OrchestratorDep,
    memory: SQLiteConversationStore = MemoryDep,
) -> StreamingResponse:
    """Stream a RAG-powered chat response via Server-Sent Events."""
    return StreamingResponse(
        _sse_stream(request, orchestrator, memory),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
