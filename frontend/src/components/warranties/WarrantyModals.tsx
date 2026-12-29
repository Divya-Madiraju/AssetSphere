import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type { Asset, Vendor, VendorContract, Warranty, WarrantyClaim } from "../../types";

export function WarrantyFormModal({
  open,
  onClose,
  assets,
  vendors,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  assets: Asset[];
  vendors: Vendor[];
  onCreated: () => void;
}) {
  const [assetId, setAssetId] = useState("");
  const [vendorId, setVendorId] = useState("");
  const [providerName, setProviderName] = useState("");
  const [warrantyType, setWarrantyType] = useState<"manufacturer" | "extended" | "service_plan">(
    "manufacturer"
  );
  const [policyNumber, setPolicyNumber] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [coverage, setCoverage] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setAssetId("");
    setVendorId("");
    setProviderName("");
    setWarrantyType("manufacturer");
    setPolicyNumber("");
    const today = new Date().toISOString().slice(0, 10);
    setStartDate(today);
    const nextYear = new Date();
    nextYear.setFullYear(nextYear.getFullYear() + 1);
    setEndDate(nextYear.toISOString().slice(0, 10));
    setCoverage("");
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !assetId && assets[0]?.id) setAssetId(assets[0].id);
  }, [assetId, assets, open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/warranties", {
        asset_id: assetId,
        vendor_id: vendorId || null,
        provider_name: providerName.trim(),
        warranty_type: warrantyType,
        policy_number: policyNumber.trim() || null,
        start_date: startDate,
        end_date: endDate,
        coverage_details: coverage.trim() || null,
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to register warranty.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Register Asset Warranty" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Asset"
          name="war_asset_id"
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
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Warranty Provider"
            name="war_provider"
            required
            placeholder="Dell ProSupport Plus"
            value={providerName}
            onChange={(e) => setProviderName(e.target.value)}
          />
          <Select
            label="Linked Vendor"
            name="war_vendor_id"
            value={vendorId}
            onChange={(e) => setVendorId(e.target.value)}
          >
            <option value="">None</option>
            {vendors.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </Select>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Select
            label="Type"
            name="war_type"
            value={warrantyType}
            onChange={(e) =>
              setWarrantyType(e.target.value as "manufacturer" | "extended" | "service_plan")
            }
          >
            <option value="manufacturer">Manufacturer</option>
            <option value="extended">Extended</option>
            <option value="service_plan">Service Plan</option>
          </Select>
          <Input
            label="Start Date"
            name="war_start"
            type="date"
            required
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <Input
            label="Expiration Date"
            name="war_end"
            type="date"
            required
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
        </div>
        <Input
          label="Policy Number"
          name="war_policy"
          value={policyNumber}
          onChange={(e) => setPolicyNumber(e.target.value)}
        />
        <Textarea
          label="Coverage Terms"
          name="war_coverage"
          rows={2}
          value={coverage}
          onChange={(e) => setCoverage(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!assetId}>
            Save Warranty
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function ContractFormModal({
  open,
  onClose,
  vendors,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  vendors: Vendor[];
  onCreated: () => void;
}) {
  const [vendorId, setVendorId] = useState("");
  const [title, setTitle] = useState("");
  const [contractType, setContractType] = useState<"sla" | "maintenance" | "lease" | "support">(
    "sla"
  );
  const [startDate, setStartDate] = useState(new Date().toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState("");
  const [annualValue, setAnnualValue] = useState("12000.00");
  const [autoRenew, setAutoRenew] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setVendorId("");
    setTitle("");
    const ny = new Date();
    ny.setFullYear(ny.getFullYear() + 1);
    setEndDate(ny.toISOString().slice(0, 10));
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !vendorId && vendors[0]?.id) setVendorId(vendors[0].id);
  }, [open, vendorId, vendors]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/warranties/contracts", {
        vendor_id: vendorId,
        title: title.trim(),
        contract_type: contractType,
        start_date: startDate,
        end_date: endDate,
        annual_value: Number(annualValue),
        auto_renew: autoRenew,
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create contract.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create Vendor Contract / SLA" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Vendor"
          name="con_vendor_id"
          required
          value={vendorId}
          onChange={(e) => setVendorId(e.target.value)}
        >
          <option value="">Select vendor...</option>
          {vendors.map((v) => (
            <option key={v.id} value={v.id}>
              {v.name}
            </option>
          ))}
        </Select>
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Contract Title"
            name="con_title"
            required
            placeholder="CNC Calibration SLA"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <Select
            label="Agreement Type"
            name="con_type"
            value={contractType}
            onChange={(e) =>
              setContractType(e.target.value as "sla" | "maintenance" | "lease" | "support")
            }
          >
            <option value="sla">SLA</option>
            <option value="maintenance">Maintenance</option>
            <option value="lease">Lease</option>
            <option value="support">Support</option>
          </Select>
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Start Date"
            name="con_start"
            type="date"
            required
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <Input
            label="End Date"
            name="con_end"
            type="date"
            required
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
          <Input
            label="Annual Value"
            name="con_value"
            type="number"
            step="0.01"
            min="0"
            value={annualValue}
            onChange={(e) => setAnnualValue(e.target.value)}
          />
        </div>
        <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
          <input
            type="checkbox"
            checked={autoRenew}
            onChange={(e) => setAutoRenew(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Enable auto-renewal notice
        </label>
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!vendorId}>
            Save Contract
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function RenewContractModal({
  open,
  onClose,
  contract,
  onRenewed,
}: {
  open: boolean;
  onClose: () => void;
  contract: VendorContract | null;
  onRenewed: () => void;
}) {
  const [newStart, setNewStart] = useState("");
  const [newEnd, setNewEnd] = useState("");
  const [annualValue, setAnnualValue] = useState("");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !contract) return;
    setNewStart(contract.end_date);
    const nextEnd = new Date(contract.end_date);
    nextEnd.setFullYear(nextEnd.getFullYear() + 1);
    setNewEnd(nextEnd.toISOString().slice(0, 10));
    setAnnualValue(contract.annual_value);
    setNotes("");
    setError(null);
  }, [contract, open]);

  if (!contract) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/warranties/contracts/${contract.id}/renew`, {
        new_start_date: newStart,
        new_end_date: newEnd,
        annual_value: Number(annualValue),
        notes: notes.trim() || null,
      });
      onRenewed();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Renewal failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Renew ${contract.contract_number}`} size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="New Term Start"
            name="renew_start"
            type="date"
            required
            value={newStart}
            onChange={(e) => setNewStart(e.target.value)}
          />
          <Input
            label="New Term End"
            name="renew_end"
            type="date"
            required
            value={newEnd}
            onChange={(e) => setNewEnd(e.target.value)}
          />
        </div>
        <Input
          label="Renewed Annual Value"
          name="renew_value"
          type="number"
          step="0.01"
          min="0"
          value={annualValue}
          onChange={(e) => setAnnualValue(e.target.value)}
        />
        <Textarea label="Renewal Notes" name="renew_notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Renew Contract
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function ClaimFormModal({
  open,
  onClose,
  warranties,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  warranties: Warranty[];
  onCreated: () => void;
}) {
  const [warrantyId, setWarrantyId] = useState("");
  const [claimDate, setClaimDate] = useState(new Date().toISOString().slice(0, 10));
  const [claimedAmount, setClaimedAmount] = useState("500.00");
  const [issue, setIssue] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setWarrantyId("");
    setIssue("");
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !warrantyId && warranties[0]?.id) setWarrantyId(warranties[0].id);
  }, [open, warranties, warrantyId]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/warranties/claims", {
        warranty_id: warrantyId,
        claim_date: claimDate,
        claimed_amount: Number(claimedAmount),
        issue_description: issue.trim(),
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit claim.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Submit Warranty Claim" size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Covered Warranty"
          name="claim_warranty_id"
          required
          value={warrantyId}
          onChange={(e) => setWarrantyId(e.target.value)}
        >
          <option value="">Select warranty...</option>
          {warranties.map((w) => (
            <option key={w.id} value={w.id}>
              {w.provider_name} ({w.policy_number ?? w.warranty_type})
            </option>
          ))}
        </Select>
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Claim Date"
            name="claim_date"
            type="date"
            required
            value={claimDate}
            onChange={(e) => setClaimDate(e.target.value)}
          />
          <Input
            label="Claimed Amount"
            name="claimed_amount"
            type="number"
            step="0.01"
            min="0"
            value={claimedAmount}
            onChange={(e) => setClaimedAmount(e.target.value)}
          />
        </div>
        <Textarea
          label="Defect / Failure Details"
          name="claim_issue"
          required
          minLength={5}
          rows={3}
          value={issue}
          onChange={(e) => setIssue(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!warrantyId}>
            Submit Claim
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function AdjudicateClaimModal({
  open,
  onClose,
  claim,
  onUpdated,
}: {
  open: boolean;
  onClose: () => void;
  claim: WarrantyClaim | null;
  onUpdated: () => void;
}) {
  const [status, setStatus] = useState("approved");
  const [recovered, setRecovered] = useState("0.00");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !claim) return;
    setStatus(claim.status === "submitted" ? "approved" : claim.status);
    setRecovered(claim.recovered_amount || claim.claimed_amount);
    setNotes(claim.resolution_notes ?? "");
    setError(null);
  }, [claim, open]);

  if (!claim) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.patch(`/warranties/claims/${claim.id}`, {
        status,
        recovered_amount: Number(recovered),
        resolution_notes: notes.trim() || null,
      });
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update claim.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Adjudicate ${claim.claim_number}`} size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Claim Status"
          name="adj_status"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="under_review">Under Review</option>
          <option value="approved">Approved</option>
          <option value="repaired_replaced">Repaired / Replaced</option>
          <option value="rejected">Rejected</option>
          <option value="closed">Closed</option>
        </Select>
        <Input
          label="Recovered Cost"
          name="adj_recovered"
          type="number"
          step="0.01"
          min="0"
          value={recovered}
          onChange={(e) => setRecovered(e.target.value)}
        />
        <Textarea
          label="Resolution Notes"
          name="adj_notes"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Update Claim
          </Button>
        </div>
      </form>
    </Modal>
  );
}
