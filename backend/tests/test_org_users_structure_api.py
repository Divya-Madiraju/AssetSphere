"""Integration tests for organization, user management, and structure endpoints."""

from fastapi.testclient import TestClient


def test_org_users_and_structure_crud_api(client: TestClient) -> None:
    """Org Admin can configure org settings, manage users, and create structure."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Meridian Corp",
            "organization_slug": "meridian-corp",
            "currency": "USD",
            "full_name": "Pat Admin",
            "email": "pat@meridian.example.com",
            "password": "StrongPassword!123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Update current org settings
    org_res = client.patch(
        "/api/v1/organizations/current",
        headers=headers,
        json={"currency": "CAD", "timezone": "America/Toronto"},
    )
    assert org_res.status_code == 200
    assert org_res.json()["currency"] == "CAD"

    # Org Admin cannot list all orgs (Super Admin only)
    assert client.get("/api/v1/organizations", headers=headers).status_code == 403

    # Create user & update dashboard preference
    user_res = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "tech@meridian.example.com",
            "full_name": "Riley Tech",
            "password": "StrongPassword!123",
            "role": "maintenance_technician",
        },
    )
    assert user_res.status_code == 201
    assert user_res.json()["role"] == "maintenance_technician"

    pref_res = client.put(
        "/api/v1/users/me/dashboard-preferences",
        headers=headers,
        json={"layout_config": {"widgets": ["kpi_summary"]}, "default_theme": "dark"},
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["default_theme"] == "dark"

    # Structure CRUD
    dept = client.post(
        "/api/v1/departments",
        headers=headers,
        json={"name": "Facilities", "code": "FAC", "cost_center": "CC-01"},
    )
    assert dept.status_code == 201
    loc = client.post(
        "/api/v1/locations",
        headers=headers,
        json={"name": "Plant North", "code": "PLT-N", "city": "Detroit"},
    )
    assert loc.status_code == 201
    cat = client.post(
        "/api/v1/categories",
        headers=headers,
        json={
            "name": "HVAC",
            "code": "HVAC",
            "default_depreciation_method": "straight_line",
            "default_useful_life_months": 120,
        },
    )
    assert cat.status_code == 201

    assert client.get("/api/v1/departments", headers=headers).json()["total"] == 1
    assert client.get("/api/v1/locations", headers=headers).json()["total"] == 1
    assert client.get("/api/v1/categories", headers=headers).json()["total"] == 1
