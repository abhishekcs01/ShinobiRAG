"""Health check endpoint."""

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.core.config import Settings
from app.schemas.health import HealthResponse
from app.services.llm.factory import get_model_resolver

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = SettingsDep) -> HealthResponse:
    """Return service liveness and component status."""
    resolver = get_model_resolver()
    resolved = resolver.resolve()

    return HealthResponse(
        status="ok",
        version=settings.app_version,
        environment=settings.app_env,
        llm_provider="ollama",
        llm_model=settings.ollama_model or "auto",
        resolved_llm_model=resolved,
        ollama_reachable=resolver.is_reachable,
        index_ready=settings.index_exists,
        embedding_model=settings.embedding_model,
        reranker_enabled=settings.enable_reranker,
    )
