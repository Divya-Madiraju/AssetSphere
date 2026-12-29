import { useCallback, useEffect, useState } from "react";
import { Building2, DollarSign, FilePlus2, Plus, ShoppingCart } from "lucide-react";

import {
  CreatePurchaseOrderModal,
  GoodsReceiptModal,
} from "../components/procurement/PurchaseOrderModals";
import {
  CreateRequisitionModal,
  RequisitionDetailModal,
} from "../components/procurement/RequisitionModals";
import { BudgetFormModal, VendorFormModal } from "../components/procurement/VendorBudgetModals";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatDate, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import type {
  AssetCategory,
  Department,
  Location,
  PaginatedResponse,
  ProcurementBudget,
  PurchaseOrder,
  PurchaseRequisition,
  Vendor,
} from "../types";

export function ProcurementPage() {
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [tab, setTab] = useState("requisitions");
  const [requisitions, setRequisitions] = useState<PurchaseRequisition[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrder[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [budgets, setBudgets] = useState<ProcurementBudget[]>([]);
  const [categories, setCategories] = useState<AssetCategory[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modal, setModal] = useState<"req" | "po" | "vendor" | "budget" | null>(null);
  const [selectedReq, setSelectedReq] = useState<PurchaseRequisition | null>(null);
  const [selectedPo, setSelectedPo] = useState<PurchaseOrder | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [reqRes, poRes, vendRes, budRes, cats, depts, locs] = await Promise.all([
        api.get<PaginatedResponse<PurchaseRequisition>>("/procurement/requisitions", {
          page: 1,
          page_size: 50,
        }),
        api.get<PaginatedResponse<PurchaseOrder>>("/procurement/purchase-orders", {
          page: 1,
          page_size: 50,
        }),
        api.get<PaginatedResponse<Vendor>>("/procurement/vendors", { page: 1, page_size: 100 }),
        api.get<ProcurementBudget[] | PaginatedResponse<ProcurementBudget>>(
          "/procurement/budgets"
        ),
        can("structure:read")
          ? api
              .get<PaginatedResponse<AssetCategory>>("/categories", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Department>>("/departments", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Location>>("/locations", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
      ]);
      setRequisitions(reqRes.items);
      setPurchaseOrders(poRes.items);
      setVendors(vendRes.items);
      setBudgets(Array.isArray(budRes) ? budRes : budRes.items);
      setCategories(cats);
      setDepartments(depts);
      setLocations(locs);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load procurement workspace.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const totalAllocated = budgets.reduce((sum, b) => sum + Number(b.allocated_amount), 0);
  const totalSpent = budgets.reduce((sum, b) => sum + Number(b.spent_amount), 0);
  const pendingApprovalCount = requisitions.filter((r) => r.status === "submitted").length;
  const approvedReqs = requisitions.filter((r) => r.status === "approved");
  const vendorById = Object.fromEntries(vendors.map((v) => [v.id, v.name]));

  const reqColumns: ColumnDef<PurchaseRequisition>[] = [
    {
      key: "req_number",
      header: "Req #",
      render: (r) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {r.req_number}
        </span>
      ),
    },
    { key: "title", header: "Title", render: (r) => <span className="font-medium">{r.title}</span> },
    {
      key: "priority",
      header: "Priority",
      render: (r) => (
        <Badge variant={statusBadgeVariant(r.priority)}>{formatStatusLabel(r.priority)}</Badge>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (r) => (
        <Badge variant={statusBadgeVariant(r.status)}>{formatStatusLabel(r.status)}</Badge>
      ),
    },
    {
      key: "total_estimated_amount",
      header: "Est. Total",
      align: "right",
      render: (r) => formatCurrency(r.total_estimated_amount, currency),
    },
  ];

  const poColumns: ColumnDef<PurchaseOrder>[] = [
    {
      key: "po_number",
      header: "PO #",
      render: (r) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {r.po_number}
        </span>
      ),
    },
    {
      key: "vendor_id",
      header: "Vendor",
      render: (r) => vendorById[r.vendor_id] ?? "Vendor",
    },
    {
      key: "order_date",
      header: "Order Date",
      render: (r) => formatDate(r.order_date),
    },
    {
      key: "status",
      header: "Status",
      render: (r) => (
        <Badge variant={statusBadgeVariant(r.status)}>{formatStatusLabel(r.status)}</Badge>
      ),
    },
    {
      key: "total_amount",
      header: "PO Total",
      align: "right",
      render: (r) => formatCurrency(r.total_amount, currency),
    },
  ];

  const vendorColumns: ColumnDef<Vendor>[] = [
    {
      key: "code",
      header: "Code",
      render: (v) => <span className="font-mono text-xs">{v.code}</span>,
    },
    { key: "name", header: "Vendor Name", render: (v) => <span className="font-medium">{v.name}</span> },
    { key: "contact_name", header: "Contact", render: (v) => v.contact_name ?? "—" },
    { key: "payment_terms", header: "Terms", render: (v) => v.payment_terms ?? "—" },
    {
      key: "is_active",
      header: "Status",
      render: (v) => (
        <Badge variant={v.is_active ? "success" : "default"}>
          {v.is_active ? "Approved" : "Inactive"}
        </Badge>
      ),
    },
  ];

  const budgetColumns: ColumnDef<ProcurementBudget>[] = [
    { key: "name", header: "Budget", render: (b) => <span className="font-medium">{b.name}</span> },
    { key: "fiscal_year", header: "FY", render: (b) => b.fiscal_year },
    {
      key: "allocated_amount",
      header: "Allocated",
      align: "right",
      render: (b) => formatCurrency(b.allocated_amount, currency),
    },
    {
      key: "committed_amount",
      header: "Committed",
      align: "right",
      render: (b) => formatCurrency(b.committed_amount, currency),
    },
    {
      key: "remaining_amount",
      header: "Remaining",
      align: "right",
      render: (b) => (
        <span className="font-semibold text-emerald-600 dark:text-emerald-400">
          {formatCurrency(b.remaining_amount, currency)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Procurement & Receiving
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Purchase requisitions, budget approvals, supplier POs, and goods receipt commissioning
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("finance:write") && (
            <Button type="button" variant="secondary" onClick={() => setModal("budget")}>
              <DollarSign className="h-4 w-4" />
              Allocate Budget
            </Button>
          )}
          {can("procurement:write") && (
            <>
              <Button type="button" variant="secondary" onClick={() => setModal("vendor")}>
                <Building2 className="h-4 w-4" />
                Add Vendor
              </Button>
              <Button type="button" variant="secondary" onClick={() => setModal("po")}>
                <ShoppingCart className="h-4 w-4" />
                New PO
              </Button>
              <Button type="button" onClick={() => setModal("req")}>
                <Plus className="h-4 w-4" />
                New Requisition
              </Button>
            </>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Pending Approvals"
          value={pendingApprovalCount}
          hint={`${requisitions.length} total requisitions`}
          icon={<FilePlus2 className="h-5 w-5" />}
        />
        <StatCard
          label="Purchase Orders"
          value={purchaseOrders.length}
          hint={`${purchaseOrders.filter((p) => p.status !== "received" && p.status !== "cancelled").length} awaiting receipt`}
        />
        <StatCard
          label="Approved Budgets"
          value={formatCurrency(totalAllocated, currency)}
          hint={`${formatCurrency(totalSpent, currency)} spent to date`}
        />
        <StatCard label="Registered Vendors" value={vendors.length} hint="Qualified suppliers" />
      </div>

      <Card>
        <div className="px-5 pt-3">
          <Tabs
            activeTab={tab}
            onChange={setTab}
            tabs={[
              { id: "requisitions", label: "Requisitions", badge: requisitions.length },
              { id: "purchase_orders", label: "Purchase Orders", badge: purchaseOrders.length },
              { id: "vendors", label: "Vendors", badge: vendors.length },
              { id: "budgets", label: "Budgets", badge: budgets.length },
            ]}
          />
        </div>

        <div className="p-5">
          {tab === "requisitions" && (
            <DataTable
              columns={reqColumns}
              rows={requisitions}
              rowKey={(r) => r.id}
              loading={loading}
              onRowClick={setSelectedReq}
            />
          )}
          {tab === "purchase_orders" && (
            <DataTable
              columns={poColumns}
              rows={purchaseOrders}
              rowKey={(r) => r.id}
              loading={loading}
              onRowClick={setSelectedPo}
            />
          )}
          {tab === "vendors" && (
            <DataTable columns={vendorColumns} rows={vendors} rowKey={(v) => v.id} loading={loading} />
          )}
          {tab === "budgets" && (
            <DataTable columns={budgetColumns} rows={budgets} rowKey={(b) => b.id} loading={loading} />
          )}
        </div>
      </Card>

      <CreateRequisitionModal
        open={modal === "req"}
        onClose={() => setModal(null)}
        categories={categories}
        departments={departments}
        budgets={budgets}
        onCreated={() => void loadData()}
      />
      <RequisitionDetailModal
        open={Boolean(selectedReq)}
        onClose={() => setSelectedReq(null)}
        requisition={selectedReq}
        currency={currency}
        canWrite={can("procurement:write")}
        canApprove={can("procurement:approve")}
        onUpdated={() => void loadData()}
      />
      <CreatePurchaseOrderModal
        open={modal === "po"}
        onClose={() => setModal(null)}
        vendors={vendors}
        approvedRequisitions={approvedReqs}
        budgets={budgets}
        onCreated={() => void loadData()}
      />
      <GoodsReceiptModal
        open={Boolean(selectedPo)}
        onClose={() => setSelectedPo(null)}
        po={selectedPo}
        currency={currency}
        locations={locations}
        departments={departments}
        canWrite={can("procurement:write")}
        onReceived={() => void loadData()}
      />
      <VendorFormModal
        open={modal === "vendor"}
        onClose={() => setModal(null)}
        onCreated={() => void loadData()}
      />
      <BudgetFormModal
        open={modal === "budget"}
        onClose={() => setModal(null)}
        departments={departments}
        currency={currency}
        onCreated={() => void loadData()}
      />
    </div>
  );
}
