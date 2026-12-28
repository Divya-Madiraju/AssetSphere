"""Add warranty, contract, claim, inspection, and corrective action tables.

Revision ID: 0006_warranties_inspections
Revises: 0005_procurement
Create Date: 2026-12-28 11:28:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_warranties_inspections"
down_revision: str | Sequence[str] | None = "0005_procurement"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "warranties",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("vendor_id", sa.Uuid(), nullable=True),
        sa.Column("provider_name", sa.String(length=180), nullable=False),
        sa.Column("warranty_type", sa.String(length=40), nullable=False),
        sa.Column("policy_number", sa.String(length=80), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("coverage_details", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_warranties_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_warranties_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["vendor_id"],
            ["vendors.id"],
            name="fk_warranties_vendor_id_vendors",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_warranties"),
    )
    op.create_index("ix_warranties_asset_id", "warranties", ["asset_id"])
    op.create_index("ix_warranties_end_date", "warranties", ["end_date"])
    op.create_index("ix_warranties_organization_id", "warranties", ["organization_id"])
    op.create_index("ix_warranties_status", "warranties", ["status"])

    op.create_table(
        "vendor_contracts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("contract_number", sa.String(length=64), nullable=False),
        sa.Column("vendor_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("contract_type", sa.String(length=40), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("annual_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("auto_renew", sa.Boolean(), nullable=False),
        sa.Column("renewal_notice_days", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("terms_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_vendor_contracts_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["vendor_id"],
            ["vendors.id"],
            name="fk_vendor_contracts_vendor_id_vendors",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_vendor_contracts"),
        sa.UniqueConstraint(
            "organization_id",
            "contract_number",
            name="uq_vendor_contracts_org_num",
        ),
    )
    op.create_index("ix_vendor_contracts_contract_number", "vendor_contracts", ["contract_number"])
    op.create_index("ix_vendor_contracts_end_date", "vendor_contracts", ["end_date"])
    op.create_index("ix_vendor_contracts_organization_id", "vendor_contracts", ["organization_id"])
    op.create_index("ix_vendor_contracts_status", "vendor_contracts", ["status"])
    op.create_index("ix_vendor_contracts_vendor_id", "vendor_contracts", ["vendor_id"])

    op.create_table(
        "warranty_claims",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("claim_number", sa.String(length=64), nullable=False),
        sa.Column("warranty_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("submitted_by_id", sa.Uuid(), nullable=True),
        sa.Column("issue_description", sa.Text(), nullable=False),
        sa.Column("claim_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("claimed_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("recovered_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_warranty_claims_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_warranty_claims_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["submitted_by_id"],
            ["users.id"],
            name="fk_warranty_claims_submitted_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["warranty_id"],
            ["warranties.id"],
            name="fk_warranty_claims_warranty_id_warranties",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_warranty_claims"),
        sa.UniqueConstraint("organization_id", "claim_number", name="uq_warranty_claims_org_num"),
    )
    op.create_index("ix_warranty_claims_asset_id", "warranty_claims", ["asset_id"])
    op.create_index("ix_warranty_claims_claim_number", "warranty_claims", ["claim_number"])
    op.create_index("ix_warranty_claims_organization_id", "warranty_claims", ["organization_id"])
    op.create_index("ix_warranty_claims_status", "warranty_claims", ["status"])
    op.create_index("ix_warranty_claims_warranty_id", "warranty_claims", ["warranty_id"])

    op.create_table(
        "inspection_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["asset_categories.id"],
            name="fk_inspection_templates_category_id_asset_categories",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_inspection_templates_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inspection_templates"),
        sa.UniqueConstraint("organization_id", "code", name="uq_inspection_templates_org_code"),
    )
    op.create_index("ix_inspection_templates_code", "inspection_templates", ["code"])
    op.create_index(
        "ix_inspection_templates_organization_id",
        "inspection_templates",
        ["organization_id"],
    )

    op.create_table(
        "inspection_template_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("template_id", sa.Uuid(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("prompt", sa.String(length=255), nullable=False),
        sa.Column("response_type", sa.String(length=24), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False),
        sa.Column("severity_if_failed", sa.String(length=24), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_inspection_template_items_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["template_id"],
            ["inspection_templates.id"],
            name="fk_inspection_template_items_template_id_inspection_templates",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inspection_template_items"),
    )
    op.create_index(
        "ix_inspection_template_items_organization_id",
        "inspection_template_items",
        ["organization_id"],
    )
    op.create_index(
        "ix_inspection_template_items_template_id",
        "inspection_template_items",
        ["template_id"],
    )

    op.create_table(
        "inspections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("inspection_number", sa.String(length=64), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("template_id", sa.Uuid(), nullable=False),
        sa.Column("inspector_id", sa.Uuid(), nullable=True),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_inspections_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["inspector_id"],
            ["users.id"],
            name="fk_inspections_inspector_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_inspections_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["template_id"],
            ["inspection_templates.id"],
            name="fk_inspections_template_id_inspection_templates",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inspections"),
        sa.UniqueConstraint("organization_id", "inspection_number", name="uq_inspections_org_num"),
    )
    op.create_index("ix_inspections_asset_id", "inspections", ["asset_id"])
    op.create_index("ix_inspections_due_date", "inspections", ["due_date"])
    op.create_index("ix_inspections_inspection_number", "inspections", ["inspection_number"])
    op.create_index("ix_inspections_inspector_id", "inspections", ["inspector_id"])
    op.create_index("ix_inspections_organization_id", "inspections", ["organization_id"])
    op.create_index("ix_inspections_outcome", "inspections", ["outcome"])
    op.create_index("ix_inspections_scheduled_date", "inspections", ["scheduled_date"])
    op.create_index("ix_inspections_status", "inspections", ["status"])
    op.create_index("ix_inspections_template_id", "inspections", ["template_id"])

    op.create_table(
        "inspection_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("inspection_id", sa.Uuid(), nullable=False),
        sa.Column("template_item_id", sa.Uuid(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("response_value", sa.String(length=255), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.ForeignKeyConstraint(
            ["inspection_id"],
            ["inspections.id"],
            name="fk_inspection_results_inspection_id_inspections",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_inspection_results_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["template_item_id"],
            ["inspection_template_items.id"],
            name="fk_inspection_results_template_item_id_inspection_template_items",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inspection_results"),
    )
    op.create_index("ix_inspection_results_inspection_id", "inspection_results", ["inspection_id"])
    op.create_index(
        "ix_inspection_results_organization_id",
        "inspection_results",
        ["organization_id"],
    )

    op.create_table(
        "corrective_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("inspection_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("work_order_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("assigned_to_id", sa.Uuid(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_id"],
            ["assets.id"],
            name="fk_corrective_actions_asset_id_assets",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_to_id"],
            ["users.id"],
            name="fk_corrective_actions_assigned_to_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["inspection_id"],
            ["inspections.id"],
            name="fk_corrective_actions_inspection_id_inspections",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_corrective_actions_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["work_order_id"],
            ["work_orders.id"],
            name="fk_corrective_actions_work_order_id_work_orders",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_corrective_actions"),
    )
    op.create_index("ix_corrective_actions_asset_id", "corrective_actions", ["asset_id"])
    op.create_index("ix_corrective_actions_inspection_id", "corrective_actions", ["inspection_id"])
    op.create_index(
        "ix_corrective_actions_organization_id",
        "corrective_actions",
        ["organization_id"],
    )
    op.create_index("ix_corrective_actions_severity", "corrective_actions", ["severity"])
    op.create_index("ix_corrective_actions_status", "corrective_actions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_corrective_actions_status", table_name="corrective_actions")
    op.drop_index("ix_corrective_actions_severity", table_name="corrective_actions")
    op.drop_index("ix_corrective_actions_organization_id", table_name="corrective_actions")
    op.drop_index("ix_corrective_actions_inspection_id", table_name="corrective_actions")
    op.drop_index("ix_corrective_actions_asset_id", table_name="corrective_actions")
    op.drop_table("corrective_actions")
    op.drop_index("ix_inspection_results_organization_id", table_name="inspection_results")
    op.drop_index("ix_inspection_results_inspection_id", table_name="inspection_results")
    op.drop_table("inspection_results")
    op.drop_index("ix_inspections_template_id", table_name="inspections")
    op.drop_index("ix_inspections_status", table_name="inspections")
    op.drop_index("ix_inspections_scheduled_date", table_name="inspections")
    op.drop_index("ix_inspections_outcome", table_name="inspections")
    op.drop_index("ix_inspections_organization_id", table_name="inspections")
    op.drop_index("ix_inspections_inspector_id", table_name="inspections")
    op.drop_index("ix_inspections_inspection_number", table_name="inspections")
    op.drop_index("ix_inspections_due_date", table_name="inspections")
    op.drop_index("ix_inspections_asset_id", table_name="inspections")
    op.drop_table("inspections")
    op.drop_index(
        "ix_inspection_template_items_template_id",
        table_name="inspection_template_items",
    )
    op.drop_index(
        "ix_inspection_template_items_organization_id",
        table_name="inspection_template_items",
    )
    op.drop_table("inspection_template_items")
    op.drop_index("ix_inspection_templates_organization_id", table_name="inspection_templates")
    op.drop_index("ix_inspection_templates_code", table_name="inspection_templates")
    op.drop_table("inspection_templates")
    op.drop_index("ix_warranty_claims_warranty_id", table_name="warranty_claims")
    op.drop_index("ix_warranty_claims_status", table_name="warranty_claims")
    op.drop_index("ix_warranty_claims_organization_id", table_name="warranty_claims")
    op.drop_index("ix_warranty_claims_claim_number", table_name="warranty_claims")
    op.drop_index("ix_warranty_claims_asset_id", table_name="warranty_claims")
    op.drop_table("warranty_claims")
    op.drop_index("ix_vendor_contracts_vendor_id", table_name="vendor_contracts")
    op.drop_index("ix_vendor_contracts_status", table_name="vendor_contracts")
    op.drop_index("ix_vendor_contracts_organization_id", table_name="vendor_contracts")
    op.drop_index("ix_vendor_contracts_end_date", table_name="vendor_contracts")
    op.drop_index("ix_vendor_contracts_contract_number", table_name="vendor_contracts")
    op.drop_table("vendor_contracts")
    op.drop_index("ix_warranties_status", table_name="warranties")
    op.drop_index("ix_warranties_organization_id", table_name="warranties")
    op.drop_index("ix_warranties_end_date", table_name="warranties")
    op.drop_index("ix_warranties_asset_id", table_name="warranties")
    op.drop_table("warranties")
