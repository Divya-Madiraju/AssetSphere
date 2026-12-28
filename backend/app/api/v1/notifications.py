"""Notification center endpoints for reading and acknowledging alerts."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.audit import NotificationResponse, NotificationUnreadCountResponse
from app.schemas.common import CountResponse
from app.services.notification_service import (
    get_unread_count,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=PaginatedResponse[NotificationResponse])
def get_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = False,
    category: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.NOTIFICATIONS_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[NotificationResponse]:
    """List notifications visible to the authenticated user."""
    items, total = list_notifications(
        db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        page=page,
        page_size=page_size,
        unread_only=unread_only,
        category=category,
    )
    return PaginatedResponse(
        items=[NotificationResponse.model_validate(n) for n in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.get("/unread-count", response_model=NotificationUnreadCountResponse)
def unread_count(
    ctx: TenantContext = Depends(require_permission(Permission.NOTIFICATIONS_READ)),
    db: Session = Depends(get_db),
) -> NotificationUnreadCountResponse:
    """Return unread notification badge count."""
    count = get_unread_count(db, organization_id=ctx.organization_id, user_id=ctx.user.id)
    return NotificationUnreadCountResponse(unread_count=count)


@router.post("/{notification_id}/read", response_model=NotificationResponse)
def read_notification(
    notification_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.NOTIFICATIONS_READ)),
    db: Session = Depends(get_db),
) -> NotificationResponse:
    """Mark a single notification as read."""
    note = mark_notification_read(
        db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        notification_id=notification_id,
    )
    return NotificationResponse.model_validate(note)


@router.post("/read-all", response_model=CountResponse)
def read_all_notifications(
    ctx: TenantContext = Depends(require_permission(Permission.NOTIFICATIONS_READ)),
    db: Session = Depends(get_db),
) -> CountResponse:
    """Mark all visible unread notifications as read."""
    updated = mark_all_notifications_read(
        db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
    )
    return CountResponse(count=updated)
