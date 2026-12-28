"""Tests for procurement lifecycle: budget headroom, approval, PO, and commissioning."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.core.security import hash_password
from app.models import Asset, AssetCategory, Location, Organization, User
from app.schemas.procurement import (
    BudgetCreate,
    GoodsReceiptCreate,
    GoodsReceiptLineInput,
    PurchaseOrderCreate,
    RequisitionCreate,
    RequisitionDecisionRequest,
    RequisitionLineInput,
    VendorCreate,
)
from app.services.procurement_service import (
    create_budget,
    create_purchase_order,
    create_requisition,
    create_vendor,
    decide_requisition,
    receive_goods,
    submit_requisition,
)


def test_end_to_end_procurement_budget_and_asset_commissioning(db_session: Session) -> None:
    """Requisition -> Approval -> Budget Commit -> PO -> Goods Receipt commissions Assets."""
    org = Organization(name="Proc Flow Org", slug="proc-flow")
    db_session.add(org)
    db_session.flush()

    officer = User(
        organization_id=org.id,
        email="po@proc.example.com",
        full_name="Pat Procurement",
        password_hash=hash_password("Pass1234!"),
        role="procurement_officer",
    )
    cat = AssetCategory(organization_id=org.id, name="Switches", code="NET-SW")
    loc = Location(organization_id=org.id, name="Core Closet", code="CC-1")
    db_session.add_all([officer, cat, loc])
    db_session.commit()

    vendor = create_vendor(
        db_session,
        organization_id=org.id,
        payload=VendorCreate(code="CISCO", name="Cisco Systems"),
    )
    budget = create_budget(
        db_session,
        organization_id=org.id,
        payload=BudgetCreate(
            fiscal_year=2026,
            name="Network Upgrade",
            allocated_amount=Decimal("10000.00"),
        ),
    )

    over_budget_req = create_requisition(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        actor_email=officer.email,
        payload=RequisitionCreate(
            title="Too Expensive",
            budget_id=budget.id,
            items=[
                RequisitionLineInput(
                    category_id=cat.id,
                    item_name="Core Switch",
                    quantity=3,
                    unit_price=Decimal("5000.00"),
                )
            ],
        ),
    )
    with pytest.raises(BadRequestError):
        submit_requisition(
            db_session,
            organization_id=org.id,
            actor_user_id=officer.id,
            requisition_id=over_budget_req.id,
        )

    req = create_requisition(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        actor_email=officer.email,
        payload=RequisitionCreate(
            title="Access Switches",
            budget_id=budget.id,
            items=[
                RequisitionLineInput(
                    category_id=cat.id,
                    item_name="Catalyst 9200",
                    quantity=2,
                    unit_price=Decimal("3000.00"),
                )
            ],
        ),
    )
    req = submit_requisition(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        requisition_id=req.id,
    )
    req = decide_requisition(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        actor_email=officer.email,
        requisition_id=req.id,
        payload=RequisitionDecisionRequest(decision="approve"),
    )
    db_session.refresh(budget)
    assert budget.committed_amount == Decimal("6000.00")

    po = create_purchase_order(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        actor_email=officer.email,
        payload=PurchaseOrderCreate(
            vendor_id=vendor.id,
            requisition_id=req.id,
            order_date=date(2026, 4, 1),
        ),
    )
    assert po.total_amount == Decimal("6000.00")

    receipt = receive_goods(
        db_session,
        organization_id=org.id,
        actor_user_id=officer.id,
        actor_email=officer.email,
        purchase_order_id=po.id,
        payload=GoodsReceiptCreate(
            location_id=loc.id,
            commission_assets=True,
            lines=[GoodsReceiptLineInput(po_item_id=po.items[0].id, quantity_received=2)],
        ),
    )
    assert receipt.commissioned_assets_count == 2
    db_session.refresh(po)
    db_session.refresh(budget)
    assert po.status == "received"
    assert budget.committed_amount == Decimal("0.00")
    assert budget.spent_amount == Decimal("6000.00")

    commissioned = list(
        db_session.scalars(select(Asset).where(Asset.purchase_order_id == po.id)).all()
    )
    assert len(commissioned) == 2
