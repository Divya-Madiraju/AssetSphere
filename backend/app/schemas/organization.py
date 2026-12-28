"""Pydantic schemas for enterprise Organization management."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    """Create a new tenant organization (Super Admin)."""

    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    domain: str | None = Field(default=None, max_length=160)
    currency: str = Field(default="USD", min_length=3, max_length=10)
    timezone: str = Field(default="UTC", min_length=2, max_length=64)
    fiscal_year_start_month: int = Field(default=1, ge=1, le=12)
    settings_json: dict[str, Any] = Field(default_factory=dict)


class OrganizationUpdate(BaseModel):
    """Update tenant organization settings."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    domain: str | None = Field(default=None, max_length=160)
    currency: str | None = Field(default=None, min_length=3, max_length=10)
    timezone: str | None = Field(default=None, min_length=2, max_length=64)
    fiscal_year_start_month: int | None = Field(default=None, ge=1, le=12)
    is_active: bool | None = None
    settings_json: dict[str, Any] | None = None


class OrganizationResponse(BaseModel):
    """Serialized Organization DTO."""

    id: uuid.UUID
    name: str
    slug: str
    domain: str | None
    currency: str
    timezone: str
    fiscal_year_start_month: int
    is_active: bool
    settings_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
