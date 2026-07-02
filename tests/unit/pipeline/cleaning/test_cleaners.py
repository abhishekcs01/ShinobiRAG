"""Unit tests for text cleaners."""

from shinobirag.pipeline.cleaning.cleaners import clean_wikitext, normalize_title, sanitize_text


def test_clean_wikitext_removes_markup():
    raw = "'''Naruto''' is a [[shinobi]] from {{Konoha}}."
    cleaned = clean_wikitext(raw)
    assert "Naruto" in cleaned
    assert "[[" not in cleaned
    assert "{{" not in cleaned


def test_sanitize_text():
    html = "<p>Itachi <b>Uchiha</b> was an ANBU captain.</p>"
    result = sanitize_text(html)
    assert "Itachi" in result
    assert "<" not in result


def test_normalize_title():
    assert normalize_title("  Itachi Uchiha  ") == "itachi uchiha"
