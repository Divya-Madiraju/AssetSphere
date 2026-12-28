"""Enterprise Role-Based Access Control (RBAC) roles and granular permissions."""

from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    """Eight enterprise roles supported across AssetSphere."""

    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    ASSET_MANAGER = "asset_manager"
    FINANCE_MANAGER = "finance_manager"
    PROCUREMENT_OFFICER = "procurement_officer"
    MAINTENANCE_TECHNICIAN = "maintenance_technician"
    INSPECTOR = "inspector"
    VIEWER = "viewer"


class Permission(StrEnum):
    """Granular resource:action permission strings."""

    ORGS_MANAGE = "orgs:manage"
    ORG_SETTINGS = "org:settings"
    USERS_READ = "users:read"
    USERS_MANAGE = "users:manage"
    STRUCTURE_READ = "structure:read"
    STRUCTURE_WRITE = "structure:write"

    ASSETS_READ = "assets:read"
    ASSETS_WRITE = "assets:write"
    ASSETS_TRANSFER = "assets:transfer"
    ASSETS_DISPOSE = "assets:dispose"
    ASSETS_IMPORT = "assets:import"

    MAINTENANCE_READ = "maintenance:read"
    MAINTENANCE_WRITE = "maintenance:write"
    MAINTENANCE_COMPLETE = "maintenance:complete"

    PROCUREMENT_READ = "procurement:read"
    PROCUREMENT_WRITE = "procurement:write"
    PROCUREMENT_APPROVE = "procurement:approve"

    FINANCE_READ = "finance:read"
    FINANCE_WRITE = "finance:write"

    WARRANTIES_READ = "warranties:read"
    WARRANTIES_WRITE = "warranties:write"

    INSPECTIONS_READ = "inspections:read"
    INSPECTIONS_WRITE = "inspections:write"
    INSPECTIONS_EXECUTE = "inspections:execute"

    ANALYTICS_READ = "analytics:read"
    REPORTS_EXPORT = "reports:export"
    AUDIT_READ = "audit:read"
    NOTIFICATIONS_READ = "notifications:read"
    FILES_READ = "files:read"
    FILES_WRITE = "files:write"


