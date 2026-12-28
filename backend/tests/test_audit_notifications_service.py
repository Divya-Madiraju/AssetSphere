"""Unit tests for audit logging redaction and notification inbox services."""

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Organization, User
from app.services.audit_service import list_audit_logs, record_audit_log
from app.services.notification_service import (
    create_notification,
    get_unread_count,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)


def test_audit_log_redacts_secrets_and_filters(db_session: Session) -> None:
    """Audit logs mask sensitive fields and scope queries by organization."""
    org = Organization(name="Audit Org", slug="audit-org")
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="auditor@audit.example.com",
        full_name="Sam Auditor",
        password_hash=hash_password("Pass1234!"),
        role="org_admin",
    )
    db_session.add(user)
    db_session.flush()

    record_audit_log(
        db_session,
        organization_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        action="user.created",
        entity_type="user",
        entity_id=str(user.id),
        summary="Provisioned user account",
        changes={"role": "org_admin", "password": "plain-secret-value"},
    )
    db_session.commit()

    logs, total = list_audit_logs(db_session, organization_id=org.id, action="user.")
    assert total == 1
    assert logs[0].changes_json["password"] == "[REDACTED]"


def test_notifications_deduplicate_and_mark_read(db_session: Session) -> None:
    """Notifications deduplicate identical open alerts and track read state."""
    org = Organization(name="Alert Org", slug="alert-org")
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="ops@alert.example.com",
        full_name="Ops User",
        password_hash=hash_password("Pass1234!"),
        role="asset_manager",
    )
    db_session.add(user)
    db_session.flush()

    first = create_notification(
        db_session,
        organization_id=org.id,
        category="warranty",
        severity="warning",
        title="Warranty Expiring",
        message="Warranty ends in 14 days",
        entity_type="warranty",
        entity_id="war-1",
    )
    dup = create_notification(
        db_session,
        organization_id=org.id,
        category="warranty",
        severity="warning",
        title="Warranty Expiring",
        message="Warranty ends in 14 days",
        entity_type="warranty",
        entity_id="war-1",
    )
    db_session.commit()
    assert first is not None and dup is not None and first.id == dup.id
    assert get_unread_count(db_session, organization_id=org.id, user_id=user.id) == 1

    notes, total = list_notifications(db_session, organization_id=org.id, user_id=user.id)
    assert total == 1
    mark_notification_read(
        db_session,
        organization_id=org.id,
        user_id=user.id,
        notification_id=notes[0].id,
    )
    assert get_unread_count(db_session, organization_id=org.id, user_id=user.id) == 0

    create_notification(
        db_session,
        organization_id=org.id,
        user_id=user.id,
        category="maintenance",
        severity="critical",
        title="Overdue PM",
        message="Chiller maintenance overdue",
    )
    db_session.commit()
    assert mark_all_notifications_read(db_session, organization_id=org.id, user_id=user.id) == 1
    assert get_unread_count(db_session, organization_id=org.id, user_id=user.id) == 0
