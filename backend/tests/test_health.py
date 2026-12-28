"""Integration tests for FastAPI application bootstrap and health probes."""

from fastapi.testclient import TestClient


def test_root_and_api_liveness_health(client: TestClient) -> None:
    """Both root /health and /api/v1/health respond 200 with metadata and request ID."""
    root_res = client.get("/health")
    assert root_res.status_code == 200
    assert root_res.json()["status"] == "ok"
    assert "X-Request-ID" in root_res.headers

    v1_res = client.get("/api/v1/health")
    assert v1_res.status_code == 200
    assert v1_res.json()["service"] == "AssetSphere"


def test_database_readiness_health(client: TestClient) -> None:
    """Readiness probe verifies database SELECT 1 connectivity."""
    res = client.get("/api/v1/health/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready", "database": "connected"}


def test_openapi_docs_accessible(client: TestClient) -> None:
    """OpenAPI schema endpoint returns valid FastAPI specification."""
    res = client.get("/api/v1/openapi.json")
    assert res.status_code == 200
    assert res.json()["info"]["title"].startswith("AssetSphere")
