"""Query normalization with Naruto alias expansion."""

from __future__ import annotations

import re

from shinobirag.core.logging import get_logger
from shinobirag.knowledge.aliases.resolver import AliasResolver

logger = get_logger(__name__)


class QueryNormalizer:
    """Expand Naruto aliases and normalize queries for retrieval."""

    def __init__(self, resolver: AliasResolver | None = None) -> None:
        self._resolver = resolver or AliasResolver()

    def normalize(self, query: str) -> str:
        """Return query with alias expansions appended for better retrieval."""
        stripped = query.strip()
        if not stripped:
            return stripped

        canonicals = self._resolver.find_in_text(stripped)
        lower_query = stripped.lower()

        if canonicals and any(c.lower() in lower_query for c in canonicals):
            return stripped

        expansions: list[str] = []
        for canonical in canonicals:
            if canonical.lower() not in lower_query:
                expansions.append(canonical)
            for alias in self._resolver.get_aliases(canonical):
                if alias.lower() not in lower_query and alias not in expansions:
                    expansions.append(alias)

        if canonicals and canonicals[0].lower() in lower_query:
            expansions = [e for e in expansions if e.lower() not in lower_query]

        if expansions:
            unique = list(dict.fromkeys(expansions))
            return f"{stripped} ({'; '.join(unique)})"

        return stripped

    def normalize_whitespace(self, query: str) -> str:
        """Collapse repeated whitespace."""
        return re.sub(r"\s+", " ", query.strip())
