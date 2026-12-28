import { useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";

import { Alert } from "../ui/feedback";
import { Button, Card, CardHeader } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";

const REPORT_DEFS = [
  {
    type: "assets",
    title: "Asset Inventory & Valuation",
    description: "Complete asset registry, condition, purchase basis, and carrying book values.",
  },
  {
    type: "depreciation",
    title: "Depreciation Ledger Report",
    description: "Period-by-period straight-line and declining-balance ledger postings.",
  },
  {
    type: "maintenance",
    title: "Maintenance & Downtime",
    description: "Preventive/corrective work orders, repair labor/parts costs, and downtime.",
  },
  {
    type: "procurement",
    title: "Procurement & Purchase Orders",
    description: "Approved vendor purchase orders, spend commitments, and receiving statuses.",
  },
] as const;

type ReportType = (typeof REPORT_DEFS)[number]["type"];
type ExportFmt = "pdf" | "xlsx" | "csv";

export function ReportExportPanel({ canExport }: { canExport: boolean }) {
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = async (reportType: ReportType, format: ExportFmt) => {
    const key = `${reportType}:${format}`;
    setBusyKey(key);
    setError(null);
    try {
      const { blob } = await api.download(`/reports/${reportType}?format=${format}`);
      if (typeof URL.createObjectURL === "function") {
        const href = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = href;
        link.download = `assetsphere-${reportType}.${format}`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL?.(href);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate report export.");
    } finally {
      setBusyKey(null);
    }
  };

  return (
    <Card>
      <CardHeader
        title="Executive Report Exports"
        subtitle="Generate tenant-scoped PDF briefs, Excel workbooks (.xlsx), or CSV extracts"
      />
      <div className="space-y-4 p-5">
        {error && <Alert variant="error" message={error} />}
        {!canExport && (
          <Alert
            variant="info"
            message="Report export requires reports:export permission. Contact an administrator for export access."
          />
        )}
        <div className="grid gap-4 md:grid-cols-2">
          {REPORT_DEFS.map((rep) => (
            <div
              key={rep.type}
              className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/40"
            >
              <div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
                  {rep.title}
                </h4>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {rep.description}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={!canExport}
                  loading={busyKey === `${rep.type}:pdf`}
                  onClick={() => void handleDownload(rep.type, "pdf")}
                >
                  <FileText className="h-3.5 w-3.5 text-rose-500" />
                  PDF
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={!canExport}
                  loading={busyKey === `${rep.type}:xlsx`}
                  onClick={() => void handleDownload(rep.type, "xlsx")}
                >
                  <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-600" />
                  Excel
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={!canExport}
                  loading={busyKey === `${rep.type}:csv`}
                  onClick={() => void handleDownload(rep.type, "csv")}
                >
                  <Download className="h-3.5 w-3.5 text-indigo-500" />
                  CSV
                </Button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
