"""Unit tests for cross-module enterprise analytics aggregation."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import (
    Asset,
    AssetCategory,
    Department,
    DepreciationEntry,
    Location,
    Organization,
    ProcurementBudget,
    PurchaseOrder,
    Vendor,
    WorkOrder,
)
from app.services.analytics_service import get_enterprise_analytics


def test_enterprise_analytics_aggregates_all_modules(db_session: Session) -> None:
    """Analytics accurately aggregates valuation, breakdowns, utilization, and trends."""
    org = Organization(name="Analytics Org", slug="analytics-org")
    db_session.add(org)
    db_session.flush()

    cat = AssetCategory(organization_id=org.id, name="Compute", code="CMP")
    loc = Location(organization_id=org.id, name="DC1", code="DC1")
    dept = Department(organization_id=org.id, name="Cloud", code="CLD")
    vendor = Vendor(organization_id=org.id, code="VND1", name="Cloud Hardware")
    budget = ProcurementBudget(
        organization_id=org.id,
        fiscal_year=2026,
        name="Infra",
        allocated_amount=Decimal("50000.00"),
        spent_amount=Decimal("12000.00"),
    )
    db_session.add_all([cat, loc, dept, vendor, budget])
    db_session.flush()

    a1 = Asset(
        organization_id=org.id,
        asset_tag="AST-A-1",
        name="Node 1",
        category_id=cat.id,
        location_id=loc.id,
        department_id=dept.id,
        status="assigned",
        purchase_cost=Decimal("10000.00"),
        accumulated_depreciation=Decimal("1000.00"),
        current_book_value=Decimal("9000.00"),
        qr_payload="x",
        barcode_value="AST-A-1",
    )
    a2 = Asset(
        organization_id=org.id,
        asset_tag="AST-A-2",
        name="Node 2",
        category_id=cat.id,
        location_id=loc.id,
        department_id=dept.id,
        status="in_stock",
        purchase_cost=Decimal("6000.00"),
        accumulated_depreciation=Decimal("500.00"),
        current_book_value=Decimal("5500.00"),
        qr_payload="y",
        barcode_value="AST-A-2",
    )
    db_session.add_all([a1, a2])
    db_session.flush()

    wo = WorkOrder(
        organization_id=org.id,
        work_order_number="WO-A-1",
        asset_id=a1.id,
        title="Fan Replacement",
        scheduled_date=date(2026, 2, 10),
        total_cost=Decimal("250.00"),
        downtime_hours=Decimal("1.50"),
    )
    dep = DepreciationEntry(
        organization_id=org.id,
        asset_id=a1.id,
        period_date=date(2026, 2, 1),
        period_index=1,
        method="straight_line",
        opening_book_value=Decimal("10000.00"),
        depreciation_expense=Decimal("300.00"),
        accumulated_depreciation=Decimal("300.00"),
        closing_book_value=Decimal("9700.00"),
    )
    po = PurchaseOrder(
        organization_id=org.id,
        po_number="PO-A-1",
        vendor_id=vendor.id,
        status="issued",
        order_date=date(2026, 2, 15),
        total_amount=Decimal("12000.00"),
    )
    db_session.add_all([wo, dep, po])
    db_session.commit()

    analytics = get_enterprise_analytics(db_session, organization_id=org.id)
    assert analytics.total_asset_count == 2
    assert analytics.total_acquisition_cost == Decimal("16000.00")
    assert analytics.total_net_book_value == Decimal("14500.00")
    assert analytics.utilization.utilization_rate_pct == Decimal("50.00")
    assert analytics.procurement.open_po_count == 1
    assert analytics.by_category[0].label == "Compute"
    assert len(analytics.monthly_trends) == 1
    assert analytics.monthly_trends[0].month == "2026-02"
