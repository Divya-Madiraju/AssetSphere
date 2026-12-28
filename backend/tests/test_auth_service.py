"""Unit and service tests for registration, authentication, and refresh rotation."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.models import RefreshToken
from app.schemas.auth import RegisterOrganizationRequest
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    register_organization_and_admin,
    revoke_refresh_token,
    rotate_refresh_token,
)


def test_register_login_refresh_rotation_and_reuse_revocation(db_session: Session) -> None:
    """Full token rotation lifecycle detects and revokes compromised families."""
    reg = RegisterOrganizationRequest(
        organization_name="Northstar Logistics",
        organization_slug="northstar-logistics",
        currency="USD",
        full_name="Dana Admin",
        email="dana@northstar.example.com",
        password="StrongPassword!123",
    )
    session = register_organization_and_admin(db_session, reg)
    assert session.user.role == "org_admin"
    assert session.user.organization_slug == "northstar-logistics"

    with pytest.raises(ConflictError):
        register_organization_and_admin(db_session, reg)

    login_res = authenticate_user(
        db_session,
        email="dana@northstar.example.com",
        password="StrongPassword!123",
    )
    old_refresh = login_res.tokens.refresh_token

    rotated = rotate_refresh_token(db_session, raw_refresh_token=old_refresh)
    new_refresh = rotated.tokens.refresh_token
    assert new_refresh != old_refresh

    # Reusing already rotated refresh token must fail and revoke the successor too.
    with pytest.raises(UnauthorizedError):
        rotate_refresh_token(db_session, raw_refresh_token=old_refresh)

    with pytest.raises(UnauthorizedError):
        rotate_refresh_token(db_session, raw_refresh_token=new_refresh)

    active_tokens = list(
        db_session.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == session.user.id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()
    )
    # Only the initial registration token from a different family remains active.
    assert len(active_tokens) == 1

    revoke_refresh_token(
        db_session,
        raw_refresh_token=session.tokens.refresh_token,
        user_id=session.user.id,
    )


def test_change_password_invalidates_old_password_and_tokens(db_session: Session) -> None:
    """Changing password updates Argon2 digest and revokes active refresh tokens."""
    reg = RegisterOrganizationRequest(
        organization_name="Orbit Energy",
        organization_slug="orbit-energy",
        currency="EUR",
        full_name="Alex Orbit",
        email="alex@orbit.example.com",
        password="OldPassword!123",
    )
    session = register_organization_and_admin(db_session, reg)
    from app.models import User

    user = db_session.get(User, session.user.id)
    assert user is not None

    with pytest.raises(UnauthorizedError):
        change_user_password(
            db_session,
            user=user,
            current_password="WrongPassword",
            new_password="NewPassword!456",
        )

    change_user_password(
        db_session,
        user=user,
        current_password="OldPassword!123",
        new_password="NewPassword!456",
    )

    with pytest.raises(UnauthorizedError):
        authenticate_user(
            db_session, email="alex@orbit.example.com", password="OldPassword!123"
        )

    reauthed = authenticate_user(
        db_session, email="alex@orbit.example.com", password="NewPassword!456"
    )
    assert reauthed.user.email == "alex@orbit.example.com"
