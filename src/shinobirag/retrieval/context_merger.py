"""Merge adjacent chunks from the same document for context assembly."""

from __future__ import annotations

from shinobirag.domain.models.document import RetrievedChunk


class ContextMerger:
    """Merge adjacent chunks from the same document."""

    def merge(self, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        if len(chunks) <= 1:
            return chunks

        by_doc: dict[str, list[RetrievedChunk]] = {}
        for chunk in chunks:
            by_doc.setdefault(chunk.document_id, []).append(chunk)

        merged: list[RetrievedChunk] = []
        for doc_chunks in by_doc.values():
            doc_chunks.sort(key=lambda c: c.chunk_index)
            i = 0
            while i < len(doc_chunks):
                current = doc_chunks[i]
                j = i + 1
                while j < len(doc_chunks) and doc_chunks[j].chunk_index == doc_chunks[j - 1].chunk_index + 1:
                    next_chunk = doc_chunks[j]
                    combined_text = f"{current.text}\n\n{next_chunk.text}"
                    current = current.model_copy(
                        update={
                            "text": combined_text,
                            "score": max(current.score, next_chunk.score),
                        }
                    )
                    j += 1
                merged.append(current)
                i = j

        merged.sort(key=lambda c: c.score, reverse=True)
        return merged
