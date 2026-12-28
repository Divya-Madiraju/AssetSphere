import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Badge, Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatCurrency } from "../../lib/format";
import type { Asset } from "../../types";

interface DisposalPreview {
  asset_id: string;
  asset_tag: string;
  acquisition_cost: string;
  accumulated_depreciation: string;
  net_book_value: string;
  disposal_proceeds: string;
  gain_or_loss: string;
}

export function DisposalCalculatorModal({
  open,
  onClose,
  assets,
  currency,
  onDisposed,
}: {
  open: boolean;
  onClose: () => void;
  assets: Asset[];
  currency: string;
  onDisposed: () => void;
}) {
  const eligible = assets.filter((a) => a.status !== "disposed");
  const [assetId, setAssetId] = useState("");
  const [method, setMethod] = useState<"sale" | "scrap" | "donate" | "recycle" | "write_off">(
    "sale"
  );
  const [disposalDate, setDisposalDate] = useState(new Date().toISOString().slice(0, 10));
  const [proceeds, setProceeds] = useState("0.00");
  const [notes, setNotes] = useState("");
  const [preview, setPreview] = useState<DisposalPreview | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setAssetId(eligible[0]?.id ?? "");
    setProceeds("0.00");
    setNotes("");
    setError(null);
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!open || !assetId) return;
    let cancelled = false;
    api
      .get<DisposalPreview>(`/finance/assets/${assetId}/disposal-preview`, {
        proceeds: proceeds || "0",
      })
      .then((res) => {
        if (!cancelled) setPreview(res);
      })
      .catch(() => {
        if (!cancelled) setPreview(null);
      });
    return () => {
      cancelled = true;
    };
  }, [assetId, open, proceeds]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!assetId) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.post(`/finance/assets/${assetId}/dispose`, {
        disposal_method: method,
        disposal_date: disposalDate,
        proceeds: Number(proceeds || 0),
        notes: notes.trim() || null,
      });
      onDisposed();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Asset disposal failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const gainOrLoss = preview ? Number(preview.gain_or_loss) : 0;

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Asset Disposal & Gain/Loss Calculator"
      subtitle="Preview net book value impact prior to recording permanent financial disposal"
      size="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <Select
          label="Select Active Asset"
          name="dispose_asset_id"
          required
          value={assetId}
          onChange={(e) => setAssetId(e.target.value)}
        >
          <option value="">Choose asset...</option>
          {eligible.map((a) => (
            <option key={a.id} value={a.id}>
              {a.asset_tag} — {a.name} (Book: {formatCurrency(a.current_book_value, currency)})
            </option>
          ))}
        </Select>

        <div className="grid gap-3 sm:grid-cols-3">
          <Select
            label="Disposal Method"
            name="disposal_method"
            value={method}
            onChange={(e) =>
              setMethod(e.target.value as "sale" | "scrap" | "donate" | "recycle" | "write_off")
            }
          >
            <option value="sale">Sale</option>
            <option value="scrap">Scrap</option>
            <option value="recycle">Recycle</option>
            <option value="donate">Donate</option>
            <option value="write_off">Write-Off</option>
          </Select>
          <Input
            label="Disposal Date"
            name="disposal_date"
            type="date"
            required
            value={disposalDate}
            onChange={(e) => setDisposalDate(e.target.value)}
          />
          <Input
            label="Sale Proceeds"
            name="disposal_proceeds"
            type="number"
            step="0.01"
            min="0"
            value={proceeds}
            onChange={(e) => setProceeds(e.target.value)}
          />
        </div>

        {preview && (
          <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-4 dark:border-slate-800 dark:bg-slate-950/50">
            <div>
              <p className="text-slate-500">Original Cost</p>
              <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                {formatCurrency(preview.acquisition_cost, currency)}
              </p>
            </div>
            <div>
              <p className="text-slate-500">Accum. Depr.</p>
              <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                {formatCurrency(preview.accumulated_depreciation, currency)}
              </p>
            </div>
            <div>
              <p className="text-slate-500">Net Book Value</p>
              <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                {formatCurrency(preview.net_book_value, currency)}
              </p>
            </div>
            <div>
              <p className="text-slate-500">Gain / Loss</p>
              <div className="mt-1">
                <Badge variant={gainOrLoss >= 0 ? "success" : "danger"}>
                  {formatCurrency(preview.gain_or_loss, currency)}
                </Badge>
              </div>
            </div>
          </div>
        )}

        <Textarea
          label="Finance Approval Notes"
          name="disposal_notes"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="danger" loading={submitting} disabled={!assetId}>
            Execute Financial Disposal
          </Button>
        </div>
      </form>
    </Modal>
  );
}
