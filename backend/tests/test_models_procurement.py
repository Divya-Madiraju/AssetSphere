"""ORM relationship and constraint tests for procurement models."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import (
    GoodsReceipt,
    Organization,
    ProcurementBudget,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    RequisitionItem,
    Vendor,
)


def test_procurement_models_relationships(db_session: Session) -> None:
    """Vendors, budgets, requisitions, POs, and goods receipts persist cleanly."""
    org = Organization(name="Proc Org", slug="proc-org")
    db_session.add(org)
    db_session.flush()

    vendor = Vendor(organization_id=org.id, code="VND-DELL", name="Dell Technologies")
    budget = ProcurementBudget(
        organization_id=org.id,
        fiscal_year=2026,
        name="IT Hardware CapEx",
        allocated_amount=Decimal("250000.00"),
    )
    db_session.add_all([vendor, budget])
    db_session.flush()

    req = PurchaseRequisition(
        organization_id=org.id,
        req_number="PR-2026-0001",
        title="Developer Workstations",
        budget_id=budget.id,
        status="approved",
        total_estimated_amount=Decimal("10000.00"),
    )
    db_session.add(req)
    db_session.flush()

    req_item = RequisitionItem(
        organization_id=org.id,
        requisition_id=req.id,
        item_name="Precision Laptop",
        quantity=4,
        unit_price=Decimal("2500.00"),
        line_total=Decimal("10000.00"),
    )
    po = PurchaseOrder(
        organization_id=org.id,
        po_number="PO-2026-0001",
        vendor_id=vendor.id,
        requisition_id=req.id,
        budget_id=budget.id,
        order_date=date(2026, 3, 1),
        total_amount=Decimal("10000.00"),
    )
    db_session.add_all([req_item, po])
    db_session.flush()

    po_item = PurchaseOrderItem(
        organization_id=org.id,
        purchase_order_id=po.id,
        item_name="Precision Laptop",
        quantity_ordered=4,
        quantity_received=4,
        unit_price=Decimal("2500.00"),
        line_total=Decimal("10000.00"),
    )
    receipt = GoodsReceipt(
        organization_id=org.id,
        receipt_number="GR-2026-0001",
        purchase_order_id=po.id,
        commissioned_assets_count=4,
    )
    db_session.add_all([po_item, receipt])
    db_session.commit()

    db_session.refresh(po)
    assert len(po.items) == 1
    assert len(po.receipts) == 1
