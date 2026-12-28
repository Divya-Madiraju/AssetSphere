"""Asset operational workflows: check-out, check-in, transfer, retirement, and timeline."""

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError
from app.core.tenancy import get_scoped_record
from app.models.asset import (
    Asset,
    AssetAssignment,
    AssetLifecycleEvent,
    AssetTransfer,
)
from app.models.base import utc_now
from app.models.structure import Department, Location
from app.models.user import User
from app.services.audit_service import record_audit_log

_NON_OPERATIONAL_STATUSES = frozenset({"retired", "disposed", "lost"})


def checkout_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    assignee_user_id: uuid.UUID,
    due_date: date | None = None,
    checkout_condition: str = "good",
    notes: str | None = None,
) -> AssetAssignment:
    """Assign and check out an operational asset to a tenant user."""
    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    if asset.status in _NON_OPERATIONAL_STATUSES:
        raise BadRequestError(f"Cannot check out asset in '{asset.status}' status")
    if asset.status == "in_maintenance":
        raise ConflictError("Asset is currently in maintenance")

    open_assignment = db.scalars(
        select(AssetAssignment).where(
            AssetAssignment.organization_id == organization_id,
            AssetAssignment.asset_id == asset.id,
            AssetAssignment.checked_in_at.is_(None),
        )
    ).first()
    if open_assignment is not None:
        raise ConflictError("Asset is already checked out; check in before reassigning")

    assignee = get_scoped_record(
        db,
        User,
        assignee_user_id,
        organization_id,
        resource_name="Assignee user",
    )

    now = utc_now()
    assignment = AssetAssignment(
        organization_id=organization_id,
        asset_id=asset.id,
        user_id=assignee.id,
        checked_out_by_id=actor_user_id,
        checked_out_at=now,
        due_date=due_date,
        checkout_condition=checkout_condition,
        notes=notes,
    )
    db.add(assignment)

    asset.custodian_user_id = assignee.id
    asset.status = "assigned"
    asset.condition = checkout_condition

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="checked_out",
            title=f"Checked out to {assignee.full_name}",
            description=notes,
            details_json={"user_id": str(assignee.id), "condition": checkout_condition},
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.checked_out",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Checked out asset {asset.asset_tag} to {assignee.email}",
        changes={"assignee_id": str(assignee.id), "condition": checkout_condition},
    )
    db.commit()
    db.refresh(assignment)
    return assignment


def checkin_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    checkin_condition: str = "good",
    location_id: uuid.UUID | None = None,
    notes: str | None = None,
) -> Asset:
    """Return an assigned asset back to organizational stock."""
    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    if location_id is not None:
        get_scoped_record(db, Location, location_id, organization_id, resource_name="Location")
        asset.location_id = location_id

    open_assignment = db.scalars(
        select(AssetAssignment).where(
            AssetAssignment.organization_id == organization_id,
            AssetAssignment.asset_id == asset.id,
            AssetAssignment.checked_in_at.is_(None),
        )
    ).first()
    if open_assignment is None and asset.status != "assigned":
        raise BadRequestError("Asset is not currently checked out")

    now = utc_now()
    if open_assignment is not None:
        open_assignment.checked_in_at = now
        open_assignment.checkin_condition = checkin_condition
        if notes:
            open_assignment.notes = notes

    asset.custodian_user_id = None
    asset.status = "in_stock"
    asset.condition = checkin_condition

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="checked_in",
            title="Checked back into inventory",
            description=notes,
            details_json={"condition": checkin_condition},
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.checked_in",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Checked in asset {asset.asset_tag}",
        changes={"condition": checkin_condition},
    )
    db.commit()
    db.refresh(asset)
    return asset


