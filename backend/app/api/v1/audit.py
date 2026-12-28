"""Immutable audit trail query endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.audit import AuditLogResponse
from app.services.audit_service import list_audit_logs

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
def get_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    search: str | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.AUDIT_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuditLogResponse]:
    """Query tenant-scoped immutable audit logs."""
    items, total = list_audit_logs(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        search=search,
    )
    return PaginatedResponse(
        items=[AuditLogResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )
