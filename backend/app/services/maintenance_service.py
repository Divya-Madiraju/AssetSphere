"""Maintenance schedule automation, work order lifecycle, and analytics service."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.base import utc_now
from app.models.maintenance import MaintenanceLog, MaintenanceSchedule, WorkOrder
from app.models.user import User
from app.schemas.maintenance import (
    MaintenanceAnalyticsResponse,
    MaintenanceLogCreate,
    MaintenanceScheduleCreate,
    MaintenanceScheduleUpdate,
    WorkOrderCompleteRequest,
    WorkOrderCreate,
    WorkOrderUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification


def _next_work_order_number(db: Session, organization_id: uuid.UUID) -> str:
    year = datetime.now(UTC).year
    prefix = f"WO-{year}-"
    count = int(
        db.execute(
            select(func.count(WorkOrder.id)).where(
                WorkOrder.organization_id == organization_id,
                WorkOrder.work_order_number.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = count + 1
    while True:
        candidate = f"{prefix}{seq:04d}"
        exists = db.scalars(
            select(WorkOrder.id).where(
                WorkOrder.organization_id == organization_id,
                WorkOrder.work_order_number == candidate,
            )
        ).first()
        if exists is None:
            return candidate
        seq += 1


def list_schedules(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    asset_id: uuid.UUID | None = None,
    is_active: bool | None = None,
) -> tuple[list[MaintenanceSchedule], int]:
    """List recurring preventive maintenance schedules."""
    stmt = (
        select(MaintenanceSchedule)
        .where(MaintenanceSchedule.organization_id == organization_id)
        .order_by(MaintenanceSchedule.next_due_date.asc())
    )
    if asset_id is not None:
        stmt = stmt.where(MaintenanceSchedule.asset_id == asset_id)
    if is_active is not None:
        stmt = stmt.where(MaintenanceSchedule.is_active == is_active)
    return paginate_model(db, stmt, MaintenanceSchedule, page=page, page_size=page_size)


def create_schedule(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: MaintenanceScheduleCreate,
) -> MaintenanceSchedule:
    """Create a preventive maintenance schedule tied to an asset."""
    get_scoped_record(db, Asset, payload.asset_id, organization_id, resource_name="Asset")
    if payload.assigned_technician_id is not None:
        get_scoped_record(
            db,
            User,
            payload.assigned_technician_id,
            organization_id,
            resource_name="Technician",
        )
    sched = MaintenanceSchedule(
        organization_id=organization_id,
        asset_id=payload.asset_id,
        title=payload.title.strip(),
        maintenance_type=payload.maintenance_type,
        interval_days=payload.interval_days,
        next_due_date=payload.next_due_date,
        assigned_technician_id=payload.assigned_technician_id,
        estimated_cost=payload.estimated_cost,
        instructions=payload.instructions,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


def update_schedule(
    db: Session,
    *,
    organization_id: uuid.UUID,
    schedule_id: uuid.UUID,
    payload: MaintenanceScheduleUpdate,
) -> MaintenanceSchedule:
    """Update a maintenance schedule."""
    sched = get_scoped_record(
        db,
        MaintenanceSchedule,
        schedule_id,
        organization_id,
        resource_name="Maintenance schedule",
    )
    data = payload.model_dump(exclude_unset=True)
    if data.get("assigned_technician_id") is not None:
        get_scoped_record(
            db,
            User,
            data["assigned_technician_id"],
            organization_id,
            resource_name="Technician",
        )
    for field, value in data.items():
        setattr(sched, field, value)
    db.commit()
    db.refresh(sched)
    return sched


def run_schedule_automation(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    horizon_days: int = 7,
) -> tuple[int, int]:
    """Generate work orders for due schedules and emit overdue maintenance reminders."""
    today = date.today()
    cutoff = today + timedelta(days=horizon_days)

    due_schedules = list(
        db.scalars(
            select(MaintenanceSchedule).where(
                MaintenanceSchedule.organization_id == organization_id,
                MaintenanceSchedule.is_active.is_(True),
                MaintenanceSchedule.next_due_date <= cutoff,
            )
        ).all()
    )

    created_orders = 0
    for sched in due_schedules:
        wo = WorkOrder(
            organization_id=organization_id,
            work_order_number=_next_work_order_number(db, organization_id),
            asset_id=sched.asset_id,
            schedule_id=sched.id,
            title=sched.title,
            description=sched.instructions,
            maintenance_type=sched.maintenance_type,
            priority="medium",
            status="scheduled",
            assigned_technician_id=sched.assigned_technician_id,
            requested_by_id=actor_user_id,
            scheduled_date=sched.next_due_date,
            due_date=sched.next_due_date,
        )
        db.add(wo)
        db.flush()
        sched.last_generated_date = today
        sched.next_due_date = sched.next_due_date + timedelta(days=sched.interval_days)
        create_notification(
            db,
            organization_id=organization_id,
            user_id=sched.assigned_technician_id,
            category="maintenance",
            severity="info",
            title=f"Scheduled Maintenance: {wo.work_order_number}",
            message=f"Preventive maintenance '{sched.title}' due on {wo.due_date}.",
            entity_type="work_order",
            entity_id=str(wo.id),
        )
        created_orders += 1

    overdue_orders = list(
        db.scalars(
            select(WorkOrder).where(
                WorkOrder.organization_id == organization_id,
                WorkOrder.status.in_(["open", "scheduled", "in_progress"]),
                WorkOrder.due_date.is_not(None),
                WorkOrder.due_date < today,
            )
        ).all()
    )
    reminders_sent = 0
    for wo in overdue_orders:
        create_notification(
            db,
            organization_id=organization_id,
            user_id=wo.assigned_technician_id,
            category="maintenance",
            severity="warning",
            title=f"Overdue Work Order: {wo.work_order_number}",
            message=f"Work order '{wo.title}' was due on {wo.due_date}.",
            entity_type="work_order",
            entity_id=str(wo.id),
        )
        reminders_sent += 1

    db.commit()
    return created_orders, reminders_sent


def list_work_orders(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    priority: str | None = None,
    maintenance_type: str | None = None,
    asset_id: uuid.UUID | None = None,
    technician_id: uuid.UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[list[WorkOrder], int]:
    """List work orders with status, priority, asset, technician, and calendar filters."""
    stmt = (
        select(WorkOrder)
        .where(WorkOrder.organization_id == organization_id)
        .order_by(WorkOrder.created_at.desc())
    )
    if status:
        stmt = stmt.where(WorkOrder.status == status)
    if priority:
        stmt = stmt.where(WorkOrder.priority == priority)
    if maintenance_type:
        stmt = stmt.where(WorkOrder.maintenance_type == maintenance_type)
    if asset_id is not None:
        stmt = stmt.where(WorkOrder.asset_id == asset_id)
    if technician_id is not None:
        stmt = stmt.where(WorkOrder.assigned_technician_id == technician_id)
    if start_date is not None:
        stmt = stmt.where(WorkOrder.scheduled_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(WorkOrder.scheduled_date <= end_date)
    return paginate_model(db, stmt, WorkOrder, page=page, page_size=page_size)


def create_work_order(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: WorkOrderCreate,
) -> WorkOrder:
    """Create a preventive or corrective work order and record lifecycle/audit events."""
    asset = get_scoped_record(db, Asset, payload.asset_id, organization_id, resource_name="Asset")
    if payload.assigned_technician_id is not None:
        get_scoped_record(
            db,
            User,
            payload.assigned_technician_id,
            organization_id,
            resource_name="Technician",
        )

    wo = WorkOrder(
        organization_id=organization_id,
        work_order_number=_next_work_order_number(db, organization_id),
        asset_id=asset.id,
        title=payload.title.strip(),
        description=payload.description,
        maintenance_type=payload.maintenance_type,
        priority=payload.priority,
        status="scheduled" if payload.scheduled_date else "open",
        assigned_technician_id=payload.assigned_technician_id,
        requested_by_id=actor_user_id,
        scheduled_date=payload.scheduled_date,
        due_date=payload.due_date,
    )
    db.add(wo)
    db.flush()

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="maintenance_opened",
            title=f"Work order {wo.work_order_number} opened",
            description=wo.title,
            details_json={"work_order_id": str(wo.id), "priority": wo.priority},
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="work_order.created",
        entity_type="work_order",
        entity_id=str(wo.id),
        summary=f"Created work order {wo.work_order_number} for {asset.asset_tag}",
        changes={"priority": wo.priority, "type": wo.maintenance_type},
    )
    db.commit()
    db.refresh(wo)
    return wo


def update_work_order(
    db: Session,
    *,
    organization_id: uuid.UUID,
    work_order_id: uuid.UUID,
    payload: WorkOrderUpdate,
) -> WorkOrder:
    """Update work order scheduling, technician, or active status."""
    wo = get_scoped_record(
        db, WorkOrder, work_order_id, organization_id, resource_name="Work order"
    )
    if wo.status in {"completed", "cancelled"}:
        raise BadRequestError(f"Work order in '{wo.status}' status cannot be edited")

    data = payload.model_dump(exclude_unset=True)
    if data.get("assigned_technician_id") is not None:
        get_scoped_record(
            db,
            User,
            data["assigned_technician_id"],
            organization_id,
            resource_name="Technician",
        )
    if data.get("status") == "in_progress" and wo.started_at is None:
        wo.started_at = utc_now()
        asset = db.get(Asset, wo.asset_id)
        if asset is not None and asset.status not in {"retired", "disposed", "lost"}:
            asset.status = "in_maintenance"

    for field, value in data.items():
        setattr(wo, field, value)
    db.commit()
    db.refresh(wo)
    return wo


def complete_work_order(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    work_order_id: uuid.UUID,
    payload: WorkOrderCompleteRequest,
) -> WorkOrder:
    """Complete a work order, compute repair costs, restore asset status, and log history."""
    wo = get_scoped_record(
        db, WorkOrder, work_order_id, organization_id, resource_name="Work order"
    )
    if wo.status in {"completed", "cancelled"}:
        raise BadRequestError(f"Work order is already '{wo.status}'")

    now = utc_now()
    if wo.started_at is None:
        wo.started_at = now
    wo.completed_at = now
    wo.status = "completed"
    wo.downtime_hours = payload.downtime_hours
    wo.labor_cost = payload.labor_cost
    wo.parts_cost = payload.parts_cost
    wo.total_cost = payload.labor_cost + payload.parts_cost
    wo.resolution_notes = payload.resolution_notes

    asset = db.get(Asset, wo.asset_id)
    if asset is not None and asset.status == "in_maintenance":
        asset.status = "assigned" if asset.custodian_user_id is not None else "in_stock"

    db.add(
        MaintenanceLog(
            organization_id=organization_id,
            work_order_id=wo.id,
            actor_user_id=actor_user_id,
            entry_type="completion",
            notes=payload.resolution_notes,
            hours_spent=payload.downtime_hours,
            cost_incurred=wo.total_cost,
            logged_at=now,
        )
    )
    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=wo.asset_id,
            actor_user_id=actor_user_id,
            event_type="maintenance_completed",
            title=f"Work order {wo.work_order_number} completed",
            description=payload.resolution_notes,
            details_json={
                "total_cost": str(wo.total_cost),
                "downtime_hours": str(wo.downtime_hours),
            },
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="work_order.completed",
        entity_type="work_order",
        entity_id=str(wo.id),
        summary=f"Completed work order {wo.work_order_number} (cost {wo.total_cost})",
        changes={"total_cost": str(wo.total_cost), "downtime_hours": str(wo.downtime_hours)},
    )
    db.commit()
    db.refresh(wo)
    return wo


def add_maintenance_log(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    work_order_id: uuid.UUID,
    payload: MaintenanceLogCreate,
) -> MaintenanceLog:
    """Append a service log entry to a work order."""
    wo = get_scoped_record(
        db, WorkOrder, work_order_id, organization_id, resource_name="Work order"
    )
    entry = MaintenanceLog(
        organization_id=organization_id,
        work_order_id=wo.id,
        actor_user_id=actor_user_id,
        entry_type=payload.entry_type,
        notes=payload.notes,
        hours_spent=payload.hours_spent,
        cost_incurred=payload.cost_incurred,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_work_order_logs(
    db: Session,
    *,
    organization_id: uuid.UUID,
    work_order_id: uuid.UUID,
) -> list[MaintenanceLog]:
    """Return service log history for a tenant work order."""
    get_scoped_record(db, WorkOrder, work_order_id, organization_id, resource_name="Work order")
    return list(
        db.scalars(
            select(MaintenanceLog)
            .where(
                MaintenanceLog.organization_id == organization_id,
                MaintenanceLog.work_order_id == work_order_id,
            )
            .order_by(MaintenanceLog.logged_at.desc())
        ).all()
    )


def get_maintenance_analytics(
    db: Session,
    *,
    organization_id: uuid.UUID,
) -> MaintenanceAnalyticsResponse:
    """Compute maintenance KPIs, cost totals, and downtime aggregates."""
    orders = list(
        db.scalars(select(WorkOrder).where(WorkOrder.organization_id == organization_id)).all()
    )
    today = date.today()
    total = len(orders)
    open_count = sum(1 for o in orders if o.status in {"open", "scheduled"})
    in_prog = sum(1 for o in orders if o.status == "in_progress")
    completed = sum(1 for o in orders if o.status == "completed")
    overdue = sum(
        1
        for o in orders
        if o.status in {"open", "scheduled", "in_progress"}
        and o.due_date is not None
        and o.due_date < today
    )
    preventive = sum(1 for o in orders if o.maintenance_type == "preventive")
    corrective = sum(1 for o in orders if o.maintenance_type == "corrective")
    total_cost = sum((o.total_cost for o in orders), Decimal("0.00"))
    total_downtime = sum((o.downtime_hours for o in orders), Decimal("0.00"))
    avg_downtime = (
        (total_downtime / Decimal(completed)).quantize(Decimal("0.01"))
        if completed > 0
        else Decimal("0.00")
    )
    return MaintenanceAnalyticsResponse(
        total_work_orders=total,
        open_work_orders=open_count,
        in_progress_work_orders=in_prog,
        completed_work_orders=completed,
        overdue_work_orders=overdue,
        preventive_count=preventive,
        corrective_count=corrective,
        total_repair_cost=total_cost,
        total_downtime_hours=total_downtime,
        avg_downtime_hours=avg_downtime,
    )
