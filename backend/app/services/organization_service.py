"""Organization CRUD and settings service."""

import uuid
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.pagination import paginate_scalars
from app.models.organization import Organization
from app.schemas.organization import OrganizationCreate, OrganizationUpdate


def list_organizations(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
) -> tuple[list[Organization], int]:
    """List organizations with optional name/slug search."""
    stmt = select(Organization).order_by(Organization.name.asc())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Organization.name.ilike(pattern) | Organization.slug.ilike(pattern))
    return cast(
        tuple[list[Organization], int],
        paginate_scalars(db, cast(Any, stmt), page=page, page_size=page_size),
    )


def get_organization(db: Session, organization_id: uuid.UUID) -> Organization:
    """Fetch organization by UUID or raise NotFoundError."""
    org = db.get(Organization, organization_id)
    if org is None:
        raise NotFoundError("Organization not found")
    return org


def create_organization(db: Session, payload: OrganizationCreate) -> Organization:
    """Create a new organization ensuring unique slug."""
    normalized_slug = payload.slug.strip().lower()
    if db.scalars(select(Organization).where(Organization.slug == normalized_slug)).first():
        raise ConflictError("Organization slug already exists")
    org = Organization(
        name=payload.name.strip(),
        slug=normalized_slug,
        domain=payload.domain.strip() if payload.domain else None,
        currency=payload.currency.upper(),
        timezone=payload.timezone.strip(),
        fiscal_year_start_month=payload.fiscal_year_start_month,
        settings_json=payload.settings_json,
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


def update_organization(
    db: Session,
    organization_id: uuid.UUID,
    payload: OrganizationUpdate,
) -> Organization:
    """Update organization configuration attributes."""
    org = get_organization(db, organization_id)
    data = payload.model_dump(exclude_unset=True)
    if "currency" in data and data["currency"] is not None:
        data["currency"] = data["currency"].upper()
    for field, value in data.items():
        setattr(org, field, value)
    db.commit()
    db.refresh(org)
    return org
