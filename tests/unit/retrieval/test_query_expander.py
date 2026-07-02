"""Unit tests for query expander."""

from shinobirag.retrieval.query_expander import QueryExpander


def test_expand_pervy_sage():
    expander = QueryExpander()
    queries = expander.expand("Tell me about Pervy Sage")
    assert "Tell me about Pervy Sage" in queries
    assert "Jiraiya" in queries
    assert len(queries) <= 4


def test_expand_includes_related():
    expander = QueryExpander()
    queries = expander.expand("Who is Jiraiya?")
    assert any("Naruto" in q or "Sannin" in q for q in queries)


def test_expanded_terms():
    expander = QueryExpander()
    terms = expander.expanded_terms("Who is Kyubi?")
    assert "kurama" in terms.lower() or "Kyubi" in terms
