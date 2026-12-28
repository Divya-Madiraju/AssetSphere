"""Procurement API endpoints: vendors, budgets, requisitions, POs, and goods receipts."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.procurement import (
    BudgetCreate,
    BudgetResponse,
    BudgetUpdate,
    GoodsReceiptCreate,
    GoodsReceiptResponse,
    PurchaseOrderCreate,
    PurchaseOrderResponse,
    RequisitionCreate,
    RequisitionDecisionRequest,
    RequisitionResponse,
    VendorCreate,
    VendorResponse,
    VendorUpdate,
)
from app.services.procurement_service import (
    budget_to_response,
    create_budget,
    create_purchase_order,
    create_requisition,
    create_vendor,
    decide_requisition,
    list_budgets,
    list_purchase_orders,
    list_requisitions,
    list_vendors,
    receive_goods,
    submit_requisition,
    update_budget,
    update_vendor,
)

router = APIRouter(prefix="/procurement", tags=["Procurement"])


@router.get("/vendors", response_model=PaginatedResponse[VendorResponse])
def get_vendors(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    search: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[VendorResponse]:
    """List suppliers and service vendors."""
    items, total = list_vendors(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        search=search,
    )
    return PaginatedResponse(
        items=[VendorResponse.model_validate(v) for v in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post("/vendors", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
def post_vendor(
    payload: VendorCreate,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> VendorResponse:
    """Create a vendor."""
    vendor = create_vendor(db, organization_id=ctx.organization_id, payload=payload)
    return VendorResponse.model_validate(vendor)


@router.patch("/vendors/{vendor_id}", response_model=VendorResponse)
def patch_vendor(
    vendor_id: uuid.UUID,
    payload: VendorUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> VendorResponse:
    """Update vendor details."""
    vendor = update_vendor(
        db,
        organization_id=ctx.organization_id,
        vendor_id=vendor_id,
        payload=payload,
    )
    return VendorResponse.model_validate(vendor)


@router.get("/budgets", response_model=list[BudgetResponse])
def get_budgets(
    fiscal_year: int | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_READ)),
    db: Session = Depends(get_db),
) -> list[BudgetResponse]:
    """List procurement budgets and remaining headroom."""
    return [
        budget_to_response(b)
        for b in list_budgets(db, organization_id=ctx.organization_id, fiscal_year=fiscal_year)
    ]


@router.post("/budgets", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def post_budget(
    payload: BudgetCreate,
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_WRITE)),
    db: Session = Depends(get_db),
) -> BudgetResponse:
    """Create a fiscal year procurement budget."""
    budget = create_budget(db, organization_id=ctx.organization_id, payload=payload)
    return budget_to_response(budget)


@router.patch("/budgets/{budget_id}", response_model=BudgetResponse)
def patch_budget(
    budget_id: uuid.UUID,
    payload: BudgetUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.FINANCE_WRITE)),
    db: Session = Depends(get_db),
) -> BudgetResponse:
    """Update procurement budget allocation."""
    budget = update_budget(
        db,
        organization_id=ctx.organization_id,
        budget_id=budget_id,
        payload=payload,
    )
    return budget_to_response(budget)


@router.get("/requisitions", response_model=PaginatedResponse[RequisitionResponse])
def get_requisitions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[RequisitionResponse]:
    """List purchase requisitions."""
    items, total = list_requisitions(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )
    return PaginatedResponse(
        items=[RequisitionResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/requisitions",
    response_model=RequisitionResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_requisition(
    payload: RequisitionCreate,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> RequisitionResponse:
    """Create a draft purchase requisition."""
    req = create_requisition(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return RequisitionResponse.model_validate(req)


@router.post("/requisitions/{requisition_id}/submit", response_model=RequisitionResponse)
def post_submit_requisition(
    requisition_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> RequisitionResponse:
    """Submit a draft requisition for approval."""
    req = submit_requisition(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        requisition_id=requisition_id,
    )
    return RequisitionResponse.model_validate(req)


@router.post("/requisitions/{requisition_id}/decide", response_model=RequisitionResponse)
def post_decide_requisition(
    requisition_id: uuid.UUID,
    payload: RequisitionDecisionRequest,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_APPROVE)),
    db: Session = Depends(get_db),
) -> RequisitionResponse:
    """Approve or reject a submitted purchase requisition."""
    req = decide_requisition(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        requisition_id=requisition_id,
        payload=payload,
    )
    return RequisitionResponse.model_validate(req)


@router.get("/purchase-orders", response_model=PaginatedResponse[PurchaseOrderResponse])
def get_purchase_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PurchaseOrderResponse]:
    """List purchase orders."""
    items, total = list_purchase_orders(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )
    return PaginatedResponse(
        items=[PurchaseOrderResponse.model_validate(po) for po in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/purchase-orders",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_purchase_order(
    payload: PurchaseOrderCreate,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> PurchaseOrderResponse:
    """Issue a purchase order directly or from an approved requisition."""
    po = create_purchase_order(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return PurchaseOrderResponse.model_validate(po)


@router.post(
    "/purchase-orders/{purchase_order_id}/receive",
    response_model=GoodsReceiptResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_receive_goods(
    purchase_order_id: uuid.UUID,
    payload: GoodsReceiptCreate,
    ctx: TenantContext = Depends(require_permission(Permission.PROCUREMENT_WRITE)),
    db: Session = Depends(get_db),
) -> GoodsReceiptResponse:
    """Record goods receipt against a PO and optionally commission new assets."""
    receipt = receive_goods(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        purchase_order_id=purchase_order_id,
        payload=payload,
    )
    return GoodsReceiptResponse.model_validate(receipt)
