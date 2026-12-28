"""Unit tests for organization CRUD and configuration service."""

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.schemas.organization import OrganizationCreate, OrganizationUpdate
from app.services.organization_service import (
    create_organization,
    get_organization,
    list_organizations,
    update_organization,
)


def test_organization_create_list_and_update(db_session: Session) -> None:
    """Organizations support creation, duplicate slug rejection, search, and updates."""
    created = create_organization(
        db_session,
        OrganizationCreate(
            name="Apex Manufacturing",
            slug="apex-mfg",
            currency="usd",
            fiscal_year_start_month=4,
        ),
    )
    assert created.currency == "USD"
    assert created.fiscal_year_start_month == 4

    with pytest.raises(ConflictError):
        create_organization(
            db_session,
            OrganizationCreate(name="Dup", slug="apex-mfg"),
        )

    fetched = get_organization(db_session, created.id)
    assert fetched.slug == "apex-mfg"

    updated = update_organization(
        db_session,
        created.id,
        OrganizationUpdate(name="Apex Global Mfg", currency="eur"),
    )
    assert updated.name == "Apex Global Mfg"
    assert updated.currency == "EUR"

    items, total = list_organizations(db_session, search="apex")
    assert total == 1
    assert items[0].id == created.id
