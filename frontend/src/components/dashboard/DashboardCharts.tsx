import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardHeader } from "../ui/primitives";
import { EmptyState } from "../ui/feedback";
import { formatCurrency, formatStatusLabel } from "../../lib/format";
import type { EnterpriseAnalytics } from "../../types";

const CHART_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#06b6d4", "#f43f5e", "#8b5cf6"];

export function MonthlyTrendsChart({
  trends,
  currency,
}: {
  trends: EnterpriseAnalytics["monthly_trends"];
  currency: string;
}) {
  const data = trends.map((row) => ({
    month: row.month,
    Depreciation: Number(row.depreciation_expense),
    Maintenance: Number(row.maintenance_cost),
    Procurement: Number(row.procurement_spend),
  }));

  return (
    <Card>
      <CardHeader
        title="Monthly Financial & Operational Spend"
        subtitle="Depreciation expense, maintenance cost, and procurement expenditure"
      />
      <div className="p-5">
        {data.length === 0 ? (
          <EmptyState
            title="No monthly trend data yet"
            description="Post depreciation runs, work orders, or purchase orders to populate trends."
          />
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(value: number) => formatCurrency(value, currency)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="Depreciation"
                  stroke="#6366f1"
                  fill="#6366f1"
                  fillOpacity={0.2}
                />
                <Area
                  type="monotone"
                  dataKey="Maintenance"
                  stroke="#f59e0b"
                  fill="#f59e0b"
                  fillOpacity={0.2}
                />
                <Area
                  type="monotone"
                  dataKey="Procurement"
                  stroke="#10b981"
                  fill="#10b981"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </Card>
  );
}

export function CategoryBreakdownChart({
  buckets,
  currency,
}: {
  buckets: EnterpriseAnalytics["by_category"];
  currency: string;
}) {
  const data = buckets.slice(0, 8).map((row) => ({
    name: row.label,
    Cost: Number(row.total_cost),
    BookValue: Number(row.net_book_value),
  }));

  return (
    <Card>
      <CardHeader
        title="Asset Value by Category"
        subtitle="Acquisition cost vs current net book value"
      />
      <div className="p-5">
        {data.length === 0 ? (
          <EmptyState
            title="No category distribution available"
            description="Register assets across categories to inspect value concentration."
          />
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.25} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(value: number) => formatCurrency(value, currency)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Cost" name="Acquisition Cost" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="BookValue" name="Net Book Value" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </Card>
  );
}

export function StatusDistributionChart({
  buckets,
}: {
  buckets: EnterpriseAnalytics["by_status"];
}) {
  const data = buckets
    .filter((row) => row.count > 0)
    .map((row) => ({
      name: formatStatusLabel(row.label),
      value: row.count,
    }));

  return (
    <Card>
      <CardHeader
        title="Asset Lifecycle Distribution"
        subtitle="Current fleet status counts across the organization"
      />
      <div className="p-5">
        {data.length === 0 ? (
          <EmptyState
            title="No assets tracked yet"
            description="Add assets to monitor utilization and lifecycle state."
          />
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%" minWidth={0}>
              <PieChart>
                <Pie
                  data={data}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                >
                  {data.map((entry, idx) => (
                    <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </Card>
  );
}