def transfer_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    to_location_id: uuid.UUID | None = None,
    to_department_id: uuid.UUID | None = None,
    to_user_id: uuid.UUID | None = None,
    reason: str | None = None,
) -> AssetTransfer:
    """Relocate or reassign an asset across locations, departments, and custodians."""
    if to_location_id is None and to_department_id is None and to_user_id is None:
        raise BadRequestError("Specify at least one target location, department, or custodian")

    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    if asset.status == "disposed":
        raise BadRequestError("Disposed assets cannot be transferred")

    if to_location_id is not None:
        get_scoped_record(db, Location, to_location_id, organization_id, resource_name="Location")
    if to_department_id is not None:
        get_scoped_record(
            db, Department, to_department_id, organization_id, resource_name="Department"
        )
    if to_user_id is not None:
        get_scoped_record(db, User, to_user_id, organization_id, resource_name="User")

    now = utc_now()
    transfer = AssetTransfer(
        organization_id=organization_id,
        asset_id=asset.id,
        from_location_id=asset.location_id,
        to_location_id=to_location_id or asset.location_id,
        from_department_id=asset.department_id,
        to_department_id=to_department_id or asset.department_id,
        from_user_id=asset.custodian_user_id,
        to_user_id=to_user_id if to_user_id is not None else asset.custodian_user_id,
        transferred_by_id=actor_user_id,
        transferred_at=now,
        reason=reason,
    )
    db.add(transfer)

    if to_location_id is not None:
        asset.location_id = to_location_id
    if to_department_id is not None:
        asset.department_id = to_department_id
    if to_user_id is not None and to_user_id != asset.custodian_user_id:
        open_assignment = db.scalars(
            select(AssetAssignment).where(
                AssetAssignment.organization_id == organization_id,
                AssetAssignment.asset_id == asset.id,
                AssetAssignment.checked_in_at.is_(None),
            )
        ).first()
        if open_assignment is not None:
            open_assignment.checked_in_at = now
            open_assignment.checkin_condition = asset.condition
        db.add(
            AssetAssignment(
                organization_id=organization_id,
                asset_id=asset.id,
                user_id=to_user_id,
                checked_out_by_id=actor_user_id,
                checked_out_at=now,
                checkout_condition=asset.condition,
                notes=reason or "Custody transfer",
            )
        )
        asset.custodian_user_id = to_user_id
        if asset.status == "in_stock":
            asset.status = "assigned"

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="transferred",
            title="Asset relocated / reassigned",
            description=reason,
            details_json={
                "to_location_id": str(to_location_id) if to_location_id else None,
                "to_department_id": str(to_department_id) if to_department_id else None,
                "to_user_id": str(to_user_id) if to_user_id else None,
            },
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="asset.transferred",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Transferred asset {asset.asset_tag}",
        changes={"reason": reason},
    )
    db.commit()
    db.refresh(transfer)
    return transfer


def retire_asset(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    asset_id: uuid.UUID,
    reason: str,
    target_status: str = "retired",
) -> Asset:
    """Retire an asset from active use (or mark lost), closing open assignments."""
    if target_status not in {"retired", "lost"}:
        raise BadRequestError("Target retirement status must be 'retired' or 'lost'")

    asset = get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    if asset.status == "disposed":
        raise BadRequestError("Disposed asset cannot be retired again")

    now = utc_now()
    open_assignment = db.scalars(
        select(AssetAssignment).where(
            AssetAssignment.organization_id == organization_id,
            AssetAssignment.asset_id == asset.id,
            AssetAssignment.checked_in_at.is_(None),
        )
    ).first()
    if open_assignment is not None:
        open_assignment.checked_in_at = now
        open_assignment.checkin_condition = asset.condition

    asset.custodian_user_id = None
    asset.status = target_status

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type=target_status,
            title=f"Asset marked {target_status}",
            description=reason,
            details_json={"reason": reason},
            occurred_at=now,
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action=f"asset.{target_status}",
        entity_type="asset",
        entity_id=str(asset.id),
        summary=f"Marked asset {asset.asset_tag} as {target_status}",
        changes={"reason": reason},
    )
    db.commit()
    db.refresh(asset)
    return asset


def get_asset_lifecycle_history(
    db: Session,
    *,
    organization_id: uuid.UUID,
    asset_id: uuid.UUID,
) -> tuple[list[AssetLifecycleEvent], list[AssetAssignment], list[AssetTransfer]]:
    """Return chronological lifecycle events, assignments, and transfers for an asset."""
    get_scoped_record(db, Asset, asset_id, organization_id, resource_name="Asset")
    events = list(
        db.scalars(
            select(AssetLifecycleEvent)
            .where(
                AssetLifecycleEvent.organization_id == organization_id,
                AssetLifecycleEvent.asset_id == asset_id,
            )
            .order_by(AssetLifecycleEvent.occurred_at.desc())
        ).all()
    )
    assignments = list(
        db.scalars(
            select(AssetAssignment)
            .where(
                AssetAssignment.organization_id == organization_id,
                AssetAssignment.asset_id == asset_id,
            )
            .order_by(AssetAssignment.checked_out_at.desc())
        ).all()
    )
    transfers = list(
        db.scalars(
            select(AssetTransfer)
            .where(
                AssetTransfer.organization_id == organization_id,
                AssetTransfer.asset_id == asset_id,
            )
            .order_by(AssetTransfer.transferred_at.desc())
        ).all()
    )
    return events, assignments, transfers
