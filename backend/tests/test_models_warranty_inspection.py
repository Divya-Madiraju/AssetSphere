"""ORM tests for warranties, vendor contracts, claims, inspections, and corrective actions."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import (
    Asset,
    CorrectiveAction,
    Inspection,
    InspectionResult,
    InspectionTemplate,
    InspectionTemplateItem,
    Organization,
    Vendor,
    VendorContract,
    Warranty,
    WarrantyClaim,
)


def test_warranty_and_inspection_models_relationships(db_session: Session) -> None:
    """Warranties, contracts, claims, checklists, and corrective actions persist cleanly."""
    org = Organization(name="WI Org", slug="wi-org")
    db_session.add(org)
    db_session.flush()

    vendor = Vendor(organization_id=org.id, code="VND-HP", name="HP Enterprise")
    asset = Asset(
        organization_id=org.id,
        asset_tag="AST-WI-001",
        name="Rack Server G11",
        purchase_cost=Decimal("8500.00"),
        current_book_value=Decimal("8500.00"),
        qr_payload="assetsphere://asset/AST-WI-001",
        barcode_value="AST-WI-001",
    )
    db_session.add_all([vendor, asset])
    db_session.flush()

    warranty = Warranty(
        organization_id=org.id,
        asset_id=asset.id,
        vendor_id=vendor.id,
        provider_name="HP ProCare",
        start_date=date(2026, 1, 1),
        end_date=date(2029, 1, 1),
    )
    contract = VendorContract(
        organization_id=org.id,
        contract_number="CNT-2026-001",
        vendor_id=vendor.id,
        title="4-Hour Hardware SLA",
        start_date=date(2026, 1, 1),
        end_date=date(2027, 1, 1),
        annual_value=Decimal("4200.00"),
        auto_renew=True,
    )
    db_session.add_all([warranty, contract])
    db_session.flush()

    claim = WarrantyClaim(
        organization_id=org.id,
        claim_number="CLM-2026-001",
        warranty_id=warranty.id,
        asset_id=asset.id,
        issue_description="Redundant PSU fault",
        claim_date=date(2026, 6, 1),
        claimed_amount=Decimal("650.00"),
    )
    tpl = InspectionTemplate(organization_id=org.id, name="Server Safety", code="SRV-SAFE")
    db_session.add_all([claim, tpl])
    db_session.flush()

    tpl_item = InspectionTemplateItem(
        organization_id=org.id,
        template_id=tpl.id,
        order_index=1,
        prompt="Verify dual power supply status LEDs",
        severity_if_failed="high",
    )
    db_session.add(tpl_item)
    db_session.flush()

    insp = Inspection(
        organization_id=org.id,
        inspection_number="INS-2026-0001",
        asset_id=asset.id,
        template_id=tpl.id,
        scheduled_date=date(2026, 6, 15),
        status="completed",
        outcome="failed",
        score=Decimal("0.00"),
    )
    db_session.add(insp)
    db_session.flush()

    result = InspectionResult(
        organization_id=org.id,
        inspection_id=insp.id,
        template_item_id=tpl_item.id,
        passed=False,
        response_value="PSU-2 amber fault",
        severity="high",
    )
    action = CorrectiveAction(
        organization_id=org.id,
        inspection_id=insp.id,
        asset_id=asset.id,
        title="Replace PSU-2 under warranty",
        severity="high",
    )
    db_session.add_all([result, action])
    db_session.commit()

    db_session.refresh(tpl)
    db_session.refresh(insp)
    assert len(tpl.items) == 1
    assert len(insp.results) == 1
