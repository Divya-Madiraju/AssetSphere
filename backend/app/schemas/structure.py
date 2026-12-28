"""Pydantic schemas for departments, locations, and asset categories."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

DepreciationMethod = Literal["straight_line", "declining_balance"]


class DepartmentCreate(BaseModel):
    """Create an organizational department."""

    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=1, max_length=32)
    cost_center: str | None = Field(default=None, max_length=40)
    manager_user_id: uuid.UUID | None = None
    parent_id: uuid.UUID | None = None
    description: str | None = Field(default=None, max_length=500)


class DepartmentUpdate(BaseModel):
    """Update an organizational department."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    cost_center: str | None = Field(default=None, max_length=40)
    manager_user_id: uuid.UUID | None = None
    parent_id: uuid.UUID | None = None
    description: str | None = Field(default=None, max_length=500)


class DepartmentResponse(BaseModel):
    """Serialized department record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    code: str
    cost_center: str | None
    manager_user_id: uuid.UUID | None
    parent_id: uuid.UUID | None
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LocationCreate(BaseModel):
    """Create a physical asset location."""

    name: str = Field(min_length=2, max_length=140)
    code: str = Field(min_length=1, max_length=32)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    building: str | None = Field(default=None, max_length=80)
    floor: str | None = Field(default=None, max_length=40)
    room: str | None = Field(default=None, max_length=40)


class LocationUpdate(BaseModel):
    """Update a physical location."""

    name: str | None = Field(default=None, min_length=2, max_length=140)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    building: str | None = Field(default=None, max_length=80)
    floor: str | None = Field(default=None, max_length=40)
    room: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class LocationResponse(BaseModel):
    """Serialized location record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    code: str
    address: str | None
    city: str | None
    country: str | None
    building: str | None
    floor: str | None
    room: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssetCategoryCreate(BaseModel):
    """Create an asset category with default depreciation policy."""

    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=1, max_length=32)
    parent_id: uuid.UUID | None = None
    default_depreciation_method: DepreciationMethod = "straight_line"
    default_useful_life_months: int = Field(default=60, ge=1, le=600)
    default_salvage_percent: Decimal = Field(default=Decimal("10.00"), ge=0, le=90)
    description: str | None = Field(default=None, max_length=500)


class AssetCategoryUpdate(BaseModel):
    """Update an asset category."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    parent_id: uuid.UUID | None = None
    default_depreciation_method: DepreciationMethod | None = None
    default_useful_life_months: int | None = Field(default=None, ge=1, le=600)
    default_salvage_percent: Decimal | None = Field(default=None, ge=0, le=90)
    description: str | None = Field(default=None, max_length=500)


class AssetCategoryResponse(BaseModel):
    """Serialized asset category record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    code: str
    parent_id: uuid.UUID | None
    default_depreciation_method: str
    default_useful_life_months: int
    default_salvage_percent: Decimal
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
