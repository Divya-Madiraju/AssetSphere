"""Pydantic schemas for audit logs and notification center alerts."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Immutable audit trail entry DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    actor_email: str | None
    action: str
    entity_type: str
    entity_id: str | None
    summary: str
    changes_json: dict[str, Any]
    ip_address: str | None
    request_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationResponse(BaseModel):
    """User or organization notification alert DTO."""

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID | None
    category: str
    severity: str
    title: str
    message: str
    entity_type: str | None
    entity_id: str | None
    is_read: bool
    read_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationUnreadCountResponse(BaseModel):
    """Unread notifications badge count."""

    unread_count: int
