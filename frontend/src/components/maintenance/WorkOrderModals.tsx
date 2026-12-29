import { useCallback, useEffect, useState, type FormEvent } from "react";

import { Alert, Modal, Skeleton } from "../ui/feedback";
import { Badge, Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatCurrency, formatDateTime, formatStatusLabel, statusBadgeVariant } from "../../lib/format";
import type { Asset, UserRecord, WorkOrder } from "../../types";

interface MaintenanceLogItem {
  id: string;
  entry_type: string;
  notes: string;
  hours_spent: string;
  cost_incurred: string;
  logged_at: string;
}

export function CreateWorkOrderModal({
  open,
  onClose,
  assets,
  technicians,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  assets: Asset[];
  technicians: UserRecord[];
  onCreated: () => void;
}) {
  const [assetId, setAssetId] = useState("");
  const [title, setTitle] = useState("");
  const [maintenanceType, setMaintenanceType] = useState<"corrective" | "preventive" | "emergency" | "predictive">("corrective");
  const [priority, setPriority] = useState<"low" | "medium" | "high" | "critical">("medium");
  const [technicianId, setTechnicianId] = useState("");
  const [scheduledDate, setScheduledDate] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setAssetId("");
    setTitle("");
    setMaintenanceType("corrective");
    setPriority("medium");
    setTechnicianId("");
    setScheduledDate(new Date().toISOString().slice(0, 10));
    setDueDate("");
    setDescription("");
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !assetId && assets[0]?.id) {
      setAssetId(assets[0].id);
    }
  }, [assetId, assets, open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/maintenance/work-orders", {
        asset_id: assetId,
        title: title.trim(),
        maintenance_type: maintenanceType,
        priority,
        assigned_technician_id: technicianId || null,
        scheduled_date: scheduledDate || null,
        due_date: dueDate || null,
        description: description.trim() || null,
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create work order.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create Maintenance Work Order" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Target Asset"
          required
          value={assetId}
          onChange={(e) => setAssetId(e.target.value)}
        >
          <option value="">Select asset...</option>
          {assets.map((a) => (
            <option key={a.id} value={a.id}>
              {a.asset_tag} — {a.name}
            </option>
          ))}
        </Select>
        <Input
          label="Work Order Title"
          required
          placeholder="Replace spindle bearings"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <div className="grid gap-3 sm:grid-cols-3">
          <Select
            label="Type"
            value={maintenanceType}
            onChange={(e) =>
              setMaintenanceType(
                e.target.value as "corrective" | "preventive" | "emergency" | "predictive"
              )
            }
          >
            <option value="corrective">Corrective</option>
            <option value="preventive">Preventive</option>
            <option value="emergency">Emergency</option>
            <option value="predictive">Predictive</option>
          </Select>
          <Select
            label="Priority"
            value={priority}
            onChange={(e) =>
              setPriority(e.target.value as "low" | "medium" | "high" | "critical")
            }
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </Select>
          <Select
            label="Assign Technician"
            value={technicianId}
            onChange={(e) => setTechnicianId(e.target.value)}
          >
            <option value="">Unassigned</option>
            {technicians.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
          </Select>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Scheduled Date"
            type="date"
            value={scheduledDate}
            onChange={(e) => setScheduledDate(e.target.value)}
          />
          <Input
            label="Due Date"
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
          />
        </div>
        <Textarea
          label="Issue Description"
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!assetId}>
            Create Work Order
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function WorkOrderDetailModal({
  open,
  onClose,
  workOrder,
  currency,
  canWrite,
  canComplete,
  onUpdated,
}: {
  open: boolean;
  onClose: () => void;
  workOrder: WorkOrder | null;
  currency: string;
  canWrite: boolean;
  canComplete: boolean;
  onUpdated: () => void;
}) {
  const [logs, setLogs] = useState<MaintenanceLogItem[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [noteText, setNoteText] = useState("");
  const [hoursSpent, setHoursSpent] = useState("1.0");
  const [downtimeHours, setDowntimeHours] = useState("2.0");
  const [laborCost, setLaborCost] = useState("150.00");
  const [partsCost, setPartsCost] = useState("0.00");
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    if (!workOrder) return;
    setLoadingLogs(true);
    try {
      const items = await api.get<MaintenanceLogItem[]>(
        `/maintenance/work-orders/${workOrder.id}/logs`
      );
      setLogs(items);
    } catch {
      setLogs([]);
    } finally {
      setLoadingLogs(false);
    }
  }, [workOrder]);

  useEffect(() => {
    if (!open || !workOrder) return;
    setError(null);
    setResolutionNotes("");
    void loadLogs();
  }, [loadLogs, open, workOrder]);

  if (!workOrder) return null;

  const isClosed = workOrder.status === "completed" || workOrder.status === "cancelled";

  const handleStatusChange = async (nextStatus: string) => {
    setBusy(true);
    setError(null);
    try {
      await api.patch(`/maintenance/work-orders/${workOrder.id}`, { status: nextStatus });
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update status.");
    } finally {
      setBusy(false);
    }
  };

  const handleAddLog = async (e: FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api.post(`/maintenance/work-orders/${workOrder.id}/logs`, {
        entry_type: "service_note",
        notes: noteText.trim(),
        hours_spent: Number(hoursSpent),
        cost_incurred: 0,
      });
      setNoteText("");
      await loadLogs();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to record service log.");
    } finally {
      setBusy(false);
    }
  };

  const handleComplete = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post(`/maintenance/work-orders/${workOrder.id}/complete`, {
        downtime_hours: Number(downtimeHours),
        labor_cost: Number(laborCost),
        parts_cost: Number(partsCost),
        resolution_notes: resolutionNotes.trim(),
      });
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to complete work order.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`${workOrder.work_order_number} — ${workOrder.title}`}
      subtitle={`Priority: ${formatStatusLabel(workOrder.priority)} • Total Cost: ${formatCurrency(workOrder.total_cost, currency)}`}
      size="lg"
    >
      <div className="space-y-5">
        {error && <Alert variant="error" message={error} />}

        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-800 dark:bg-slate-950/40">
          <div className="flex items-center gap-2">
            <Badge variant={statusBadgeVariant(workOrder.status)}>
              {formatStatusLabel(workOrder.status)}
            </Badge>
            <span className="text-xs text-slate-500">
              Downtime: {workOrder.downtime_hours} hrs
            </span>
          </div>
          {canWrite && !isClosed && workOrder.status !== "in_progress" && (
            <Button
              type="button"
              size="sm"
              variant="secondary"
              loading={busy}
              onClick={() => void handleStatusChange("in_progress")}
            >
              Start Work
            </Button>
          )}
        </div>

        <div className="space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Technician Service Log
          </h4>
          {loadingLogs ? (
            <Skeleton className="h-16 w-full" />
          ) : logs.length === 0 ? (
            <p className="text-xs text-slate-500">No service entries logged yet.</p>
          ) : (
            <ul className="max-h-40 space-y-2 overflow-y-auto rounded-xl border border-slate-200 p-3 text-xs dark:border-slate-800">
              {logs.map((entry) => (
                <li key={entry.id} className="flex justify-between gap-2">
                  <div>
                    <span className="font-medium text-slate-900 dark:text-white">
                      {entry.notes}
                    </span>
                    <span className="ml-2 text-slate-400">({entry.hours_spent}h)</span>
                  </div>
                  <span className="shrink-0 text-slate-400">{formatDateTime(entry.logged_at)}</span>
                </li>
              ))}
            </ul>
          )}

          {canComplete && !isClosed && (
            <form onSubmit={handleAddLog} className="flex flex-wrap items-end gap-2 pt-1">
              <div className="flex-1">
                <Input
                  aria-label="Service log note"
                  placeholder="Add diagnostic or repair update..."
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                />
              </div>
              <div className="w-24">
                <Input
                  aria-label="Hours spent"
                  type="number"
                  step="0.5"
                  min="0"
                  value={hoursSpent}
                  onChange={(e) => setHoursSpent(e.target.value)}
                />
              </div>
              <Button type="submit" size="sm" variant="secondary" loading={busy}>
                Add Note
              </Button>
            </form>
          )}
        </div>

        {canComplete && !isClosed && (
          <form
            onSubmit={handleComplete}
            className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800"
          >
            <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Complete Work Order
            </h4>
            <div className="grid gap-3 sm:grid-cols-3">
              <Input
                label="Downtime (Hours)"
                type="number"
                step="0.5"
                min="0"
                value={downtimeHours}
                onChange={(e) => setDowntimeHours(e.target.value)}
              />
              <Input
                label="Labor Cost"
                type="number"
                step="0.01"
                min="0"
                value={laborCost}
                onChange={(e) => setLaborCost(e.target.value)}
              />
              <Input
                label="Parts Cost"
                type="number"
                step="0.01"
                min="0"
                value={partsCost}
                onChange={(e) => setPartsCost(e.target.value)}
              />
            </div>
            <Textarea
              label="Resolution Summary"
              name="resolution_notes"
              required
              minLength={2}
              rows={2}
              placeholder="Replaced worn seal, tested nominal load"
              value={resolutionNotes}
              onChange={(e) => setResolutionNotes(e.target.value)}
            />
            <div className="flex justify-end">
              <Button type="submit" loading={busy}>
                Complete Work Order
              </Button>
            </div>
          </form>
        )}
      </div>
    </Modal>
  );
}
