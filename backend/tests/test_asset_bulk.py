"""Unit tests for bulk CSV asset import validation and CSV export."""

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import AssetCategory, Department, Location, Organization, User
from app.services.asset_bulk_service import export_assets_csv, import_assets_csv


def test_bulk_csv_import_and_export(db_session: Session) -> None:
    """Valid CSV rows import with code resolution while invalid rows are reported."""
    org = Organization(name="Bulk Org", slug="bulk-org")
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="bulk@bulk.example.com",
        full_name="Bulk Ops",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    cat = AssetCategory(organization_id=org.id, name="Monitors", code="MON")
    dept = Department(organization_id=org.id, name="IT", code="IT")
    loc = Location(organization_id=org.id, name="HQ", code="HQ")
    db_session.add_all([user, cat, dept, loc])
    db_session.commit()

    csv_payload = (
        b"asset_tag,name,category_code,department_code,location_code,purchase_cost,purchase_date\n"
        b"AST-CSV-001,Dell UltraSharp 32,MON,IT,HQ,899.00,2026-03-01\n"
        b"AST-CSV-001,Duplicate Tag Row,MON,IT,HQ,500.00,2026-03-01\n"
        b",Bad Category Asset,UNKNOWN,IT,HQ,300.00,2026-03-01\n"
        b",LG DualUp Monitor,MON,IT,HQ,699.50,2026-03-02\n"
    )

    summary = import_assets_csv(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        csv_bytes=csv_payload,
    )
    assert summary.created_count == 2
    assert summary.skipped_count == 2
    assert "AST-CSV-001" in summary.created_tags

    exported = export_assets_csv(db_session, organization_id=org.id).decode("utf-8")
    assert "Dell UltraSharp 32" in exported
    assert "LG DualUp Monitor" in exported
