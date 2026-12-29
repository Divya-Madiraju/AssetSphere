# AssetSphere Database Schema & Migrations

AssetSphere uses **SQLAlchemy 2.0** ORM models and sequential **Alembic** migrations targeting **PostgreSQL 16**. Every operational entity carries a non-null `organization_id` foreign key cascading on tenant removal (`ON DELETE CASCADE`) and scoped in every API query via `get_scoped_record` / `TenantContext`.

## Alembic Migration Chain

1. **`0001_identity_tenancy`**: `organizations`, `users`, `refresh_tokens`, `dashboard_preferences`
2. **`0002_structure_audit_files`**: `departments`, `locations`, `asset_categories`, `audit_logs`, `notifications`, `file_attachments`
3. **`0003_assets_lifecycle`**: `assets`, `asset_assignments`, `asset_transfers`, `asset_lifecycle_events`
4. **`0004_maintenance_finance`**: `maintenance_schedules`, `work_orders`, `maintenance_logs`, `depreciation_entries`, `asset_disposals`
5. **`0005_procurement`**: `vendors`, `procurement_budgets`, `purchase_requisitions`, `requisition_items`, `purchase_orders`, `purchase_order_items`, `goods_receipts`
6. **`0006_warranties_inspections`**: `warranties`, `vendor_contracts`, `warranty_claims`, `inspection_templates`, `inspection_template_items`, `inspections`, `inspection_results`, `corrective_actions`
7. **`0007_performance_indexes`**: Composite multi-tenant B-tree indexes (`ix_assets_org_status`, `ix_assets_org_cat_loc`, `ix_wo_org_status_due`, `ix_req_org_status`, `ix_notif_org_user_read`, `ix_audit_org_created`, `ix_file_org_entity`)

## Key Integrity Constraints

- **Tenant uniqueness:** `(organization_id, email)` on `users`, `(organization_id, asset_tag)` on `assets`, `(organization_id, work_order_number)` on `work_orders`, `(organization_id, req_number)` on `purchase_requisitions`, `(organization_id, po_number)` on `purchase_orders`.
- **Financial precision:** All currency amounts, depreciation values, costs, and proceeds use `NUMERIC(14, 2)` / `NUMERIC(12, 2)` with `Decimal` arithmetic (`ROUND_HALF_UP`).
- **Audit immutability:** Every state-changing workflow appends structured event metadata into `audit_logs` and asset custody actions write chronological records into `asset_lifecycle_events`.
