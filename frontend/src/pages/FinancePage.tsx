import { useCallback, useEffect, useState } from "react";
import { Calculator, Download, FileSpreadsheet, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { AssetScheduleModal, RunDepreciationModal } from "../components/finance/DepreciationModals";
import { DisposalCalculatorModal } from "../components/finance/DisposalCalculatorModal";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, EmptyState, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, CardHeader, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatDate, formatStatusLabel } from "../lib/format";
import type {
  Asset,
  AssetDisposal,
  EnterpriseAnalytics,
  FinancePortfolioSummary,
  PaginatedResponse,
} from "../types";

interface DepreciationEntryItem {
  id: string;
  asset_id: string;
  period_date: string;
  period_index: number;
  method: string;
  opening_book_value: string;
  depreciation_expense: string;
  accumulated_depreciation: string;
  closing_book_value: string;
}

export function FinancePage() {
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [tab, setTab] = useState("assets");
  const [summary, setSummary] = useState<FinancePortfolioSummary | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [entries, setEntries] = useState<DepreciationEntryItem[]>([]);
  const [disposals, setDisposals] = useState<AssetDisposal[]>([]);
  const [analytics, setAnalytics] = useState<EnterpriseAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [runOpen, setRunOpen] = useState(false);
  const [disposeOpen, setDisposeOpen] = useState(false);
  const [scheduleAsset, setScheduleAsset] = useState<Asset | null>(null);

  const loadFinance = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, assetsRes, entryRes, dispRes, analyticsRes] = await Promise.all([
        api.get<FinancePortfolioSummary>("/finance/summary"),
        can("assets:read")
          ? api.get<PaginatedResponse<Asset>>("/assets", { page: 1, page_size: 100 })
          : Promise.resolve({ items: [], total: 0, page: 1, page_size: 100, pages: 1 }),
        api.get<PaginatedResponse<DepreciationEntryItem>>("/finance/depreciation-entries", {
          page: 1,
          page_size: 50,
        }),
        api.get<PaginatedResponse<AssetDisposal>>("/finance/disposals", {
          page: 1,
          page_size: 50,
        }),
        can("analytics:read")
          ? api.get<EnterpriseAnalytics>("/analytics/overview").catch(() => null)
          : Promise.resolve(null),
      ]);
      setSummary(sumRes);
      setAssets(assetsRes.items);
      setEntries(entryRes.items);
      setDisposals(dispRes.items);
      setAnalytics(analyticsRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load financial workspace.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadFinance();
  }, [loadFinance]);

  const handleExport = async (format: "pdf" | "xlsx") => {
    try {
      const { blob } = await api.download(`/reports/depreciation?format=${format}`);
      if (typeof URL.createObjectURL === "function") {
        const href = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = href;
        a.download = `depreciation-report.${format}`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL?.(href);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Report export failed.");
    }
  };

  const assetById = Object.fromEntries(assets.map((a) => [a.id, a]));
  const trendData = (analytics?.monthly_trends ?? []).map((row) => ({
    month: row.month,
    Depreciation: Number(row.depreciation_expense),
  }));

  const assetColumns: ColumnDef<Asset>[] = [
    {
      key: "asset_tag",
      header: "Tag",
      render: (a) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {a.asset_tag}
        </span>
      ),
    },
    { key: "name", header: "Asset", render: (a) => <span className="font-medium">{a.name}</span> },
    {
      key: "depreciation_method",
      header: "Method",
      render: (a) => formatStatusLabel(a.depreciation_method),
    },
    {
      key: "purchase_cost",
      header: "Acquisition Cost",
      align: "right",
      render: (a) => formatCurrency(a.purchase_cost, currency),
    },
    {
      key: "accumulated_depreciation",
      header: "Accum. Depr.",
      align: "right",
      render: (a) => formatCurrency(a.accumulated_depreciation, currency),
    },
    {
      key: "current_book_value",
      header: "Net Book Value",
      align: "right",
      render: (a) => (
        <span className="font-semibold text-slate-900 dark:text-white">
          {formatCurrency(a.current_book_value, currency)}
        </span>
      ),
    },
  ];

  const entryColumns: ColumnDef<DepreciationEntryItem>[] = [
    {
      key: "asset_id",
      header: "Asset",
      render: (e) => assetById[e.asset_id]?.asset_tag ?? e.asset_id.slice(0, 8),
    },
    { key: "period_date", header: "Period Date", render: (e) => formatDate(e.period_date) },
    {
      key: "period_index",
      header: "Period #",
      render: (e) => `#${e.period_index}`,
    },
    {
      key: "depreciation_expense",
      header: "Expense",
      align: "right",
      render: (e) => formatCurrency(e.depreciation_expense, currency),
    },
    {
      key: "closing_book_value",
      header: "Closing NBV",
      align: "right",
      render: (e) => formatCurrency(e.closing_book_value, currency),
    },
  ];

  const disposalColumns: ColumnDef<AssetDisposal>[] = [
    {
      key: "asset_id",
      header: "Asset",
      render: (d) => assetById[d.asset_id]?.name ?? d.asset_id.slice(0, 8),
    },
    {
      key: "disposal_method",
      header: "Method",
      render: (d) => <Badge variant="default">{formatStatusLabel(d.disposal_method)}</Badge>,
    },
    { key: "disposal_date", header: "Date", render: (d) => formatDate(d.disposal_date) },
    {
      key: "net_book_value",
      header: "Book Value",
      align: "right",
      render: (d) => formatCurrency(d.net_book_value, currency),
    },
    {
      key: "proceeds",
      header: "Proceeds",
      align: "right",
      render: (d) => formatCurrency(d.proceeds, currency),
    },
    {
      key: "gain_or_loss",
      header: "Gain / Loss",
      align: "right",
      render: (d) => (
        <Badge variant={Number(d.gain_or_loss) >= 0 ? "success" : "danger"}>
          {formatCurrency(d.gain_or_loss, currency)}
        </Badge>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Depreciation & Fixed Asset Finance
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Straight-line & declining-balance schedules, monthly ledger runs, and disposal accounting
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("reports:export") && (
            <>
              <Button type="button" variant="secondary" onClick={() => void handleExport("xlsx")}>
                <Download className="h-4 w-4" />
                Export Excel
              </Button>
              <Button type="button" variant="secondary" onClick={() => void handleExport("pdf")}>
                <Download className="h-4 w-4" />
                Export PDF
              </Button>
            </>
          )}
          {can("finance:write") && (
            <>
              <Button type="button" variant="secondary" onClick={() => setDisposeOpen(true)}>
                <Trash2 className="h-4 w-4" />
                Dispose Asset
              </Button>
              <Button type="button" onClick={() => setRunOpen(true)}>
                <Calculator className="h-4 w-4" />
                Run Depreciation
              </Button>
            </>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Gross Asset Cost"
            value={formatCurrency(summary.total_acquisition_cost, currency)}
            hint={`${summary.active_asset_count} active assets`}
            icon={<FileSpreadsheet className="h-5 w-5" />}
          />
          <StatCard
            label="Accumulated Depreciation"
            value={formatCurrency(summary.total_accumulated_depreciation, currency)}
            hint="Cumulative posted expense"
          />
          <StatCard
            label="Total Net Book Value"
            value={formatCurrency(summary.total_net_book_value, currency)}
            hint="Current carrying valuation"
          />
          <StatCard
            label="Disposal Proceeds / Gain"
            value={formatCurrency(summary.total_disposal_proceeds, currency)}
            hint={`Net gain/loss: ${formatCurrency(summary.net_disposal_gain_loss, currency)} (${summary.disposed_asset_count} disposed)`}
          />
        </div>
      )}

      <Card>
        <CardHeader
          title="Monthly Depreciation Expense Trend"
          subtitle="Ledger-posted expense distribution by accounting period"
        />
        <div className="p-5">
          {trendData.length === 0 ? (
            <EmptyState
              title="No posted depreciation periods yet"
              description="Run a monthly depreciation posting batch to graph period expenses."
            />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.25} />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(value: number) => formatCurrency(value, currency)} />
                  <Bar dataKey="Depreciation" fill="#6366f1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </Card>

      <Card>
        <div className="px-5 pt-3">
          <Tabs
            activeTab={tab}
            onChange={setTab}
            tabs={[
              { id: "assets", label: "Asset Valuation & Schedules", badge: assets.length },
              { id: "entries", label: "Posted Ledger Entries", badge: entries.length },
              { id: "disposals", label: "Financial Disposals", badge: disposals.length },
            ]}
          />
        </div>
        <div className="p-5">
          {tab === "assets" && (
            <DataTable
              columns={assetColumns}
              rows={assets}
              rowKey={(a) => a.id}
              loading={loading}
              onRowClick={setScheduleAsset}
            />
          )}
          {tab === "entries" && (
            <DataTable
              columns={entryColumns}
              rows={entries}
              rowKey={(e) => e.id}
              loading={loading}
            />
          )}
          {tab === "disposals" && (
            <DataTable
              columns={disposalColumns}
              rows={disposals}
              rowKey={(d) => d.id}
              loading={loading}
            />
          )}
        </div>
      </Card>

      <RunDepreciationModal
        open={runOpen}
        onClose={() => setRunOpen(false)}
        currency={currency}
        onCompleted={() => void loadFinance()}
      />
      <AssetScheduleModal
        open={Boolean(scheduleAsset)}
        onClose={() => setScheduleAsset(null)}
        asset={scheduleAsset}
        currency={currency}
      />
      <DisposalCalculatorModal
        open={disposeOpen}
        onClose={() => setDisposeOpen(false)}
        assets={assets}
        currency={currency}
        onDisposed={() => void loadFinance()}
      />
    </div>
  );
}
