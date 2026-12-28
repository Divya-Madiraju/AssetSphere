"""Maintenance schedules, work orders, service logs, automation, and analytics endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import PaginatedResponse, compute_pages
from app.core.rbac import Permission
from app.core.tenancy import TenantContext, require_permission
from app.schemas.maintenance import (
    MaintenanceAnalyticsResponse,
    MaintenanceLogCreate,
    MaintenanceLogResponse,
    MaintenanceScheduleCreate,
    MaintenanceScheduleResponse,
    MaintenanceScheduleUpdate,
    WorkOrderCompleteRequest,
    WorkOrderCreate,
    WorkOrderResponse,
    WorkOrderUpdate,
)
from app.services.maintenance_service import (
    add_maintenance_log,
    complete_work_order,
    create_schedule,
    create_work_order,
    get_maintenance_analytics,
    list_schedules,
    list_work_order_logs,
    list_work_orders,
    run_schedule_automation,
    update_schedule,
    update_work_order,
)

router = APIRouter(prefix="/maintenance", tags=["Maintenance"])


@router.get("/schedules", response_model=PaginatedResponse[MaintenanceScheduleResponse])
def get_schedules(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    asset_id: uuid.UUID | None = None,
    is_active: bool | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MaintenanceScheduleResponse]:
    """List preventive maintenance schedules."""
    items, total = list_schedules(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        asset_id=asset_id,
        is_active=is_active,
    )
    return PaginatedResponse(
        items=[MaintenanceScheduleResponse.model_validate(s) for s in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/schedules",
    response_model=MaintenanceScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_schedule(
    payload: MaintenanceScheduleCreate,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> MaintenanceScheduleResponse:
    """Create a preventive maintenance schedule."""
    sched = create_schedule(db, organization_id=ctx.organization_id, payload=payload)
    return MaintenanceScheduleResponse.model_validate(sched)


@router.patch("/schedules/{schedule_id}", response_model=MaintenanceScheduleResponse)
def patch_schedule(
    schedule_id: uuid.UUID,
    payload: MaintenanceScheduleUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> MaintenanceScheduleResponse:
    """Update a preventive maintenance schedule."""
    sched = update_schedule(
        db,
        organization_id=ctx.organization_id,
        schedule_id=schedule_id,
        payload=payload,
    )
    return MaintenanceScheduleResponse.model_validate(sched)


@router.post("/schedules/run-automation")
def trigger_schedule_automation(
    horizon_days: int = Query(default=7, ge=0, le=90),
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Generate work orders for due schedules and issue overdue reminders."""
    created_orders, reminders_sent = run_schedule_automation(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        horizon_days=horizon_days,
    )
    return {"created_work_orders": created_orders, "reminders_sent": reminders_sent}


@router.get("/work-orders", response_model=PaginatedResponse[WorkOrderResponse])
def get_work_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = None,
    maintenance_type: str | None = None,
    asset_id: uuid.UUID | None = None,
    technician_id: uuid.UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_READ)),
    db: Session = Depends(get_db),
) -> PaginatedResponse[WorkOrderResponse]:
    """List maintenance work orders with calendar and status filters."""
    items, total = list_work_orders(
        db,
        organization_id=ctx.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
        priority=priority,
        maintenance_type=maintenance_type,
        asset_id=asset_id,
        technician_id=technician_id,
        start_date=start_date,
        end_date=end_date,
    )
    return PaginatedResponse(
        items=[WorkOrderResponse.model_validate(wo) for wo in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=compute_pages(total, page_size),
    )


@router.post(
    "/work-orders",
    response_model=WorkOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_work_order(
    payload: WorkOrderCreate,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> WorkOrderResponse:
    """Create a preventive or corrective maintenance work order."""
    wo = create_work_order(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        payload=payload,
    )
    return WorkOrderResponse.model_validate(wo)


@router.patch("/work-orders/{work_order_id}", response_model=WorkOrderResponse)
def patch_work_order(
    work_order_id: uuid.UUID,
    payload: WorkOrderUpdate,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> WorkOrderResponse:
    """Update work order scheduling, technician assignment, or status."""
    wo = update_work_order(
        db,
        organization_id=ctx.organization_id,
        work_order_id=work_order_id,
        payload=payload,
    )
    return WorkOrderResponse.model_validate(wo)


@router.post("/work-orders/{work_order_id}/complete", response_model=WorkOrderResponse)
def finish_work_order(
    work_order_id: uuid.UUID,
    payload: WorkOrderCompleteRequest,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_COMPLETE)),
    db: Session = Depends(get_db),
) -> WorkOrderResponse:
    """Complete a work order with repair cost, downtime, and resolution notes."""
    wo = complete_work_order(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_email=ctx.user.email,
        work_order_id=work_order_id,
        payload=payload,
    )
    return WorkOrderResponse.model_validate(wo)


@router.get("/work-orders/{work_order_id}/logs", response_model=list[MaintenanceLogResponse])
def get_wo_logs(
    work_order_id: uuid.UUID,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_READ)),
    db: Session = Depends(get_db),
) -> list[MaintenanceLogResponse]:
    """List technician service log entries for a work order."""
    logs = list_work_order_logs(
        db,
        organization_id=ctx.organization_id,
        work_order_id=work_order_id,
    )
    return [MaintenanceLogResponse.model_validate(entry) for entry in logs]


@router.post(
    "/work-orders/{work_order_id}/logs",
    response_model=MaintenanceLogResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_wo_log(
    work_order_id: uuid.UUID,
    payload: MaintenanceLogCreate,
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_WRITE)),
    db: Session = Depends(get_db),
) -> MaintenanceLogResponse:
    """Add a technician service record entry to a work order."""
    entry = add_maintenance_log(
        db,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        work_order_id=work_order_id,
        payload=payload,
    )
    return MaintenanceLogResponse.model_validate(entry)


@router.get("/analytics", response_model=MaintenanceAnalyticsResponse)
def maintenance_analytics(
    ctx: TenantContext = Depends(require_permission(Permission.MAINTENANCE_READ)),
    db: Session = Depends(get_db),
) -> MaintenanceAnalyticsResponse:
    """Return aggregated maintenance KPIs, cost totals, and downtime stats."""
    return get_maintenance_analytics(db, organization_id=ctx.organization_id)
