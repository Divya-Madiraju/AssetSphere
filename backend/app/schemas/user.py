"""Pydantic schemas for tenant user management and dashboard customization."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field

from app.core.rbac import Role


class UserCreate(BaseModel):
    """Create a user inside the organization."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    role: Role = Role.VIEWER
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)


class UserUpdate(BaseModel):
    """Update user profile, role assignment, or activation state."""

    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role: Role | None = None
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class UserResponse(BaseModel):
    """Serialized user record."""

    id: uuid.UUID
    organization_id: uuid.UUID
    email: str
    full_name: str
    role: str
    job_title: str | None
    phone: str | None
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DashboardPreferenceUpdate(BaseModel):
    """Persist user-customized dashboard widget arrangement and theme."""

    layout_config: dict[str, Any]
    default_theme: Literal["light", "dark"] = "light"


class DashboardPreferenceResponse(BaseModel):
    """Serialized dashboard preference payload."""

    user_id: uuid.UUID
    organization_id: uuid.UUID
    layout_config: dict[str, Any]
    default_theme: str
    updated_at: datetime

    model_config = {"from_attributes": True}
