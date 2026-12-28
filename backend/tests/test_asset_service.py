"""Unit tests for Asset registration, auto-tagging, category inheritance, and filtering."""

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models import AssetCategory, Organization, User
from app.schemas.asset import AssetCreate, AssetUpdate
from app.services.asset_service import create_asset, get_asset, list_assets, update_asset


def test_asset_registration_defaults_and_filtering(db_session: Session) -> None:
    """Assets auto-generate sequential tags, inherit category policy, and filter accurately."""
    org_a = Organization(name="Org Alpha", slug="asset-alpha")
    org_b = Organization(name="Org Beta", slug="asset-beta")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    user = User(
        organization_id=org_a.id,
        email="am@alpha.example.com",
        full_name="Asset Mgr",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    cat = AssetCategory(
        organization_id=org_a.id,
        name="Laptops",
        code="LAP",
        default_depreciation_method="declining_balance",
        default_useful_life_months=36,
        default_salvage_percent=Decimal("10.00"),
    )
    db_session.add_all([user, cat])
    db_session.flush()

    a1 = create_asset(
        db_session,
        organization_id=org_a.id,
        actor_user_id=user.id,
        actor_email=user.email,
        payload=AssetCreate(
            name="ThinkPad X1 Carbon",
            category_id=cat.id,
            purchase_cost=Decimal("2000.00"),
            manufacturer="Lenovo",
        ),
    )
    assert a1.asset_tag.endswith("-0001")
    assert a1.depreciation_method == "declining_balance"
    assert a1.useful_life_months == 36
    assert a1.salvage_value == Decimal("200.00")
    assert a1.current_book_value == Decimal("2000.00")

    a2 = create_asset(
        db_session,
        organization_id=org_a.id,
        actor_user_id=user.id,
        actor_email=user.email,
        payload=AssetCreate(
            name="MacBook Pro 16",
            purchase_cost=Decimal("3500.00"),
            manufacturer="Apple",
        ),
    )
    assert a2.asset_tag.endswith("-0002")

    with pytest.raises(ConflictError):
        create_asset(
            db_session,
            organization_id=org_a.id,
            actor_user_id=user.id,
            actor_email=user.email,
            payload=AssetCreate(asset_tag=a1.asset_tag, name="Duplicate"),
        )

    with pytest.raises(NotFoundError):
        get_asset(db_session, organization_id=org_b.id, asset_id=a1.id)

    updated = update_asset(
        db_session,
        organization_id=org_a.id,
        actor_user_id=user.id,
        actor_email=user.email,
        asset_id=a1.id,
        payload=AssetUpdate(condition="excellent"),
    )
    assert updated.condition == "excellent"

    filtered, total = list_assets(
        db_session,
        organization_id=org_a.id,
        search="Apple",
        min_cost=Decimal("3000.00"),
    )
    assert total == 1
    assert filtered[0].id == a2.id
