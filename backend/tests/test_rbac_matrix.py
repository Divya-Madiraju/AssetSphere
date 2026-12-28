"""HTTP RBAC matrix enforcement tests across all 8 enterprise roles."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rbac import Role
from app.core.security import create_access_token
from app.models import Organization, User
from app.seed import seed_enterprise_data


def _auth_header_for_role(db_session: Session, role: Role) -> dict[str, str]:
    org = db_session.query(Organization).filter_by(slug="apex-manufacturing").one()
    user = (
        db_session.query(User)
        .filter_by(organization_id=org.id, role=role.value)
        .one()
    )
    token = create_access_token(user_id=user.id, organization_id=org.id, role=user.role)
    return {"Authorization": f"Bearer {token}"}


def test_rbac_matrix_across_all_eight_roles(
    client: TestClient,
    db_session: Session,
) -> None:
    """Every role is strictly constrained to its authorized module endpoints."""
    seed_enterprise_data(db_session)

    h_super = _auth_header_for_role(db_session, Role.SUPER_ADMIN)
    h_org = _auth_header_for_role(db_session, Role.ORG_ADMIN)
    h_asset = _auth_header_for_role(db_session, Role.ASSET_MANAGER)
    h_fin = _auth_header_for_role(db_session, Role.FINANCE_MANAGER)
    h_proc = _auth_header_for_role(db_session, Role.PROCUREMENT_OFFICER)
    h_tech = _auth_header_for_role(db_session, Role.MAINTENANCE_TECHNICIAN)
    h_insp = _auth_header_for_role(db_session, Role.INSPECTOR)
    h_view = _auth_header_for_role(db_session, Role.VIEWER)

    # Organization management: Super Admin only
    assert client.get("/api/v1/organizations", headers=h_super).status_code == 200
    assert client.get("/api/v1/organizations", headers=h_org).status_code == 403

    # User management: Org Admin allowed, Asset Manager read-only, Viewer forbidden
    assert client.get("/api/v1/users", headers=h_asset).status_code == 200
    assert client.get("/api/v1/users", headers=h_view).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            headers=h_asset,
            json={
                "email": "blocked@apex.example.com",
                "full_name": "Blocked User",
                "password": "StrongPassword!123",
                "role": "viewer",
            },
        ).status_code
        == 403
    )

    # Asset creation: Asset Manager & Procurement allowed; Viewer, Tech, Inspector forbidden
    asset_payload = {"name": "RBAC Check Scanner", "purchase_cost": "500.00"}
    assert client.post("/api/v1/assets", headers=h_asset, json=asset_payload).status_code == 201
    assert client.post("/api/v1/assets", headers=h_view, json=asset_payload).status_code == 403
    assert client.post("/api/v1/assets", headers=h_tech, json=asset_payload).status_code == 403
    assert client.post("/api/v1/assets", headers=h_insp, json=asset_payload).status_code == 403

    # Procurement approval: Finance Manager & Org Admin allowed; Procurement Officer forbidden
    reqs = client.get("/api/v1/procurement/requisitions", headers=h_proc).json()["items"]
    req_id = reqs[0]["id"]
    assert (
        client.post(
            f"/api/v1/procurement/requisitions/{req_id}/decide",
            headers=h_proc,
            json={"decision": "approve"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/procurement/requisitions/{req_id}/decide",
            headers=h_fin,
            json={"decision": "approve"},
        ).status_code
        == 200
    )

    # Finance depreciation posting: Finance Manager allowed; Asset Manager forbidden
    assert (
        client.post(
            "/api/v1/finance/depreciation-runs",
            headers=h_asset,
            json={"through_date": "2026-06-01"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/finance/depreciation-runs",
            headers=h_fin,
            json={"through_date": "2026-06-01"},
        ).status_code
        == 200
    )

    # Reports export & Audit logs: Viewer forbidden on both
    assert client.get("/api/v1/reports/assets?format=csv", headers=h_view).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=h_view).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=h_fin).status_code == 200
