import { useEffect, useState, type FormEvent } from "react";
import { Calculator } from "lucide-react";

import { Alert, Modal, Skeleton } from "../ui/feedback";
import { Badge, Button, Input } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatCurrency, formatDate } from "../../lib/format";
import type { Asset, DepreciationSchedulePoint } from "../../types";

interface RunDepreciationResult {
  assets_processed: number;
  entries_posted: number;
  total_expense_posted: string;
}

export function RunDepreciationModal({
  open,
  onClose,
  currency,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  currency: string;
  onCompleted: () => void;
}) {
  const [throughDate, setThroughDate] = useState(new Date().toISOString().slice(0, 10));
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<RunDepreciationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setResult(null);
    setError(null);
  }, [open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await api.post<RunDepreciationResult>("/finance/depreciation-runs", {
        through_date: throughDate,
      });
      setResult(res);
      onCompleted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Depreciation posting run failed.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Run Monthly Depreciation Posting"
      subtitle="Post unrecorded depreciation periods through the target cutoff date"
      size="sm"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Input
          label="Post Depreciation Through Date"
          name="through_date"
          type="date"
          required
          value={throughDate}
          onChange={(e) => setThroughDate(e.target.value)}
        />
        {result && (
          <Alert
            variant="success"
            title="Posting batch complete"
            message={`Processed ${result.assets_processed} asset(s), posted ${result.entries_posted} ledger entries totaling ${formatCurrency(result.total_expense_posted, currency)}.`}
          />
        )}
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Close
          </Button>
          <Button type="submit" loading={running}>
            <Calculator className="h-4 w-4" />
            Post Depreciation
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AssetScheduleModal({
  open,
  onClose,
  asset,
  currency,
}: {
  open: boolean;
  onClose: () => void;
  asset: Asset | null;
  currency: string;
}) {
  const [points, setPoints] = useState<DepreciationSchedulePoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !asset) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .get<DepreciationSchedulePoint[]>(`/finance/assets/${asset.id}/schedule`)
      .then((res) => {
        if (!cancelled) setPoints(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Failed to load schedule.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [asset, open]);

  if (!asset) return null;

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`Depreciation Schedule — ${asset.asset_tag}`}
      subtitle={`${asset.name} (${asset.useful_life_months} months, ${asset.depreciation_method})`}
      size="lg"
    >
      <div className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        {loading ? (
          <Skeleton className="h-64 w-full" />
        ) : (
          <div className="max-h-96 overflow-auto rounded-xl border border-slate-200 dark:border-slate-800">
            <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
              <thead className="sticky top-0 bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
                <tr>
                  <th className="px-3 py-2 text-left">Period</th>
                  <th className="px-3 py-2 text-left">Date</th>
                  <th className="px-3 py-2 text-right">Opening</th>
                  <th className="px-3 py-2 text-right">Expense</th>
                  <th className="px-3 py-2 text-right">Accumulated</th>
                  <th className="px-3 py-2 text-right">Closing Book</th>
                  <th className="px-3 py-2 text-center">Ledger</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {points.map((pt) => (
                  <tr key={pt.period_index}>
                    <td className="px-3 py-2 font-mono text-xs">#{pt.period_index}</td>
                    <td className="px-3 py-2">{formatDate(pt.period_date)}</td>
                    <td className="px-3 py-2 text-right">
                      {formatCurrency(pt.opening_book_value, currency)}
                    </td>
                    <td className="px-3 py-2 text-right">
                      {formatCurrency(pt.depreciation_expense, currency)}
                    </td>
                    <td className="px-3 py-2 text-right">
                      {formatCurrency(pt.accumulated_depreciation, currency)}
                    </td>
                    <td className="px-3 py-2 text-right font-semibold">
                      {formatCurrency(pt.closing_book_value, currency)}
                    </td>
                    <td className="px-3 py-2 text-center">
                      <Badge variant={pt.is_posted ? "success" : "default"}>
                        {pt.is_posted ? "Posted" : "Projected"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Modal>
  );
}
