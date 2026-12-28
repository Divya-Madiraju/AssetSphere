"""Organizational structure ORM models: Department, Location, and AssetCategory."""

import uuid
from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin


class Department(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Organizational department or cost center."""

    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_departments_org_code"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    cost_center: Mapped[str | None] = mapped_column(String(40), nullable=True)
    manager_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)


class Location(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Physical site, building, floor, or storage facility."""

    __tablename__ = "locations"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_locations_org_code"),
    )

    name: Mapped[str] = mapped_column(String(140), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    building: Mapped[str | None] = mapped_column(String(80), nullable=True)
    floor: Mapped[str | None] = mapped_column(String(40), nullable=True)
    room: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AssetCategory(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Asset taxonomy with default depreciation policy."""

    __tablename__ = "asset_categories"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_asset_categories_org_code"),
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("asset_categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    default_depreciation_method: Mapped[str] = mapped_column(
        String(32),
        default="straight_line",
        nullable=False,
    )
    default_useful_life_months: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    default_salvage_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal("10.00"),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
