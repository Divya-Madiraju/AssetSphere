"""Tests for maintenance schedules, automated work order generation, and completion analytics."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Asset, Organization, User
from app.schemas.maintenance import (
    MaintenanceLogCreate,
    MaintenanceScheduleCreate,
    WorkOrderCompleteRequest,
    WorkOrderCreate,
    WorkOrderUpdate,
)
from app.services.maintenance_service import (
    add_maintenance_log,
    complete_work_order,
    create_schedule,
    create_work_order,
    get_maintenance_analytics,
    list_work_order_logs,
    list_work_orders,
    run_schedule_automation,
    update_work_order,
)


def test_maintenance_schedule_automation_and_completion_flow(db_session: Session) -> None:
    """Schedules auto-generate due work orders and completions aggregate downtime/cost."""
    org = Organization(name="Maint Org", slug="maint-org")
    db_session.add(org)
    db_session.flush()

    tech = User(
        organization_id=org.id,
        email="tech@maint.example.com",
        full_name="Taylor Tech",
        password_hash=hash_password("Pass1234!"),
        role="maintenance_technician",
    )
    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-M-001",
        name="Chiller Unit 4",
        purchase_cost=Decimal("25000.00"),
        current_book_value=Decimal("25000.00"),
        qr_payload="assetsphere://asset/AST-M-001",
        barcode_value="AST-M-001",
    )
    db_session.add_all([tech, asset])
    db_session.commit()

    create_schedule(
        db_session,
        organization_id=org.id,
        payload=MaintenanceScheduleCreate(
            asset_id=asset.id,
            title="Quarterly Coil Cleaning",
            interval_days=90,
            next_due_date=date.today(),
            assigned_technician_id=tech.id,
            estimated_cost=Decimal("350.00"),
        ),
    )

    generated, _ = run_schedule_automation(
        db_session,
        organization_id=org.id,
        actor_user_id=tech.id,
        horizon_days=7,
    )
    assert generated == 1

    wo = create_work_order(
        db_session,
        organization_id=org.id,
        actor_user_id=tech.id,
        actor_email=tech.email,
        payload=WorkOrderCreate(
            asset_id=asset.id,
            title="Bearing Replacement",
            maintenance_type="corrective",
            priority="high",
            assigned_technician_id=tech.id,
            due_date=date.today() - timedelta(days=1),
        ),
    )
    assert wo.work_order_number.endswith("-0002")

    update_work_order(
        db_session,
        organization_id=org.id,
        work_order_id=wo.id,
        payload=WorkOrderUpdate(status="in_progress"),
    )
    db_session.refresh(asset)
    assert asset.status == "in_maintenance"

    add_maintenance_log(
        db_session,
        organization_id=org.id,
        actor_user_id=tech.id,
        work_order_id=wo.id,
        payload=MaintenanceLogCreate(notes="Disassembled housing", hours_spent=Decimal("1.00")),
    )
    assert len(list_work_order_logs(db_session, organization_id=org.id, work_order_id=wo.id)) == 1

    completed = complete_work_order(
        db_session,
        organization_id=org.id,
        actor_user_id=tech.id,
        actor_email=tech.email,
        work_order_id=wo.id,
        payload=WorkOrderCompleteRequest(
            downtime_hours=Decimal("3.50"),
            labor_cost=Decimal("280.00"),
            parts_cost=Decimal("170.00"),
            resolution_notes="Replaced worn bearing and tested vibration",
        ),
    )
    assert completed.total_cost == Decimal("450.00")
    db_session.refresh(asset)
    assert asset.status == "in_stock"

    orders, total = list_work_orders(db_session, organization_id=org.id)
    assert total == 2 and len(orders) == 2

    analytics = get_maintenance_analytics(db_session, organization_id=org.id)
    assert analytics.completed_work_orders == 1
    assert analytics.total_repair_cost == Decimal("450.00")
    assert analytics.total_downtime_hours == Decimal("3.50")
