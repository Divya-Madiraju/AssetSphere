"""Tests verifying hardened HTTP security response headers on API endpoints."""

from fastapi.testclient import TestClient


def test_security_headers_attached_to_api_responses(client: TestClient) -> None:
    """API responses include nosniff, X-Frame-Options, Referrer-Policy, and no-store."""
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert res.headers["Cache-Control"] == "no-store"
