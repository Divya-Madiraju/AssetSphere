"""Inspection checklists, scheduled inspections, results, and corrective actions ORM models."""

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
from app.models.base import TenantMixin, TimestampMixin, UUIDMixin


class InspectionTemplate(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Reusable digital inspection checklist template."""

    __tablename__ = "inspection_templates"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_inspection_templates_org_code"),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    code: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("asset_categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    items: Mapped[list["InspectionTemplateItem"]] = relationship(
        back_populates="template",
        cascade="all, delete-orphan",
        order_by="InspectionTemplateItem.order_index.asc()",
    )


class InspectionTemplateItem(Base, UUIDMixin, TenantMixin):
    """Individual checklist line item inside an inspection template."""

    __tablename__ = "inspection_template_items"

    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inspection_templates.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    prompt: Mapped[str] = mapped_column(String(255), nullable=False)
    response_type: Mapped[str] = mapped_column(String(24), default="pass_fail", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    severity_if_failed: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)

    template: Mapped[InspectionTemplate] = relationship(back_populates="items")


class Inspection(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Scheduled or completed digital inspection of an asset."""

    __tablename__ = "inspections"
    __table_args__ = (
        UniqueConstraint("organization_id", "inspection_number", name="uq_inspections_org_num"),
    )

    inspection_number: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inspection_templates.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    inspector_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    scheduled_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", index=True, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), default="pending", index=True, nullable=False)
    score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    results: Mapped[list["InspectionResult"]] = relationship(
        back_populates="inspection",
        cascade="all, delete-orphan",
    )


class InspectionResult(Base, UUIDMixin, TenantMixin):
    """Recorded response for one checklist item during an inspection."""

    __tablename__ = "inspection_results"

    inspection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inspections.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    template_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inspection_template_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    response_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(24), default="none", nullable=False)

    inspection: Mapped[Inspection] = relationship(back_populates="results")


class CorrectiveAction(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """Defect corrective action generated from a failed inspection item."""

    __tablename__ = "corrective_actions"

    inspection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inspections.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    work_order_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("work_orders.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(24), default="medium", index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True, nullable=False)
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
