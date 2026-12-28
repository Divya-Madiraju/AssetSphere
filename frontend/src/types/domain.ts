export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AuthenticatedUser {
  id: string;
  organization_id: string;
  organization_name: string;
  organization_slug: string;
  currency: string;
  email: string;
  full_name: string;
  role: string;
  job_title: string | null;
  is_active: boolean;
  permissions: string[];
  last_login_at: string | null;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthSession {
  tokens: TokenPair;
  user: AuthenticatedUser;
}

export interface RoleDefinition {
  role: string;
  label: string;
  description: string;
  permissions: string[];
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  domain: string | null;
  currency: string;
  timezone: string;
  fiscal_year_start_month: number;
  is_active: boolean;
  settings_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface UserRecord {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: string;
  job_title: string | null;
  phone: string | null;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DashboardPreference {
  user_id: string;
  organization_id: string;
  layout_config: {
    widgets?: string[];
  };
  default_theme: "light" | "dark";
  updated_at: string;
}

export interface Department {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  cost_center: string | null;
  manager_user_id: string | null;
  parent_id: string | null;
  description: string | null;
  created_at: string;
}

export interface Location {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  address: string | null;
  city: string | null;
  country: string | null;
  building: string | null;
  floor: string | null;
  room: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AssetCategory {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  parent_id: string | null;
  default_depreciation_method: "straight_line" | "declining_balance";
  default_useful_life_months: number;
  default_salvage_percent: string;
  description: string | null;
}

export type AssetStatus =
  | "draft"
  | "in_stock"
  | "assigned"
  | "in_maintenance"
  | "in_inspection"
  | "retired"
  | "disposed"
  | "lost";

export type AssetCondition =
  | "excellent"
  | "good"
  | "fair"
  | "poor"
  | "damaged"
  | "beyond_repair";

export interface Asset {
  id: string;
  organization_id: string;
  asset_tag: string;
  serial_number: string | null;
  name: string;
  description: string | null;
  category_id: string | null;
  department_id: string | null;
  location_id: string | null;
  custodian_user_id: string | null;
  status: AssetStatus;
  condition: AssetCondition;
  manufacturer: string | null;
  model_name: string | null;
  purchase_date: string | null;
  in_service_date: string | null;
  purchase_cost: string;
  salvage_value: string;
  useful_life_months: number;
  depreciation_method: "straight_line" | "declining_balance";
  declining_factor: string;
  accumulated_depreciation: string;
  current_book_value: string;
  vendor_id: string | null;
  purchase_order_id: string | null;
  qr_payload: string;
  barcode_value: string;
  disposed_at: string | null;
  disposal_method: string | null;
  disposal_proceeds: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetAssignment {
  id: string;
  asset_id: string;
  user_id: string;
  checked_out_at: string;
  due_date: string | null;
  checked_in_at: string | null;
  checkout_condition: string;
  checkin_condition: string | null;
  notes: string | null;
}

export interface AssetTransfer {
  id: string;
  asset_id: string;
  from_location_id: string | null;
  to_location_id: string | null;
  from_department_id: string | null;
  to_department_id: string | null;
  from_user_id: string | null;
  to_user_id: string | null;
  transferred_at: string;
  reason: string | null;
}

export interface AssetLifecycleEvent {
  id: string;
  asset_id: string;
  event_type: string;
  title: string;
  description: string | null;
  details_json: Record<string, unknown>;
  occurred_at: string;
}

export interface AssetTimelineResponse {
  events: AssetLifecycleEvent[];
  assignments: AssetAssignment[];
  transfers: AssetTransfer[];
}

export interface BulkImportResponse {
  created_count: number;
  skipped_count: number;
  created_tags: string[];
  errors: Array<{ row_number: number; asset_tag?: string | null; error: string }>;
}

export interface MaintenanceSchedule {
  id: string;
  asset_id: string;
  title: string;
  maintenance_type: string;
  interval_days: number;
  next_due_date: string;
  last_generated_date: string | null;
  assigned_technician_id: string | null;
  estimated_cost: string;
  is_active: boolean;
  instructions: string | null;
}

export interface WorkOrder {
  id: string;
  work_order_number: string;
  asset_id: string;
  schedule_id: string | null;
  title: string;
  description: string | null;
  maintenance_type: string;
  priority: "low" | "medium" | "high" | "critical";
  status: "open" | "scheduled" | "in_progress" | "on_hold" | "completed" | "cancelled";
  assigned_technician_id: string | null;
  scheduled_date: string | null;
  due_date: string | null;
  started_at: string | null;
  completed_at: string | null;
  downtime_hours: string;
  labor_cost: string;
  parts_cost: string;
  total_cost: string;
  resolution_notes: string | null;
  created_at: string;
}

export interface MaintenanceAnalytics {
  total_work_orders: number;
  open_work_orders: number;
  in_progress_work_orders: number;
  completed_work_orders: number;
  overdue_work_orders: number;
  preventive_count: number;
  corrective_count: number;
  total_repair_cost: string;
  total_downtime_hours: string;
  avg_downtime_hours: string;
}

export interface Vendor {
  id: string;
  code: string;
  name: string;
  contact_name: string | null;
  email: string | null;
  phone: string | null;
  payment_terms: string | null;
  rating: string | null;
  is_active: boolean;
}

export interface ProcurementBudget {
  id: string;
  fiscal_year: number;
  department_id: string | null;
  name: string;
  allocated_amount: string;
  committed_amount: string;
  spent_amount: string;
  remaining_amount: string;
  currency: string;
}

export interface PurchaseRequisition {
  id: string;
  req_number: string;
  title: string;
  department_id: string | null;
  budget_id: string | null;
  status: string;
  priority: string;
  needed_by_date: string | null;
  total_estimated_amount: string;
  justification: string | null;
  rejection_reason: string | null;
  items: Array<{
    id: string;
    category_id: string | null;
    item_name: string;
    quantity: number;
    unit_price: string;
    line_total: string;
  }>;
  created_at: string;
}

export interface PurchaseOrder {
  id: string;
  po_number: string;
  vendor_id: string;
  requisition_id: string | null;
  budget_id: string | null;
  status: string;
  order_date: string;
  expected_delivery_date: string | null;
  total_amount: string;
  items: Array<{
    id: string;
    category_id: string | null;
    item_name: string;
    quantity_ordered: number;
    quantity_received: number;
    unit_price: string;
    line_total: string;
  }>;
  created_at: string;
}

export interface DepreciationSchedulePoint {
  period_index: number;
  period_date: string;
  opening_book_value: string;
  depreciation_expense: string;
  accumulated_depreciation: string;
  closing_book_value: string;
  is_posted: boolean;
}

export interface FinancePortfolioSummary {
  active_asset_count: number;
  disposed_asset_count: number;
  total_acquisition_cost: string;
  total_accumulated_depreciation: string;
  total_net_book_value: string;
  total_disposal_proceeds: string;
  net_disposal_gain_loss: string;
}

export interface AssetDisposal {
  id: string;
  asset_id: string;
  disposal_method: string;
  disposal_date: string;
  acquisition_cost: string;
  accumulated_depreciation: string;
  net_book_value: string;
  proceeds: string;
  gain_or_loss: string;
  notes: string | null;
}

export interface Warranty {
  id: string;
  asset_id: string;
  vendor_id: string | null;
  provider_name: string;
  warranty_type: string;
  policy_number: string | null;
  start_date: string;
  end_date: string;
  status: string;
  coverage_details: string | null;
}

export interface VendorContract {
  id: string;
  contract_number: string;
  vendor_id: string;
  title: string;
  contract_type: string;
  start_date: string;
  end_date: string;
  annual_value: string;
  auto_renew: boolean;
  renewal_notice_days: number;
  status: string;
  terms_summary: string | null;
}

export interface WarrantyClaim {
  id: string;
  claim_number: string;
  warranty_id: string;
  asset_id: string;
  issue_description: string;
  claim_date: string;
  status: string;
  claimed_amount: string;
  recovered_amount: string;
  resolution_notes: string | null;
}

export interface WarrantySummary {
  total_warranties: number;
  active_warranties: number;
  expiring_soon_warranties: number;
  expired_warranties: number;
  total_contracts: number;
  expiring_soon_contracts: number;
  open_claims: number;
  total_recovered_amount: string;
}

export interface InspectionTemplate {
  id: string;
  name: string;
  code: string;
  category_id: string | null;
  description: string | null;
  items: Array<{
    id: string;
    order_index: number;
    prompt: string;
    response_type: string;
    is_required: boolean;
    severity_if_failed: string;
  }>;
}

export interface InspectionRecord {
  id: string;
  inspection_number: string;
  asset_id: string;
  template_id: string;
  inspector_id: string | null;
  scheduled_date: string;
  due_date: string | null;
  completed_at: string | null;
  status: string;
  outcome: string;
  score: string | null;
  notes: string | null;
}

export interface CorrectiveAction {
  id: string;
  inspection_id: string;
  asset_id: string;
  work_order_id: string | null;
  title: string;
  description: string | null;
  severity: string;
  status: string;
  assigned_to_id: string | null;
  due_date: string | null;
}

export interface InspectionCompliance {
  total_inspections: number;
  completed_inspections: number;
  passed_count: number;
  passed_with_findings_count: number;
  failed_count: number;
  overdue_count: number;
  compliance_rate_pct: string;
  open_corrective_actions: number;
}

export interface EnterpriseAnalytics {
  total_asset_count: number;
  total_acquisition_cost: string;
  total_accumulated_depreciation: string;
  total_net_book_value: string;
  total_maintenance_cost: string;
  total_downtime_hours: string;
  utilization: {
    total_assets: number;
    assigned_count: number;
    in_stock_count: number;
    in_maintenance_count: number;
    retired_or_disposed_count: number;
    utilization_rate_pct: string;
    availability_rate_pct: string;
  };
  procurement: {
    total_allocated: string;
    total_committed: string;
    total_spent: string;
    total_po_count: number;
    open_po_count: number;
  };
  by_category: Array<{ label: string; count: number; total_cost: string; net_book_value: string }>;
  by_location: Array<{ label: string; count: number; total_cost: string; net_book_value: string }>;
  by_department: Array<{ label: string; count: number; total_cost: string; net_book_value: string }>;
  by_status: Array<{ label: string; count: number; total_cost: string; net_book_value: string }>;
  monthly_trends: Array<{
    month: string;
    depreciation_expense: string;
    maintenance_cost: string;
    downtime_hours: string;
    procurement_spend: string;
  }>;
}

export interface NotificationItem {
  id: string;
  category: string;
  severity: "info" | "warning" | "critical";
  title: string;
  message: string;
  entity_type: string | null;
  entity_id: string | null;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  summary: string;
  changes_json: Record<string, unknown>;
  ip_address: string | null;
  request_id: string | null;
  created_at: string;
}

export interface FileAttachmentItem {
  id: string;
  entity_type: string;
  entity_id: string;
  category: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface SearchHit {
  entity_type: string;
  entity_id: string;
  title: string;
  subtitle: string;
  route: string;
}
