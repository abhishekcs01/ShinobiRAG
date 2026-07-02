"""Unit tests for query normalizer."""

from shinobirag.retrieval.query_normalizer import QueryNormalizer


def test_alias_expansion_naruto():
    normalizer = QueryNormalizer()
    result = normalizer.normalize("Tell me about Naruto")
    assert "Naruto Uzumaki" in result


def test_alias_expansion_kyubi():
    normalizer = QueryNormalizer()
    result = normalizer.normalize("Who is Kyubi?")
    assert "Kurama" in result


def test_alias_expansion_fourth_war():
    normalizer = QueryNormalizer()
    result = normalizer.normalize("What happened in the Fourth Ninja War?")
    assert "Fourth Great Ninja War" in result


def test_no_duplicate_expansion():
    normalizer = QueryNormalizer()
    result = normalizer.normalize("Tell me about Naruto Uzumaki")
    assert result == "Tell me about Naruto Uzumaki"


def test_ems_expansion():
    normalizer = QueryNormalizer()
    result = normalizer.normalize("What is EMS?")
    assert "Eternal Mangekyo Sharingan" in result
