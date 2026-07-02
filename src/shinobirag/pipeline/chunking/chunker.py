"""Semantic document chunking with paragraph/sentence awareness."""

from __future__ import annotations

import re

from shinobirag.core.config import Settings
from shinobirag.domain.models.document import Chunk, Document

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


class TextChunker:
    """Split documents into overlapping chunks while preserving metadata."""

    def __init__(self, settings: Settings) -> None:
        self._chunk_size = settings.chunk_size
        self._chunk_overlap = settings.chunk_overlap

    def chunk_document(self, document: Document) -> list[Chunk]:
        """Split a single document into semantic chunks."""
        text = document.content
        if len(text) <= self._chunk_size:
            return [
                Chunk(
                    document_id=document.document_id,
                    text=text,
                    chunk_index=0,
                    metadata=document.metadata,
                )
            ]

        segments = self._split_segments(text)
        chunks: list[Chunk] = []
        current_parts: list[str] = []
        current_len = 0
        index = 0

        for segment in segments:
            seg_len = len(segment) + (2 if current_parts else 0)
            if current_len + seg_len > self._chunk_size and current_parts:
                chunk_text = "\n\n".join(current_parts).strip()
                if chunk_text:
                    chunks.append(
                        Chunk(
                            document_id=document.document_id,
                            text=chunk_text,
                            chunk_index=index,
                            metadata=document.metadata.model_copy(deep=True),
                        )
                    )
                    index += 1
                current_parts = self._overlap_tail(current_parts)
                current_len = sum(len(p) for p in current_parts) + max(0, len(current_parts) - 1) * 2

            current_parts.append(segment)
            current_len += seg_len

        if current_parts:
            chunk_text = "\n\n".join(current_parts).strip()
            if chunk_text:
                chunks.append(
                    Chunk(
                        document_id=document.document_id,
                        text=chunk_text,
                        chunk_index=index,
                        metadata=document.metadata.model_copy(deep=True),
                    )
                )

        return self._dedup_chunks(chunks)

    def chunk_documents(self, documents: list[Document]) -> list[Chunk]:
        """Chunk multiple documents."""
        all_chunks: list[Chunk] = []
        for doc in documents:
            all_chunks.extend(self.chunk_document(doc))
        return all_chunks

    def _split_segments(self, text: str) -> list[str]:
        """Split on paragraphs, then sentences for long paragraphs."""
        paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
        segments: list[str] = []
        for para in paragraphs:
            if len(para) <= self._chunk_size:
                segments.append(para)
            else:
                sentences = SENTENCE_SPLIT.split(para)
                buf = ""
                for sentence in sentences:
                    if len(buf) + len(sentence) + 1 <= self._chunk_size:
                        buf = f"{buf} {sentence}".strip() if buf else sentence
                    else:
                        if buf:
                            segments.append(buf)
                        buf = sentence
                if buf:
                    segments.append(buf)
        return segments

    def _overlap_tail(self, parts: list[str]) -> list[str]:
        """Keep trailing content for overlap."""
        if not parts:
            return []
        combined = "\n\n".join(parts)
        if len(combined) <= self._chunk_overlap:
            return parts[-1:]
        tail = combined[-self._chunk_overlap :]
        return [tail.strip()]

    def _dedup_chunks(self, chunks: list[Chunk]) -> list[Chunk]:
        """Remove near-duplicate chunks within a document."""
        if len(chunks) <= 1:
            return chunks
        unique: list[Chunk] = []
        seen_texts: set[str] = set()
        for chunk in chunks:
            normalized = chunk.text[:200].lower()
            if normalized in seen_texts:
                continue
            seen_texts.add(normalized)
            unique.append(chunk)
        return unique
