"""Multi-tenant dependency injection, RBAC enforcement, and IDOR protection."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import cast

from fastapi import Depends, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.rbac import Permission, Role, get_role_permissions
from app.core.security import TokenValidationError, decode_token
from app.models.organization import Organization
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


@dataclass(frozen=True)
class TenantContext:
    """Verified actor and tenant scope for the current request."""

    user: User
    organization_id: uuid.UUID
    role: Role
    permissions: frozenset[Permission]

    def has(self, permission: Permission) -> bool:
        """Return True if actor has the requested permission."""
        return permission in self.permissions


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate Bearer JWT access token and return active User."""
    try:
        claims = decode_token(token, expected_type="access")
        user_id = uuid.UUID(str(claims["sub"]))
        token_org_id = uuid.UUID(str(claims["org_id"]))
    except (TokenValidationError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired authentication credentials") from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive or does not exist")
    if user.organization_id != token_org_id:
        raise UnauthorizedError("Token tenant mismatch")

    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise ForbiddenError("Organization is inactive")

    return user


def get_tenant_context(
    current_user: User = Depends(get_current_user),
    x_organization_id: str | None = Header(default=None, alias="X-Organization-ID"),
    db: Session = Depends(get_db),
) -> TenantContext:
    """Resolve effective tenant context; only super_admin may switch tenant header."""
    try:
        role = Role(current_user.role)
    except ValueError as exc:
        raise ForbiddenError("Account has an unrecognized role") from exc

    effective_org_id = current_user.organization_id
    if x_organization_id:
        if role != Role.SUPER_ADMIN:
            raise ForbiddenError("Cross-tenant organization switching is restricted")
        try:
            target_org_id = uuid.UUID(x_organization_id)
        except ValueError as exc:
            raise ForbiddenError("Invalid X-Organization-ID header") from exc
        target_org = db.get(Organization, target_org_id)
        if target_org is None or not target_org.is_active:
            raise NotFoundError("Target organization not found or inactive")
        effective_org_id = target_org_id

    return TenantContext(
        user=current_user,
        organization_id=effective_org_id,
        role=role,
        permissions=get_role_permissions(role),
    )


def require_permission(permission: Permission) -> Callable[[TenantContext], TenantContext]:
    """Dependency factory verifying actor possesses a specific granular permission."""

    def _dependency(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if not ctx.has(permission):
            raise ForbiddenError(f"Missing required permission: {permission.value}")
        return ctx

    return _dependency


def require_any_permission(
    *permissions: Permission,
) -> Callable[[TenantContext], TenantContext]:
    """Dependency factory verifying actor possesses at least one listed permission."""

    def _dependency(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if not any(ctx.has(perm) for perm in permissions):
            names = ", ".join(perm.value for perm in permissions)
            raise ForbiddenError(f"Missing required permission (one of: {names})")
        return ctx

    return _dependency


def require_roles(*roles: Role) -> Callable[[TenantContext], TenantContext]:
    """Dependency factory restricting endpoint access to explicit roles."""

    allowed = frozenset(roles)

    def _dependency(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if ctx.role not in allowed:
            raise ForbiddenError("Role is not authorized for this action")
        return ctx

    return _dependency


def get_scoped_record[ModelT](
    db: Session,
    model: type[ModelT],
    record_id: uuid.UUID,
    organization_id: uuid.UUID,
    *,
    resource_name: str = "Resource",
) -> ModelT:
    """Fetch an entity strictly scoped by id and organization_id to prevent IDOR/BOLA."""
    stmt = select(model).where(
        model.id == record_id,  # type: ignore[attr-defined]
        model.organization_id == organization_id,  # type: ignore[attr-defined]
    )
    record = db.scalars(stmt).first()
    if record is None:
        raise NotFoundError(f"{resource_name} not found")
    return cast(ModelT, record)
