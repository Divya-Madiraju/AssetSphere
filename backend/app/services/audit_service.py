"""Immutable audit logging service with sensitive-field redaction."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx
from app.core.pagination import paginate_model
from app.models.audit import AuditLog

_SENSITIVE_KEYS = frozenset({"password", "password_hash", "token", "refresh_token", "secret"})


def sanitize_changes(changes: dict[str, Any] | None) -> dict[str, Any]:
    """Redact credential or secret keys recursively from audit diff payloads."""
    if not changes:
        return {}
    sanitized: dict[str, Any] = {}
    for key, value in changes.items():
        if key.lower() in _SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_changes(value)
        else:
            sanitized[key] = value
    return sanitized


def record_audit_log(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    action: str,
    entity_type: str,
    entity_id: str | None,
    summary: str,
    changes: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """Append an immutable audit log record without committing outer transaction."""
    entry = AuditLog(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary[:500],
        changes_json=sanitize_changes(changes),
        ip_address=ip_address,
        request_id=request_id_ctx.get(),
    )
    db.add(entry)
    return entry


def list_audit_logs(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 25,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    search: str | None = None,
) -> tuple[list[AuditLog], int]:
    """Query tenant-scoped audit trail entries with optional filters."""
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.created_at.desc())
    )
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type.strip())
    if entity_id:
        stmt = stmt.where(AuditLog.entity_id == entity_id.strip())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            AuditLog.summary.ilike(pattern)
            | AuditLog.actor_email.ilike(pattern)
            | AuditLog.action.ilike(pattern)
        )
    return paginate_model(db, stmt, AuditLog, page=page, page_size=page_size)
