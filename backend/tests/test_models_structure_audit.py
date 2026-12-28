"""ORM tests for organizational structure, audit logs, notifications, and attachments."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AssetCategory,
    AuditLog,
    Department,
    FileAttachment,
    Location,
    Notification,
    Organization,
)


def test_structure_audit_and_attachment_models(db_session: Session) -> None:
    """Structure, audit, notification, and attachment entities enforce tenant uniqueness."""
    org = Organization(name="Helios Corp", slug="helios-corp")
    db_session.add(org)
    db_session.flush()

    dept = Department(organization_id=org.id, name="Engineering", code="ENG", cost_center="CC-100")
    loc = Location(organization_id=org.id, name="HQ San Jose", code="HQ-SJC", city="San Jose")
    cat = AssetCategory(
        organization_id=org.id,
        name="Workstations",
        code="IT-WS",
        default_depreciation_method="straight_line",
        default_useful_life_months=36,
        default_salvage_percent=Decimal("10.00"),
    )
    db_session.add_all([dept, loc, cat])
    db_session.flush()

    log = AuditLog(
        organization_id=org.id,
        action="category.created",
        entity_type="asset_category",
        entity_id=str(cat.id),
        summary="Created Workstations category",
        changes_json={"code": "IT-WS"},
    )
    alert = Notification(
        organization_id=org.id,
        category="warranty",
        severity="warning",
        title="Warranty expiring soon",
        message="3 workstations expire within 30 days",
    )
    att = FileAttachment(
        organization_id=org.id,
        entity_type="organization",
        entity_id=str(org.id),
        category="policy",
        original_filename="asset-policy.pdf",
        storage_key=f"{org.id}/sample.pdf",
        content_type="application/pdf",
        size_bytes=1024,
        sha256="a" * 64,
    )
    db_session.add_all([log, alert, att])
    db_session.commit()

    dup_dept = Department(organization_id=org.id, name="Eng 2", code="ENG")
    db_session.add(dup_dept)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
