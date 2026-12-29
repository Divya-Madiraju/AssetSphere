"""Unit tests for global cross-entity tenant-scoped search."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Asset, Location, Organization, PurchaseOrder, Vendor, WorkOrder
from app.services.search_service import search_tenant_entities


def test_global_search_isolates_tenants_and_finds_multiple_entities(db_session: Session) -> None:
    """Global search returns matching assets, work orders, vendors, and POs for current tenant."""
    org_a = Organization(name="Search A", slug="search-a")
    org_b = Organization(name="Search B", slug="search-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    loc = Location(organization_id=org_a.id, name="Server Room Alpha", code="SR-A")
    asset_a = Asset(
        organization_id=org_a.id,
        asset_tag="AST-ALPHA-9",
        name="Alpha Turbine",
        purchase_cost=Decimal("5000.00"),
        current_book_value=Decimal("5000.00"),
        qr_payload="assetsphere://asset/AST-ALPHA-9",
        barcode_value="AST-ALPHA-9",
    )
    asset_b = Asset(
        organization_id=org_b.id,
        asset_tag="AST-ALPHA-SECRET",
        name="Alpha Secret Beta Asset",
        purchase_cost=Decimal("5000.00"),
        current_book_value=Decimal("5000.00"),
        qr_payload="assetsphere://asset/AST-ALPHA-SECRET",
        barcode_value="AST-ALPHA-SECRET",
    )
    vendor = Vendor(organization_id=org_a.id, code="ALPHA-V", name="Alpha Supply Co")
    db_session.add_all([loc, asset_a, asset_b, vendor])
    db_session.flush()

    wo = WorkOrder(
        organization_id=org_a.id,
        work_order_number="WO-2026-0099",
        asset_id=asset_a.id,
        title="Alpha Calibration",
    )
    po = PurchaseOrder(
        organization_id=org_a.id,
        po_number="PO-ALPHA-01",
        vendor_id=vendor.id,
        order_date=date(2026, 5, 1),
    )
    db_session.add_all([wo, po])
    db_session.commit()

    res = search_tenant_entities(db_session, organization_id=org_a.id, query="Alpha")
    titles = [hit.title for hit in res.results]
    assert any("AST-ALPHA-9" in t for t in titles)
    assert any("WO-2026-0099" in t for t in titles)
    assert any("ALPHA-V" in t for t in titles)
    assert any("PO-ALPHA-01" in t for t in titles)
    assert not any("SECRET" in t for t in titles)


def test_global_search_returns_assets_ordered_deterministically_by_tag(db_session: Session) -> None:
    """Global search orders matching assets ascending by asset_tag rather than UUID order."""
    org = Organization(name="Ordered Search Org", slug="ordered-search-org")
    db_session.add(org)
    db_session.flush()

    tags = ["AST-ORD-0004", "AST-ORD-0001", "AST-ORD-0003", "AST-ORD-0002", "AST-ORD-0005"]
    for idx, tag in enumerate(tags):
        db_session.add(
            Asset(
                organization_id=org.id,
                asset_tag=tag,
                name=f"Ordered Device {idx}",
                purchase_cost=Decimal("1000.00"),
                current_book_value=Decimal("1000.00"),
                qr_payload=f"assetsphere://asset/{tag}",
                barcode_value=tag,
            )
        )
    db_session.commit()

    res = search_tenant_entities(db_session, organization_id=org.id, query="AST-ORD-", limit=15)
    returned_tags = [hit.title.split(" — ")[0] for hit in res.results if hit.entity_type == "asset"]
    assert returned_tags == ["AST-ORD-0001", "AST-ORD-0002", "AST-ORD-0003"]
