"""Cross-tenant isolation and BOLA/IDOR security test suite across all modules."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rbac import Role
from app.core.security import create_access_token
from app.models import Asset, Organization, User
from app.seed import seed_enterprise_data


def test_strict_cross_tenant_isolation_across_endpoints(
    client: TestClient,
    db_session: Session,
) -> None:
    """Tenant B users cannot read, modify, or spoof Tenant A resources."""
    seed_enterprise_data(db_session)

    org_a = db_session.query(Organization).filter_by(slug="apex-manufacturing").one()
    org_b = db_session.query(Organization).filter_by(slug="vanguard-biolabs").one()
    user_b = db_session.query(User).filter_by(organization_id=org_b.id).one()

    token_b = create_access_token(
        user_id=user_b.id,
        organization_id=org_b.id,
        role=Role.ORG_ADMIN.value,
    )
    headers_b = {"Authorization": f"Bearer {token_b}"}

    asset_a = db_session.query(Asset).filter_by(organization_id=org_a.id).first()
    assert asset_a is not None

    # Tenant B cannot read, update, check out, or inspect Tenant A asset
    assert client.get(f"/api/v1/assets/{asset_a.id}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/assets/{asset_a.id}",
            headers=headers_b,
            json={"name": "Tampered"},
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/assets/{asset_a.id}/qr", headers=headers_b).status_code == 404
    assert (
        client.get(f"/api/v1/finance/assets/{asset_a.id}/schedule", headers=headers_b).status_code
        == 404
    )

    # Tenant B list queries never expose Tenant A records
    assets_b = client.get("/api/v1/assets", headers=headers_b).json()
    assert assets_b["total"] == 1
    assert assets_b["items"][0]["asset_tag"] == "VBL-2026-0001"

    assert client.get("/api/v1/maintenance/work-orders", headers=headers_b).json()["total"] == 0
    assert (
        client.get("/api/v1/procurement/requisitions", headers=headers_b).json()["total"] == 0
    )
    assert client.get("/api/v1/audit-logs", headers=headers_b).json()["total"] == 0

    # Tenant B Org Admin cannot spoof X-Organization-ID to access Tenant A
    spoof_headers = {
        "Authorization": f"Bearer {token_b}",
        "X-Organization-ID": str(org_a.id),
    }
    assert client.get("/api/v1/assets", headers=spoof_headers).status_code == 403
