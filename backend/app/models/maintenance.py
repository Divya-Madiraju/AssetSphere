"""Maintenance schedules, work orders, and technician service logs ORM models."""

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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin, utc_now


class MaintenanceSchedule(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Recurring preventive maintenance schedule tied to an asset."""

    __tablename__ = "maintenance_schedules"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    maintenance_type: Mapped[str] = mapped_column(
        String(32),
        default="preventive",
        nullable=False,
    )
    interval_days: Mapped[int] = mapped_column(Integer, default=90, nullable=False)
    next_due_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    last_generated_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_technician_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)


class WorkOrder(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Preventive or corrective maintenance work order."""

    __tablename__ = "work_orders"
    __table_args__ = (
        UniqueConstraint("organization_id", "work_order_number", name="uq_work_orders_org_number"),
    )

    work_order_number: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    schedule_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("maintenance_schedules.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    maintenance_type: Mapped[str] = mapped_column(
        String(32),
        default="corrective",
        index=True,
        nullable=False,
    )
    priority: Mapped[str] = mapped_column(String(24), default="medium", index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True, nullable=False)

    assigned_technician_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    requested_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    scheduled_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    downtime_hours: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    labor_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    parts_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    total_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    logs: Mapped[list["MaintenanceLog"]] = relationship(
        back_populates="work_order",
        cascade="all, delete-orphan",
    )


class MaintenanceLog(Base, UUIDMixin, TenantMixin):
    """Service notes, parts usage, and activity log on a work order."""

    __tablename__ = "maintenance_logs"

    work_order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("work_orders.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    entry_type: Mapped[str] = mapped_column(String(32), default="service_note", nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    hours_spent: Mapped[Decimal] = mapped_column(
        Numeric(6, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    cost_incurred: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    work_order: Mapped[WorkOrder] = relationship(back_populates="logs")
