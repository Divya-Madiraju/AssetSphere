"""Pydantic schemas for maintenance schedules, work orders, logs, and analytics."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

MaintenanceType = Literal["preventive", "corrective", "emergency", "predictive"]
WorkOrderPriority = Literal["low", "medium", "high", "critical"]
WorkOrderStatus = Literal["open", "scheduled", "in_progress", "on_hold", "completed", "cancelled"]


class MaintenanceScheduleCreate(BaseModel):
    """Create a recurring preventive maintenance schedule."""

    asset_id: uuid.UUID
    title: str = Field(min_length=2, max_length=180)
    maintenance_type: MaintenanceType = "preventive"
    interval_days: int = Field(default=90, ge=1, le=3650)
    next_due_date: date
    assigned_technician_id: uuid.UUID | None = None
    estimated_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    instructions: str | None = None


class MaintenanceScheduleUpdate(BaseModel):
    """Update a preventive maintenance schedule."""

    title: str | None = Field(default=None, min_length=2, max_length=180)
    interval_days: int | None = Field(default=None, ge=1, le=3650)
    next_due_date: date | None = None
    assigned_technician_id: uuid.UUID | None = None
    estimated_cost: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None
    instructions: str | None = None


class MaintenanceScheduleResponse(BaseModel):
    """Serialized maintenance schedule DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    asset_id: uuid.UUID
    title: str
    maintenance_type: str
    interval_days: int
    next_due_date: date
    last_generated_date: date | None
    assigned_technician_id: uuid.UUID | None
    estimated_cost: Decimal
    is_active: bool
    instructions: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkOrderCreate(BaseModel):
    """Create a maintenance work order."""

    asset_id: uuid.UUID
    title: str = Field(min_length=2, max_length=180)
    description: str | None = None
    maintenance_type: MaintenanceType = "corrective"
    priority: WorkOrderPriority = "medium"
    assigned_technician_id: uuid.UUID | None = None
    scheduled_date: date | None = None
    due_date: date | None = None


class WorkOrderUpdate(BaseModel):
    """Update work order scheduling, technician, or status."""

    title: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = None
    priority: WorkOrderPriority | None = None
    status: Literal["open", "scheduled", "in_progress", "on_hold", "cancelled"] | None = None
    assigned_technician_id: uuid.UUID | None = None
    scheduled_date: date | None = None
    due_date: date | None = None


class WorkOrderCompleteRequest(BaseModel):
    """Complete a work order with repair cost, downtime, and resolution notes."""

    downtime_hours: Decimal = Field(default=Decimal("0.00"), ge=0)
    labor_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    parts_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    resolution_notes: str = Field(min_length=2, max_length=2000)


class MaintenanceLogCreate(BaseModel):
    """Append a technician service record entry to a work order."""

    entry_type: str = Field(default="service_note", max_length=32)
    notes: str = Field(min_length=2, max_length=2000)
    hours_spent: Decimal = Field(default=Decimal("0.00"), ge=0)
    cost_incurred: Decimal = Field(default=Decimal("0.00"), ge=0)


class MaintenanceLogResponse(BaseModel):
    """Serialized maintenance log entry."""

    id: uuid.UUID
    work_order_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    entry_type: str
    notes: str
    hours_spent: Decimal
    cost_incurred: Decimal
    logged_at: datetime

    model_config = {"from_attributes": True}


class WorkOrderResponse(BaseModel):
    """Serialized work order DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    work_order_number: str
    asset_id: uuid.UUID
    schedule_id: uuid.UUID | None
    title: str
    description: str | None
    maintenance_type: str
    priority: str
    status: str
    assigned_technician_id: uuid.UUID | None
    requested_by_id: uuid.UUID | None
    scheduled_date: date | None
    due_date: date | None
    started_at: datetime | None
    completed_at: datetime | None
    downtime_hours: Decimal
    labor_cost: Decimal
    parts_cost: Decimal
    total_cost: Decimal
    resolution_notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MaintenanceAnalyticsResponse(BaseModel):
    """Aggregated maintenance KPI and performance analytics."""

    total_work_orders: int
    open_work_orders: int
    in_progress_work_orders: int
    completed_work_orders: int
    overdue_work_orders: int
    preventive_count: int
    corrective_count: int
    total_repair_cost: Decimal
    total_downtime_hours: Decimal
    avg_downtime_hours: Decimal
