"""ORM relationship and uniqueness tests for Asset and lifecycle models."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Asset,
    AssetAssignment,
    AssetCategory,
    AssetLifecycleEvent,
    AssetTransfer,
    Department,
    Location,
    Organization,
    User,
)


def test_asset_assignments_transfers_and_lifecycle_events(db_session: Session) -> None:
    """Assets persist relationships across custody, transfers, and lifecycle events."""
    org = Organization(name="Delta Robotics", slug="delta-robotics")
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="eng@delta.example.com",
        full_name="Eng Lead",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    dept = Department(organization_id=org.id, name="R&D", code="RND")
    loc_a = Location(organization_id=org.id, name="Lab 1", code="LAB-1")
    loc_b = Location(organization_id=org.id, name="Lab 2", code="LAB-2")
    cat = AssetCategory(organization_id=org.id, name="Robotics", code="ROB")
    db_session.add_all([user, dept, loc_a, loc_b, cat])
    db_session.flush()

    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-2026-0001",
        name="UR10e Robotic Arm",
        category_id=cat.id,
        department_id=dept.id,
        location_id=loc_a.id,
        purchase_cost=Decimal("42000.00"),
        salvage_value=Decimal("4200.00"),
        current_book_value=Decimal("42000.00"),
        qr_payload="assetsphere://asset/AST-2026-0001",
        barcode_value="AST-2026-0001",
    )
    db_session.add(asset)
    db_session.flush()

    assignment = AssetAssignment(
        organization_id=org.id,
        asset_id=asset.id,
        user_id=user.id,
        checked_out_by_id=user.id,
        checkout_condition="excellent",
    )
    transfer = AssetTransfer(
        organization_id=org.id,
        asset_id=asset.id,
        from_location_id=loc_a.id,
        to_location_id=loc_b.id,
        transferred_by_id=user.id,
        reason="Cell calibration relocation",
    )
    event = AssetLifecycleEvent(
        organization_id=org.id,
        asset_id=asset.id,
        actor_user_id=user.id,
        event_type="commissioned",
        title="Asset commissioned into Lab 1",
    )
    db_session.add_all([assignment, transfer, event])
    db_session.commit()

    db_session.refresh(asset)
    assert len(asset.assignments) == 1
    assert len(asset.transfers) == 1
    assert len(asset.lifecycle_events) == 1

    dup = Asset(
        organization_id=org.id,
        asset_tag="AST-2026-0001",
        name="Duplicate Tag",
        qr_payload="x",
        barcode_value="x",
    )
    db_session.add(dup)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
