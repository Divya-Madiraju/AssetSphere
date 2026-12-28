"""Tests for depreciation schedule posting, disposal gain/loss, and portfolio summary."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models import Asset, Organization, User
from app.schemas.finance import AssetDisposeRequest
from app.services.finance_service import (
    dispose_asset,
    get_asset_depreciation_schedule,
    get_finance_summary,
    list_depreciation_entries,
    preview_asset_disposal,
    run_depreciation_posting,
)


def test_depreciation_run_and_asset_disposal(db_session: Session) -> None:
    """Monthly depreciation run updates book value and disposal computes gain/loss."""
    org = Organization(name="Fin Org", slug="fin-org")
    db_session.add(org)
    db_session.flush()

    fin = User(
        organization_id=org.id,
        email="cfo@fin.example.com",
        full_name="Morgan Finance",
        password_hash=hash_password("Pass1234!"),
        role="finance_manager",
    )
    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-FIN-001",
        name="CNC Milling Machine",
        in_service_date=date(2026, 1, 1),
        purchase_cost=Decimal("12000.00"),
        salvage_value=Decimal("2000.00"),
        useful_life_months=20,
        depreciation_method="straight_line",
        current_book_value=Decimal("12000.00"),
        qr_payload="assetsphere://asset/AST-FIN-001",
        barcode_value="AST-FIN-001",
    )
    db_session.add_all([fin, asset])
    db_session.commit()

    schedule = get_asset_depreciation_schedule(
        db_session, organization_id=org.id, asset_id=asset.id
    )
    assert len(schedule) == 20
    assert schedule[0].depreciation_expense == Decimal("500.00")

    # Post 3 months of depreciation (Jan, Feb, Mar)
    run_res = run_depreciation_posting(
        db_session,
        organization_id=org.id,
        actor_user_id=fin.id,
        actor_email=fin.email,
        through_date=date(2026, 3, 15),
    )
    assert run_res.entries_posted == 3
    assert run_res.total_expense_posted == Decimal("1500.00")

    db_session.refresh(asset)
    assert asset.accumulated_depreciation == Decimal("1500.00")
    assert asset.current_book_value == Decimal("10500.00")

    # Re-running through same date is idempotent
    run_2 = run_depreciation_posting(
        db_session,
        organization_id=org.id,
        actor_user_id=fin.id,
        actor_email=fin.email,
        through_date=date(2026, 3, 15),
    )
    assert run_2.entries_posted == 0

    entries, total = list_depreciation_entries(
        db_session, organization_id=org.id, asset_id=asset.id
    )
    assert total == 3 and len(entries) == 3

    preview = preview_asset_disposal(
        db_session,
        organization_id=org.id,
        asset_id=asset.id,
        proceeds=Decimal("11200.00"),
    )
    assert preview.net_book_value == Decimal("10500.00")
    assert preview.gain_or_loss == Decimal("700.00")

    disposal = dispose_asset(
        db_session,
        organization_id=org.id,
        actor_user_id=fin.id,
        actor_email=fin.email,
        asset_id=asset.id,
        payload=AssetDisposeRequest(
            disposal_method="sale",
            disposal_date=date(2026, 4, 1),
            proceeds=Decimal("11200.00"),
            notes="Sold to external partner",
        ),
    )
    assert disposal.gain_or_loss == Decimal("700.00")

    with pytest.raises(ConflictError):
        dispose_asset(
            db_session,
            organization_id=org.id,
            actor_user_id=fin.id,
            actor_email=fin.email,
            asset_id=asset.id,
            payload=AssetDisposeRequest(
                disposal_method="scrap",
                disposal_date=date(2026, 4, 2),
                proceeds=Decimal("0.00"),
            ),
        )

    summary = get_finance_summary(db_session, organization_id=org.id)
    assert summary.disposed_asset_count == 1
    assert summary.total_disposal_proceeds == Decimal("11200.00")
    assert summary.net_disposal_gain_loss == Decimal("700.00")
