"""Unit tests for HTML enricher."""

from shinobirag.pipeline.cleaning.enrichers.html_enricher import (
    enrich_from_html,
    extract_infobox,
    format_infobox_summary,
)

SAMPLE_HTML = """
<aside class="portable-infobox">
  <div class="pi-item">
    <div class="pi-data-label">Name</div>
    <div class="pi-data-value">Jiraiya</div>
  </div>
  <div class="pi-item">
    <div class="pi-data-label">Alias</div>
    <div class="pi-data-value">Pervy Sage, Ero Sennin</div>
  </div>
  <div class="pi-item">
    <div class="pi-data-label">Affiliation</div>
    <div class="pi-data-value">Konohagakure</div>
  </div>
</aside>
<h2>Background</h2>
<p>Jiraiya was one of the Legendary Sannin trained by the Third Hokage.</p>
"""


def test_extract_infobox():
    fields = extract_infobox(SAMPLE_HTML)
    assert "name" in fields
    assert fields["name"] == "Jiraiya"


def test_format_infobox_summary():
    fields = {"name": "Jiraiya", "alias": "Pervy Sage"}
    summary = format_infobox_summary(fields)
    assert "Jiraiya" in summary


def test_enrich_from_html():
    fields, sections = enrich_from_html(SAMPLE_HTML)
    assert fields
    assert any("Background" in s for s in sections)
