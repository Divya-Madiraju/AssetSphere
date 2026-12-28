"""Tests for multi-tenant authentication dependencies and IDOR guards."""

import uuid

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.rbac import Permission, Role
from app.core.security import create_access_token, hash_password
from app.core.tenancy import TenantContext, get_scoped_record, require_permission
from app.models import Organization, User


def test_tenancy_auth_dependencies_and_idor_guard(
    db_session: Session,
) -> None:
    """RBAC dependency and cross-tenant header/record isolation enforce boundaries."""
    org_a = Organization(name="Org Alpha", slug="org-alpha")
    org_b = Organization(name="Org Beta", slug="org-beta")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    viewer_a = User(
        organization_id=org_a.id,
        email="viewer@alpha.test",
        full_name="Alpha Viewer",
        password_hash=hash_password("Pass1234!"),
        role=Role.VIEWER.value,
    )
    super_admin = User(
        organization_id=org_a.id,
        email="root@assetsphere.test",
        full_name="Super Admin",
        password_hash=hash_password("Pass1234!"),
        role=Role.SUPER_ADMIN.value,
    )
    user_b = User(
        organization_id=org_b.id,
        email="mgr@beta.test",
        full_name="Beta Manager",
        password_hash=hash_password("Pass1234!"),
        role=Role.ASSET_MANAGER.value,
    )
    db_session.add_all([viewer_a, super_admin, user_b])
    db_session.commit()

    app = FastAPI()
    register_exception_handlers(app)

    def _db_override() -> Session:
        return db_session

    app.dependency_overrides[get_db] = _db_override

    @app.get("/assets-write-check")
    def write_check(
        ctx: TenantContext = Depends(require_permission(Permission.ASSETS_WRITE)),
    ) -> dict[str, str]:
        return {"org": str(ctx.organization_id)}

    @app.get("/scoped-user/{target_id}")
    def read_scoped_user(
        target_id: uuid.UUID,
        ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    ) -> dict[str, str]:
        found = get_scoped_record(
            db_session,
            User,
            target_id,
            ctx.organization_id,
            resource_name="User",
        )
        return {"email": found.email}

    client = TestClient(app)
    viewer_token = create_access_token(
        user_id=viewer_a.id,
        organization_id=org_a.id,
        role=viewer_a.role,
    )
    admin_token = create_access_token(
        user_id=super_admin.id,
        organization_id=org_a.id,
        role=super_admin.role,
    )

    assert (
        client.get(
            "/assets-write-check",
            headers={"Authorization": f"Bearer {viewer_token}"},
        ).status_code
        == 403
    )

    assert (
        client.get(
            f"/scoped-user/{user_b.id}",
            headers={"Authorization": f"Bearer {viewer_token}"},
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/scoped-user/{user_b.id}",
            headers={
                "Authorization": f"Bearer {viewer_token}",
                "X-Organization-ID": str(org_b.id),
            },
        ).status_code
        == 403
    )

    switched = client.get(
        f"/scoped-user/{user_b.id}",
        headers={
            "Authorization": f"Bearer {admin_token}",
            "X-Organization-ID": str(org_b.id),
        },
    )
    assert switched.status_code == 200
    assert switched.json()["email"] == "mgr@beta.test"
