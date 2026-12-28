"""Notification creation, inbox querying, and read-state management."""

import uuid

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.pagination import paginate_model
from app.models.audit import Notification
from app.models.base import utc_now


def create_notification(
    db: Session,
    *,
    organization_id: uuid.UUID,
    category: str,
    severity: str,
    title: str,
    message: str,
    user_id: uuid.UUID | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    deduplicate_unread: bool = True,
) -> Notification | None:
    """Create a notification alert, optionally avoiding duplicate unread alerts."""
    if deduplicate_unread and entity_type and entity_id:
        existing = db.scalars(
            select(Notification).where(
                Notification.organization_id == organization_id,
                Notification.category == category,
                Notification.entity_type == entity_type,
                Notification.entity_id == entity_id,
                Notification.is_read.is_(False),
            )
        ).first()
        if existing is not None:
            return existing

    note = Notification(
        organization_id=organization_id,
        user_id=user_id,
        category=category,
        severity=severity,
        title=title[:180],
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    db.add(note)
    db.flush()
    return note


def list_notifications(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    unread_only: bool = False,
    category: str | None = None,
) -> tuple[list[Notification], int]:
    """List tenant-wide and user-targeted notifications."""
    stmt = (
        select(Notification)
        .where(
            Notification.organization_id == organization_id,
            or_(Notification.user_id.is_(None), Notification.user_id == user_id),
        )
        .order_by(Notification.created_at.desc())
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    if category:
        stmt = stmt.where(Notification.category == category.strip())
    return paginate_model(db, stmt, Notification, page=page, page_size=page_size)


def get_unread_count(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> int:
    """Count unread notifications visible to the authenticated user."""
    stmt = select(func.count(Notification.id)).where(
        Notification.organization_id == organization_id,
        Notification.is_read.is_(False),
        or_(Notification.user_id.is_(None), Notification.user_id == user_id),
    )
    return int(db.execute(stmt).scalar_one() or 0)


def mark_notification_read(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    notification_id: uuid.UUID,
) -> Notification:
    """Mark a single visible notification as read."""
    stmt = select(Notification).where(
        Notification.id == notification_id,
        Notification.organization_id == organization_id,
        or_(Notification.user_id.is_(None), Notification.user_id == user_id),
    )
    note = db.scalars(stmt).first()
    if note is None:
        raise NotFoundError("Notification not found")
    if not note.is_read:
        note.is_read = True
        note.read_at = utc_now()
        db.commit()
        db.refresh(note)
    return note


def mark_all_notifications_read(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> int:
    """Mark all visible unread notifications as read and return updated row count."""
    now = utc_now()
    result = db.execute(
        update(Notification)
        .where(
            Notification.organization_id == organization_id,
            Notification.is_read.is_(False),
            or_(Notification.user_id.is_(None), Notification.user_id == user_id),
        )
        .values(is_read=True, read_at=now)
    )
    db.commit()
    return int(getattr(result, "rowcount", 0) or 0)
