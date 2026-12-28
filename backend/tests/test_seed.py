"""Tests for idempotent multi-tenant enterprise demo seeding."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Asset, Organization, User
from app.seed import seed_enterprise_data


def test_seed_enterprise_data_is_idempotent_and_multi_tenant(db_session: Session) -> None:
    """Seeding creates multi-tenant demo data across all 8 roles and skips duplicates."""
    first = seed_enterprise_data(db_session)
    assert first["organizations_created"] == 2
    assert first["assets_created"] == 11

    second = seed_enterprise_data(db_session)
    assert second["organizations_created"] == 0

    orgs = list(db_session.scalars(select(Organization)).all())
    assert len(orgs) == 2
    users = list(db_session.scalars(select(User)).all())
    assert len(users) == 9
    assets = list(db_session.scalars(select(Asset)).all())
    assert len(assets) == 11
