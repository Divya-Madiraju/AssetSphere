"""Warranties, vendor contracts, renewals, warranty claims, and alert sweep endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.common import CountResponse
from app.schemas.warranty import (
    ContractRenewRequest,
    VendorContractCreate,
    VendorContractResponse,
    WarrantyClaimCreate,
    WarrantyClaimResponse,
    WarrantyClaimUpdate,
    WarrantyCreate,
    WarrantyResponse,
    WarrantySummaryResponse,
)
from app.services.warranty_service import (
    create_claim,
    create_contract,
    create_warranty,
    get_warranty_summary,
    list_claims,
    list_contracts,
    list_warranties,
    renew_contract,
    run_warranty_expiration_sweep,
    update_claim,
)

router = APIRouter(prefix="/warranties", tags=["Warranties & Contracts"])


@router.get("/summary", response_model=WarrantySummaryResponse)
def warranty_summary(
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_READ)),
    db: Session = Depends(get_db),
) -> WarrantySummaryResponse:
    """Return warranty and contract expiration dashboard summary."""
    return get_warranty_summary(db, organization_id=ctx.organization_id)


@router.post("/alerts/sweep", response_model=CountResponse)
def sweep_expiration_alerts(
    horizon_days: int = Query(default=45, ge=1, le=365),
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> CountResponse:
    """Refresh warranty/contract statuses and emit expiration alerts."""
    count = run_warranty_expiration_sweep(
        db,
        organization_id=ctx.organization_id,
        horizon_days=horizon_days,
    )
    return CountResponse(count=count)


@router.get("", response_model=PaginatedResponse[WarrantyResponse])
def get_warranties(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    asset_id: uuid.UUID | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[WarrantyResponse]:
    """List asset warranties."""
    items, total = list_warranties(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
        asset_id=asset_id,
    )
    return PaginatedResponse(
        items=[WarrantyResponse.model_validate(w) for w in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("", response_model=WarrantyResponse, status_code=status.HTTP_201_CREATED)
def post_warranty(
    payload: WarrantyCreate,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> WarrantyResponse:
    """Register an asset warranty."""
    w = create_warranty(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return WarrantyResponse.model_validate(w)


@router.get("/contracts", response_model=PaginatedResponse[VendorContractResponse])
def get_contracts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[VendorContractResponse]:
    """List vendor service contracts and SLAs."""
    items, total = list_contracts(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )
    return PaginatedResponse(
        items=[VendorContractResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/contracts",
    response_model=VendorContractResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_contract(
    payload: VendorContractCreate,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> VendorContractResponse:
    """Create a vendor service contract."""
    c = create_contract(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return VendorContractResponse.model_validate(c)


@router.post("/contracts/{contract_id}/renew", response_model=VendorContractResponse)
def post_renew_contract(
    contract_id: uuid.UUID,
    payload: ContractRenewRequest,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> VendorContractResponse:
    """Renew an existing vendor contract."""
    c = renew_contract(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        contract_id=contract_id,
        payload=payload,
    )
    return VendorContractResponse.model_validate(c)


@router.get("/claims", response_model=PaginatedResponse[WarrantyClaimResponse])
def get_claims(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[WarrantyClaimResponse]:
    """List warranty claims."""
    items, total = list_claims(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )
    return PaginatedResponse(
        items=[WarrantyClaimResponse.model_validate(cl) for cl in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/claims",
    response_model=WarrantyClaimResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_claim(
    payload: WarrantyClaimCreate,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> WarrantyClaimResponse:
    """Submit a warranty claim."""
    cl = create_claim(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return WarrantyClaimResponse.model_validate(cl)


@router.patch("/claims/{claim_id}", response_model=WarrantyClaimResponse)
def patch_claim(
    claim_id: uuid.UUID,
    payload: WarrantyClaimUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.WARRANTIES_WRITE)),
    db: Session = Depends(get_db),
) -> WarrantyClaimResponse:
    """Adjudicate or close a warranty claim."""
    cl = update_claim(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        claim_id=claim_id,
        payload=payload,
    )
    return WarrantyClaimResponse.model_validate(cl)
