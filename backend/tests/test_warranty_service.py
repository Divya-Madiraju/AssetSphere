"""Unit tests for warranties, vendor contract renewals, claims, and expiration alerts."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Asset, Organization, User, Vendor
from app.schemas.warranty import (
    ContractRenewRequest,
    VendorContractCreate,
    WarrantyClaimCreate,
    WarrantyClaimUpdate,
    WarrantyCreate,
)
from app.services.warranty_service import (
    create_claim,
    create_contract,
    create_warranty,
    get_warranty_summary,
    renew_contract,
    run_warranty_expiration_sweep,
    update_claim,
)


def test_warranty_contract_renewal_claims_and_alerts(db_session: Session) -> None:
    """Warranties, contract renewals, claims, and expiration sweep alerts work cleanly."""
    org = Organization(name="War Org", slug="war-org")
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="ops@war.example.com",
        full_name="Ops Lead",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    vendor = Vendor(organization_id=org.id, code="DELL", name="Dell ProSupport")
    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-W-001",
        name="PowerEdge R760",
        purchase_cost=Decimal("9000.00"),
        current_book_value=Decimal("9000.00"),
        qr_payload="x",
        barcode_value="AST-W-001",
    )
    db_session.add_all([user, vendor, asset])
    db_session.commit()

    soon = date.today() + timedelta(days=15)
    warranty = create_warranty(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        payload=WarrantyCreate(
            asset_id=asset.id,
            vendor_id=vendor.id,
            provider_name="Dell ProSupport Plus",
            start_date=date.today() - timedelta(days=350),
            end_date=soon,
        ),
    )
    assert warranty.status == "expiring_soon"

    contract = create_contract(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        payload=VendorContractCreate(
            vendor_id=vendor.id,
            title="Mission Critical SLA",
            start_date=date.today() - timedelta(days=350),
            end_date=soon,
            annual_value=Decimal("3600.00"),
        ),
    )
    assert contract.status == "expiring_soon"

    alerts = run_warranty_expiration_sweep(db_session, organization_id=org.id, horizon_days=30)
    assert alerts == 2

    renewed = renew_contract(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        contract_id=contract.id,
        payload=ContractRenewRequest(
            new_start_date=soon,
            new_end_date=soon + timedelta(days=365),
            annual_value=Decimal("3800.00"),
        ),
    )
    assert renewed.status == "active"

    claim = create_claim(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        payload=WarrantyClaimCreate(
            warranty_id=warranty.id,
            issue_description="Failed NVMe controller backplane",
            claim_date=date.today(),
            claimed_amount=Decimal("1200.00"),
        ),
    )
    updated_claim = update_claim(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        claim_id=claim.id,
        payload=WarrantyClaimUpdate(
            status="repaired_replaced",
            recovered_amount=Decimal("1200.00"),
            resolution_notes="Vendor replaced controller under warranty",
        ),
    )
    assert updated_claim.recovered_amount == Decimal("1200.00")

    summary = get_warranty_summary(db_session, organization_id=org.id)
    assert summary.expiring_soon_warranties == 1
    assert summary.total_recovered_amount == Decimal("1200.00")
