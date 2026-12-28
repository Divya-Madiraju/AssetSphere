"""Pydantic schemas for assets, workflows, transfers, lifecycle events, and bulk import."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

AssetStatus = Literal[
    "draft",
    "in_stock",
    "assigned",
    "in_maintenance",
    "in_inspection",
    "retired",
    "disposed",
    "lost",
]
AssetCondition = Literal["excellent", "good", "fair", "poor", "damaged", "beyond_repair"]
DepreciationMethod = Literal["straight_line", "declining_balance"]


class AssetCreate(BaseModel):
    """Register a new organizational asset."""

    asset_tag: str | None = Field(default=None, max_length=64)
    serial_number: str | None = Field(default=None, max_length=120)
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    category_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    location_id: uuid.UUID | None = None
    custodian_user_id: uuid.UUID | None = None
    status: AssetStatus = "in_stock"
    condition: AssetCondition = "good"
    manufacturer: str | None = Field(default=None, max_length=120)
    model_name: str | None = Field(default=None, max_length=120)
    purchase_date: date | None = None
    in_service_date: date | None = None
    purchase_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    salvage_value: Decimal | None = Field(default=None, ge=0)
    useful_life_months: int | None = Field(default=None, ge=1, le=600)
    depreciation_method: DepreciationMethod | None = None
    declining_factor: Decimal = Field(default=Decimal("2.00"), gt=0, le=5)
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class AssetUpdate(BaseModel):
    """Update editable asset attributes."""

    serial_number: str | None = Field(default=None, max_length=120)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = None
    category_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    location_id: uuid.UUID | None = None
    condition: AssetCondition | None = None
    manufacturer: str | None = Field(default=None, max_length=120)
    model_name: str | None = Field(default=None, max_length=120)
    purchase_date: date | None = None
    in_service_date: date | None = None
    salvage_value: Decimal | None = Field(default=None, ge=0)
    useful_life_months: int | None = Field(default=None, ge=1, le=600)
    depreciation_method: DepreciationMethod | None = None
    metadata_json: dict[str, Any] | None = None


class AssetResponse(BaseModel):
    """Serialized Asset record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    asset_tag: str
    serial_number: str | None
    name: str
    description: str | None
    category_id: uuid.UUID | None
    department_id: uuid.UUID | None
    location_id: uuid.UUID | None
    custodian_user_id: uuid.UUID | None
    status: str
    condition: str
    manufacturer: str | None
    model_name: str | None
    purchase_date: date | None
    in_service_date: date | None
    purchase_cost: Decimal
    salvage_value: Decimal
    useful_life_months: int
    depreciation_method: str
    declining_factor: Decimal
    accumulated_depreciation: Decimal
    current_book_value: Decimal
    vendor_id: uuid.UUID | None
    purchase_order_id: uuid.UUID | None
    qr_payload: str
    barcode_value: str
    metadata_json: dict[str, Any]
    disposed_at: datetime | None
    disposal_method: str | None
    disposal_proceeds: Decimal | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssetCheckoutRequest(BaseModel):
    """Assign and check out an asset to a user."""

    user_id: uuid.UUID
    due_date: date | None = None
    checkout_condition: AssetCondition = "good"
    notes: str | None = None


class AssetCheckinRequest(BaseModel):
    """Check an assigned asset back into inventory."""

    checkin_condition: AssetCondition = "good"
    location_id: uuid.UUID | None = None
    notes: str | None = None


class AssetTransferRequest(BaseModel):
    """Relocate or reassign an asset across location, department, or custodian."""

    to_location_id: uuid.UUID | None = None
    to_department_id: uuid.UUID | None = None
    to_user_id: uuid.UUID | None = None
    reason: str | None = Field(default=None, max_length=500)


class AssetRetireRequest(BaseModel):
    """Retire an asset from active service."""

    reason: str = Field(min_length=3, max_length=500)
    target_status: Literal["retired", "lost"] = "retired"


class AssetAssignmentResponse(BaseModel):
    """Serialized assignment record."""

    id: uuid.UUID
    asset_id: uuid.UUID
    user_id: uuid.UUID
    checked_out_by_id: uuid.UUID | None
    checked_out_at: datetime
    due_date: date | None
    checked_in_at: datetime | None
    checkout_condition: str
    checkin_condition: str | None
    notes: str | None

    model_config = {"from_attributes": True}


class AssetTransferResponse(BaseModel):
    """Serialized transfer record."""

    id: uuid.UUID
    asset_id: uuid.UUID
    from_location_id: uuid.UUID | None
    to_location_id: uuid.UUID | None
    from_department_id: uuid.UUID | None
    to_department_id: uuid.UUID | None
    from_user_id: uuid.UUID | None
    to_user_id: uuid.UUID | None
    transferred_by_id: uuid.UUID | None
    transferred_at: datetime
    reason: str | None

    model_config = {"from_attributes": True}


class AssetLifecycleEventResponse(BaseModel):
    """Serialized asset lifecycle event."""

    id: uuid.UUID
    asset_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    event_type: str
    title: str
    description: str | None
    details_json: dict[str, Any]
    occurred_at: datetime

    model_config = {"from_attributes": True}


class BulkImportErrorItem(BaseModel):
    """Row-level error reported during CSV asset import."""

    row_number: int
    asset_tag: str | None = None
    error: str


class BulkImportResponse(BaseModel):
    """Summary of a bulk CSV asset import operation."""

    created_count: int
    skipped_count: int
    created_tags: list[str]
    errors: list[BulkImportErrorItem]
