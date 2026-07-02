"""Multi-query expansion using entity graph."""

from __future__ import annotations

import re

from shinobirag.knowledge.aliases.resolver import AliasResolver

MAX_EXPANDED_QUERIES = 4


class QueryExpander:
    """Generate expanded queries for multi-query retrieval."""

    def __init__(self, resolver: AliasResolver | None = None, max_queries: int = MAX_EXPANDED_QUERIES) -> None:
        self._resolver = resolver or AliasResolver()
        self._max_queries = max_queries

    def expand(self, query: str) -> list[str]:
        """Return deduplicated query variants for retrieval."""
        stripped = query.strip()
        if not stripped:
            return [stripped]

        queries: list[str] = [stripped]
        canonicals = self._resolver.find_in_text(stripped)

        for canonical in canonicals:
            if canonical not in queries:
                queries.append(canonical)
            substituted = self._substitute_canonical(stripped, canonical)
            if substituted and substituted not in queries:
                queries.append(substituted)
            for related in self._resolver.get_related(canonical):
                if related not in queries:
                    queries.append(related)
                if len(queries) >= self._max_queries:
                    break
            if len(queries) >= self._max_queries:
                break

        return queries[: self._max_queries]

    def expanded_terms(self, query: str) -> str:
        """Return query augmented with expanded terms for BM25."""
        expanded = self.expand(query)
        unique_terms: list[str] = []
        seen: set[str] = set()
        for q in expanded:
            for term in q.split():
                lower = term.lower()
                if lower not in seen:
                    seen.add(lower)
                    unique_terms.append(term)
        return " ".join(unique_terms)

    def _substitute_canonical(self, query: str, canonical: str) -> str | None:
        """Replace matched alias in query with canonical name."""
        for alias in [canonical] + self._resolver.get_aliases(canonical):
            pattern = rf"\b{re.escape(alias)}\b"
            if re.search(pattern, query, flags=re.IGNORECASE):
                return re.sub(pattern, canonical, query, count=1, flags=re.IGNORECASE)
        return None
