"""Integration tests for API endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from shinobirag.api.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "ShinobiRAG"


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "llm_provider" in data
    assert "index_ready" in data
    assert "resolved_llm_model" in data
    assert "ollama_reachable" in data


@pytest.mark.asyncio
async def test_kb_stats(client):
    response = await client.get("/api/v1/kb/stats")
    assert response.status_code == 200
    data = response.json()
    assert "chunk_count" in data
    assert "index_ready" in data


@pytest.mark.asyncio
async def test_sources_without_index(client):
    response = await client.get("/api/v1/sources")
    assert response.status_code == 200
    data = response.json()
    assert "chunk_count" in data


@pytest.mark.asyncio
async def test_documents_list(client):
    response = await client.get("/api/v1/documents")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert isinstance(data["items"], list)
