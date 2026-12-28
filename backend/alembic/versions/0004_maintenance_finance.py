"""Add maintenance and financial depreciation/disposal tables.

Revision ID: 0004_maintenance_finance
Revises: 0003_assets_lifecycle
Create Date: 2026-12-28 11:12:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_maintenance_finance"
down_revision: str | Sequence[str] | None = "0003_assets_lifecycle"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "maintenance_schedules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("maintenance_type", sa.String(length=32), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=False),
        sa.Column("last_generated_date", sa.Date(), nullable=True),
        sa.Column("assigned_technician_id", sa.Uuid(), nullable=True),
        sa.Column("estimated_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_maintenance_schedules_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_technician_id"],
            ["users.id"],
            name="fk_maintenance_schedules_assigned_technician_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_maintenance_schedules_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_maintenance_schedules"),
    )
    op.create_index("ix_maintenance_schedules_asset_id", "maintenance_schedules", ["asset_id"])
    op.create_index(
        "ix_maintenance_schedules_next_due_date",
        "maintenance_schedules",
        ["next_due_date"],
    )
    op.create_index(
        "ix_maintenance_schedules_organization_id",
        "maintenance_schedules",
        ["organization_id"],
    )

    op.create_table(
        "work_orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_order_number", sa.String(length=64), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("schedule_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("maintenance_type", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("assigned_technician_id", sa.Uuid(), nullable=True),
        sa.Column("requested_by_id", sa.Uuid(), nullable=True),
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("downtime_hours", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("labor_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("parts_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_work_orders_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_technician_id"],
            ["users.id"],
            name="fk_work_orders_assigned_technician_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_work_orders_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_id"],
            ["users.id"],
            name="fk_work_orders_requested_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["schedule_id"],
            ["maintenance_schedules.id"],
            name="fk_work_orders_schedule_id_maintenance_schedules",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_work_orders"),
        sa.UniqueConstraint(
            "organization_id",
            "work_order_number",
            name="uq_work_orders_org_number",
        ),
    )
    op.create_index("ix_work_orders_asset_id", "work_orders", ["asset_id"])
    op.create_index(
        "ix_work_orders_assigned_technician_id",
        "work_orders",
        ["assigned_technician_id"],
    )
    op.create_index("ix_work_orders_due_date", "work_orders", ["due_date"])
    op.create_index("ix_work_orders_maintenance_type", "work_orders", ["maintenance_type"])
    op.create_index("ix_work_orders_organization_id", "work_orders", ["organization_id"])
    op.create_index("ix_work_orders_priority", "work_orders", ["priority"])
    op.create_index("ix_work_orders_scheduled_date", "work_orders", ["scheduled_date"])
    op.create_index("ix_work_orders_status", "work_orders", ["status"])
    op.create_index("ix_work_orders_work_order_number", "work_orders", ["work_order_number"])

    op.create_table(
        "maintenance_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_order_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("entry_type", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("hours_spent", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("cost_incurred", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("logged_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_maintenance_logs_actor_user_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_maintenance_logs_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["work_order_id"],
            ["work_orders.id"],
            name="fk_maintenance_logs_work_order_id_work_orders",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_maintenance_logs"),
    )
    op.create_index("ix_maintenance_logs_organization_id", "maintenance_logs", ["organization_id"])
    op.create_index("ix_maintenance_logs_work_order_id", "maintenance_logs", ["work_order_id"])

    op.create_table(
        "depreciation_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("period_date", sa.Date(), nullable=False),
        sa.Column("period_index", sa.Integer(), nullable=False),
        sa.Column("method", sa.String(length=32), nullable=False),
        sa.Column("opening_book_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("depreciation_expense", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("accumulated_depreciation", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("closing_book_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("posted_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_depreciation_entries_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_depreciation_entries_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["posted_by_id"],
            ["users.id"],
            name="fk_depreciation_entries_posted_by_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_depreciation_entries"),
        sa.UniqueConstraint(
            "asset_id",
            "period_date",
            name="uq_depreciation_entries_asset_period",
        ),
    )
    op.create_index("ix_depreciation_entries_asset_id", "depreciation_entries", ["asset_id"])
    op.create_index(
        "ix_depreciation_entries_organization_id",
        "depreciation_entries",
        ["organization_id"],
    )
    op.create_index("ix_depreciation_entries_period_date", "depreciation_entries", ["period_date"])

    op.create_table(
        "asset_disposals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("disposal_method", sa.String(length=40), nullable=False),
        sa.Column("disposal_date", sa.Date(), nullable=False),
        sa.Column("acquisition_cost", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("accumulated_depreciation", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("net_book_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("proceeds", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("gain_or_loss", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("approved_by_id", sa.Uuid(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["approved_by_id"],
            ["users.id"],
            name="fk_asset_disposals_approved_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_asset_disposals_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_asset_disposals_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_asset_disposals"),
        sa.UniqueConstraint("asset_id", name="uq_asset_disposals_asset_id"),
    )
    op.create_index("ix_asset_disposals_asset_id", "asset_disposals", ["asset_id"])
    op.create_index("ix_asset_disposals_organization_id", "asset_disposals", ["organization_id"])


def downgrade() -> None:
    op.drop_index("ix_asset_disposals_organization_id", table_name="asset_disposals")
    op.drop_index("ix_asset_disposals_asset_id", table_name="asset_disposals")
    op.drop_table("asset_disposals")
    op.drop_index("ix_depreciation_entries_period_date", table_name="depreciation_entries")
    op.drop_index("ix_depreciation_entries_organization_id", table_name="depreciation_entries")
    op.drop_index("ix_depreciation_entries_asset_id", table_name="depreciation_entries")
    op.drop_table("depreciation_entries")
    op.drop_index("ix_maintenance_logs_work_order_id", table_name="maintenance_logs")
    op.drop_index("ix_maintenance_logs_organization_id", table_name="maintenance_logs")
    op.drop_table("maintenance_logs")
    op.drop_index("ix_work_orders_work_order_number", table_name="work_orders")
    op.drop_index("ix_work_orders_status", table_name="work_orders")
    op.drop_index("ix_work_orders_scheduled_date", table_name="work_orders")
    op.drop_index("ix_work_orders_priority", table_name="work_orders")
    op.drop_index("ix_work_orders_organization_id", table_name="work_orders")
    op.drop_index("ix_work_orders_maintenance_type", table_name="work_orders")
    op.drop_index("ix_work_orders_due_date", table_name="work_orders")
    op.drop_index("ix_work_orders_assigned_technician_id", table_name="work_orders")
    op.drop_index("ix_work_orders_asset_id", table_name="work_orders")
    op.drop_table("work_orders")
    op.drop_index("ix_maintenance_schedules_organization_id", table_name="maintenance_schedules")
    op.drop_index("ix_maintenance_schedules_next_due_date", table_name="maintenance_schedules")
    op.drop_index("ix_maintenance_schedules_asset_id", table_name="maintenance_schedules")
    op.drop_table("maintenance_schedules")
