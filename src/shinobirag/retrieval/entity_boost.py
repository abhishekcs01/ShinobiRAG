"""Boost retrieval scores when query targets a known entity title."""

from __future__ import annotations

import re
import unicodedata

from shinobirag.domain.models.document import RetrievedChunk

ENTITY_PATTERNS = (
    r"who is (.+?)\??$",
    r"what is (.+?)\??$",
    r"what are (.+?)\??$",
    r"tell me about (.+?)\??$",
    r"explain (.+?)\??$",
    r"describe (.+?)\??$",
    r"give me (?:info|information) (?:on|about) (.+?)\??$",
)

EXACT_TITLE_BOOST = 5.0
PARTIAL_TITLE_BOOST = 1.5
TOKEN_OVERLAP_BOOST = 0.75


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _tokenize(text: str) -> set[str]:
    return set(_normalize(text).split())


def extract_query_entity(query: str) -> str | None:
    """Extract the subject entity from common question forms."""
    stripped = query.strip()
    if not stripped:
        return None

    for pattern in ENTITY_PATTERNS:
        match = re.search(pattern, stripped, flags=re.IGNORECASE)
        if match:
            entity = match.group(1).strip()
            entity = re.sub(r"^(the|a|an)\s+", "", entity, flags=re.IGNORECASE)
            if entity:
                return entity
    return None


def _title_match_boost(entity: str, chunk: RetrievedChunk) -> float:
    entity_norm = _normalize(entity)
    title_norm = _normalize(chunk.metadata.title)
    if not entity_norm or not title_norm:
        return 0.0

    if entity_norm == title_norm:
        return EXACT_TITLE_BOOST

    entity_tokens = _tokenize(entity)
    title_tokens = _tokenize(chunk.metadata.title)
    if entity_tokens and entity_tokens <= title_tokens:
        return PARTIAL_TITLE_BOOST

    alias_tokens = set()
    for alias in chunk.metadata.aliases:
        alias_tokens |= _tokenize(alias)
    if entity_tokens and entity_tokens <= alias_tokens:
        return PARTIAL_TITLE_BOOST

    overlap = len(entity_tokens & title_tokens)
    if overlap >= 2 or (len(entity_tokens) == 1 and overlap == 1):
        return TOKEN_OVERLAP_BOOST

    if entity_norm in title_norm or title_norm in entity_norm:
        return TOKEN_OVERLAP_BOOST

    return 0.0


def apply_entity_boost(
    query: str,
    chunks: list[RetrievedChunk],
) -> list[RetrievedChunk]:
    """Re-rank chunks with boosts for title/alias matches to the queried entity."""
    entity = extract_query_entity(query)
    if not entity or not chunks:
        return chunks

    boosted = [
        chunk.model_copy(update={"score": chunk.score + _title_match_boost(entity, chunk)})
        for chunk in chunks
    ]
    return sorted(boosted, key=lambda c: c.score, reverse=True)
