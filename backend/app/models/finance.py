"""Depreciation ledger entries and asset disposal ORM models."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin


class DepreciationEntry(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Persisted monthly depreciation posting per asset and period."""

    __tablename__ = "depreciation_entries"
    __table_args__ = (
        UniqueConstraint("asset_id", "period_date", name="uq_depreciation_entries_asset_period"),
    )

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    period_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    period_index: Mapped[int] = mapped_column(Integer, nullable=False)
    method: Mapped[str] = mapped_column(String(32), nullable=False)
    opening_book_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    depreciation_expense: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    accumulated_depreciation: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    closing_book_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    posted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )


class AssetDisposal(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Financial disposal record capturing proceeds and gain/loss."""

    __tablename__ = "asset_disposals"
    __table_args__ = (
        UniqueConstraint("asset_id", name="uq_asset_disposals_asset_id"),
    )

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    disposal_method: Mapped[str] = mapped_column(String(40), nullable=False)
    disposal_date: Mapped[date] = mapped_column(Date, nullable=False)
    acquisition_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    accumulated_depreciation: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    net_book_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    proceeds: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    gain_or_loss: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
