import { useCallback, useEffect, useState } from "react";
import { BarChart3, MapPin } from "lucide-react";

import { ReportExportPanel } from "../components/analytics/ReportExportPanel";
import {
  CategoryBreakdownChart,
  MonthlyTrendsChart,
  StatusDistributionChart,
} from "../components/dashboard/DashboardCharts";
import { Alert, Skeleton } from "../components/ui/feedback";
import { Card, CardHeader, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatNumber } from "../lib/format";
import type { EnterpriseAnalytics } from "../types";

export function AnalyticsPage() {
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [analytics, setAnalytics] = useState<EnterpriseAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<EnterpriseAnalytics>("/analytics/overview");
      setAnalytics(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load enterprise analytics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 sm:grid-cols-4">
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
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Enterprise Analytics & Reporting
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Cross-site utilization, financial valuation, maintenance trends, and audit-ready exports
        </p>
      </div>

      {error && <Alert variant="error" message={error} />}

      {analytics && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Assets"
              value={formatNumber(analytics.total_asset_count)}
              hint={`${analytics.utilization.assigned_count} assigned • ${analytics.utilization.in_stock_count} stocked`}
              icon={<BarChart3 className="h-5 w-5" />}
            />
            <StatCard
              label="Portfolio Book Value"
              value={formatCurrency(analytics.total_net_book_value, currency)}
              hint={`Orig. ${formatCurrency(analytics.total_acquisition_cost, currency)}`}
            />
            <StatCard
              label="Fleet Utilization"
              value={`${analytics.utilization.utilization_rate_pct}%`}
              hint={`Availability ${analytics.utilization.availability_rate_pct}%`}
            />
            <StatCard
              label="Procurement Spend"
              value={formatCurrency(analytics.procurement.total_spent, currency)}
              hint={`Committed ${formatCurrency(analytics.procurement.total_committed, currency)}`}
            />
          </div>

          <MonthlyTrendsChart trends={analytics.monthly_trends} currency={currency} />

          <div className="grid gap-6 lg:grid-cols-2">
            <CategoryBreakdownChart buckets={analytics.by_category} currency={currency} />
            <StatusDistributionChart buckets={analytics.by_status} />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader title="Valuation by Location" subtitle="Physical site distribution" />
              <div className="overflow-x-auto p-5">
                <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
                  <thead className="text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2 text-left">Location</th>
                      <th className="py-2 text-right">Assets</th>
                      <th className="py-2 text-right">Book Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {analytics.by_location.map((row) => (
                      <tr key={row.label}>
                        <td className="flex items-center gap-2 py-2.5 font-medium text-slate-900 dark:text-white">
                          <MapPin className="h-3.5 w-3.5 text-indigo-500" />
                          {row.label}
                        </td>
                        <td className="py-2.5 text-right">{row.count}</td>
                        <td className="py-2.5 text-right font-semibold">
                          {formatCurrency(row.net_book_value, currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card>
              <CardHeader title="Valuation by Department" subtitle="Departmental allocation" />
              <div className="overflow-x-auto p-5">
                <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
                  <thead className="text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-2 text-left">Department</th>
                      <th className="py-2 text-right">Assets</th>
                      <th className="py-2 text-right">Book Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {analytics.by_department.map((row) => (
                      <tr key={row.label}>
                        <td className="py-2.5 font-medium text-slate-900 dark:text-white">
                          {row.label}
                        </td>
                        <td className="py-2.5 text-right">{row.count}</td>
                        <td className="py-2.5 text-right font-semibold">
                          {formatCurrency(row.net_book_value, currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        </>
      )}

      <ReportExportPanel canExport={can("reports:export")} />
    </div>
  );
}
