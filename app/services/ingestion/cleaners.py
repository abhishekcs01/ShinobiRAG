"""Text cleaning and normalization for wiki content."""

import re

from bs4 import BeautifulSoup

WIKI_NOISE_PATTERNS = [
    re.compile(r"\{\{[^}]+\}\}", re.DOTALL),
    re.compile(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]"),
    re.compile(r"'''+?(.+?)'''+?", re.DOTALL),
    re.compile(r"''(.+?)''", re.DOTALL),
    re.compile(r"<ref[^>]*>.*?</ref>", re.DOTALL | re.IGNORECASE),
    re.compile(r"<ref[^>]*/>", re.IGNORECASE),
    re.compile(r"<!--.*?-->", re.DOTALL),
    re.compile(r"\{\|.*?\|\}", re.DOTALL),
    re.compile(r"^=+\s*(.+?)\s*=+\s*$", re.MULTILINE),
]


def strip_html(text: str) -> str:
    """Remove HTML tags from text."""
    if BeautifulSoup is not None:
        return BeautifulSoup(text, "lxml").get_text(separator=" ", strip=True)
    return re.sub(r"<[^>]+>", " ", text)


def clean_wikitext(text: str) -> str:
    """Convert raw wikitext/HTML to plain readable text."""
    text = strip_html(text)
    for pattern in WIKI_NOISE_PATTERNS:
        if "]]" in pattern.pattern or "'''" in pattern.pattern or "''" in pattern.pattern:
            text = pattern.sub(r"\1", text)
        elif "=+" in pattern.pattern:
            text = pattern.sub(r"\1\n", text)
        else:
            text = pattern.sub(" ", text)

    text = re.sub(r"[#*;:]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_whitespace(text: str) -> str:
    """Collapse whitespace and strip."""
    return re.sub(r"\s+", " ", text).strip()


def sanitize_text(text: str) -> str:
    """Full clean pipeline for document content."""
    cleaned = clean_wikitext(text)
    return normalize_whitespace(cleaned).strip()


def normalize_title(title: str) -> str:
    """Normalize document title for deduplication."""
    return re.sub(r"\s+", " ", title.strip().lower())
