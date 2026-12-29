import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type {
  Asset,
  AssetCondition,
  Department,
  Location,
  UserRecord,
} from "../../types";

export function AssetCheckoutModal({
  open,
  onClose,
  asset,
  users,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  asset: Asset;
  users: UserRecord[];
  onCompleted: () => void;
}) {
  const [userId, setUserId] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [condition, setCondition] = useState<AssetCondition>(asset.condition);
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setUserId("");
    setDueDate("");
    setCondition(asset.condition);
    setNotes("");
    setError(null);
  }, [asset.condition, open]);

  useEffect(() => {
    if (open && !userId && users[0]?.id) setUserId(users[0].id);
  }, [open, userId, users]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/assets/${asset.id}/checkout`, {
        user_id: userId,
        due_date: dueDate || null,
        checkout_condition: condition,
        notes: notes.trim() || null,
      });
      onCompleted();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Checkout failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Check Out — ${asset.asset_tag}`} size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Assign Custodian"
          value={userId}
          required
          onChange={(e) => setUserId(e.target.value)}
        >
          {users.map((u) => (
            <option key={u.id} value={u.id}>
              {u.full_name} ({u.email})
            </option>
          ))}
        </Select>
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Expected Return Date"
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
          />
          <Select
            label="Condition at Checkout"
            value={condition}
            onChange={(e) => setCondition(e.target.value as AssetCondition)}
          >
            <option value="excellent">Excellent</option>
            <option value="good">Good</option>
            <option value="fair">Fair</option>
            <option value="poor">Poor</option>
          </Select>
        </div>
        <Textarea label="Custody Notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!userId}>
            Confirm Check Out
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AssetCheckinModal({
  open,
  onClose,
  asset,
  locations,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  asset: Asset;
  locations: Location[];
  onCompleted: () => void;
}) {
  const [condition, setCondition] = useState<AssetCondition>(asset.condition);
  const [locationId, setLocationId] = useState(asset.location_id ?? "");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setCondition(asset.condition);
    setLocationId(asset.location_id ?? "");
    setNotes("");
    setError(null);
  }, [asset.condition, asset.location_id, open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/assets/${asset.id}/checkin`, {
        checkin_condition: condition,
        location_id: locationId || null,
        notes: notes.trim() || null,
      });
      onCompleted();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Check-in failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Check In — ${asset.asset_tag}`} size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Return Condition"
          value={condition}
          onChange={(e) => setCondition(e.target.value as AssetCondition)}
        >
          <option value="excellent">Excellent</option>
          <option value="good">Good</option>
          <option value="fair">Fair</option>
          <option value="poor">Poor</option>
          <option value="damaged">Damaged</option>
        </Select>
        <Select
          label="Return Location"
          value={locationId}
          onChange={(e) => setLocationId(e.target.value)}
        >
          <option value="">Keep current location</option>
          {locations.map((loc) => (
            <option key={loc.id} value={loc.id}>
              {loc.name}
            </option>
          ))}
        </Select>
        <Textarea label="Inspection Notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Confirm Check In
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AssetTransferModal({
  open,
  onClose,
  asset,
  locations,
  departments,
  users,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  asset: Asset;
  locations: Location[];
  departments: Department[];
  users: UserRecord[];
  onCompleted: () => void;
}) {
  const [toLocationId, setToLocationId] = useState(asset.location_id ?? "");
  const [toDepartmentId, setToDepartmentId] = useState(asset.department_id ?? "");
  const [toUserId, setToUserId] = useState(asset.custodian_user_id ?? "");
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setToLocationId(asset.location_id ?? "");
    setToDepartmentId(asset.department_id ?? "");
    setToUserId(asset.custodian_user_id ?? "");
    setReason("");
    setError(null);
  }, [asset.custodian_user_id, asset.department_id, asset.location_id, open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/assets/${asset.id}/transfer`, {
        to_location_id: toLocationId || null,
        to_department_id: toDepartmentId || null,
        to_user_id: toUserId || null,
        reason: reason.trim() || null,
      });
      onCompleted();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Transfer failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Transfer Asset — ${asset.asset_tag}`} size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Destination Location"
          value={toLocationId}
          onChange={(e) => setToLocationId(e.target.value)}
        >
          <option value="">No location change</option>
          {locations.map((loc) => (
            <option key={loc.id} value={loc.id}>
              {loc.name}
            </option>
          ))}
        </Select>
        <Select
          label="Destination Department"
          value={toDepartmentId}
          onChange={(e) => setToDepartmentId(e.target.value)}
        >
          <option value="">No department change</option>
          {departments.map((dept) => (
            <option key={dept.id} value={dept.id}>
              {dept.name}
            </option>
          ))}
        </Select>
        <Select
          label="New Custodian"
          value={toUserId}
          onChange={(e) => setToUserId(e.target.value)}
        >
          <option value="">No custodian change</option>
          {users.map((u) => (
            <option key={u.id} value={u.id}>
              {u.full_name}
            </option>
          ))}
        </Select>
        <Textarea
          label="Transfer Reason"
          rows={2}
          required
          placeholder="Site expansion / departmental reallocation"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Execute Transfer
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AssetRetireModal({
  open,
  onClose,
  asset,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  asset: Asset;
  onCompleted: () => void;
}) {
  const [targetStatus, setTargetStatus] = useState<"retired" | "lost">("retired");
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/assets/${asset.id}/retire`, {
        target_status: targetStatus,
        reason: reason.trim(),
      });
      onCompleted();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Retire action failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Retire Asset — ${asset.asset_tag}`} size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Target Status"
          value={targetStatus}
          onChange={(e) => setTargetStatus(e.target.value as "retired" | "lost")}
        >
          <option value="retired">Retired</option>
          <option value="lost">Lost / Missing</option>
        </Select>
        <Textarea
          label="Retirement Reason"
          required
          minLength={3}
          rows={3}
          placeholder="End of useful service life"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="danger" loading={saving}>
            Confirm Status Change
          </Button>
        </div>
      </form>
    </Modal>
  );
}
