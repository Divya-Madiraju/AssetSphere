"""Organization management and tenant settings API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, get_tenant_context, require_permission
from app.schemas.organization import OrganizationCreate, OrganizationResponse, OrganizationUpdate
from app.services.audit_service import record_audit_log
from app.services.organization_service import (
    create_organization,
    get_organization,
    list_organizations,
    update_organization,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("", response_model=PaginatedResponse[OrganizationResponse])
def list_orgs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    search: str | None = None,
    _ctx: TenantContext = Depends(require_permission(Permission.ORGS_MANAGE)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OrganizationResponse]:
    """List all tenant organizations (Super Admin only)."""
    items, total = list_organizations(db, page=page, page_size=page_size, search=search)
    return PaginatedResponse(
        items=[OrganizationResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_org(
    payload: OrganizationCreate,
    ctx: TenantContext = Depends(require_permission(Permission.ORGS_MANAGE)),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    """Provision a new tenant organization (Super Admin only)."""
    org = create_organization(db, payload)
    record_audit_log(
        db,
        organization_id=org.id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="organization.created",
        entity_type="organization",
        entity_id=str(org.id),
        summary=f"Created organization {org.name} ({org.slug})",
    )
    db.commit()
    return OrganizationResponse.model_validate(org)


@router.get("/current", response_model=OrganizationResponse)
def get_current_org(
    ctx: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    """Fetch settings for the active organization."""
    org = get_organization(db, ctx.organization_id)
    return OrganizationResponse.model_validate(org)


@router.patch("/current", response_model=OrganizationResponse)
def update_current_org(
    payload: OrganizationUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.ORG_SETTINGS)),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    """Update active organization settings."""
    org = update_organization(db, ctx.organization_id, payload)
    record_audit_log(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="organization.updated",
        entity_type="organization",
        entity_id=str(org.id),
        summary=f"Updated settings for {org.name}",
        changes=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    return OrganizationResponse.model_validate(org)


@router.patch("/{organization_id}", response_model=OrganizationResponse)
def update_org_by_id(
    organization_id: uuid.UUID,
    payload: OrganizationUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.ORGS_MANAGE)),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    """Update any organization by UUID (Super Admin only)."""
    org = update_organization(db, organization_id, payload)
    record_audit_log(
        db,
        organization_id=org.id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        action="organization.updated",
        entity_type="organization",
        entity_id=str(org.id),
        summary=f"Super Admin updated organization {org.name}",
    )
    db.commit()
    return OrganizationResponse.model_validate(org)
