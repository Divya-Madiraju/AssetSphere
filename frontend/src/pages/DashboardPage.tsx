import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  Boxes,
  CheckCircle2,
  DollarSign,
  ShieldAlert,
  SlidersHorizontal,
  Wrench,
} from "lucide-react";

import {
  CategoryBreakdownChart,
  MonthlyTrendsChart,
  StatusDistributionChart,
} from "../components/dashboard/DashboardCharts";
import {
  DEFAULT_DASHBOARD_WIDGETS,
  WidgetCustomizerModal,
} from "../components/dashboard/WidgetCustomizerModal";
import { Alert, Skeleton } from "../components/ui/feedback";
import { Button, Card, CardHeader, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatNumber } from "../lib/format";
import type {
  DashboardPreference,
  EnterpriseAnalytics,
  InspectionCompliance,
  MaintenanceAnalytics,
} from "../types";

interface WarrantySummary {
  total_warranties: number;
  active_warranties: number;
  expiring_soon_warranties: number;
  expired_warranties: number;
  total_contracts: number;
  expiring_soon_contracts: number;
  open_claims: number;
  total_recovered_amount: string;
}

export function DashboardPage() {
  const { user, can } = useAuth();
  const { theme } = useTheme();
  const currency = user?.currency ?? "USD";

  const [analytics, setAnalytics] = useState<EnterpriseAnalytics | null>(null);
  const [maintAnalytics, setMaintAnalytics] = useState<MaintenanceAnalytics | null>(null);
  const [warrantySummary, setWarrantySummary] = useState<WarrantySummary | null>(null);
  const [inspectionCompliance, setInspectionCompliance] =
    useState<InspectionCompliance | null>(null);
  const [activeWidgets, setActiveWidgets] = useState<string[]>(DEFAULT_DASHBOARD_WIDGETS);
  const [customizerOpen, setCustomizerOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [overviewRes, prefRes, maintRes, warRes, inspRes] = await Promise.all([
        can("analytics:read")
          ? api.get<EnterpriseAnalytics>("/analytics/overview")
          : Promise.resolve(null),
        api.get<DashboardPreference>("/users/me/dashboard-preferences").catch(() => null),
        can("maintenance:read")
          ? api.get<MaintenanceAnalytics>("/maintenance/analytics").catch(() => null)
          : Promise.resolve(null),
        can("warranties:read")
          ? api.get<WarrantySummary>("/warranties/summary").catch(() => null)
          : Promise.resolve(null),
        can("inspections:read")
          ? api.get<InspectionCompliance>("/inspections/compliance").catch(() => null)
          : Promise.resolve(null),
      ]);

      setAnalytics(overviewRes);
      setMaintAnalytics(maintRes);
      setWarrantySummary(warRes);
      setInspectionCompliance(inspRes);
      const savedWidgets = prefRes?.layout_config?.widgets;
      if (savedWidgets && savedWidgets.length > 0) {
        setActiveWidgets(savedWidgets);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load dashboard overview.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Enterprise Command Center
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Real-time portfolio health across {user?.organization_name ?? "your organization"}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="secondary" onClick={() => setCustomizerOpen(true)}>
            <SlidersHorizontal className="h-4 w-4" />
            Customize Layout
          </Button>
          {can("assets:read") && (
            <Link to="/assets">
              <Button type="button">Manage Assets</Button>
            </Link>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      {activeWidgets.map((widgetId) => {
        if (widgetId === "kpi_cards" && analytics) {
          return (
            <div key={widgetId} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                label="Managed Assets"
                value={formatNumber(analytics.total_asset_count)}
                hint={`${analytics.utilization.utilization_rate_pct}% utilization • ${analytics.utilization.availability_rate_pct}% available`}
                icon={<Boxes className="h-5 w-5" />}
              />
              <StatCard
                label="Net Book Value"
                value={formatCurrency(analytics.total_net_book_value, currency)}
                hint={`Cost ${formatCurrency(analytics.total_acquisition_cost, currency)}`}
                icon={<DollarSign className="h-5 w-5" />}
              />
              <StatCard
                label="Accumulated Depreciation"
                value={formatCurrency(analytics.total_accumulated_depreciation, currency)}
                hint="Ledger-posted across active assets"
                icon={<Activity className="h-5 w-5" />}
              />
              <StatCard
                label="Maintenance Expenditure"
                value={formatCurrency(analytics.total_maintenance_cost, currency)}
                hint={`${analytics.total_downtime_hours} hrs recorded downtime`}
                icon={<Wrench className="h-5 w-5" />}
              />
            </div>
          );
        }

        if (widgetId === "monthly_trends" && analytics) {
          return (
            <MonthlyTrendsChart
              key={widgetId}
              trends={analytics.monthly_trends}
              currency={currency}
            />
          );
        }

        if (widgetId === "category_breakdown" && analytics) {
          return (
            <CategoryBreakdownChart
              key={widgetId}
              buckets={analytics.by_category}
              currency={currency}
            />
          );
        }

        if (widgetId === "status_distribution" && analytics) {
          return <StatusDistributionChart key={widgetId} buckets={analytics.by_status} />;
        }

        if (widgetId === "maintenance_health" && (maintAnalytics || inspectionCompliance)) {
          return (
            <div key={widgetId} className="grid gap-4 md:grid-cols-2">
              {maintAnalytics && (
                <Card>
                  <CardHeader
                    title="Maintenance Work Orders"
                    subtitle="Active queue & repair SLA health"
                    action={
                      <Link
                        to="/maintenance"
                        className="text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                      >
                        Open Workspace
                      </Link>
                    }
                  />
                  <div className="grid grid-cols-2 gap-4 p-5 text-sm">
                    <div>
                      <p className="text-xs text-slate-500">Open / Scheduled</p>
                      <p className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
                        {maintAnalytics.open_work_orders + maintAnalytics.in_progress_work_orders}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Overdue Tasks</p>
                      <p className="mt-1 text-xl font-bold text-rose-600 dark:text-rose-400">
                        {maintAnalytics.overdue_work_orders}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Preventive vs Corrective</p>
                      <p className="mt-1 font-medium text-slate-800 dark:text-slate-200">
                        {maintAnalytics.preventive_count} PM / {maintAnalytics.corrective_count} CM
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Avg Downtime</p>
                      <p className="mt-1 font-medium text-slate-800 dark:text-slate-200">
                        {maintAnalytics.avg_downtime_hours} hrs
                      </p>
                    </div>
                  </div>
                </Card>
              )}

              {inspectionCompliance && (
                <Card>
                  <CardHeader
                    title="Compliance & Inspections"
                    subtitle="Checklist pass rate & corrective actions"
                    action={
                      <Link
                        to="/inspections"
                        className="text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                      >
                        Inspect Now
                      </Link>
                    }
                  />
                  <div className="grid grid-cols-2 gap-4 p-5 text-sm">
                    <div>
                      <p className="text-xs text-slate-500">Compliance Rate</p>
                      <p className="mt-1 flex items-center gap-1.5 text-xl font-bold text-emerald-600 dark:text-emerald-400">
                        <CheckCircle2 className="h-5 w-5" />
                        {inspectionCompliance.compliance_rate_pct}%
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Open Corrective Actions</p>
                      <p className="mt-1 text-xl font-bold text-amber-600 dark:text-amber-400">
                        {inspectionCompliance.open_corrective_actions}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Completed Inspections</p>
                      <p className="mt-1 font-medium text-slate-800 dark:text-slate-200">
                        {inspectionCompliance.completed_inspections} /{" "}
                        {inspectionCompliance.total_inspections}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Overdue</p>
                      <p className="mt-1 font-medium text-slate-800 dark:text-slate-200">
                        {inspectionCompliance.overdue_count}
                      </p>
                    </div>
                  </div>
                </Card>
              )}
            </div>
          );
        }

        if (widgetId === "warranty_alerts" && (warrantySummary || analytics)) {
          return (
            <Card key={widgetId}>
              <CardHeader
                title="Warranties, Contracts & Procurement Budget"
                subtitle="Upcoming renewals and fiscal spend posture"
                action={
                  <Link
                    to="/warranties"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                  >
                    <ShieldAlert className="h-3.5 w-3.5" />
                    Review Expirations
                  </Link>
                }
              />
              <div className="grid gap-4 p-5 text-sm sm:grid-cols-2 lg:grid-cols-4">
                {warrantySummary && (
                  <>
                    <div>
                      <p className="text-xs text-slate-500">Expiring Warranties</p>
                      <p className="mt-1 text-lg font-bold text-amber-600 dark:text-amber-400">
                        {warrantySummary.expiring_soon_warranties}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Expiring Contracts</p>
                      <p className="mt-1 text-lg font-bold text-amber-600 dark:text-amber-400">
                        {warrantySummary.expiring_soon_contracts}
                      </p>
                    </div>
                  </>
                )}
                {analytics && (
                  <>
                    <div>
                      <p className="text-xs text-slate-500">Budget Allocated</p>
                      <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                        {formatCurrency(analytics.procurement.total_allocated, currency)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-slate-500">Procurement Spent</p>
                      <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                        {formatCurrency(analytics.procurement.total_spent, currency)} (
                        {analytics.procurement.open_po_count} open POs)
                      </p>
                    </div>
                  </>
                )}
              </div>
            </Card>
          );
        }

        return null;
      })}

      <WidgetCustomizerModal
        open={customizerOpen}
        onClose={() => setCustomizerOpen(false)}
        activeWidgets={activeWidgets}
        theme={theme}
        onSaved={setActiveWidgets}
      />
    </div>
  );
}
