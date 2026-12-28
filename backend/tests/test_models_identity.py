"""ORM relationship and constraint tests for identity and multi-tenancy models."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import Base, build_engine
from app.models import DashboardPreference, Organization, RefreshToken, User


def test_identity_models_relationships_and_constraints() -> None:
    """Organizations, users, refresh tokens, and preferences persist with strict FKs."""
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        org = Organization(name="Acme Enterprise", slug="acme-enterprise", currency="USD")
        db.add(org)
        db.flush()

        user = User(
            organization_id=org.id,
            email="admin@acme.test",
            full_name="Alice Admin",
            password_hash="hashed-secret",
            role="org_admin",
        )
        db.add(user)
        db.flush()

        token = RefreshToken(
            organization_id=org.id,
            user_id=user.id,
            token_hash="sha256-digest-001",
            family_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        pref = DashboardPreference(
            organization_id=org.id,
            user_id=user.id,
            layout_config={"widgets": ["kpis", "asset_value_trend"]},
            default_theme="dark",
        )
        db.add_all([token, pref])
        db.commit()

        db.refresh(user)
        assert len(user.refresh_tokens) == 1
        assert user.dashboard_preference is not None
        assert user.dashboard_preference.default_theme == "dark"

        duplicate = User(
            organization_id=org.id,
            email="admin@acme.test",
            full_name="Dup",
            password_hash="hash",
            role="viewer",
        )
        db.add(duplicate)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    engine.dispose()
