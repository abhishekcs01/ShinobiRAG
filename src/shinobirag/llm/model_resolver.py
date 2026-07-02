"""Ollama model auto-detection with priority-based fallback."""

from __future__ import annotations

import httpx

from shinobirag.core.config import Settings
from shinobirag.core.logging import get_logger

logger = get_logger(__name__)

MODEL_PRIORITY = [
    "qwen3:14b",
    "qwen2.5:14b-instruct",
    "gemma3:12b",
    "llama3.1:8b",
    "qwen2.5:7b",
]


class OllamaModelResolver:
    """Resolve the best available Ollama model from installed tags."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._resolved_model: str | None = None
        self._reachable: bool | None = None
        self._installed: list[str] = []

    def _fetch_installed_models(self) -> list[str]:
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(f"{self._settings.ollama_base_url.rstrip('/')}/api/tags")
                response.raise_for_status()
                data = response.json()
            models = [m.get("name", "") for m in data.get("models", [])]
            self._reachable = True
            self._installed = [m for m in models if m]
            return self._installed
        except httpx.HTTPError as exc:
            logger.warning("Ollama unreachable at %s: %s", self._settings.ollama_base_url, exc)
            self._reachable = False
            self._installed = []
            return []

    @staticmethod
    def _matches(installed: str, preferred: str) -> bool:
        installed_base = installed.split(":")[0]
        preferred_base = preferred.split(":")[0]
        return installed == preferred or installed.startswith(f"{preferred}:") or (
            installed_base == preferred_base and preferred in installed
        )

    def resolve(self) -> str:
        """Return the resolved model name, using override or priority fallback."""
        if self._resolved_model is not None:
            return self._resolved_model

        installed = self._fetch_installed_models()
        override = self._settings.ollama_model.strip()

        if override:
            if installed and not any(self._matches(m, override) for m in installed):
                logger.warning(
                    "OLLAMA_MODEL override '%s' not found in installed models: %s",
                    override,
                    installed,
                )
            self._resolved_model = override
            logger.info("Using OLLAMA_MODEL override: %s", override)
            return override

        for preferred in MODEL_PRIORITY:
            for model in installed:
                if self._matches(model, preferred):
                    self._resolved_model = model
                    logger.info("Auto-selected Ollama model: %s", model)
                    return model

        fallback = MODEL_PRIORITY[-1]
        self._resolved_model = fallback
        logger.warning(
            "No preferred model found among %s; falling back to %s",
            installed,
            fallback,
        )
        return fallback

    @property
    def is_reachable(self) -> bool:
        if self._reachable is None:
            self._fetch_installed_models()
        return bool(self._reachable)

    @property
    def installed_models(self) -> list[str]:
        if not self._installed:
            self._fetch_installed_models()
        return self._installed

    def reset(self) -> None:
        """Clear cached resolution (for tests)."""
        self._resolved_model = None
        self._reachable = None
        self._installed = []
