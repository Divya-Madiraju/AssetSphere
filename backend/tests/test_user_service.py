"""Unit tests for tenant-scoped user CRUD, privilege guards, and dashboard preferences."""

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.rbac import Role
from app.models import Organization
from app.schemas.user import DashboardPreferenceUpdate, UserCreate, UserUpdate
from app.services.user_service import (
    create_user,
    get_dashboard_preference,
    list_users,
    update_dashboard_preference,
    update_user,
)


def test_user_lifecycle_and_privilege_escalation_guards(db_session: Session) -> None:
    """User creation/updates respect tenant isolation and prohibit privilege escalation."""
    org_a = Organization(name="Org A", slug="org-a")
    org_b = Organization(name="Org B", slug="org-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    mgr = create_user(
        db_session,
        organization_id=org_a.id,
        actor_role=Role.ORG_ADMIN,
        payload=UserCreate(
            email="mgr@orga.example.com",
            full_name="Maya Manager",
            password="StrongPassword!123",
            role=Role.ASSET_MANAGER,
        ),
    )
    assert mgr.role == "asset_manager"

    with pytest.raises(ForbiddenError):
        create_user(
            db_session,
            organization_id=org_a.id,
            actor_role=Role.ORG_ADMIN,
            payload=UserCreate(
                email="root@orga.example.com",
                full_name="Fake Root",
                password="StrongPassword!123",
                role=Role.SUPER_ADMIN,
            ),
        )

    # Cannot deactivate self
    with pytest.raises(ForbiddenError):
        update_user(
            db_session,
            organization_id=org_a.id,
            actor_user_id=mgr.id,
            actor_role=Role.ORG_ADMIN,
            user_id=mgr.id,
            payload=UserUpdate(is_active=False),
        )

    # Cross-tenant user update returns NotFoundError
    with pytest.raises(NotFoundError):
        update_user(
            db_session,
            organization_id=org_b.id,
            actor_user_id=mgr.id,
            actor_role=Role.ORG_ADMIN,
            user_id=mgr.id,
            payload=UserUpdate(full_name="Hacked"),
        )

    users, total = list_users(db_session, organization_id=org_a.id, search="maya")
    assert total == 1
    assert users[0].id == mgr.id

    pref = get_dashboard_preference(db_session, organization_id=org_a.id, user_id=mgr.id)
    assert pref.default_theme == "light"
    updated_pref = update_dashboard_preference(
        db_session,
        organization_id=org_a.id,
        user_id=mgr.id,
        payload=DashboardPreferenceUpdate(
            layout_config={"widgets": ["kpi_summary"]},
            default_theme="dark",
        ),
    )
    assert updated_pref.default_theme == "dark"
    assert updated_pref.layout_config["widgets"] == ["kpi_summary"]
