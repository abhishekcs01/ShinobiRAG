"""Extract structured data from rendered wiki HTML."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from shinobirag.core.logging import get_logger

logger = get_logger(__name__)

INFOBOX_FIELD_MAP = {
    "name": "name",
    "english": "english_name",
    "alias": "aliases",
    "aliases": "aliases",
    "affiliation": "village",
    "village": "village",
    "clan": "clan",
    "classification": "classification",
    "nature": "nature",
    "rank": "rank",
    "status": "status",
    "jutsu": "jutsu",
    "kekkei genkai": "kekkei_genkai",
}


def extract_infobox(html: str) -> dict[str, str]:
    """Parse infobox table fields from rendered wiki HTML."""
    if not html.strip():
        return {}

    soup = BeautifulSoup(html, "lxml")
    infobox = soup.find("aside", class_=re.compile(r"portable-infobox", re.I))
    if infobox is None:
        infobox = soup.find("table", class_=re.compile(r"infobox", re.I))
    if infobox is None:
        return {}

    fields: dict[str, str] = {}
    for row in infobox.find_all(["tr", "div"], class_=re.compile(r"pi-item|infobox", re.I)):
        label_el = row.find(class_=re.compile(r"pi-data-label|infobox-label", re.I))
        value_el = row.find(class_=re.compile(r"pi-data-value|infobox-data", re.I))
        if label_el and value_el:
            label = label_el.get_text(" ", strip=True).lower().rstrip(":")
            value = value_el.get_text(" ", strip=True)
            if label and value:
                fields[label] = value

    if not fields:
        for th in infobox.find_all("th"):
            td = th.find_next_sibling("td")
            if td:
                label = th.get_text(" ", strip=True).lower().rstrip(":")
                value = td.get_text(" ", strip=True)
                if label and value:
                    fields[label] = value

    return fields


def extract_section_summaries(html: str, max_sections: int = 8) -> list[str]:
    """Extract heading + first paragraph pairs from wiki HTML."""
    if not html.strip():
        return []

    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(["nav", "table", "aside", "script", "style"]):
        tag.decompose()

    summaries: list[str] = []
    headings = soup.find_all(["h2", "h3"])
    for heading in headings[:max_sections]:
        title = heading.get_text(" ", strip=True)
        if not title or title.lower() in ("navigation", "references", "external links"):
            continue
        paragraph = heading.find_next_sibling("p")
        if paragraph:
            text = paragraph.get_text(" ", strip=True)
            if len(text) > 40:
                summaries.append(f"{title}: {text}")

    return summaries


def format_infobox_summary(fields: dict[str, str]) -> str:
    """Format infobox fields as a compact summary block."""
    if not fields:
        return ""

    parts: list[str] = []
    for label, key in INFOBOX_FIELD_MAP.items():
        for field_label, value in fields.items():
            if label in field_label and value:
                parts.append(f"{key.replace('_', ' ').title()}: {value}")
                break

    if not parts:
        for label, value in list(fields.items())[:6]:
            parts.append(f"{label.title()}: {value}")

    return " | ".join(parts)


def enrich_from_html(html: str) -> tuple[dict[str, str], list[str]]:
    """Return infobox fields and section summaries from HTML."""
    fields = extract_infobox(html)
    sections = extract_section_summaries(html)
    return fields, sections
