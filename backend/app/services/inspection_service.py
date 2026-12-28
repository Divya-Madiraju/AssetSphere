"""Digital inspection checklist templates, execution, corrective actions, and compliance."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BadRequestError, ConflictError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.base import utc_now
from app.models.inspection import (
    CorrectiveAction,
    Inspection,
    InspectionResult,
    InspectionTemplate,
    InspectionTemplateItem,
)
from app.models.maintenance import WorkOrder
from app.models.structure import AssetCategory
from app.models.user import User
from app.schemas.inspection import (
    CorrectiveActionUpdate,
    InspectionComplianceSummary,
    InspectionCreate,
    InspectionExecuteRequest,
    InspectionTemplateCreate,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification


def _next_inspection_num(db: Session, organization_id: uuid.UUID) -> str:
    year = datetime.now(UTC).year
    prefix = f"INS-{year}-"
    count = int(
        db.execute(
            select(func.count(Inspection.id)).where(
                Inspection.organization_id == organization_id,
                Inspection.inspection_number.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = count + 1
    while True:
        candidate = f"{prefix}{seq:04d}"
        if (
            db.scalars(
                select(Inspection.id).where(
                    Inspection.organization_id == organization_id,
                    Inspection.inspection_number == candidate,
                )
            ).first()
            is None
        ):
            return candidate
        seq += 1


def _next_wo_num(db: Session, organization_id: uuid.UUID) -> str:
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
        if (
            db.scalars(
                select(WorkOrder.id).where(
                    WorkOrder.organization_id == organization_id,
                    WorkOrder.work_order_number == candidate,
                )
            ).first()
            is None
        ):
            return candidate
        seq += 1


def list_templates(
    db: Session,
    *,
    organization_id: uuid.UUID,
) -> list[InspectionTemplate]:
    """List digital inspection templates with items."""
    return list(
        db.scalars(
            select(InspectionTemplate)
            .options(selectinload(InspectionTemplate.items))
            .where(InspectionTemplate.organization_id == organization_id)
            .order_by(InspectionTemplate.name.asc())
        ).all()
    )


def create_template(
    db: Session,
    *,
    organization_id: uuid.UUID,
    payload: InspectionTemplateCreate,
) -> InspectionTemplate:
    """Create a digital inspection checklist template."""
    code = payload.code.strip().upper()
    if db.scalars(
        select(InspectionTemplate.id).where(
            InspectionTemplate.organization_id == organization_id,
            InspectionTemplate.code == code,
        )
    ).first():
        raise ConflictError("Inspection template code already exists")

    if payload.category_id is not None:
        get_scoped_record(
            db, AssetCategory, payload.category_id, organization_id, resource_name="Category"
        )

    tpl = InspectionTemplate(
        organization_id=organization_id,
        name=payload.name.strip(),
        code=code,
        category_id=payload.category_id,
        description=payload.description,
    )
    db.add(tpl)
    db.flush()

    for idx, item in enumerate(payload.items, start=1):
        db.add(
            InspectionTemplateItem(
                organization_id=organization_id,
                template_id=tpl.id,
                order_index=item.order_index or idx,
                prompt=item.prompt.strip(),
                response_type=item.response_type,
                is_required=item.is_required,
                severity_if_failed=item.severity_if_failed,
            )
        )
    db.commit()
    db.refresh(tpl)
    return tpl


def list_inspections(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    outcome: str | None = None,
    asset_id: uuid.UUID | None = None,
) -> tuple[list[Inspection], int]:
    """List scheduled and completed asset inspections."""
    stmt = (
        select(Inspection)
        .options(selectinload(Inspection.results))
        .where(Inspection.organization_id == organization_id)
        .order_by(Inspection.scheduled_date.desc())
    )
    if status:
        stmt = stmt.where(Inspection.status == status)
    if outcome:
        stmt = stmt.where(Inspection.outcome == outcome)
    if asset_id is not None:
        stmt = stmt.where(Inspection.asset_id == asset_id)
    return paginate_model(db, stmt, Inspection, page=page, page_size=page_size)


def schedule_inspection(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: InspectionCreate,
) -> Inspection:
    """Schedule a digital inspection for an asset using a checklist template."""
    asset = get_scoped_record(db, Asset, payload.asset_id, organization_id, resource_name="Asset")
    get_scoped_record(
        db,
        InspectionTemplate,
        payload.template_id,
        organization_id,
        resource_name="Inspection template",
    )
    if payload.inspector_id is not None:
        get_scoped_record(
            db, User, payload.inspector_id, organization_id, resource_name="Inspector"
        )

    insp = Inspection(
        organization_id=organization_id,
        inspection_number=_next_inspection_num(db, organization_id),
        asset_id=asset.id,
        template_id=payload.template_id,
        inspector_id=payload.inspector_id,
        scheduled_date=payload.scheduled_date,
        due_date=payload.due_date or payload.scheduled_date,
        notes=payload.notes,
    )
    db.add(insp)
    db.flush()
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="inspection.scheduled",
        entity_type="inspection",
        entity_id=str(insp.id),
        summary=f"Scheduled inspection {insp.inspection_number} for {asset.asset_tag}",
    )
    db.commit()
    db.refresh(insp)
    return insp


def execute_inspection(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    inspection_id: uuid.UUID,
    payload: InspectionExecuteRequest,
) -> Inspection:
    """Submit checklist results, score outcome, and generate corrective actions."""
    insp = db.scalars(
        select(Inspection)
        .options(selectinload(Inspection.results))
        .where(
            Inspection.id == inspection_id,
            Inspection.organization_id == organization_id,
        )
    ).first()
    if insp is None:
        raise BadRequestError("Inspection not found")
    if insp.status == "completed":
        raise BadRequestError("Inspection has already been completed")

    tpl = db.scalars(
        select(InspectionTemplate)
        .options(selectinload(InspectionTemplate.items))
        .where(
            InspectionTemplate.id == insp.template_id,
            InspectionTemplate.organization_id == organization_id,
        )
    ).first()
    if tpl is None:
        raise BadRequestError("Inspection template missing")

    items_by_id = {item.id: item for item in tpl.items}
    submitted_ids = {res.template_item_id for res in payload.results}
    missing_required = [
        item.prompt for item in tpl.items if item.is_required and item.id not in submitted_ids
    ]
    if missing_required:
        raise BadRequestError(
            f"Missing required checklist items: {', '.join(missing_required[:3])}"
        )

    passed_count = 0
    failed_items: list[tuple[InspectionTemplateItem, str | None]] = []

    for res_in in payload.results:
        tpl_item = items_by_id.get(res_in.template_item_id)
        if tpl_item is None:
            raise BadRequestError("Checklist item does not belong to template")
        severity = "none" if res_in.passed else tpl_item.severity_if_failed
        db.add(
            InspectionResult(
                organization_id=organization_id,
                inspection_id=insp.id,
                template_item_id=tpl_item.id,
                passed=res_in.passed,
                response_value=res_in.response_value,
                notes=res_in.notes,
                severity=severity,
            )
        )
        if res_in.passed:
            passed_count += 1
        else:
            failed_items.append((tpl_item, res_in.notes))

    total_answered = len(payload.results)
    score = (Decimal(passed_count) * Decimal("100") / Decimal(total_answered)).quantize(
        Decimal("0.01")
    )
    has_severe_failure = any(
        tpl_item.severity_if_failed in {"high", "critical"} for tpl_item, _ in failed_items
    )
    if not failed_items:
        outcome = "passed"
    elif has_severe_failure or score < Decimal("70.00"):
        outcome = "failed"
    else:
        outcome = "passed_with_findings"

    now = utc_now()
    insp.status = "completed"
    insp.outcome = outcome
    insp.score = score
    insp.completed_at = now
    if payload.notes:
        insp.notes = payload.notes

    linked_wo_id: uuid.UUID | None = None
    if failed_items and payload.create_work_order_on_failure:
        highest_sev = "critical" if any(
            it.severity_if_failed == "critical" for it, _ in failed_items
        ) else ("high" if has_severe_failure else "medium")
        wo = WorkOrder(
            organization_id=organization_id,
            work_order_number=_next_wo_num(db, organization_id),
            asset_id=insp.asset_id,
            title=f"Corrective repair from {insp.inspection_number}",
            description="; ".join(f"{it.prompt}: {note or 'Failed'}" for it, note in failed_items),
            maintenance_type="corrective",
            priority=highest_sev,
            status="open",
            requested_by_id=actor_user_id,
            scheduled_date=date.today(),
        )
        db.add(wo)
        db.flush()
        linked_wo_id = wo.id

    for tpl_item, note in failed_items:
        db.add(
            CorrectiveAction(
                organization_id=organization_id,
                inspection_id=insp.id,
                asset_id=insp.asset_id,
                work_order_id=linked_wo_id,
                title=f"Fix defect: {tpl_item.prompt[:160]}",
                description=note,
                severity=tpl_item.severity_if_failed,
                status="open",
            )
        )

    if failed_items:
        create_notification(
            db,
            organization_id=organization_id,
            category="inspection",
            severity="critical" if outcome == "failed" else "warning",
            title=f"Inspection {insp.inspection_number}: {outcome.replace('_', ' ').title()}",
            message=f"{len(failed_items)} defect(s) flagged; score {score}%.",
            entity_type="inspection",
            entity_id=str(insp.id),
        )

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=insp.asset_id,
            actor_user_id=actor_user_id,
            event_type="inspected",
            title=f"Inspection {insp.inspection_number} ({outcome})",
            description=f"Score: {score}%",
            details_json={"outcome": outcome, "score": str(score)},
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="inspection.completed",
        entity_type="inspection",
        entity_id=str(insp.id),
        summary=f"Completed inspection {insp.inspection_number} ({outcome}, {score}%)",
    )
    db.commit()
    db.refresh(insp)
    return insp


def list_corrective_actions(
    db: Session,
    *,
    organization_id: uuid.UUID,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[CorrectiveAction], int]:
    """List inspection corrective actions."""
    stmt = (
        select(CorrectiveAction)
        .where(CorrectiveAction.organization_id == organization_id)
        .order_by(CorrectiveAction.created_at.desc())
    )
    if status:
        stmt = stmt.where(CorrectiveAction.status == status)
    return paginate_model(db, stmt, CorrectiveAction, page=page, page_size=page_size)


def update_corrective_action(
    db: Session,
    *,
    organization_id: uuid.UUID,
    action_id: uuid.UUID,
    payload: CorrectiveActionUpdate,
) -> CorrectiveAction:
    """Update corrective action workflow status and assignee."""
    action = get_scoped_record(
        db,
        CorrectiveAction,
        action_id,
        organization_id,
        resource_name="Corrective action",
    )
    if payload.assigned_to_id is not None:
        get_scoped_record(
            db, User, payload.assigned_to_id, organization_id, resource_name="Assignee"
        )
        action.assigned_to_id = payload.assigned_to_id
    action.status = payload.status
    if payload.description is not None:
        action.description = payload.description
    if payload.status in {"resolved", "verified"} and action.resolved_at is None:
        action.resolved_at = utc_now()
    db.commit()
    db.refresh(action)
    return action


def get_inspection_compliance_summary(
    db: Session,
    *,
    organization_id: uuid.UUID,
) -> InspectionComplianceSummary:
    """Compute inspection pass/compliance rates and open corrective action counts."""
    inspections = list(
        db.scalars(select(Inspection).where(Inspection.organization_id == organization_id)).all()
    )
    actions = list(
        db.scalars(
            select(CorrectiveAction).where(CorrectiveAction.organization_id == organization_id)
        ).all()
    )
    today = date.today()
    completed = [i for i in inspections if i.status == "completed"]
    passed = sum(1 for i in completed if i.outcome == "passed")
    findings = sum(1 for i in completed if i.outcome == "passed_with_findings")
    failed = sum(1 for i in completed if i.outcome == "failed")
    overdue = sum(
        1
        for i in inspections
        if i.status in {"scheduled", "in_progress"} and i.due_date and i.due_date < today
    )
    compliant = passed + findings
    rate = (
        (Decimal(compliant) * Decimal("100") / Decimal(len(completed))).quantize(Decimal("0.01"))
        if completed
        else Decimal("100.00")
    )
    open_actions = sum(1 for a in actions if a.status in {"open", "in_progress"})
    return InspectionComplianceSummary(
        total_inspections=len(inspections),
        completed_inspections=len(completed),
        passed_count=passed,
        passed_with_findings_count=findings,
        failed_count=failed,
        overdue_count=overdue,
        compliance_rate_pct=rate,
        open_corrective_actions=open_actions,
    )
