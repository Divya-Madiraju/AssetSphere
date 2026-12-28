import { useCallback, useEffect, useState } from "react";
import { BellRing, CalendarClock, Plus, Wrench } from "lucide-react";

import { MaintenanceCalendar } from "../components/maintenance/MaintenanceCalendar";
import { ScheduleModal } from "../components/maintenance/ScheduleModal";
import {
  CreateWorkOrderModal,
  WorkOrderDetailModal,
} from "../components/maintenance/WorkOrderModals";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, CardHeader, Select, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatDate, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import type {
  Asset,
  MaintenanceAnalytics,
  MaintenanceSchedule,
  PaginatedResponse,
  UserRecord,
  WorkOrder,
} from "../types";

export function MaintenancePage() {
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [tab, setTab] = useState("work_orders");
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [schedules, setSchedules] = useState<MaintenanceSchedule[]>([]);
  const [analytics, setAnalytics] = useState<MaintenanceAnalytics | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [users, setUsers] = useState<UserRecord[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [createWoOpen, setCreateWoOpen] = useState(false);
  const [createSchedOpen, setCreateSchedOpen] = useState(false);
  const [selectedWo, setSelectedWo] = useState<WorkOrder | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [woRes, schedRes, analyticsRes, assetsRes, usersRes] = await Promise.all([
        api.get<PaginatedResponse<WorkOrder>>("/maintenance/work-orders", {
          page,
          page_size: 20,
          status: statusFilter || undefined,
        }),
        api.get<PaginatedResponse<MaintenanceSchedule>>("/maintenance/schedules", {
          page: 1,
          page_size: 50,
        }),
        api.get<MaintenanceAnalytics>("/maintenance/analytics"),
        can("assets:read")
          ? api
              .get<PaginatedResponse<Asset>>("/assets", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("users:read")
          ? api
              .get<PaginatedResponse<UserRecord>>("/users", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
      ]);
      setWorkOrders(woRes.items);
      setTotal(woRes.total);
      setPages(woRes.pages);
      setSchedules(schedRes.items);
      setAnalytics(analyticsRes);
      setAssets(assetsRes);
      setUsers(usersRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load maintenance workspace.");
    } finally {
      setLoading(false);
    }
  }, [can, page, statusFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRunAutomation = async () => {
    setError(null);
    setNotice(null);
    try {
      const res = await api.post<{ work_orders_created: number; reminders_sent: number }>(
        "/maintenance/schedules/run-automation?horizon_days=7"
      );
      setNotice(
        `Automation complete: created ${res.work_orders_created} work order(s), sent ${res.reminders_sent} reminder(s).`
      );
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "PM automation run failed.");
    }
  };

  const woColumns: ColumnDef<WorkOrder>[] = [
    {
      key: "work_order_number",
      header: "WO #",
      render: (row) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {row.work_order_number}
        </span>
      ),
    },
    {
      key: "title",
      header: "Work Order",
      render: (row) => (
        <div>
          <p className="font-medium text-slate-900 dark:text-white">{row.title}</p>
          <p className="text-xs text-slate-500">{formatStatusLabel(row.maintenance_type)}</p>
        </div>
      ),
    },
    {
      key: "priority",
      header: "Priority",
      render: (row) => (
        <Badge variant={statusBadgeVariant(row.priority)}>{formatStatusLabel(row.priority)}</Badge>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (row) => (
        <Badge variant={statusBadgeVariant(row.status)}>{formatStatusLabel(row.status)}</Badge>
      ),
    },
    {
      key: "due_date",
      header: "Due Date",
      render: (row) => formatDate(row.due_date ?? row.scheduled_date),
    },
    {
      key: "total_cost",
      header: "Repair Cost",
      align: "right",
      render: (row) => formatCurrency(row.total_cost, currency),
    },
  ];

  const schedColumns: ColumnDef<MaintenanceSchedule>[] = [
    {
      key: "title",
      header: "Schedule Title",
      render: (row) => (
        <span className="font-medium text-slate-900 dark:text-white">{row.title}</span>
      ),
    },
    {
      key: "interval_days",
      header: "Interval",
      render: (row) => `Every ${row.interval_days} days`,
    },
    {
      key: "next_due_date",
      header: "Next Due",
      render: (row) => formatDate(row.next_due_date),
    },
    {
      key: "estimated_cost",
      header: "Est. Cost",
      align: "right",
      render: (row) => formatCurrency(row.estimated_cost, currency),
    },
    {
      key: "is_active",
      header: "State",
      render: (row) => (
        <Badge variant={row.is_active ? "success" : "default"}>
          {row.is_active ? "Active" : "Paused"}
        </Badge>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Maintenance & Work Orders
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Preventive schedules, corrective work orders, downtime telemetry, and repair costing
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("maintenance:write") && (
            <>
              <Button type="button" variant="secondary" onClick={() => void handleRunAutomation()}>
                <BellRing className="h-4 w-4" />
                Run PM Reminders
              </Button>
              <Button type="button" variant="secondary" onClick={() => setCreateSchedOpen(true)}>
                <CalendarClock className="h-4 w-4" />
                New PM Schedule
              </Button>
              <Button type="button" onClick={() => setCreateWoOpen(true)}>
                <Plus className="h-4 w-4" />
                New Work Order
              </Button>
            </>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}
      {notice && <Alert variant="success" message={notice} />}

      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Active Work Orders"
            value={analytics.open_work_orders + analytics.in_progress_work_orders}
            hint={`${analytics.overdue_work_orders} overdue • ${analytics.completed_work_orders} completed`}
            icon={<Wrench className="h-5 w-5" />}
          />
          <StatCard
            label="Total Repair Cost"
            value={formatCurrency(analytics.total_repair_cost, currency)}
            hint="Labor + parts cumulative"
          />
          <StatCard
            label="Total Downtime"
            value={`${analytics.total_downtime_hours} hrs`}
            hint={`Avg ${analytics.avg_downtime_hours} hrs / order`}
          />
          <StatCard
            label="PM vs Corrective"
            value={`${analytics.preventive_count} / ${analytics.corrective_count}`}
            hint={`${schedules.filter((s) => s.is_active).length} active PM schedules`}
          />
        </div>
      )}

      <Card>
        <div className="px-5 pt-3">
          <Tabs
            activeTab={tab}
            onChange={setTab}
            tabs={[
              { id: "work_orders", label: "Work Orders", badge: total },
              { id: "schedules", label: "Preventive Schedules", badge: schedules.length },
              { id: "calendar", label: "Maintenance Calendar" },
            ]}
          />
        </div>

        {tab === "work_orders" && (
          <>
            <CardHeader
              title="Work Order Queue"
              subtitle="Click any row to update progress, log service hours, or record completion"
              action={
                <div className="w-44">
                  <Select
                    aria-label="Filter work order status"
                    value={statusFilter}
                    onChange={(e) => {
                      setStatusFilter(e.target.value);
                      setPage(1);
                    }}
                  >
                    <option value="">All Statuses</option>
                    <option value="open">Open</option>
                    <option value="scheduled">Scheduled</option>
                    <option value="in_progress">In Progress</option>
                    <option value="completed">Completed</option>
                  </Select>
                </div>
              }
            />
            <div className="p-5">
              <DataTable
                columns={woColumns}
                rows={workOrders}
                rowKey={(r) => r.id}
                loading={loading}
                page={page}
                totalPages={pages}
                totalItems={total}
                onPageChange={setPage}
                onRowClick={setSelectedWo}
              />
            </div>
          </>
        )}

        {tab === "schedules" && (
          <div className="p-5">
            <DataTable
              columns={schedColumns}
              rows={schedules}
              rowKey={(r) => r.id}
              loading={loading}
              emptyTitle="No preventive schedules defined"
              emptyDescription="Create recurring maintenance intervals to auto-generate upcoming work orders."
            />
          </div>
        )}

        {tab === "calendar" && (
          <div className="p-5">
            <MaintenanceCalendar
              workOrders={workOrders}
              schedules={schedules}
              onSelectWorkOrder={setSelectedWo}
            />
          </div>
        )}
      </Card>

      <CreateWorkOrderModal
        open={createWoOpen}
        onClose={() => setCreateWoOpen(false)}
        assets={assets}
        technicians={users}
        onCreated={() => void loadData()}
      />
      <ScheduleModal
        open={createSchedOpen}
        onClose={() => setCreateSchedOpen(false)}
        assets={assets}
        technicians={users}
        onCreated={() => void loadData()}
      />
      <WorkOrderDetailModal
        open={Boolean(selectedWo)}
        onClose={() => setSelectedWo(null)}
        workOrder={selectedWo}
        currency={currency}
        canWrite={can("maintenance:write")}
        canComplete={can("maintenance:complete")}
        onUpdated={() => void loadData()}
      />
    </div>
  );
}
