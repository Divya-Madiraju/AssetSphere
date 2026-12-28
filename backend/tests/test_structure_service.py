"""Unit tests for departments, locations, and asset category services."""

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Organization
from app.schemas.structure import (
    AssetCategoryCreate,
    AssetCategoryUpdate,
    DepartmentCreate,
    DepartmentUpdate,
    LocationCreate,
    LocationUpdate,
)
from app.services.structure_service import (
    create_category,
    create_department,
    create_location,
    list_categories,
    list_departments,
    list_locations,
    update_category,
    update_department,
    update_location,
)


def test_structure_crud_and_isolation(db_session: Session) -> None:
    """Departments, locations, and categories enforce uniqueness and tenant scoping."""
    org_a = Organization(name="Org A", slug="struct-a")
    org_b = Organization(name="Org B", slug="struct-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    dept = create_department(
        db_session,
        organization_id=org_a.id,
        payload=DepartmentCreate(name="IT Operations", code="it-ops", cost_center="CC-200"),
    )
    assert dept.code == "IT-OPS"

    with pytest.raises(ConflictError):
        create_department(
            db_session,
            organization_id=org_a.id,
            payload=DepartmentCreate(name="Dup", code="IT-OPS"),
        )

    with pytest.raises(BadRequestError):
        update_department(
            db_session,
            organization_id=org_a.id,
            department_id=dept.id,
            payload=DepartmentUpdate(parent_id=dept.id),
        )

    with pytest.raises(NotFoundError):
        update_department(
            db_session,
            organization_id=org_b.id,
            department_id=dept.id,
            payload=DepartmentUpdate(name="Cross-tenant"),
        )

    loc = create_location(
        db_session,
        organization_id=org_a.id,
        payload=LocationCreate(name="Austin Data Center", code="AUS-DC1", city="Austin"),
    )
    loc = update_location(
        db_session,
        organization_id=org_a.id,
        location_id=loc.id,
        payload=LocationUpdate(floor="2F"),
    )
    assert loc.floor == "2F"

    cat = create_category(
        db_session,
        organization_id=org_a.id,
        payload=AssetCategoryCreate(
            name="Servers",
            code="SRV",
            default_depreciation_method="declining_balance",
            default_useful_life_months=48,
            default_salvage_percent=Decimal("15.00"),
        ),
    )
    cat = update_category(
        db_session,
        organization_id=org_a.id,
        category_id=cat.id,
        payload=AssetCategoryUpdate(default_useful_life_months=60),
    )
    assert cat.default_useful_life_months == 60

    assert list_departments(db_session, organization_id=org_a.id)[1] == 1
    assert list_locations(db_session, organization_id=org_a.id, search="Austin")[1] == 1
    assert list_categories(db_session, organization_id=org_a.id)[1] == 1
