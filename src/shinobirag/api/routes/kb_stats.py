"""Knowledge base statistics endpoint."""

import json
from collections import Counter

from fastapi import APIRouter

from shinobirag.api.deps import SettingsDep, VectorStoreDep
from shinobirag.core.config import Settings
from shinobirag.core.exceptions import IndexNotFoundError
from shinobirag.domain.schemas.kb_stats import KBStatsResponse
from shinobirag.llm.factory import get_model_resolver
from shinobirag.storage.vector.faiss_store import FaissVectorStore

router = APIRouter(tags=["kb"])


def _load_validation_summary(settings: Settings) -> dict:
    path = settings.validation_report_path
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


@router.get("/kb/stats", response_model=KBStatsResponse)
async def kb_stats(
    settings: Settings = SettingsDep,
    store: FaissVectorStore = VectorStoreDep,
) -> KBStatsResponse:
    """Return knowledge base statistics for the UI sidebar."""
    resolver = get_model_resolver()

    if not settings.index_exists:
        return KBStatsResponse(
            index_ready=False,
            embedding_model=settings.embedding_model,
            resolved_llm_model=resolver.resolve(),
        )

    try:
        store.ensure_loaded()
    except IndexNotFoundError:
        return KBStatsResponse(
            index_ready=False,
            embedding_model=settings.embedding_model,
            resolved_llm_model=resolver.resolve(),
        )

    records = store.list_metadata()
    categories: Counter[str] = Counter()
    for record in records:
        meta = record.get("metadata", {})
        cat = meta.get("category", "general")
        if isinstance(cat, dict):
            cat = cat.get("value", "general")
        categories[str(cat)] += 1

    validation = _load_validation_summary(settings)

    return KBStatsResponse(
        index_ready=True,
        chunk_count=store.chunk_count,
        embedding_model=settings.embedding_model,
        resolved_llm_model=resolver.resolve(),
        categories=dict(categories),
        document_sources=store.unique_values("source"),
        validation_coverage=validation.get("coverage"),
        missing_entities_count=validation.get("missing_count"),
        characters_indexed=validation.get("characters_indexed"),
        jutsu_indexed=validation.get("jutsu_indexed"),
    )
