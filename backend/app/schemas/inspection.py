"""Pydantic schemas for digital inspections, checklists, corrective actions, and compliance."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

SeverityLevel = Literal["none", "low", "medium", "high", "critical"]
ResponseType = Literal["pass_fail", "numeric", "text"]


class TemplateItemInput(BaseModel):
    """Single item inside a digital inspection checklist template."""

    order_index: int = Field(default=1, ge=1)
    prompt: str = Field(min_length=2, max_length=255)
    response_type: ResponseType = "pass_fail"
    is_required: bool = True
    severity_if_failed: Literal["low", "medium", "high", "critical"] = "medium"


class InspectionTemplateCreate(BaseModel):
    """Create a digital inspection checklist template."""

    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=40)
    category_id: uuid.UUID | None = None
    description: str | None = None
    items: list[TemplateItemInput] = Field(min_length=1)


class TemplateItemResponse(BaseModel):
    """Serialized checklist item."""

    id: uuid.UUID
    order_index: int
    prompt: str
    response_type: str
    is_required: bool
    severity_if_failed: str

    model_config = {"from_attributes": True}


class InspectionTemplateResponse(BaseModel):
    """Serialized digital checklist template."""

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    code: str
    category_id: uuid.UUID | None
    description: str | None
    is_active: bool
    items: list[TemplateItemResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InspectionCreate(BaseModel):
    """Schedule an asset inspection."""

    asset_id: uuid.UUID
    template_id: uuid.UUID
    inspector_id: uuid.UUID | None = None
    scheduled_date: date
    due_date: date | None = None
    notes: str | None = None


class InspectionResultInput(BaseModel):
    """Submitted answer for a template item during inspection execution."""

    template_item_id: uuid.UUID
    passed: bool
    response_value: str | None = Field(default=None, max_length=255)
    notes: str | None = None


class InspectionExecuteRequest(BaseModel):
    """Submit completed checklist items for an inspection."""

    notes: str | None = None
    create_work_order_on_failure: bool = True
    results: list[InspectionResultInput] = Field(min_length=1)


class InspectionResultResponse(BaseModel):
    """Serialized checklist response item."""

    id: uuid.UUID
    template_item_id: uuid.UUID
    passed: bool
    response_value: str | None
    notes: str | None
    severity: str

    model_config = {"from_attributes": True}


class InspectionResponse(BaseModel):
    """Serialized inspection record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    inspection_number: str
    asset_id: uuid.UUID
    template_id: uuid.UUID
    inspector_id: uuid.UUID | None
    scheduled_date: date
    due_date: date | None
    completed_at: datetime | None
    status: str
    outcome: str
    score: Decimal | None
    notes: str | None
    results: list[InspectionResultResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CorrectiveActionUpdate(BaseModel):
    """Advance corrective action resolution status."""

    status: Literal["open", "in_progress", "resolved", "verified"]
    assigned_to_id: uuid.UUID | None = None
    description: str | None = None


class CorrectiveActionResponse(BaseModel):
    """Serialized corrective action record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    inspection_id: uuid.UUID
    asset_id: uuid.UUID
    work_order_id: uuid.UUID | None
    title: str
    description: str | None
    severity: str
    status: str
    assigned_to_id: uuid.UUID | None
    due_date: date | None
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InspectionComplianceSummary(BaseModel):
    """Inspection pass rate and open defect summary."""

    total_inspections: int
    completed_inspections: int
    passed_count: int
    passed_with_findings_count: int
    failed_count: int
    overdue_count: int
    compliance_rate_pct: Decimal
    open_corrective_actions: int