_ALL_PERMISSIONS: frozenset[Permission] = frozenset(Permission)
_TENANT_ADMIN_PERMISSIONS: frozenset[Permission] = _ALL_PERMISSIONS - {Permission.ORGS_MANAGE}

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.SUPER_ADMIN: _ALL_PERMISSIONS,
    Role.ORG_ADMIN: _TENANT_ADMIN_PERMISSIONS,
    Role.ASSET_MANAGER: frozenset(
        {
            Permission.USERS_READ,
            Permission.STRUCTURE_READ,
            Permission.STRUCTURE_WRITE,
            Permission.ASSETS_READ,
            Permission.ASSETS_WRITE,
            Permission.ASSETS_TRANSFER,
            Permission.ASSETS_DISPOSE,
            Permission.ASSETS_IMPORT,
            Permission.MAINTENANCE_READ,
            Permission.MAINTENANCE_WRITE,
            Permission.PROCUREMENT_READ,
            Permission.PROCUREMENT_WRITE,
            Permission.FINANCE_READ,
            Permission.WARRANTIES_READ,
            Permission.WARRANTIES_WRITE,
            Permission.INSPECTIONS_READ,
            Permission.INSPECTIONS_WRITE,
            Permission.ANALYTICS_READ,
            Permission.REPORTS_EXPORT,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
            Permission.FILES_WRITE,
        }
    ),
    Role.FINANCE_MANAGER: frozenset(
        {
            Permission.STRUCTURE_READ,
            Permission.ASSETS_READ,
            Permission.ASSETS_DISPOSE,
            Permission.MAINTENANCE_READ,
            Permission.PROCUREMENT_READ,
            Permission.PROCUREMENT_APPROVE,
            Permission.FINANCE_READ,
            Permission.FINANCE_WRITE,
            Permission.WARRANTIES_READ,
            Permission.ANALYTICS_READ,
            Permission.REPORTS_EXPORT,
            Permission.AUDIT_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
            Permission.FILES_WRITE,
        }
    ),
    Role.PROCUREMENT_OFFICER: frozenset(
        {
            Permission.STRUCTURE_READ,
            Permission.ASSETS_READ,
            Permission.ASSETS_WRITE,
            Permission.PROCUREMENT_READ,
            Permission.PROCUREMENT_WRITE,
            Permission.FINANCE_READ,
            Permission.WARRANTIES_READ,
            Permission.WARRANTIES_WRITE,
            Permission.ANALYTICS_READ,
            Permission.REPORTS_EXPORT,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
            Permission.FILES_WRITE,
        }
    ),
    Role.MAINTENANCE_TECHNICIAN: frozenset(
        {
            Permission.STRUCTURE_READ,
            Permission.ASSETS_READ,
            Permission.MAINTENANCE_READ,
            Permission.MAINTENANCE_WRITE,
            Permission.MAINTENANCE_COMPLETE,
            Permission.WARRANTIES_READ,
            Permission.INSPECTIONS_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
            Permission.FILES_WRITE,
        }
    ),
    Role.INSPECTOR: frozenset(
        {
            Permission.STRUCTURE_READ,
            Permission.ASSETS_READ,
            Permission.MAINTENANCE_READ,
            Permission.MAINTENANCE_WRITE,
            Permission.INSPECTIONS_READ,
            Permission.INSPECTIONS_WRITE,
            Permission.INSPECTIONS_EXECUTE,
            Permission.WARRANTIES_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
            Permission.FILES_WRITE,
        }
    ),
    Role.VIEWER: frozenset(
        {
            Permission.STRUCTURE_READ,
            Permission.ASSETS_READ,
            Permission.MAINTENANCE_READ,
            Permission.PROCUREMENT_READ,
            Permission.FINANCE_READ,
            Permission.WARRANTIES_READ,
            Permission.INSPECTIONS_READ,
            Permission.ANALYTICS_READ,
            Permission.NOTIFICATIONS_READ,
            Permission.FILES_READ,
        }
    ),
}

ROLE_DESCRIPTIONS: dict[Role, str] = {
    Role.SUPER_ADMIN: "Platform-wide administrator across all tenant organizations.",
    Role.ORG_ADMIN: "Full administrative control within the assigned organization.",
    Role.ASSET_MANAGER: "Manages asset registration, transfers, bulk imports, and lifecycles.",
    Role.FINANCE_MANAGER: "Manages depreciation, disposals, budgets, and procurement approvals.",
    Role.PROCUREMENT_OFFICER: "Manages vendors, requisitions, purchase orders, and receipts.",
    Role.MAINTENANCE_TECHNICIAN: "Executes work orders, logs service repairs, and tracks downtime.",
    Role.INSPECTOR: "Conducts digital asset inspections and tracks corrective actions.",
    Role.VIEWER: "Read-only observer across organizational asset portfolios and dashboards.",
}


@dataclass(frozen=True)
class RoleDefinition:
    """Serializable metadata describing a role and its permissions."""

    role: str
    label: str
    description: str
    permissions: list[str]


def get_role_permissions(role: str | Role) -> frozenset[Permission]:
    """Return granted Permission set for a given role name or enum."""
    try:
        role_enum = role if isinstance(role, Role) else Role(role)
    except ValueError:
        return frozenset()
    return ROLE_PERMISSIONS.get(role_enum, frozenset())


def has_permission(role: str | Role, permission: Permission) -> bool:
    """Return True if the role grants the specified permission."""
    return permission in get_role_permissions(role)


def list_role_definitions() -> list[RoleDefinition]:
    """Return ordered metadata for all eight enterprise roles."""
    return [
        RoleDefinition(
            role=role.value,
            label=role.value.replace("_", " ").title(),
            description=ROLE_DESCRIPTIONS[role],
            permissions=sorted(perm.value for perm in ROLE_PERMISSIONS[role]),
        )
        for role in Role
    ]
