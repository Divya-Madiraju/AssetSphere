"""Digital inspection checklist templates, scheduling, execution, and corrective actions."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.inspection import (
    CorrectiveActionResponse,
    CorrectiveActionUpdate,
    InspectionComplianceSummary,
    InspectionCreate,
    InspectionExecuteRequest,
    InspectionResponse,
    InspectionTemplateCreate,
    InspectionTemplateResponse,
)
from app.services.inspection_service import (
    create_template,
    execute_inspection,
    get_inspection_compliance_summary,
    list_corrective_actions,
    list_inspections,
    list_templates,
    schedule_inspection,
    update_corrective_action,
)

router = APIRouter(prefix="/inspections", tags=["Inspections"])


@router.get("/compliance", response_model=InspectionComplianceSummary)
def compliance_summary(
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_READ)),
    db: Session = Depends(get_db),
) -> InspectionComplianceSummary:
    """Return inspection pass/compliance rate and open corrective action metrics."""
    return get_inspection_compliance_summary(db, organization_id=ctx.organization_id)


@router.get("/templates", response_model=list[InspectionTemplateResponse])
def get_templates(
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_READ)),
    db: Session = Depends(get_db),
) -> list[InspectionTemplateResponse]:
    """List digital inspection checklist templates."""
    return [
        InspectionTemplateResponse.model_validate(t)
        for t in list_templates(db, organization_id=ctx.organization_id)
    ]


@router.post(
    "/templates",
    response_model=InspectionTemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_template(
    payload: InspectionTemplateCreate,
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_WRITE)),
    db: Session = Depends(get_db),
) -> InspectionTemplateResponse:
    """Create a digital inspection checklist template."""
    tpl = create_template(db, organization_id=ctx.organization_id, payload=payload)
    return InspectionTemplateResponse.model_validate(tpl)


@router.get("", response_model=PaginatedResponse[InspectionResponse])
def get_inspections(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    outcome: str | None = None,
    asset_id: uuid.UUID | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[InspectionResponse]:
    """List scheduled and completed asset inspections."""
    items, total = list_inspections(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
        outcome=outcome,
        asset_id=asset_id,
    )
    return PaginatedResponse(
        items=[InspectionResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("", response_model=InspectionResponse, status_code=status.HTTP_201_CREATED)
def post_inspection(
    payload: InspectionCreate,
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_WRITE)),
    db: Session = Depends(get_db),
) -> InspectionResponse:
    """Schedule a digital inspection for an asset."""
    insp = schedule_inspection(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return InspectionResponse.model_validate(insp)


@router.post("/{inspection_id}/execute", response_model=InspectionResponse)
def post_execute_inspection(
    inspection_id: uuid.UUID,
    payload: InspectionExecuteRequest,
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_EXECUTE)),
    db: Session = Depends(get_db),
) -> InspectionResponse:
    """Submit completed checklist items, score results, and trigger corrective actions."""
    insp = execute_inspection(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        inspection_id=inspection_id,
        payload=payload,
    )
    return InspectionResponse.model_validate(insp)


@router.get("/corrective-actions", response_model=PaginatedResponse[CorrectiveActionResponse])
def get_corrective_actions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CorrectiveActionResponse]:
    """List inspection corrective actions."""
    items, total = list_corrective_actions(
        db,
        organization_id=ctx.organization_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[CorrectiveActionResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.patch("/corrective-actions/{action_id}", response_model=CorrectiveActionResponse)
def patch_corrective_action(
    action_id: uuid.UUID,
    payload: CorrectiveActionUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.INSPECTIONS_WRITE)),
    db: Session = Depends(get_db),
) -> CorrectiveActionResponse:
    """Update corrective action status or assignee."""
    action = update_corrective_action(
        db,
        organization_id=ctx.organization_id,
        action_id=action_id,
        payload=payload,
    )
    return CorrectiveActionResponse.model_validate(action)
