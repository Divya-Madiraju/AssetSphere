"""Unit tests for RBAC role definitions and granular permission matrix."""

from app.core.rbac import (
    Permission,
    Role,
    get_role_permissions,
    has_permission,
    list_role_definitions,
)


def test_all_eight_enterprise_roles_exist() -> None:
    """Exactly eight expected enterprise roles are configured."""
    expected = {
        "super_admin",
        "org_admin",
        "asset_manager",
        "finance_manager",
        "procurement_officer",
        "maintenance_technician",
        "inspector",
        "viewer",
    }
    assert {role.value for role in Role} == expected
    assert len(list_role_definitions()) == 8


def test_super_admin_and_org_admin_boundaries() -> None:
    """Super admin can manage organizations while org admin is scoped inside one tenant."""
    assert has_permission(Role.SUPER_ADMIN, Permission.ORGS_MANAGE)
    assert not has_permission(Role.ORG_ADMIN, Permission.ORGS_MANAGE)
    assert has_permission(Role.ORG_ADMIN, Permission.USERS_MANAGE)
    assert has_permission(Role.ORG_ADMIN, Permission.ORG_SETTINGS)


def test_role_separation_of_duties() -> None:
    """Operational roles have appropriate least-privilege boundaries."""
    assert has_permission(Role.PROCUREMENT_OFFICER, Permission.PROCUREMENT_WRITE)
    assert not has_permission(Role.PROCUREMENT_OFFICER, Permission.PROCUREMENT_APPROVE)
    assert has_permission(Role.FINANCE_MANAGER, Permission.PROCUREMENT_APPROVE)
    assert has_permission(Role.FINANCE_MANAGER, Permission.FINANCE_WRITE)

    assert has_permission(Role.MAINTENANCE_TECHNICIAN, Permission.MAINTENANCE_COMPLETE)
    assert not has_permission(Role.MAINTENANCE_TECHNICIAN, Permission.ASSETS_DISPOSE)

    assert has_permission(Role.INSPECTOR, Permission.INSPECTIONS_EXECUTE)
    assert not has_permission(Role.INSPECTOR, Permission.FINANCE_WRITE)

    viewer_perms = get_role_permissions(Role.VIEWER)
    assert Permission.ASSETS_READ in viewer_perms
    assert Permission.ASSETS_WRITE not in viewer_perms
    assert Permission.REPORTS_EXPORT not in viewer_perms
    assert get_role_permissions("unknown_role") == frozenset()
