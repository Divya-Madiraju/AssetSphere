import { useState, type FormEvent } from "react";
import { FileSpreadsheet, Upload } from "lucide-react";

import { Alert, Modal } from "../ui/feedback";
import { Button } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type { BulkImportResponse } from "../../types";

export function BulkImportModal({
  open,
  onClose,
  onImported,
}: {
  open: boolean;
  onClose: () => void;
  onImported: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BulkImportResponse | null>(null);

  const handleUpload = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const summary = await api.upload<BulkImportResponse>("/assets/import/csv", formData);
      setResult(summary);
      if (summary.created_count > 0) {
        onImported();
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Bulk import failed.");
    } finally {
      setUploading(false);
    }
  };

  const downloadTemplate = () => {
    const csv =
      "asset_tag,name,serial_number,category_code,department_code,location_code,purchase_cost,salvage_value,useful_life_months,depreciation_method\n" +
      "AST-9001,ThinkPad X1 Carbon,SN-9001,LAP,ENG,HQ,2200.00,200.00,48,straight_line\n";
    const blob = new Blob([csv], { type: "text/csv" });
    if (typeof URL.createObjectURL === "function") {
      const href = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = href;
      a.download = "assets-import-template.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL?.(href);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Bulk Import Assets (CSV)"
      subtitle="Upload a comma-separated inventory file matching template columns"
      size="md"
    >
      <div className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs dark:border-slate-800 dark:bg-slate-950/50">
          <div className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
            <FileSpreadsheet className="h-4 w-4 text-indigo-500" />
            <span>Need exact column headers?</span>
          </div>
          <Button type="button" size="sm" variant="secondary" onClick={downloadTemplate}>
            Download CSV Template
          </Button>
        </div>

        <form onSubmit={handleUpload} className="space-y-4">
          <div className="space-y-1">
            <label
              htmlFor="bulk-csv-input"
              className="block text-xs font-medium text-slate-700 dark:text-slate-300"
            >
              CSV File
            </label>
            <input
              id="bulk-csv-input"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="block w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 dark:text-slate-300 dark:file:border-slate-700 dark:file:bg-slate-800"
            />
          </div>

          {result && (
            <Alert
              variant={result.errors.length > 0 ? "warning" : "success"}
              title={`Imported ${result.created_count} asset(s), skipped ${result.skipped_count}`}
              message={
                result.errors.length > 0
                  ? `Row issues: ${result.errors.map((e) => `Row ${e.row_number}: ${e.error}`).join("; ")}`
                  : "All rows validated and commissioned into inventory."
              }
            />
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Close
            </Button>
            <Button type="submit" loading={uploading} disabled={!file}>
              <Upload className="h-4 w-4" />
              Run Import
            </Button>
          </div>
        </form>
      </div>
    </Modal>
  );
}
