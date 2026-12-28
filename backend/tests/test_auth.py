"""End-to-end API tests for auth registration, login, refresh rotation, and RBAC metadata."""

from fastapi.testclient import TestClient


def test_auth_full_http_lifecycle(client: TestClient) -> None:
    """Register org+admin, inspect /me and /roles, rotate tokens, detect reuse, and logout."""
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Vanguard Aerospace",
            "organization_slug": "vanguard-aero",
            "currency": "USD",
            "full_name": "Elena Vance",
            "email": "elena@vanguard.example.com",
            "password": "StrongPassword!2026",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    access = reg_data["tokens"]["access_token"]
    refresh_1 = reg_data["tokens"]["refresh_token"]
    assert reg_data["user"]["role"] == "org_admin"

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me_res.status_code == 200
    assert me_res.json()["organization_slug"] == "vanguard-aero"

    roles_res = client.get("/api/v1/auth/roles", headers={"Authorization": f"Bearer {access}"})
    assert roles_res.status_code == 200
    assert len(roles_res.json()) == 8

    # Login endpoint
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "elena@vanguard.example.com", "password": "StrongPassword!2026"},
    )
    assert login_res.status_code == 200
    login_refresh_1 = login_res.json()["tokens"]["refresh_token"]

    # Rotate refresh token
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_refresh_1},
    )
    assert refresh_res.status_code == 200
    login_refresh_2 = refresh_res.json()["tokens"]["refresh_token"]
    assert login_refresh_2 != login_refresh_1

    # Reusing already rotated token must fail and revoke family
    reuse_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_refresh_1},
    )
    assert reuse_res.status_code == 401

    revoked_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_refresh_2},
    )
    assert revoked_res.status_code == 401

    # Change password & verify login with new password
    cp_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access}"},
        json={
            "current_password": "StrongPassword!2026",
            "new_password": "EvenStronger!2027",
        },
    )
    assert cp_res.status_code == 200

    # Original registration refresh token must also be revoked by password change
    old_session_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_1},
    )
    assert old_session_res.status_code == 401

    relogin_res = client.post(
        "/api/v1/auth/login",
        json={"email": "elena@vanguard.example.com", "password": "EvenStronger!2027"},
    )
    assert relogin_res.status_code == 200

    new_access = relogin_res.json()["tokens"]["access_token"]
    new_refresh = relogin_res.json()["tokens"]["refresh_token"]
    logout_res = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_access}"},
        json={"refresh_token": new_refresh},
    )
    assert logout_res.status_code == 200
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code
        == 401
    )
