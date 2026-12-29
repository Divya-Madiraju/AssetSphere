import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type { Asset, UserRecord } from "../../types";

export function ScheduleModal({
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
  const [intervalDays, setIntervalDays] = useState("90");
  const [nextDueDate, setNextDueDate] = useState("");
  const [technicianId, setTechnicianId] = useState("");
  const [estimatedCost, setEstimatedCost] = useState("250.00");
  const [instructions, setInstructions] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setAssetId("");
    setTitle("");
    setIntervalDays("90");
    setNextDueDate(new Date().toISOString().slice(0, 10));
    setTechnicianId("");
    setEstimatedCost("250.00");
    setInstructions("");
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
      await api.post("/maintenance/schedules", {
        asset_id: assetId,
        title: title.trim(),
        maintenance_type: "preventive",
        interval_days: Number(intervalDays),
        next_due_date: nextDueDate,
        assigned_technician_id: technicianId || null,
        estimated_cost: Number(estimatedCost),
        instructions: instructions.trim() || null,
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create schedule.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create Preventive Maintenance Schedule" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Asset"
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
          label="Schedule Title"
          name="schedule_title"
          required
          placeholder="Quarterly Coolant & Alignment Check"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Interval (Days)"
            type="number"
            min="1"
            max="3650"
            value={intervalDays}
            onChange={(e) => setIntervalDays(e.target.value)}
          />
          <Input
            label="Next Due Date"
            type="date"
            required
            value={nextDueDate}
            onChange={(e) => setNextDueDate(e.target.value)}
          />
          <Input
            label="Estimated Cost"
            type="number"
            step="0.01"
            min="0"
            value={estimatedCost}
            onChange={(e) => setEstimatedCost(e.target.value)}
          />
        </div>
        <Select
          label="Default Technician"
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
        <Textarea
          label="Checklist / Instructions"
          rows={3}
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!assetId}>
            Save Schedule
          </Button>
        </div>
      </form>
    </Modal>
  );
}
