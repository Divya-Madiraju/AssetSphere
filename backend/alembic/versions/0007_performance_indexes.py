"""Add composite multi-tenant query performance indexes across core tables.

Revision ID: 0007_performance_indexes
Revises: 0006_warranties_inspections
Create Date: 2026-12-29 09:35:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007_performance_indexes"
down_revision: str | Sequence[str] | None = "0006_warranties_inspections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_assets_org_status", "assets", ["organization_id", "status"])
    op.create_index(
        "ix_assets_org_cat_loc",
        "assets",
        ["organization_id", "category_id", "location_id"],
    )
    op.create_index(
        "ix_wo_org_status_due",
        "work_orders",
        ["organization_id", "status", "due_date"],
    )
    op.create_index(
        "ix_req_org_status",
        "purchase_requisitions",
        ["organization_id", "status"],
    )
    op.create_index(
        "ix_notif_org_user_read",
        "notifications",
        ["organization_id", "user_id", "is_read"],
    )
    op.create_index(
        "ix_audit_org_created",
        "audit_logs",
        ["organization_id", "created_at"],
    )
    op.create_index(
        "ix_file_org_entity",
        "file_attachments",
        ["organization_id", "entity_type", "entity_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_file_org_entity", table_name="file_attachments")
    op.drop_index("ix_audit_org_created", table_name="audit_logs")
    op.drop_index("ix_notif_org_user_read", table_name="notifications")
    op.drop_index("ix_req_org_status", table_name="purchase_requisitions")
    op.drop_index("ix_wo_org_status_due", table_name="work_orders")
    op.drop_index("ix_assets_org_cat_loc", table_name="assets")
    op.drop_index("ix_assets_org_status", table_name="assets")
