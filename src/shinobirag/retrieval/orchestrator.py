"""RAG orchestration: retrieve, prompt, generate."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Literal

from shinobirag.core.config import Settings
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.llm.base import ChatMessage
from shinobirag.llm.factory import create_llm_provider
from shinobirag.retrieval.context_builder import SYSTEM_PROMPT, build_user_prompt
from shinobirag.retrieval.retriever import RetrievalDiagnostics, RetrieverService
from shinobirag.storage.memory.sqlite_store import SQLiteConversationStore

logger = get_logger(__name__)

ConfidenceLevel = Literal["High", "Medium", "Low"]

REFUSAL_MESSAGE = (
    "I don't have enough information in my knowledge base to answer that question. "
    "Try rephrasing or asking about Naruto characters, jutsu, villages, arcs, or organizations."
)


def score_to_confidence(score: float) -> ConfidenceLevel:
    """Map retrieval score to confidence label."""
    if score >= 0.65:
        return "High"
    if score >= 0.45:
        return "Medium"
    return "Low"


@dataclass
class RAGResult:
    """Result metadata from a RAG query."""

    sources: list[RetrievedChunk] = field(default_factory=list)
    confidence: float = 0.0
    confidence_level: ConfidenceLevel = "Low"
    latency_ms: float = 0.0
    refused: bool = False
    refusal_message: str = ""
    diagnostics: RetrievalDiagnostics = field(default_factory=RetrievalDiagnostics)


class RAGOrchestrator:
    """Coordinates retrieval, prompting, and LLM generation."""

    def __init__(
        self,
        settings: Settings,
        retriever: RetrieverService,
        memory_store: SQLiteConversationStore,
    ) -> None:
        self._settings = settings
        self._retriever = retriever
        self._memory = memory_store
        self._llm = create_llm_provider(settings)

    def retrieve(
        self,
        query: str,
        final_k: int | None = None,
    ) -> RAGResult:
        """Retrieve context and evaluate confidence."""
        start = time.perf_counter()
        chunks = self._retriever.retrieve(query, final_k=final_k)
        max_score = self._retriever.max_score(chunks)
        avg_score = sum(c.score for c in chunks) / len(chunks) if chunks else 0.0
        latency_ms = (time.perf_counter() - start) * 1000

        refused = max_score < self._settings.similarity_threshold
        confidence_level = score_to_confidence(max_score) if not refused else "Low"

        return RAGResult(
            sources=chunks,
            confidence=round(avg_score, 4),
            confidence_level=confidence_level,
            latency_ms=round(latency_ms, 2),
            refused=refused,
            refusal_message=REFUSAL_MESSAGE if refused else "",
            diagnostics=self._retriever.last_diagnostics,
        )

    def _build_messages(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        session_id: str,
    ) -> list[ChatMessage]:
        messages = [ChatMessage(role="system", content=SYSTEM_PROMPT)]

        history = self._memory.get_history(session_id, limit=self._settings.max_history_turns)
        messages.extend(history)

        messages.append(
            ChatMessage(role="user", content=build_user_prompt(query, chunks))
        )
        return messages

    async def chat_stream(
        self,
        query: str,
        session_id: str,
        final_k: int | None = None,
        temperature: float | None = None,
    ) -> AsyncIterator[tuple[str, RAGResult | None]]:
        """
        Stream chat response tokens.

        Yields (token, result) where result is only set on the final yield as metadata.
        """
        rag_result = self.retrieve(query, final_k=final_k)

        if rag_result.refused:
            yield rag_result.refusal_message, rag_result
            self._memory.add_message(session_id, "user", query)
            self._memory.add_message(session_id, "assistant", rag_result.refusal_message)
            return

        messages = self._build_messages(query, rag_result.sources, session_id)
        temp = temperature if temperature is not None else self._settings.temperature

        self._memory.add_message(session_id, "user", query)

        full_response: list[str] = []
        gen_start = time.perf_counter()

        async for token in self._llm.generate(
            messages,
            temperature=temp,
            max_tokens=self._settings.max_tokens,
            stream=True,
        ):
            full_response.append(token)
            yield token, None

        answer = "".join(full_response)
        rag_result.latency_ms = round(
            rag_result.latency_ms + (time.perf_counter() - gen_start) * 1000,
            2,
        )

        sources_data = [
            {
                "chunk_id": s.chunk_id,
                "title": s.metadata.title,
                "score": s.score,
                "url": s.metadata.url,
                "excerpt": s.text[:300],
                "category": s.metadata.category.value,
            }
            for s in rag_result.sources
        ]
        self._memory.add_message(session_id, "assistant", answer, sources=sources_data)

        yield "", rag_result
