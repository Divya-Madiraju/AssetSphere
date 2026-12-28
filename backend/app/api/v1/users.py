"""Tenant user management and dashboard customization API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, get_tenant_context, require_permission
from app.schemas.user import (
    DashboardPreferenceResponse,
    DashboardPreferenceUpdate,
    UserCreate,
    UserResponse,
    UserUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.user_service import (
    create_user,
    get_dashboard_preference,
    list_users,
    update_dashboard_preference,
    update_user,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=PaginatedResponse[UserResponse])
def list_org_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    search: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.USERS_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UserResponse]:
    """List users within the current organization."""
    items, total = list_users(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        role=role,
        is_active=is_active,
    )
    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_org_user(
    payload: UserCreate,
    ctx: TenantContext = Depends(require_permission(Permission.USERS_MANAGE)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new user in the current organization."""
    user = create_user(
        db,
        organization_id=ctx.organization_id,
        actor_role=ctx.role,
        payload=payload,
    )
    record_audit_log(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="user.created",
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Created user {user.email} with role {user.role}",
        changes={"email": user.email, "role": user.role},
    )
    db.commit()
    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
def update_org_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.USERS_MANAGE)),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update a user's profile, role, or activation state."""
    user = update_user(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role,
        user_id=user_id,
        payload=payload,
    )
    record_audit_log(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="user.updated",
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Updated user {user.email}",
        changes=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    return UserResponse.model_validate(user)


@router.get("/me/dashboard-preferences", response_model=DashboardPreferenceResponse)
def read_dashboard_preferences(
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> DashboardPreferenceResponse:
    """Fetch current user's customizable dashboard layout and theme."""
    pref = get_dashboard_preference(
        db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
    )
    return DashboardPreferenceResponse.model_validate(pref)


@router.put("/me/dashboard-preferences", response_model=DashboardPreferenceResponse)
def save_dashboard_preferences(
    payload: DashboardPreferenceUpdate,
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> DashboardPreferenceResponse:
    """Persist current user's dashboard layout and theme selection."""
    pref = update_dashboard_preference(
        db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        payload=payload,
    )
    return DashboardPreferenceResponse.model_validate(pref)
