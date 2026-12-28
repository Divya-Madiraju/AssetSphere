"""Authentication business logic with rotating refresh tokens and reuse detection."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.rbac import Role, get_role_permissions
from app.core.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    needs_password_rehash,
    verify_password,
)
from app.models.base import utc_now
from app.models.organization import Organization
from app.models.user import DashboardPreference, RefreshToken, User
from app.schemas.auth import (
    AuthenticatedUserResponse,
    AuthSessionResponse,
    RegisterOrganizationRequest,
    TokenPairResponse,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def build_user_profile(user: User, org: Organization) -> AuthenticatedUserResponse:
    """Build serializable user payload with resolved role permissions."""
    perms = sorted(perm.value for perm in get_role_permissions(user.role))
    return AuthenticatedUserResponse(
        id=user.id,
        organization_id=org.id,
        organization_name=org.name,
        organization_slug=org.slug,
        currency=org.currency,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        job_title=user.job_title,
        is_active=user.is_active,
        permissions=perms,
        last_login_at=user.last_login_at,
    )


def _issue_session_tokens(
    db: Session,
    *,
    user: User,
    org: Organization,
    family_id: uuid.UUID | None = None,
    parent_token_id: uuid.UUID | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[AuthSessionResponse, uuid.UUID]:
    settings = get_settings()
    token_id = uuid.uuid4()
    resolved_family = family_id or uuid.uuid4()

    access_token = create_access_token(
        user_id=user.id,
        organization_id=org.id,
        role=user.role,
    )
    refresh_token = create_refresh_token(
        user_id=user.id,
        organization_id=org.id,
        family_id=resolved_family,
        token_id=token_id,
    )

    record = RefreshToken(
        id=token_id,
        organization_id=org.id,
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        family_id=resolved_family,
        parent_token_id=parent_token_id,
        expires_at=utc_now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        ip_address=ip_address,
        user_agent=user_agent[:255] if user_agent else None,
    )
    db.add(record)

    tokens = TokenPairResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    session = AuthSessionResponse(tokens=tokens, user=build_user_profile(user, org))
    return session, token_id


def register_organization_and_admin(
    db: Session,
    payload: RegisterOrganizationRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthSessionResponse:
    """Provision a new tenant organization and its initial Organization Admin user."""
    normalized_email = payload.email.strip().lower()
    if db.scalars(select(User).where(User.email == normalized_email)).first():
        raise ConflictError("An account with this email already exists")

    normalized_slug = payload.organization_slug.strip().lower()
    if db.scalars(select(Organization).where(Organization.slug == normalized_slug)).first():
        raise ConflictError("Organization slug is already taken")

    org = Organization(
        name=payload.organization_name.strip(),
        slug=normalized_slug,
        currency=payload.currency.upper(),
    )
    db.add(org)
    db.flush()

    user = User(
        organization_id=org.id,
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=Role.ORG_ADMIN.value,
        job_title="Organization Administrator",
        last_login_at=utc_now(),
    )
    db.add(user)
    db.flush()

    pref = DashboardPreference(
        organization_id=org.id,
        user_id=user.id,
        layout_config={
            "widgets": [
                "kpi_summary",
                "asset_status_distribution",
                "depreciation_trend",
                "maintenance_expenditure",
                "warranty_expirations",
                "procurement_spend",
            ]
        },
        default_theme="light",
    )
    db.add(pref)

    session, _ = _issue_session_tokens(
        db,
        user=user,
        org=org,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return session


def authenticate_user(
    db: Session,
    *,
    email: str,
    password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthSessionResponse:
    """Validate email/password credentials and issue an access + refresh token pair."""
    normalized_email = email.strip().lower()
    user = db.scalars(select(User).where(User.email == normalized_email)).first()
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        raise ForbiddenError("User account is deactivated")

    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise ForbiddenError("Organization is inactive")

    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = utc_now()

    session, _ = _issue_session_tokens(
        db,
        user=user,
        org=org,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return session


def rotate_refresh_token(
    db: Session,
    *,
    raw_refresh_token: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthSessionResponse:
    """Rotate a valid refresh token or revoke the entire family if reuse is detected."""
    try:
        decode_token(raw_refresh_token, expected_type="refresh")
    except TokenValidationError as exc:
        raise UnauthorizedError("Invalid or expired refresh token") from exc

    digest = hash_token(raw_refresh_token)
    stored = db.scalars(select(RefreshToken).where(RefreshToken.token_hash == digest)).first()
    if stored is None:
        raise UnauthorizedError("Refresh token not recognized")

    now = utc_now()
    if stored.revoked_at is not None:
        # Token reuse indicates theft; revoke entire token family immediately.
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == stored.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        raise UnauthorizedError("Refresh token reuse detected; session revoked")

    if _ensure_utc(stored.expires_at) <= now:
        stored.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh token has expired")

    user = db.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive")
    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise ForbiddenError("Organization is inactive")

    session, new_token_id = _issue_session_tokens(
        db,
        user=user,
        org=org,
        family_id=stored.family_id,
        parent_token_id=stored.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    stored.revoked_at = now
    stored.replaced_by_token_id = new_token_id
    db.commit()
    return session


def revoke_refresh_token(db: Session, *, raw_refresh_token: str, user_id: uuid.UUID) -> None:
    """Revoke a specific refresh token family on user logout."""
    digest = hash_token(raw_refresh_token)
    stored = db.scalars(
        select(RefreshToken).where(
            RefreshToken.token_hash == digest,
            RefreshToken.user_id == user_id,
        )
    ).first()
    if stored is not None and stored.revoked_at is None:
        now = utc_now()
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == stored.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()


def revoke_all_user_tokens(db: Session, *, user_id: uuid.UUID) -> None:
    """Revoke every active refresh token belonging to a user."""
    now = utc_now()
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()


def change_user_password(
    db: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    """Verify current password, update hash, and revoke active refresh tokens."""
    if not verify_password(current_password, user.password_hash):
        raise UnauthorizedError("Current password is incorrect")
    user.password_hash = hash_password(new_password)
    revoke_all_user_tokens(db, user_id=user.id)
    db.commit()
