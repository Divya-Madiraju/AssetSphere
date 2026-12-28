"""Tests for asset check-out, check-in, transfer, retirement, and lifecycle history."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError
from app.core.security import hash_password
from app.models import Asset, Department, Location, Organization, User
from app.services.asset_workflow_service import (
    checkin_asset,
    checkout_asset,
    get_asset_lifecycle_history,
    retire_asset,
    transfer_asset,
)


def test_asset_checkout_checkin_transfer_and_retire_workflow(db_session: Session) -> None:
    """Full operational workflow updates custody, locations, status, and timeline."""
    org = Organization(name="Workflow Org", slug="wf-org")
    db_session.add(org)
    db_session.flush()

    u1 = User(
        organization_id=org.id,
        email="u1@wf.example.com",
        full_name="User One",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    u2 = User(
        organization_id=org.id,
        email="u2@wf.example.com",
        full_name="User Two",
        password_hash=hash_password("Pass1234!"),
        role="viewer",
    )
    loc1 = Location(organization_id=org.id, name="HQ", code="HQ")
    loc2 = Location(organization_id=org.id, name="Branch", code="BR1")
    dept = Department(organization_id=org.id, name="Field Ops", code="OPS")
    db_session.add_all([u1, u2, loc1, loc2, dept])
    db_session.flush()

    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-2026-0100",
        name="Fluke Thermal Camera",
        location_id=loc1.id,
        purchase_cost=Decimal("4500.00"),
        current_book_value=Decimal("4500.00"),
        qr_payload="assetsphere://asset/AST-2026-0100",
        barcode_value="AST-2026-0100",
    )
    db_session.add(asset)
    db_session.commit()

    assignment = checkout_asset(
        db_session,
        organization_id=org.id,
        actor_user_id=u1.id,
        actor_email=u1.email,
        asset_id=asset.id,
        assignee_user_id=u2.id,
        due_date=date(2027, 1, 15),
        checkout_condition="excellent",
    )
    assert assignment.user_id == u2.id
    db_session.refresh(asset)
    assert asset.status == "assigned"

    # Double checkout must fail
    with pytest.raises(ConflictError):
        checkout_asset(
            db_session,
            organization_id=org.id,
            actor_user_id=u1.id,
            actor_email=u1.email,
            asset_id=asset.id,
            assignee_user_id=u1.id,
        )

    transfer = transfer_asset(
        db_session,
        organization_id=org.id,
        actor_user_id=u1.id,
        actor_email=u1.email,
        asset_id=asset.id,
        to_location_id=loc2.id,
        to_department_id=dept.id,
        to_user_id=u1.id,
        reason="Field team dispatch",
    )
    assert transfer.from_location_id == loc1.id
    assert transfer.to_location_id == loc2.id

    checked_in = checkin_asset(
        db_session,
        organization_id=org.id,
        actor_user_id=u1.id,
        actor_email=u1.email,
        asset_id=asset.id,
        checkin_condition="good",
    )
    assert checked_in.status == "in_stock"
    assert checked_in.custodian_user_id is None

    retired = retire_asset(
        db_session,
        organization_id=org.id,
        actor_user_id=u1.id,
        actor_email=u1.email,
        asset_id=asset.id,
        reason="End of service life",
    )
    assert retired.status == "retired"

    with pytest.raises(BadRequestError):
        checkout_asset(
            db_session,
            organization_id=org.id,
            actor_user_id=u1.id,
            actor_email=u1.email,
            asset_id=asset.id,
            assignee_user_id=u1.id,
        )

    events, assignments, transfers = get_asset_lifecycle_history(
        db_session,
        organization_id=org.id,
        asset_id=asset.id,
    )
    assert len(events) == 4
    assert len(assignments) == 2
    assert len(transfers) == 1
