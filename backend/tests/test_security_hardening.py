"""Security hardening tests covering HTTP headers, JWT rotation replay, and upload guards."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.seed import DEMO_PASSWORD, seed_enterprise_data


def _login(client: TestClient, email: str, password: str = DEMO_PASSWORD) -> dict[str, Any]:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return dict(res.json())


def test_security_response_headers_and_auth_enforcement(
    client: TestClient,
) -> None:
    """Protected routes reject unauthenticated calls and attach hardened security headers."""
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert health.headers.get("Cache-Control") == "no-store"

    assert client.get("/api/v1/assets").status_code == 401
    assert client.get("/api/v1/finance/summary").status_code == 401


def test_refresh_token_reuse_revokes_entire_family(
    client: TestClient,
    db_session: Session,
) -> None:
    """Replaying a rotated refresh token immediately revokes its descendant session family."""
    seed_enterprise_data(db_session)
    login_data = _login(client, "admin@apex.example.com")
    tokens_1 = login_data["tokens"]

    # First legitimate rotation issues tokens_2
    r1 = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_1["refresh_token"]},
    )
    assert r1.status_code == 200
    tokens_2 = r1.json()["tokens"]
    assert tokens_2["refresh_token"] != tokens_1["refresh_token"]

    # Attacker replays already-consumed tokens_1 -> rejected (401)
    replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_1["refresh_token"]},
    )
    assert replay.status_code == 401

    # Because replay was detected, tokens_2 in the same family is also revoked
    victim_retry = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens_2["refresh_token"]},
    )
    assert victim_retry.status_code == 401


def test_password_change_revokes_prior_refresh_tokens(
    client: TestClient,
    db_session: Session,
) -> None:
    """Changing password invalidates previously minted refresh tokens."""
    seed_enterprise_data(db_session)
    login_data = _login(client, "assets@apex.example.com")
    tokens = login_data["tokens"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    changed = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": DEMO_PASSWORD,
            "new_password": "NewStrongPassword#2026",
        },
    )
    assert changed.status_code == 200

    stale_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert stale_refresh.status_code == 401


def test_file_upload_sanitizes_traversal_and_blocks_disallowed_extensions(
    client: TestClient,
    db_session: Session,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upload pipeline strips path traversal sequences and rejects executable extensions."""
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        seed_enterprise_data(db_session)
        login_data = _login(client, "admin@apex.example.com")
        tokens = login_data["tokens"]
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        # Reject .exe extension
        bad = client.post(
            "/api/v1/files",
            headers=headers,
            data={"entity_type": "asset", "entity_id": "ast-1", "category": "document"},
            files={"file": ("payload.exe", b"MZ-fake", "application/octet-stream")},
        )
        assert bad.status_code in {400, 422}

        # Path traversal characters sanitized inside safe tenant directory
        good = client.post(
            "/api/v1/files",
            headers=headers,
            data={"entity_type": "asset", "entity_id": "ast-1", "category": "invoice"},
            files={"file": ("../../etc/invoice.pdf", b"%PDF-1.4\n%", "application/pdf")},
        )
        assert good.status_code == 201
        payload = good.json()
        assert ".." not in payload["original_filename"]
        assert payload["original_filename"].endswith("invoice.pdf")
    finally:
        get_settings.cache_clear()
