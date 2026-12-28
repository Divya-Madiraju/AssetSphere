"""Warranty, vendor contract renewal, claim tracking, and expiration alert service."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError
from app.core.pagination import paginate_model
from app.core.tenancy import get_scoped_record
from app.models.asset import Asset, AssetLifecycleEvent
from app.models.base import utc_now
from app.models.procurement import Vendor
from app.models.warranty import VendorContract, Warranty, WarrantyClaim
from app.schemas.warranty import (
    ContractRenewRequest,
    VendorContractCreate,
    WarrantyClaimCreate,
    WarrantyClaimUpdate,
    WarrantyCreate,
    WarrantySummaryResponse,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification


def _derive_date_status(end_date: date, *, notice_days: int = 45) -> str:
    today = date.today()
    if end_date < today:
        return "expired"
    if end_date <= today + timedelta(days=notice_days):
        return "expiring_soon"
    return "active"


def _next_doc_num(
    db: Session,
    organization_id: uuid.UUID,
    model: type[VendorContract] | type[WarrantyClaim],
    col_name: str,
    prefix_code: str,
) -> str:
    year = datetime.now(UTC).year
    prefix = f"{prefix_code}-{year}-"
    col = getattr(model, col_name)
    count = int(
        db.execute(
            select(func.count(model.id)).where(
                model.organization_id == organization_id,
                col.like(f"{prefix}%"),
            )
        ).scalar_one()
        or 0
    )
    seq = count + 1
    while True:
        candidate = f"{prefix}{seq:04d}"
        if (
            db.scalars(
                select(model.id).where(model.organization_id == organization_id, col == candidate)
            ).first()
            is None
        ):
            return candidate
        seq += 1


def list_warranties(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
    asset_id: uuid.UUID | None = None,
) -> tuple[list[Warranty], int]:
    """List asset warranties within an organization."""
    stmt = (
        select(Warranty)
        .where(Warranty.organization_id == organization_id)
        .order_by(Warranty.end_date.asc())
    )
    if status:
        stmt = stmt.where(Warranty.status == status)
    if asset_id is not None:
        stmt = stmt.where(Warranty.asset_id == asset_id)
    return paginate_model(db, stmt, Warranty, page=page, page_size=page_size)


def create_warranty(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: WarrantyCreate,
) -> Warranty:
    """Register a warranty against a tenant asset."""
    if payload.end_date < payload.start_date:
        raise BadRequestError("Warranty end date cannot precede start date")
    asset = get_scoped_record(db, Asset, payload.asset_id, organization_id, resource_name="Asset")
    if payload.vendor_id is not None:
        get_scoped_record(db, Vendor, payload.vendor_id, organization_id, resource_name="Vendor")

    warranty = Warranty(
        organization_id=organization_id,
        asset_id=asset.id,
        vendor_id=payload.vendor_id,
        provider_name=payload.provider_name.strip(),
        warranty_type=payload.warranty_type,
        policy_number=payload.policy_number,
        start_date=payload.start_date,
        end_date=payload.end_date,
        coverage_details=payload.coverage_details,
        status=_derive_date_status(payload.end_date),
    )
    db.add(warranty)
    db.flush()

    db.add(
        AssetLifecycleEvent(
            organization_id=organization_id,
            asset_id=asset.id,
            actor_user_id=actor_user_id,
            event_type="warranty_registered",
            title=f"Warranty registered ({warranty.provider_name})",
            details_json={"end_date": warranty.end_date.isoformat()},
        )
    )
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="warranty.created",
        entity_type="warranty",
        entity_id=str(warranty.id),
        summary=f"Registered {warranty.warranty_type} warranty for {asset.asset_tag}",
    )
    db.commit()
    db.refresh(warranty)
    return warranty


def list_contracts(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
) -> tuple[list[VendorContract], int]:
    """List vendor service contracts."""
    stmt = (
        select(VendorContract)
        .where(VendorContract.organization_id == organization_id)
        .order_by(VendorContract.end_date.asc())
    )
    if status:
        stmt = stmt.where(VendorContract.status == status)
    return paginate_model(db, stmt, VendorContract, page=page, page_size=page_size)


def create_contract(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: VendorContractCreate,
) -> VendorContract:
    """Register a vendor service contract or SLA."""
    if payload.end_date < payload.start_date:
        raise BadRequestError("Contract end date cannot precede start date")
    get_scoped_record(db, Vendor, payload.vendor_id, organization_id, resource_name="Vendor")

    number = (
        payload.contract_number.strip().upper()
        if payload.contract_number and payload.contract_number.strip()
        else _next_doc_num(db, organization_id, VendorContract, "contract_number", "CNT")
    )
    if db.scalars(
        select(VendorContract.id).where(
            VendorContract.organization_id == organization_id,
            VendorContract.contract_number == number,
        )
    ).first():
        raise ConflictError("Contract number already exists")

    contract = VendorContract(
        organization_id=organization_id,
        contract_number=number,
        vendor_id=payload.vendor_id,
        title=payload.title.strip(),
        contract_type=payload.contract_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        annual_value=payload.annual_value,
        auto_renew=payload.auto_renew,
        renewal_notice_days=payload.renewal_notice_days,
        status=_derive_date_status(payload.end_date, notice_days=payload.renewal_notice_days),
        terms_summary=payload.terms_summary,
    )
    db.add(contract)
    db.flush()
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="contract.created",
        entity_type="vendor_contract",
        entity_id=str(contract.id),
        summary=f"Created vendor contract {contract.contract_number} ({contract.title})",
    )
    db.commit()
    db.refresh(contract)
    return contract


def renew_contract(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    contract_id: uuid.UUID,
    payload: ContractRenewRequest,
) -> VendorContract:
    """Renew a vendor contract for an extended period."""
    if payload.new_end_date <= payload.new_start_date:
        raise BadRequestError("Renewal end date must be after start date")
    contract = get_scoped_record(
        db,
        VendorContract,
        contract_id,
        organization_id,
        resource_name="Vendor contract",
    )
    contract.start_date = payload.new_start_date
    contract.end_date = payload.new_end_date
    if payload.annual_value is not None:
        contract.annual_value = payload.annual_value
    contract.status = _derive_date_status(
        payload.new_end_date, notice_days=contract.renewal_notice_days
    )
    if payload.notes:
        contract.terms_summary = payload.notes

    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="contract.renewed",
        entity_type="vendor_contract",
        entity_id=str(contract.id),
        summary=f"Renewed contract {contract.contract_number} through {contract.end_date}",
    )
    db.commit()
    db.refresh(contract)
    return contract


def list_claims(
    db: Session,
    *,
    organization_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    status: str | None = None,
) -> tuple[list[WarrantyClaim], int]:
    """List warranty claims within an organization."""
    stmt = (
        select(WarrantyClaim)
        .where(WarrantyClaim.organization_id == organization_id)
        .order_by(WarrantyClaim.created_at.desc())
    )
    if status:
        stmt = stmt.where(WarrantyClaim.status == status)
    return paginate_model(db, stmt, WarrantyClaim, page=page, page_size=page_size)


def create_claim(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    payload: WarrantyClaimCreate,
) -> WarrantyClaim:
    """Submit a warranty claim against an active warranty."""
    warranty = get_scoped_record(
        db, Warranty, payload.warranty_id, organization_id, resource_name="Warranty"
    )
    if warranty.status == "expired":
        raise BadRequestError("Cannot submit claim on an expired warranty")

    claim = WarrantyClaim(
        organization_id=organization_id,
        claim_number=_next_doc_num(db, organization_id, WarrantyClaim, "claim_number", "CLM"),
        warranty_id=warranty.id,
        asset_id=warranty.asset_id,
        submitted_by_id=actor_user_id,
        issue_description=payload.issue_description,
        claim_date=payload.claim_date,
        claimed_amount=payload.claimed_amount,
    )
    db.add(claim)
    db.flush()
    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="warranty_claim.submitted",
        entity_type="warranty_claim",
        entity_id=str(claim.id),
        summary=f"Submitted warranty claim {claim.claim_number}",
    )
    db.commit()
    db.refresh(claim)
    return claim


def update_claim(
    db: Session,
    *,
    organization_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    actor_email: str | None,
    claim_id: uuid.UUID,
    payload: WarrantyClaimUpdate,
) -> WarrantyClaim:
    """Advance warranty claim status and record recovered funds."""
    claim = get_scoped_record(
        db, WarrantyClaim, claim_id, organization_id, resource_name="Warranty claim"
    )
    claim.status = payload.status
    if payload.recovered_amount is not None:
        claim.recovered_amount = payload.recovered_amount
    if payload.resolution_notes is not None:
        claim.resolution_notes = payload.resolution_notes
    if payload.status in {"repaired_replaced", "rejected", "closed"}:
        claim.resolved_at = utc_now()

    record_audit_log(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action="warranty_claim.updated",
        entity_type="warranty_claim",
        entity_id=str(claim.id),
        summary=f"Updated claim {claim.claim_number} to {claim.status}",
    )
    db.commit()
    db.refresh(claim)
    return claim


def run_warranty_expiration_sweep(
    db: Session,
    *,
    organization_id: uuid.UUID,
    horizon_days: int = 45,
) -> int:
    """Refresh warranty/contract expiration statuses and generate alerts."""
    today = date.today()
    cutoff = today + timedelta(days=horizon_days)
    alerts_created = 0

    warranties = list(
        db.scalars(select(Warranty).where(Warranty.organization_id == organization_id)).all()
    )
    for w in warranties:
        w.status = _derive_date_status(w.end_date, notice_days=horizon_days)
        if today <= w.end_date <= cutoff:
            create_notification(
                db,
                organization_id=organization_id,
                category="warranty",
                severity="warning",
                title=f"Warranty Expiring: {w.provider_name}",
                message=f"Asset warranty expires on {w.end_date}.",
                entity_type="warranty",
                entity_id=str(w.id),
            )
            alerts_created += 1

    contracts = list(
        db.scalars(
            select(VendorContract).where(VendorContract.organization_id == organization_id)
        ).all()
    )
    for c in contracts:
        c.status = _derive_date_status(c.end_date, notice_days=c.renewal_notice_days)
        if today <= c.end_date <= cutoff:
            create_notification(
                db,
                organization_id=organization_id,
                category="contract",
                severity="warning",
                title=f"Contract Renewal Due: {c.contract_number}",
                message=f"Contract '{c.title}' expires on {c.end_date}.",
                entity_type="vendor_contract",
                entity_id=str(c.id),
            )
            alerts_created += 1

    db.commit()
    return alerts_created


def get_warranty_summary(db: Session, *, organization_id: uuid.UUID) -> WarrantySummaryResponse:
    """Compute warranty and vendor contract health metrics."""
    warranties = list(
        db.scalars(select(Warranty).where(Warranty.organization_id == organization_id)).all()
    )
    contracts = list(
        db.scalars(
            select(VendorContract).where(VendorContract.organization_id == organization_id)
        ).all()
    )
    claims = list(
        db.scalars(
            select(WarrantyClaim).where(WarrantyClaim.organization_id == organization_id)
        ).all()
    )
    return WarrantySummaryResponse(
        total_warranties=len(warranties),
        active_warranties=sum(1 for w in warranties if w.status == "active"),
        expiring_soon_warranties=sum(1 for w in warranties if w.status == "expiring_soon"),
        expired_warranties=sum(1 for w in warranties if w.status == "expired"),
        total_contracts=len(contracts),
        expiring_soon_contracts=sum(1 for c in contracts if c.status == "expiring_soon"),
        open_claims=sum(
            1 for cl in claims if cl.status in {"submitted", "under_review", "approved"}
        ),
        total_recovered_amount=sum((cl.recovered_amount for cl in claims), Decimal("0.00")),
    )
