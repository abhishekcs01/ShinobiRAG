"""Merge wikitext and HTML-enriched content."""

from __future__ import annotations

import re

from shinobirag.pipeline.cleaning.enrichers.html_enricher import format_infobox_summary


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def deduplicate_paragraphs(paragraphs: list[str], threshold: float = 0.9) -> list[str]:
    """Remove near-duplicate paragraphs."""
    unique: list[str] = []
    token_sets: list[set[str]] = []
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        tokens = _tokenize(para)
        if any(_jaccard(tokens, seen) >= threshold for seen in token_sets):
            continue
        unique.append(para)
        token_sets.append(tokens)
    return unique


def merge_content(
    wikitext_clean: str,
    infobox_fields: dict[str, str],
    section_summaries: list[str],
) -> str:
    """Merge cleaned wikitext with HTML enrichment."""
    parts: list[str] = [wikitext_clean]

    infobox_summary = format_infobox_summary(infobox_fields)
    if infobox_summary:
        parts.append(f"\n\n[Infobox] {infobox_summary}")

    if section_summaries:
        extra = deduplicate_paragraphs(section_summaries)
        if extra:
            parts.append("\n\n" + "\n\n".join(extra))

    merged = "\n\n".join(p.strip() for p in parts if p.strip())
    return deduplicate_merged_text(merged)


def deduplicate_merged_text(text: str, threshold: float = 0.9) -> str:
    """Deduplicate paragraphs in merged document text."""
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    return "\n\n".join(deduplicate_paragraphs(paragraphs, threshold))
