"""Financial depreciation schedules, posting runs, and asset disposal endpoints."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.finance import (
    AssetDisposalResponse,
    AssetDisposeRequest,
    DepreciationEntryResponse,
    DepreciationSchedulePointResponse,
    DisposalPreviewResponse,
    FinancePortfolioSummary,
    RunDepreciationRequest,
    RunDepreciationResponse,
)
from app.services.finance_service import (
    dispose_asset,
    get_asset_depreciation_schedule,
    get_finance_summary,
    list_depreciation_entries,
    list_disposals,
    preview_asset_disposal,
    run_depreciation_posting,
)

router = APIRouter(prefix="/finance", tags=["Finance & Depreciation"])


@router.get("/summary", response_model=FinancePortfolioSummary)
def finance_summary(
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_READ)),
    db: Session = Depends(get_db),
) -> FinancePortfolioSummary:
    """Return portfolio valuation, accumulated depreciation, and disposal metrics."""
    return get_finance_summary(db, organization_id=ctx.organization_id)


@router.get(
    "/assets/{asset_id}/schedule",
    response_model=list[DepreciationSchedulePointResponse],
)
def asset_depreciation_schedule(
    asset_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_READ)),
    db: Session = Depends(get_db),
) -> list[DepreciationSchedulePointResponse]:
    """Generate period-by-period straight-line or declining-balance schedule."""
    return get_asset_depreciation_schedule(
        db,
        organization_id=ctx.organization_id,
        asset_id=asset_id,
    )


@router.get("/depreciation-entries", response_model=PaginatedResponse[DepreciationEntryResponse])
def get_depreciation_entries(
    asset_id: uuid.UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DepreciationEntryResponse]:
    """List posted depreciation ledger entries."""
    items, total = list_depreciation_entries(
        db,
        organization_id=ctx.organization_id,
        asset_id=asset_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[DepreciationEntryResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("/depreciation-runs", response_model=RunDepreciationResponse)
def post_depreciation_run(
    payload: RunDepreciationRequest,
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_WRITE)),
    db: Session = Depends(get_db),
) -> RunDepreciationResponse:
    """Post all unposted depreciation periods through target date."""
    return run_depreciation_posting(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        through_date=payload.through_date,
    )


@router.get("/assets/{asset_id}/disposal-preview", response_model=DisposalPreviewResponse)
def disposal_preview(
    asset_id: uuid.UUID,
    proceeds: Decimal = Query(default=Decimal("0.00"), ge=0),
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_READ)),
    db: Session = Depends(get_db),
) -> DisposalPreviewResponse:
    """Preview net book value and gain/loss before disposing an asset."""
    return preview_asset_disposal(
        db,
        organization_id=ctx.organization_id,
        asset_id=asset_id,
        proceeds=proceeds,
    )


@router.post(
    "/assets/{asset_id}/dispose",
    response_model=AssetDisposalResponse,
    status_code=status.HTTP_201_CREATED,
)
def execute_disposal(
    asset_id: uuid.UUID,
    payload: AssetDisposeRequest,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_DISPOSE)),
    db: Session = Depends(get_db),
) -> AssetDisposalResponse:
    """Record financial asset disposal and update book value."""
    disposal = dispose_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        payload=payload,
    )
    return AssetDisposalResponse.model_validate(disposal)


@router.get("/disposals", response_model=PaginatedResponse[AssetDisposalResponse])
def get_disposals(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AssetDisposalResponse]:
    """List recorded asset disposals and gain/loss totals."""
    items, total = list_disposals(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[AssetDisposalResponse.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )
