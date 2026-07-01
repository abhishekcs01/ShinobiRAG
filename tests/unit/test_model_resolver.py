"""Unit tests for Ollama model resolver."""

from unittest.mock import MagicMock, patch

from app.core.config import Settings
from app.services.llm.model_resolver import OllamaModelResolver


def _resolver() -> OllamaModelResolver:
    settings = Settings(ollama_model="", ollama_base_url="http://localhost:11434")
    return OllamaModelResolver(settings)


@patch("app.services.llm.model_resolver.httpx.Client")
def test_priority_selection(mock_client_cls):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "models": [
            {"name": "qwen2.5:7b"},
            {"name": "gemma3:12b"},
        ]
    }
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_cls.return_value = mock_client

    resolver = _resolver()
    assert resolver.resolve() == "gemma3:12b"


@patch("app.services.llm.model_resolver.httpx.Client")
def test_override_when_set(mock_client_cls):
    mock_response = MagicMock()
    mock_response.json.return_value = {"models": [{"name": "qwen2.5:7b"}]}
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_cls.return_value = mock_client

    settings = Settings(ollama_model="custom-model:latest")
    resolver = OllamaModelResolver(settings)
    assert resolver.resolve() == "custom-model:latest"


@patch("app.services.llm.model_resolver.httpx.Client")
def test_fallback_when_none_installed(mock_client_cls):
    mock_response = MagicMock()
    mock_response.json.return_value = {"models": []}
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_cls.return_value = mock_client

    resolver = _resolver()
    assert resolver.resolve() == "qwen2.5:7b"
