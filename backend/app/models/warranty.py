"""Warranty, VendorContract, and WarrantyClaim ORM models."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin


class Warranty(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Asset warranty registration and expiration tracking."""

    __tablename__ = "warranties"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    vendor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vendors.id", ondelete="SET NULL"),
        nullable=True,
    )
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    warranty_type: Mapped[str] = mapped_column(String(40), default="manufacturer", nullable=False)
    policy_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    coverage_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True, nullable=False)


class VendorContract(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Vendor service agreements, SLAs, and renewal tracking."""

    __tablename__ = "vendor_contracts"
    __table_args__ = (
        UniqueConstraint("organization_id", "contract_number", name="uq_vendor_contracts_org_num"),
    )

    contract_number: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    vendor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("vendors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    contract_type: Mapped[str] = mapped_column(String(40), default="sla", nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    annual_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    renewal_notice_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True, nullable=False)
    terms_summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class WarrantyClaim(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Warranty claim submission, adjudication, and financial recovery tracking."""

    __tablename__ = "warranty_claims"
    __table_args__ = (
        UniqueConstraint("organization_id", "claim_number", name="uq_warranty_claims_org_num"),
    )

    claim_number: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    warranty_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("warranties.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    submitted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    claim_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="submitted", index=True, nullable=False)
    claimed_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    recovered_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
