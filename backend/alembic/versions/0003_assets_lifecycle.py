"""Add core asset, assignment, transfer, and lifecycle event tables.

Revision ID: 0003_assets_lifecycle
Revises: 0002_structure_audit_files
Create Date: 2026-12-28 11:05:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_assets_lifecycle"
down_revision: str | Sequence[str] | None = "0002_structure_audit_files"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_tag", sa.String(length=64), nullable=False),
        sa.Column("serial_number", sa.String(length=120), nullable=True),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category_id", sa.Uuid(), nullable=True),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column("custodian_user_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("condition", sa.String(length=32), nullable=False),
        sa.Column("manufacturer", sa.String(length=120), nullable=True),
        sa.Column("model_name", sa.String(length=120), nullable=True),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("in_service_date", sa.Date(), nullable=True),
        sa.Column("purchase_cost", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("salvage_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("useful_life_months", sa.Integer(), nullable=False),
        sa.Column("depreciation_method", sa.String(length=32), nullable=False),
        sa.Column("declining_factor", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("accumulated_depreciation", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("current_book_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("vendor_id", sa.Uuid(), nullable=True),
        sa.Column("purchase_order_id", sa.Uuid(), nullable=True),
        sa.Column("qr_payload", sa.String(length=255), nullable=False),
        sa.Column("barcode_value", sa.String(length=128), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("disposed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("disposal_method", sa.String(length=40), nullable=True),
        sa.Column("disposal_proceeds", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["asset_categories.id"],
            name="fk_assets_category_id_asset_categories",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["custodian_user_id"],
            ["users.id"],
            name="fk_assets_custodian_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["department_id"],
            ["departments.id"],
            name="fk_assets_department_id_departments",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["location_id"],
            ["locations.id"],
            name="fk_assets_location_id_locations",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_assets_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_assets"),
        sa.UniqueConstraint("organization_id", "asset_tag", name="uq_assets_org_asset_tag"),
    )
    op.create_index("ix_assets_asset_tag", "assets", ["asset_tag"])
    op.create_index("ix_assets_category_id", "assets", ["category_id"])
    op.create_index("ix_assets_condition", "assets", ["condition"])
    op.create_index("ix_assets_custodian_user_id", "assets", ["custodian_user_id"])
    op.create_index("ix_assets_department_id", "assets", ["department_id"])
    op.create_index("ix_assets_location_id", "assets", ["location_id"])
    op.create_index("ix_assets_name", "assets", ["name"])
    op.create_index("ix_assets_organization_id", "assets", ["organization_id"])
    op.create_index("ix_assets_serial_number", "assets", ["serial_number"])
    op.create_index("ix_assets_status", "assets", ["status"])

    op.create_table(
        "asset_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("checked_out_by_id", sa.Uuid(), nullable=True),
        sa.Column("checked_out_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("checkout_condition", sa.String(length=32), nullable=False),
        sa.Column("checkin_condition", sa.String(length=32), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_asset_assignments_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["checked_out_by_id"],
            ["users.id"],
            name="fk_asset_assignments_checked_out_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_asset_assignments_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_asset_assignments_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_asset_assignments"),
    )
    op.create_index("ix_asset_assignments_asset_id", "asset_assignments", ["asset_id"])
    op.create_index(
        "ix_asset_assignments_organization_id",
        "asset_assignments",
        ["organization_id"],
    )
    op.create_index("ix_asset_assignments_user_id", "asset_assignments", ["user_id"])

    op.create_table(
        "asset_transfers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("from_location_id", sa.Uuid(), nullable=True),
        sa.Column("to_location_id", sa.Uuid(), nullable=True),
        sa.Column("from_department_id", sa.Uuid(), nullable=True),
        sa.Column("to_department_id", sa.Uuid(), nullable=True),
        sa.Column("from_user_id", sa.Uuid(), nullable=True),
        sa.Column("to_user_id", sa.Uuid(), nullable=True),
        sa.Column("transferred_by_id", sa.Uuid(), nullable=True),
        sa.Column("transferred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_asset_transfers_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["from_department_id"],
            ["departments.id"],
            name="fk_asset_transfers_from_department_id_departments",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["from_location_id"],
            ["locations.id"],
            name="fk_asset_transfers_from_location_id_locations",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["from_user_id"],
            ["users.id"],
            name="fk_asset_transfers_from_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_asset_transfers_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["to_department_id"],
            ["departments.id"],
            name="fk_asset_transfers_to_department_id_departments",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["to_location_id"],
            ["locations.id"],
            name="fk_asset_transfers_to_location_id_locations",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["to_user_id"],
            ["users.id"],
            name="fk_asset_transfers_to_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["transferred_by_id"],
            ["users.id"],
            name="fk_asset_transfers_transferred_by_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_asset_transfers"),
    )
    op.create_index("ix_asset_transfers_asset_id", "asset_transfers", ["asset_id"])
    op.create_index(
        "ix_asset_transfers_organization_id",
        "asset_transfers",
        ["organization_id"],
    )

    op.create_table(
        "asset_lifecycle_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_asset_lifecycle_events_actor_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_asset_lifecycle_events_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_asset_lifecycle_events_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_asset_lifecycle_events"),
    )
    op.create_index(
        "ix_asset_lifecycle_events_asset_id",
        "asset_lifecycle_events",
        ["asset_id"],
    )
    op.create_index(
        "ix_asset_lifecycle_events_event_type",
        "asset_lifecycle_events",
        ["event_type"],
    )
    op.create_index(
        "ix_asset_lifecycle_events_occurred_at",
        "asset_lifecycle_events",
        ["occurred_at"],
    )
    op.create_index(
        "ix_asset_lifecycle_events_organization_id",
        "asset_lifecycle_events",
        ["organization_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_asset_lifecycle_events_organization_id", table_name="asset_lifecycle_events")
    op.drop_index("ix_asset_lifecycle_events_occurred_at", table_name="asset_lifecycle_events")
    op.drop_index("ix_asset_lifecycle_events_event_type", table_name="asset_lifecycle_events")
    op.drop_index("ix_asset_lifecycle_events_asset_id", table_name="asset_lifecycle_events")
    op.drop_table("asset_lifecycle_events")
    op.drop_index("ix_asset_transfers_organization_id", table_name="asset_transfers")
    op.drop_index("ix_asset_transfers_asset_id", table_name="asset_transfers")
    op.drop_table("asset_transfers")
    op.drop_index("ix_asset_assignments_user_id", table_name="asset_assignments")
    op.drop_index("ix_asset_assignments_organization_id", table_name="asset_assignments")
    op.drop_index("ix_asset_assignments_asset_id", table_name="asset_assignments")
    op.drop_table("asset_assignments")
    op.drop_index("ix_assets_status", table_name="assets")
    op.drop_index("ix_assets_serial_number", table_name="assets")
    op.drop_index("ix_assets_organization_id", table_name="assets")
    op.drop_index("ix_assets_name", table_name="assets")
    op.drop_index("ix_assets_location_id", table_name="assets")
    op.drop_index("ix_assets_department_id", table_name="assets")
    op.drop_index("ix_assets_custodian_user_id", table_name="assets")
    op.drop_index("ix_assets_condition", table_name="assets")
    op.drop_index("ix_assets_category_id", table_name="assets")
    op.drop_index("ix_assets_asset_tag", table_name="assets")
    op.drop_table("assets")
