"""Unit tests for digital inspection execution, defect escalation, and compliance metrics."""

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Asset, CorrectiveAction, Organization, User, WorkOrder
from app.schemas.inspection import (
    CorrectiveActionUpdate,
    InspectionCreate,
    InspectionExecuteRequest,
    InspectionResultInput,
    InspectionTemplateCreate,
    TemplateItemInput,
)
from app.services.inspection_service import (
    create_template,
    execute_inspection,
    get_inspection_compliance_summary,
    list_corrective_actions,
    schedule_inspection,
    update_corrective_action,
)


def test_inspection_execution_generates_corrective_actions_and_work_order(
    db_session: Session,
) -> None:
    """Failing high-severity checklist items fail inspection and auto-open WorkOrder."""
    org = Organization(name="Insp Org", slug="insp-org")
    db_session.add(org)
    db_session.flush()

    inspector = User(
        organization_id=org.id,
        email="insp@insp.example.com",
        full_name="Ivan Inspector",
        password_hash=hash_password("Pass1234!"),
        role="inspector",
    )
    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-I-001",
        name="Forklift Electric 3T",
        purchase_cost=Decimal("32000.00"),
        current_book_value=Decimal("32000.00"),
        qr_payload="x",
        barcode_value="AST-I-001",
    )
    db_session.add_all([inspector, asset])
    db_session.commit()

    tpl = create_template(
        db_session,
        organization_id=org.id,
        payload=InspectionTemplateCreate(
            name="Forklift Daily Safety",
            code="FLT-SAFE",
            items=[
                TemplateItemInput(
                    order_index=1,
                    prompt="Hydraulic hoses leak-free",
                    severity_if_failed="high",
                ),
                TemplateItemInput(
                    order_index=2,
                    prompt="Backup horn & beacon operational",
                    severity_if_failed="medium",
                ),
            ],
        ),
    )

    insp = schedule_inspection(
        db_session,
        organization_id=org.id,
        actor_user_id=inspector.id,
        actor_email=inspector.email,
        payload=InspectionCreate(
            asset_id=asset.id,
            template_id=tpl.id,
            inspector_id=inspector.id,
            scheduled_date=date.today(),
        ),
    )

    completed = execute_inspection(
        db_session,
        organization_id=org.id,
        actor_user_id=inspector.id,
        actor_email=inspector.email,
        inspection_id=insp.id,
        payload=InspectionExecuteRequest(
            create_work_order_on_failure=True,
            results=[
                InspectionResultInput(
                    template_item_id=tpl.items[0].id,
                    passed=False,
                    response_value="Oil seepage near mast valve",
                    notes="Needs hydraulic seal replacement",
                ),
                InspectionResultInput(
                    template_item_id=tpl.items[1].id,
                    passed=True,
                    response_value="OK",
                ),
            ],
        ),
    )
    assert completed.outcome == "failed"
    assert completed.score == Decimal("50.00")

    actions, total_actions = list_corrective_actions(db_session, organization_id=org.id)
    assert total_actions == 1
    assert actions[0].work_order_id is not None

    wo = db_session.scalars(
        select(WorkOrder).where(WorkOrder.id == actions[0].work_order_id)
    ).first()
    assert wo is not None
    assert wo.priority == "high"

    resolved = update_corrective_action(
        db_session,
        organization_id=org.id,
        action_id=actions[0].id,
        payload=CorrectiveActionUpdate(status="verified"),
    )
    assert resolved.resolved_at is not None

    summary = get_inspection_compliance_summary(db_session, organization_id=org.id)
    assert summary.failed_count == 1
    assert summary.open_corrective_actions == 0
    assert db_session.query(CorrectiveAction).count() == 1
