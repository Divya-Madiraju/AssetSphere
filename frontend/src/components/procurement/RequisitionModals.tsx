import { useEffect, useState, type FormEvent } from "react";
import { Check, Plus, Trash2, X } from "lucide-react";

import { AttachmentManager } from "../common/AttachmentManager";
import { Alert, Modal } from "../ui/feedback";
import { Badge, Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatCurrency, formatStatusLabel, statusBadgeVariant } from "../../lib/format";
import type {
  AssetCategory,
  Department,
  ProcurementBudget,
  PurchaseRequisition,
} from "../../types";

interface LineDraft {
  category_id: string;
  item_name: string;
  quantity: string;
  unit_price: string;
}

export function CreateRequisitionModal({
  open,
  onClose,
  categories,
  departments,
  budgets,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  categories: AssetCategory[];
  departments: Department[];
  budgets: ProcurementBudget[];
  onCreated: () => void;
}) {
  const [title, setTitle] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [budgetId, setBudgetId] = useState("");
  const [priority, setPriority] = useState<"low" | "medium" | "high" | "urgent">("medium");
  const [neededByDate, setNeededByDate] = useState("");
  const [justification, setJustification] = useState("");
  const [lines, setLines] = useState<LineDraft[]>([
    { category_id: "", item_name: "", quantity: "1", unit_price: "500.00" },
  ]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setTitle("");
    setDepartmentId("");
    setBudgetId("");
    setPriority("medium");
    setNeededByDate("");
    setJustification("");
    setLines([
      {
        category_id: "",
        item_name: "",
        quantity: "1",
        unit_price: "500.00",
      },
    ]);
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !budgetId && budgets[0]?.id) {
      setBudgetId(budgets[0].id);
    }
  }, [budgetId, budgets, open]);

  useEffect(() => {
    if (open && categories[0]?.id) {
      setLines((prev) =>
        prev.map((row, idx) =>
          idx === 0 && !row.category_id ? { ...row, category_id: categories[0].id } : row
        )
      );
    }
  }, [categories, open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/procurement/requisitions", {
        title: title.trim(),
        department_id: departmentId || null,
        budget_id: budgetId || null,
        priority,
        needed_by_date: neededByDate || null,
        justification: justification.trim() || null,
        items: lines.map((line) => ({
          category_id: line.category_id || null,
          item_name: line.item_name.trim(),
          quantity: Number(line.quantity),
          unit_price: Number(line.unit_price),
        })),
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create requisition.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create Purchase Requisition" size="lg">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Requisition Title"
            name="req_title"
            required
            placeholder="Q2 Engineering Workstations"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <Select
            label="Priority"
            name="req_priority"
            value={priority}
            onChange={(e) =>
              setPriority(e.target.value as "low" | "medium" | "high" | "urgent")
            }
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </Select>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <Select
            label="Department"
            name="req_department_id"
            value={departmentId}
            onChange={(e) => setDepartmentId(e.target.value)}
          >
            <option value="">General</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </Select>
          <Select
            label="Cost Center Budget"
            name="req_budget_id"
            value={budgetId}
            onChange={(e) => setBudgetId(e.target.value)}
          >
            <option value="">No budget selected</option>
            {budgets.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name} ({b.fiscal_year})
              </option>
            ))}
          </Select>
          <Input
            label="Needed By"
            name="req_needed_by"
            type="date"
            value={neededByDate}
            onChange={(e) => setNeededByDate(e.target.value)}
          />
        </div>

        <div className="space-y-2 rounded-xl border border-slate-200 p-3 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Line Items
            </span>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() =>
                setLines((prev) => [
                  ...prev,
                  { category_id: "", item_name: "", quantity: "1", unit_price: "100.00" },
                ])
              }
            >
              <Plus className="h-3.5 w-3.5" />
              Add Item
            </Button>
          </div>

          {lines.map((line, index) => (
            <div key={index} className="grid items-end gap-2 sm:grid-cols-12">
              <div className="sm:col-span-5">
                <Input
                  label={index === 0 ? "Item Description" : undefined}
                  name={`item_name_${index}`}
                  required
                  placeholder="MacBook Pro 16 M4"
                  value={line.item_name}
                  onChange={(e) =>
                    setLines((prev) =>
                      prev.map((row, idx) =>
                        idx === index ? { ...row, item_name: e.target.value } : row
                      )
                    )
                  }
                />
              </div>
              <div className="sm:col-span-2">
                <Input
                  label={index === 0 ? "Qty" : undefined}
                  name={`item_qty_${index}`}
                  type="number"
                  min="1"
                  required
                  value={line.quantity}
                  onChange={(e) =>
                    setLines((prev) =>
                      prev.map((row, idx) =>
                        idx === index ? { ...row, quantity: e.target.value } : row
                      )
                    )
                  }
                />
              </div>
              <div className="sm:col-span-3">
                <Input
                  label={index === 0 ? "Unit Cost" : undefined}
                  name={`item_price_${index}`}
                  type="number"
                  step="0.01"
                  min="0"
                  required
                  value={line.unit_price}
                  onChange={(e) =>
                    setLines((prev) =>
                      prev.map((row, idx) =>
                        idx === index ? { ...row, unit_price: e.target.value } : row
                      )
                    )
                  }
                />
              </div>
              <div className="sm:col-span-2">
                {lines.length > 1 && (
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    aria-label={`Remove line ${index + 1}`}
                    onClick={() => setLines((prev) => prev.filter((_, idx) => idx !== index))}
                  >
                    <Trash2 className="h-4 w-4 text-rose-500" />
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>

        <Textarea
          label="Business Justification"
          name="req_justification"
          rows={2}
          value={justification}
          onChange={(e) => setJustification(e.target.value)}
        />

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Save Requisition
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function RequisitionDetailModal({
  open,
  onClose,
  requisition,
  currency,
  canWrite,
  canApprove,
  onUpdated,
}: {
  open: boolean;
  onClose: () => void;
  requisition: PurchaseRequisition | null;
  currency: string;
  canWrite: boolean;
  canApprove: boolean;
  onUpdated: () => void;
}) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setReason("");
    setError(null);
  }, [open, requisition?.id]);

  if (!requisition) return null;

  const handleSubmitDraft = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.post(`/procurement/requisitions/${requisition.id}/submit`);
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit requisition.");
    } finally {
      setBusy(false);
    }
  };

  const handleDecision = async (decision: "approve" | "reject") => {
    setBusy(true);
    setError(null);
    try {
      await api.post(`/procurement/requisitions/${requisition.id}/decide`, {
        decision,
        reason: reason.trim() || null,
      });
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Decision failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`${requisition.req_number} — ${requisition.title}`}
      subtitle={`Estimated Total: ${formatCurrency(requisition.total_estimated_amount, currency)}`}
      size="lg"
    >
      <div className="space-y-5">
        {error && <Alert variant="error" message={error} />}

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Badge variant={statusBadgeVariant(requisition.status)}>
              {formatStatusLabel(requisition.status)}
            </Badge>
            <Badge variant={statusBadgeVariant(requisition.priority)}>
              {formatStatusLabel(requisition.priority)}
            </Badge>
          </div>
          {canWrite && requisition.status === "draft" && (
            <Button type="button" size="sm" loading={busy} onClick={() => void handleSubmitDraft()}>
              Submit for Approval
            </Button>
          )}
        </div>

        <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
          <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-2 text-left">Item</th>
                <th className="px-4 py-2 text-right">Qty</th>
                <th className="px-4 py-2 text-right">Unit Cost</th>
                <th className="px-4 py-2 text-right">Line Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {requisition.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-2 font-medium text-slate-900 dark:text-white">
                    {item.item_name}
                  </td>
                  <td className="px-4 py-2 text-right">{item.quantity}</td>
                  <td className="px-4 py-2 text-right">
                    {formatCurrency(item.unit_price, currency)}
                  </td>
                  <td className="px-4 py-2 text-right font-semibold">
                    {formatCurrency(item.line_total, currency)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {canApprove && requisition.status === "submitted" && (
          <div className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/50 p-4 dark:border-indigo-900/50 dark:bg-indigo-950/20">
            <Textarea
              label="Approval / Rejection Comment"
              name="req_decision_reason"
              rows={2}
              placeholder="Optional budget approval or rejection notes"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="danger"
                loading={busy}
                onClick={() => void handleDecision("reject")}
              >
                <X className="h-4 w-4" />
                Reject
              </Button>
              <Button
                type="button"
                loading={busy}
                onClick={() => void handleDecision("approve")}
              >
                <Check className="h-4 w-4" />
                Approve Requisition
              </Button>
            </div>
          </div>
        )}

        <AttachmentManager
          entityType="purchase_requisition"
          entityId={requisition.id}
          title="Vendor Quotes & Supporting Docs"
          canUpload={canWrite}
        />
      </div>
    </Modal>
  );
}
