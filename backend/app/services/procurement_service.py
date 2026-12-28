"""Procurement workflow service: vendors, budgets, requisitions, POs, and commissioning."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BadRequestError, ConflictError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.base import utc_now
from app.models.procurement import (
    GoodsReceipt,
    ProcurementBudget,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    RequisitionItem,
    Vendor,
)
from app.models.structure import AssetCategory, Department, Location
from app.schemas.procurement import (
    BudgetCreate,
    BudgetResponse,
    BudgetUpdate,
    GoodsReceiptCreate,
    PurchaseOrderCreate,
    RequisitionCreate,
    RequisitionDecisionRequest,
    VendorCreate,
    VendorUpdate,
)
from app.services.asset_service import generate_unique_asset_tag
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification


def _next_doc_number(
    db: Session,
    *,
    organization_id: uuid.UUID,
    model: type[PurchaseRequisition] | type[PurchaseOrder] | type[GoodsReceipt],
    col_name: str,
    prefix_code: str,
) -> str:
    year = datetime.now(UTC).year
    prefix = f"{prefix_code}-{year}-"
    col = getattr(model, col_name)
    count = int(
        db.execute(
            select(func.count(model.id)).where(
                model.organization_id == organization_id,
                col.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = count + 1
    while True:
        candidate = f"{prefix}{seq:04d}"
        exists = db.scalars(
            select(model.id).where(model.organization_id == organization_id, col == candidate)
        ).first()
        if exists is None:
            return candidate
        seq += 1


def budget_to_response(budget: ProcurementBudget) -> BudgetResponse:
    """Serialize ProcurementBudget including remaining headroom."""
    remaining = budget.allocated_amount - budget.committed_amount - budget.spent_amount
    return BudgetResponse(
        id=budget.id,
        organization_id=budget.organization_id,
        fiscal_year=budget.fiscal_year,
        department_id=budget.department_id,
        name=budget.name,
        allocated_amount=budget.allocated_amount,
        committed_amount=budget.committed_amount,
        spent_amount=budget.spent_amount,
        remaining_amount=remaining,
        currency=budget.currency,
        created_at=budget.created_at,
        updated_at=budget.updated_at,
    )


def list_vendors(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
) -> tuple[list[Vendor], int]:
    """List tenant vendors."""
    stmt = (
        select(Vendor)
        .where(Vendor.organization_id == organization_id)
        .order_by(Vendor.name.asc())
    )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Vendor.name.ilike(pattern) | Vendor.code.ilike(pattern))
    return paginate_model(db, stmt, Vendor, page=page, page_size=page_size)


def create_vendor(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: VendorCreate,
) -> Vendor:
    """Create a vendor ensuring unique code per organization."""
    code = payload.code.strip().upper()
    if db.scalars(
        select(Vendor.id).where(Vendor.organization_id == organization_id, Vendor.code == code)
    ).first():
        raise ConflictError("Vendor code already exists")
    vendor = Vendor(
        organization_id=organization_id,
        code=code,
        name=payload.name.strip(),
        contact_name=payload.contact_name,
        email=payload.email,
        phone=payload.phone,
        address=payload.address,
        tax_id=payload.tax_id,
        payment_terms=payload.payment_terms,
        rating=payload.rating,
        notes=payload.notes,
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return vendor


def update_vendor(
    db: Session,
    *,
    organization_id: uuid.UUID,
    vendor_id: uuid.UUID,
    payload: VendorUpdate,
) -> Vendor:
    """Update vendor attributes."""
    vendor = get_scoped_record(db, Vendor, vendor_id, organization_id, resource_name="Vendor")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(vendor, field, value)
    db.commit()
    db.refresh(vendor)
    return vendor


def list_budgets(
    db: Session,
    *,
    organization_id: uuid.UUID,
    fiscal_year: int | None = None,
) -> list[ProcurementBudget]:
    """List procurement budgets for an organization."""
    stmt = (
        select(ProcurementBudget)
        .where(ProcurementBudget.organization_id == organization_id)
        .order_by(ProcurementBudget.fiscal_year.desc(), ProcurementBudget.name.asc())
    )
    if fiscal_year is not None:
        stmt = stmt.where(ProcurementBudget.fiscal_year == fiscal_year)
    return list(db.scalars(stmt).all())


def create_budget(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: BudgetCreate,
) -> ProcurementBudget:
    """Create a procurement budget."""
    if payload.department_id is not None:
        get_scoped_record(
            db,
            Department,
            payload.department_id,
            organization_id,
            resource_name="Department",
        )
    if db.scalars(
        select(ProcurementBudget.id).where(
            ProcurementBudget.organization_id == organization_id,
            ProcurementBudget.fiscal_year == payload.fiscal_year,
            ProcurementBudget.name == payload.name.strip(),
        )
    ).first():
        raise ConflictError("Budget already exists for this fiscal year and name")

    budget = ProcurementBudget(
        organization_id=organization_id,
        fiscal_year=payload.fiscal_year,
        department_id=payload.department_id,
        name=payload.name.strip(),
        allocated_amount=payload.allocated_amount,
        currency=payload.currency.upper(),
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


def update_budget(
    db: Session,
    *,
    organization_id: uuid.UUID,
    budget_id: uuid.UUID,
    payload: BudgetUpdate,
) -> ProcurementBudget:
    """Update procurement budget ensuring allocation covers committed+spent funds."""
    budget = get_scoped_record(
        db, ProcurementBudget, budget_id, organization_id, resource_name="Budget"
    )
    data = payload.model_dump(exclude_unset=True)
    if (
        "allocated_amount" in data
        and data["allocated_amount"] is not None
        and data["allocated_amount"] < budget.committed_amount + budget.spent_amount
    ):
        raise BadRequestError("Allocated budget cannot be below committed + spent funds")
    for field, value in data.items():
        setattr(budget, field, value)
    db.commit()
    db.refresh(budget)
    return budget


def list_requisitions(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
) -> tuple[list[PurchaseRequisition], int]:
    """List tenant purchase requisitions with line items."""
    stmt = (
        select(PurchaseRequisition)
        .options(selectinload(PurchaseRequisition.items))
        .where(PurchaseRequisition.organization_id == organization_id)
        .order_by(PurchaseRequisition.created_at.desc())
    )
    if status:
        stmt = stmt.where(PurchaseRequisition.status == status)
    return paginate_model(db, stmt, PurchaseRequisition, page=page, page_size=page_size)


def create_requisition(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: RequisitionCreate,
) -> PurchaseRequisition:
    """Create a draft purchase requisition with computed line totals."""
    if payload.department_id is not None:
        get_scoped_record(
            db, Department, payload.department_id, organization_id, resource_name="Department"
        )
    if payload.budget_id is not None:
        get_scoped_record(
            db, ProcurementBudget, payload.budget_id, organization_id, resource_name="Budget"
        )

    total = Decimal("0.00")
    req = PurchaseRequisition(
        organization_id=organization_id,
        req_number=_next_doc_number(
            db,
            organization_id=organization_id,
            model=PurchaseRequisition,
            col_name="req_number",
            prefix_code="PR",
        ),
        title=payload.title.strip(),
        department_id=payload.department_id,
        budget_id=payload.budget_id,
        requester_id=actor_user_id,
        status="draft",
        priority=payload.priority,
        needed_by_date=payload.needed_by_date,
        justification=payload.justification,
    )
    db.add(req)
    db.flush()

    for line in payload.items:
        if line.category_id is not None:
            get_scoped_record(
                db, AssetCategory, line.category_id, organization_id, resource_name="Category"
            )
        line_total = (Decimal(line.quantity) * line.unit_price).quantize(Decimal("0.01"))
        total += line_total
        db.add(
            RequisitionItem(
                organization_id=organization_id,
                requisition_id=req.id,
                category_id=line.category_id,
                item_name=line.item_name.strip(),
                description=line.description,
                quantity=line.quantity,
                unit_price=line.unit_price,
                line_total=line_total,
            )
        )

    req.total_estimated_amount = total
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="procurement.requisition_created",
        entity_type="purchase_requisition",
        entity_id=str(req.id),
        summary=f"Created requisition {req.req_number} ({total})",
    )
    db.commit()
    db.refresh(req)
    return req


def submit_requisition(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    requisition_id: uuid.UUID,
) -> PurchaseRequisition:
    """Submit a draft requisition for approval, verifying budget headroom."""
    req = get_scoped_record(
        db,
        PurchaseRequisition,
        requisition_id,
        organization_id,
        resource_name="Purchase requisition",
    )
    if req.status != "draft":
        raise BadRequestError("Only draft requisitions can be submitted")
    if req.budget_id is not None:
        budget = get_scoped_record(
            db, ProcurementBudget, req.budget_id, organization_id, resource_name="Budget"
        )
        remaining = budget.allocated_amount - budget.committed_amount - budget.spent_amount
        if req.total_estimated_amount > remaining:
            raise BadRequestError("Requisition exceeds remaining procurement budget headroom")

    req.status = "submitted"
    req.submitted_at = utc_now()
    create_notification(
        db,
        organization_id=organization_id,
        category="procurement",
        severity="info",
        title=f"Requisition Pending Approval: {req.req_number}",
        message=f"'{req.title}' ({req.total_estimated_amount}) awaits approval.",
        entity_type="purchase_requisition",
        entity_id=str(req.id),
    )
    db.commit()
    db.refresh(req)
    return req


def decide_requisition(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    requisition_id: uuid.UUID,
    payload: RequisitionDecisionRequest,
) -> PurchaseRequisition:
    """Approve or reject a submitted purchase requisition, reserving budget on approval."""
    req = get_scoped_record(
        db,
        PurchaseRequisition,
        requisition_id,
        organization_id,
        resource_name="Purchase requisition",
    )
    if req.status != "submitted":
        raise BadRequestError("Only submitted requisitions can be approved or rejected")

    now = utc_now()
    req.approver_id = actor_user_id
    req.decided_at = now

    if payload.decision == "approve":
        if req.budget_id is not None:
            budget = get_scoped_record(
                db, ProcurementBudget, req.budget_id, organization_id, resource_name="Budget"
            )
            remaining = budget.allocated_amount - budget.committed_amount - budget.spent_amount
            if req.total_estimated_amount > remaining:
                raise BadRequestError("Insufficient remaining budget to approve requisition")
            budget.committed_amount += req.total_estimated_amount
        req.status = "approved"
        action = "procurement.requisition_approved"
        summary = f"Approved requisition {req.req_number}"
    else:
        if not payload.reason:
            raise BadRequestError("Rejection reason is required")
        req.status = "rejected"
        req.rejection_reason = payload.reason
        action = "procurement.requisition_rejected"
        summary = f"Rejected requisition {req.req_number}"

    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action=action,
        entity_type="purchase_requisition",
        entity_id=str(req.id),
        summary=summary,
        changes={"decision": payload.decision, "reason": payload.reason},
    )
    db.commit()
    db.refresh(req)
    return req


def list_purchase_orders(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
) -> tuple[list[PurchaseOrder], int]:
    """List tenant purchase orders with line items."""
    stmt = (
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .where(PurchaseOrder.organization_id == organization_id)
        .order_by(PurchaseOrder.created_at.desc())
    )
    if status:
        stmt = stmt.where(PurchaseOrder.status == status)
    return paginate_model(db, stmt, PurchaseOrder, page=page, page_size=page_size)


def create_purchase_order(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: PurchaseOrderCreate,
) -> PurchaseOrder:
    """Create a PO from an approved requisition or explicit line items."""
    get_scoped_record(db, Vendor, payload.vendor_id, organization_id, resource_name="Vendor")

    budget_id = payload.budget_id
    lines = list(payload.items)
    from_req: PurchaseRequisition | None = None

    if payload.requisition_id is not None:
        from_req = db.scalars(
            select(PurchaseRequisition)
            .options(selectinload(PurchaseRequisition.items))
            .where(
                PurchaseRequisition.id == payload.requisition_id,
                PurchaseRequisition.organization_id == organization_id,
            )
        ).first()
        if from_req is None:
            raise BadRequestError("Purchase requisition not found")
        if from_req.status != "approved":
            raise BadRequestError("Only approved requisitions can be converted to purchase orders")
        budget_id = budget_id or from_req.budget_id
        if not lines:
            for item in from_req.items:
                from app.schemas.procurement import RequisitionLineInput

                lines.append(
                    RequisitionLineInput(
                        category_id=item.category_id,
                        item_name=item.item_name,
                        description=item.description,
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                    )
                )

    if not lines:
        raise BadRequestError("Purchase order must contain at least one line item")

    if budget_id is not None:
        get_scoped_record(
            db, ProcurementBudget, budget_id, organization_id, resource_name="Budget"
        )

    po = PurchaseOrder(
        organization_id=organization_id,
        po_number=_next_doc_number(
            db,
            organization_id=organization_id,
            model=PurchaseOrder,
            col_name="po_number",
            prefix_code="PO",
        ),
        vendor_id=payload.vendor_id,
        requisition_id=payload.requisition_id,
        budget_id=budget_id,
        status="issued",
        order_date=payload.order_date,
        expected_delivery_date=payload.expected_delivery_date,
        created_by_id=actor_user_id,
        notes=payload.notes,
    )
    db.add(po)
    db.flush()

    total = Decimal("0.00")
    for line in lines:
        line_total = (Decimal(line.quantity) * line.unit_price).quantize(Decimal("0.01"))
        total += line_total
        db.add(
            PurchaseOrderItem(
                organization_id=organization_id,
                purchase_order_id=po.id,
                category_id=line.category_id,
                item_name=line.item_name.strip(),
                description=line.description,
                quantity_ordered=line.quantity,
                quantity_received=0,
                unit_price=line.unit_price,
                line_total=line_total,
            )
        )
    po.total_amount = total

    if from_req is not None:
        from_req.status = "converted_to_po"
    elif budget_id is not None:
        # Direct PO commits budget funds if not already committed by requisition
        budget = get_scoped_record(
            db, ProcurementBudget, budget_id, organization_id, resource_name="Budget"
        )
        remaining = budget.allocated_amount - budget.committed_amount - budget.spent_amount
        if total > remaining:
            raise BadRequestError("Purchase order exceeds remaining procurement budget")
        budget.committed_amount += total

    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="procurement.po_issued",
        entity_type="purchase_order",
        entity_id=str(po.id),
        summary=f"Issued purchase order {po.po_number} ({total})",
    )
    db.commit()
    db.refresh(po)
    return po


def receive_goods(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    purchase_order_id: uuid.UUID,
    payload: GoodsReceiptCreate,
) -> GoodsReceipt:
    """Record goods receipt against PO items, reconcile budget spend, and commission assets."""
    po = db.scalars(
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .where(
            PurchaseOrder.id == purchase_order_id,
            PurchaseOrder.organization_id == organization_id,
        )
    ).first()
    if po is None:
        raise BadRequestError("Purchase order not found")
    if po.status in {"received", "cancelled"}:
        raise BadRequestError(f"Cannot receive goods for PO in '{po.status}' status")

    if payload.location_id is not None:
        get_scoped_record(
            db, Location, payload.location_id, organization_id, resource_name="Location"
        )
    if payload.department_id is not None:
        get_scoped_record(
            db, Department, payload.department_id, organization_id, resource_name="Department"
        )

    items_by_id = {item.id: item for item in po.items}
    received_value = Decimal("0.00")
    commissioned_count = 0

    for line in payload.lines:
        po_item = items_by_id.get(line.po_item_id)
        if po_item is None:
            raise BadRequestError("PO line item not found on this purchase order")
        remaining_qty = po_item.quantity_ordered - po_item.quantity_received
        if line.quantity_received > remaining_qty:
            raise BadRequestError(
                f"Cannot receive {line.quantity_received} of '{po_item.item_name}'; "
                f"only {remaining_qty} remaining"
            )
        po_item.quantity_received += line.quantity_received
        received_value += Decimal(line.quantity_received) * po_item.unit_price

        if payload.commission_assets:
            cat = db.get(AssetCategory, po_item.category_id) if po_item.category_id else None
            for _ in range(line.quantity_received):
                tag = generate_unique_asset_tag(db, organization_id=organization_id)
                salvage = (
                    (po_item.unit_price * cat.default_salvage_percent / Decimal("100")).quantize(
                        Decimal("0.01")
                    )
                    if cat
                    else Decimal("0.00")
                )
                asset = Asset(
                    organization_id=organization_id,
                    asset_tag=tag,
                    name=po_item.item_name,
                    description=po_item.description,
                    category_id=po_item.category_id,
                    department_id=payload.department_id,
                    location_id=payload.location_id,
                    status="in_stock",
                    condition="excellent",
                    purchase_date=date.today(),
                    in_service_date=date.today(),
                    purchase_cost=po_item.unit_price,
                    salvage_value=salvage,
                    useful_life_months=cat.default_useful_life_months if cat else 60,
                    depreciation_method=cat.default_depreciation_method if cat else "straight_line",
                    current_book_value=po_item.unit_price,
                    vendor_id=po.vendor_id,
                    purchase_order_id=po.id,
                    qr_payload=f"assetsphere://asset/{tag}",
                    barcode_value=tag,
                )
                db.add(asset)
                db.flush()
                db.add(
                    AssetLifecycleEvent(
                        organization_id=organization_id,
                        asset_id=asset.id,
                        actor_user_id=actor_user_id,
                        event_type="commissioned",
                        title=f"Commissioned via {po.po_number}",
                        details_json={"po_number": po.po_number},
                    )
                )
                commissioned_count += 1

    if po.budget_id is not None:
        budget = get_scoped_record(
            db, ProcurementBudget, po.budget_id, organization_id, resource_name="Budget"
        )
        release = min(budget.committed_amount, received_value)
        budget.committed_amount -= release
        budget.spent_amount += received_value

    all_received = all(item.quantity_received >= item.quantity_ordered for item in po.items)
    po.status = "received" if all_received else "partially_received"

    receipt = GoodsReceipt(
        organization_id=organization_id,
        receipt_number=_next_doc_number(
            db,
            organization_id=organization_id,
            model=GoodsReceipt,
            col_name="receipt_number",
            prefix_code="GR",
        ),
        purchase_order_id=po.id,
        received_by_id=actor_user_id,
        location_id=payload.location_id,
        notes=payload.notes,
        commissioned_assets_count=commissioned_count,
    )
    db.add(receipt)
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="procurement.goods_received",
        entity_type="purchase_order",
        entity_id=str(po.id),
        summary=f"Received goods on {po.po_number}; commissioned {commissioned_count} assets",
        changes={"commissioned_assets_count": commissioned_count},
    )
    db.commit()
    db.refresh(receipt)
    return receipt
