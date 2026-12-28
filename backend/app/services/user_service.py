"""User management and dashboard customization business logic."""

import uuid
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError
from app.core.pagination import paginate_scalars
from app.core.rbac import Role
from app.core.security import hash_password
from app.core.tenancy import get_scoped_record
from app.models.user import DashboardPreference, User
from app.schemas.user import DashboardPreferenceUpdate, UserCreate, UserUpdate

DEFAULT_WIDGET_LAYOUT: dict[str, Any] = {
    "widgets": [
        "kpi_summary",
        "asset_status_distribution",
        "depreciation_trend",
        "maintenance_expenditure",
        "warranty_expirations",
        "procurement_spend",
    ]
}


def list_users(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> tuple[list[User], int]:
    """List users strictly scoped to an organization."""
    stmt = (
        select(User)
        .where(User.organization_id == organization_id)
        .order_by(User.full_name.asc())
    )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(User.full_name.ilike(pattern) | User.email.ilike(pattern))
    if role:
        stmt = stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)
    return cast(
        tuple[list[User], int],
        paginate_scalars(db, cast(Any, stmt), page=page, page_size=page_size),
    )


def create_user(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_role: Role,
    payload: UserCreate,
) -> User:
    """Provision a new user inside the tenant, enforcing privilege escalation rules."""
    if payload.role == Role.SUPER_ADMIN and actor_role != Role.SUPER_ADMIN:
        raise ForbiddenError("Only Super Admin may assign the super_admin role")

    normalized_email = payload.email.strip().lower()
    if db.scalars(select(User).where(User.email == normalized_email)).first():
        raise ConflictError("A user with this email already exists")

    user = User(
        organization_id=organization_id,
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        job_title=payload.job_title.strip() if payload.job_title else None,
        phone=payload.phone.strip() if payload.phone else None,
    )
    db.add(user)
    db.flush()

    pref = DashboardPreference(
        organization_id=organization_id,
        user_id=user.id,
        layout_config=dict(DEFAULT_WIDGET_LAYOUT),
        default_theme="light",
    )
    db.add(pref)
    db.commit()
    db.refresh(user)
    return user


def update_user(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    actor_role: Role,
    user_id: uuid.UUID,
    payload: UserUpdate,
) -> User:
    """Update a tenant user while preventing self-lockout and privilege escalation."""
    user = get_scoped_record(db, User, user_id, organization_id, resource_name="User")
    data = payload.model_dump(exclude_unset=True)

    if "role" in data and data["role"] is not None:
        new_role: Role = data["role"]
        if new_role == Role.SUPER_ADMIN and actor_role != Role.SUPER_ADMIN:
            raise ForbiddenError("Only Super Admin may grant super_admin role")
        if user.id == actor_user_id and new_role != actor_role:
            raise ForbiddenError("You cannot demote or alter your own role")
        data["role"] = new_role.value

    if data.get("is_active") is False and user.id == actor_user_id:
        raise ForbiddenError("You cannot deactivate your own account")

    for field, value in data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


def get_dashboard_preference(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> DashboardPreference:
    """Return user's dashboard preferences, initializing defaults if absent."""
    pref = db.scalars(
        select(DashboardPreference).where(
            DashboardPreference.user_id == user_id,
            DashboardPreference.organization_id == organization_id,
        )
    ).first()
    if pref is None:
        pref = DashboardPreference(
            organization_id=organization_id,
            user_id=user_id,
            layout_config=dict(DEFAULT_WIDGET_LAYOUT),
            default_theme="light",
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def update_dashboard_preference(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: DashboardPreferenceUpdate,
) -> DashboardPreference:
    """Persist updated widget layout and theme preference."""
    pref = get_dashboard_preference(db, organization_id=organization_id, user_id=user_id)
    pref.layout_config = payload.layout_config
    pref.default_theme = payload.default_theme
    db.commit()
    db.refresh(pref)
    return pref
