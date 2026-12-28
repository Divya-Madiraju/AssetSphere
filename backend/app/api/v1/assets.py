"""Asset management, operational workflows, bulk CSV import/export, and timeline endpoints."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.asset import (
    AssetAssignmentResponse,
    AssetCheckinRequest,
    AssetCheckoutRequest,
    AssetCreate,
    AssetLifecycleEventResponse,
    AssetResponse,
    AssetRetireRequest,
    AssetTransferRequest,
    AssetTransferResponse,
    AssetUpdate,
    BulkImportErrorItem,
    BulkImportResponse,
)
from app.services.asset_bulk_service import export_assets_csv, import_assets_csv
from app.services.asset_service import create_asset, get_asset, list_assets, update_asset
from app.services.asset_workflow_service import (
    checkin_asset,
    checkout_asset,
    get_asset_lifecycle_history,
    retire_asset,
    transfer_asset,
)

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("", response_model=PaginatedResponse[AssetResponse])
def list_org_assets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    condition: str | None = None,
    category_id: uuid.UUID | None = None,
    department_id: uuid.UUID | None = None,
    location_id: uuid.UUID | None = None,
    custodian_user_id: uuid.UUID | None = None,
    min_cost: Decimal | None = None,
    max_cost: Decimal | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AssetResponse]:
    """List assets with multi-criteria filtering, sorting, and pagination."""
    items, total = list_assets(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
        condition=condition,
        category_id=category_id,
        department_id=department_id,
        location_id=location_id,
        custodian_user_id=custodian_user_id,
        min_cost=min_cost,
        max_cost=max_cost,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return PaginatedResponse(
        items=[AssetResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def register_asset(
    payload: AssetCreate,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_WRITE)),
    db: Session = Depends(get_db),
) -> AssetResponse:
    """Register a new organizational asset."""
    asset = create_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return AssetResponse.model_validate(asset)


@router.get("/export/csv")
def export_csv(
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> Response:
    """Export tenant asset inventory as a CSV download."""
    payload = export_assets_csv(db, organization_id=ctx.organization_id)
    return Response(
        content=payload,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assets-export.csv"'},
    )


@router.post("/import/csv", response_model=BulkImportResponse)
async def import_csv(
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_IMPORT)),
    db: Session = Depends(get_db),
) -> BulkImportResponse:
    """Bulk import assets from an uploaded CSV spreadsheet."""
    raw = await file.read()
    summary = import_assets_csv(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        csv_bytes=raw,
    )
    return BulkImportResponse(
        created_count=summary.created_count,
        skipped_count=summary.skipped_count,
        created_tags=summary.created_tags,
        errors=[
            BulkImportErrorItem(
                row_number=err.row_number,
                asset_tag=err.asset_tag,
                error=err.error,
            )
            for err in summary.errors
        ],
    )


@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset_detail(
    asset_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> AssetResponse:
    """Fetch a single tenant-scoped asset profile."""
    asset = get_asset(db, organization_id=ctx.organization_id, asset_id=asset_id)
    return AssetResponse.model_validate(asset)


@router.patch("/{asset_id}", response_model=AssetResponse)
def patch_asset(
    asset_id: uuid.UUID,
    payload: AssetUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_WRITE)),
    db: Session = Depends(get_db),
) -> AssetResponse:
    """Update asset details."""
    asset = update_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        payload=payload,
    )
    return AssetResponse.model_validate(asset)


@router.post("/{asset_id}/checkout", response_model=AssetAssignmentResponse)
def checkout(
    asset_id: uuid.UUID,
    payload: AssetCheckoutRequest,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_TRANSFER)),
    db: Session = Depends(get_db),
) -> AssetAssignmentResponse:
    """Check out an asset to an employee custodian."""
    assignment = checkout_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        assignee_user_id=payload.user_id,
        due_date=payload.due_date,
        checkout_condition=payload.checkout_condition,
        notes=payload.notes,
    )
    return AssetAssignmentResponse.model_validate(assignment)


@router.post("/{asset_id}/checkin", response_model=AssetResponse)
def checkin(
    asset_id: uuid.UUID,
    payload: AssetCheckinRequest,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_TRANSFER)),
    db: Session = Depends(get_db),
) -> AssetResponse:
    """Check an assigned asset back into inventory."""
    asset = checkin_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        checkin_condition=payload.checkin_condition,
        location_id=payload.location_id,
        notes=payload.notes,
    )
    return AssetResponse.model_validate(asset)


@router.post("/{asset_id}/transfer", response_model=AssetTransferResponse)
def transfer(
    asset_id: uuid.UUID,
    payload: AssetTransferRequest,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_TRANSFER)),
    db: Session = Depends(get_db),
) -> AssetTransferResponse:
    """Relocate or reassign an asset across locations, departments, or custodians."""
    transfer_rec = transfer_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        to_location_id=payload.to_location_id,
        to_department_id=payload.to_department_id,
        to_user_id=payload.to_user_id,
        reason=payload.reason,
    )
    return AssetTransferResponse.model_validate(transfer_rec)


@router.post("/{asset_id}/retire", response_model=AssetResponse)
def retire(
    asset_id: uuid.UUID,
    payload: AssetRetireRequest,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_DISPOSE)),
    db: Session = Depends(get_db),
) -> AssetResponse:
    """Retire or mark an asset lost."""
    asset = retire_asset(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        asset_id=asset_id,
        reason=payload.reason,
        target_status=payload.target_status,
    )
    return AssetResponse.model_validate(asset)


@router.get("/{asset_id}/timeline")
def timeline(
    asset_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.ASSETS_READ)),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return full chronological lifecycle events, assignments, and transfers."""
    events, assignments, transfers = get_asset_lifecycle_history(
        db,
        organization_id=ctx.organization_id,
        asset_id=asset_id,
    )
    return {
        "events": [AssetLifecycleEventResponse.model_validate(e) for e in events],
        "assignments": [AssetAssignmentResponse.model_validate(a) for a in assignments],
        "transfers": [AssetTransferResponse.model_validate(t) for t in transfers],
    }
