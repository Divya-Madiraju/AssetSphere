"""ORM tests for maintenance and financial depreciation/disposal models."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Asset,
    AssetDisposal,
    DepreciationEntry,
    MaintenanceLog,
    MaintenanceSchedule,
    Organization,
    WorkOrder,
)


def test_maintenance_and_finance_models_constraints(db_session: Session) -> None:
    """Work orders, schedules, depreciation entries, and disposals persist properly."""
    org = Organization(name="MF Org", slug="mf-org")
    db_session.add(org)
    db_session.flush()

    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-MF-001",
        name="Industrial Compressor",
        purchase_cost=Decimal("10000.00"),
        current_book_value=Decimal("10000.00"),
        qr_payload="assetsphere://asset/AST-MF-001",
        barcode_value="AST-MF-001",
    )
    db_session.add(asset)
    db_session.flush()

    sched = MaintenanceSchedule(
        organization_id=org.id,
        asset_id=asset.id,
        title="Quarterly Valve Inspection",
        next_due_date=date(2026, 6, 1),
    )
    db_session.add(sched)
    db_session.flush()

    wo = WorkOrder(
        organization_id=org.id,
        work_order_number="WO-2026-0001",
        asset_id=asset.id,
        schedule_id=sched.id,
        title="Replace Air Filter",
        labor_cost=Decimal("120.00"),
        parts_cost=Decimal("80.00"),
        total_cost=Decimal("200.00"),
    )
    db_session.add(wo)
    db_session.flush()

    log = MaintenanceLog(
        organization_id=org.id,
        work_order_id=wo.id,
        notes="Installed OEM filter element",
        hours_spent=Decimal("1.50"),
    )
    dep = DepreciationEntry(
        organization_id=org.id,
        asset_id=asset.id,
        period_date=date(2026, 1, 1),
        period_index=1,
        method="straight_line",
        opening_book_value=Decimal("10000.00"),
        depreciation_expense=Decimal("150.00"),
        accumulated_depreciation=Decimal("150.00"),
        closing_book_value=Decimal("9850.00"),
    )
    disposal = AssetDisposal(
        organization_id=org.id,
        asset_id=asset.id,
        disposal_method="sale",
        disposal_date=date(2026, 12, 1),
        acquisition_cost=Decimal("10000.00"),
        accumulated_depreciation=Decimal("150.00"),
        net_book_value=Decimal("9850.00"),
        proceeds=Decimal("9900.00"),
        gain_or_loss=Decimal("50.00"),
    )
    db_session.add_all([log, dep, disposal])
    db_session.commit()

    dup_dep = DepreciationEntry(
        organization_id=org.id,
        asset_id=asset.id,
        period_date=date(2026, 1, 1),
        period_index=2,
        method="straight_line",
        opening_book_value=Decimal("9850.00"),
        depreciation_expense=Decimal("150.00"),
        accumulated_depreciation=Decimal("300.00"),
        closing_book_value=Decimal("9700.00"),
    )
    db_session.add(dup_dep)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
