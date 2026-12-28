import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type { Department } from "../../types";

export function VendorFormModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [contactName, setContactName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [paymentTerms, setPaymentTerms] = useState("Net 30");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setCode("");
    setName("");
    setContactName("");
    setEmail("");
    setPhone("");
    setPaymentTerms("Net 30");
    setError(null);
  }, [open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/procurement/vendors", {
        code: code.trim(),
        name: name.trim(),
        contact_name: contactName.trim() || null,
        email: email.trim() || null,
        phone: phone.trim() || null,
        payment_terms: paymentTerms.trim() || "Net 30",
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save vendor.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Register Approved Vendor" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Vendor Code"
            name="vendor_code"
            required
            placeholder="VND-DELL"
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <Input
            label="Supplier Name"
            name="vendor_name"
            required
            placeholder="Dell Technologies Enterprise"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Account Contact"
            name="vendor_contact"
            value={contactName}
            onChange={(e) => setContactName(e.target.value)}
          />
          <Input
            label="Email"
            name="vendor_email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <Input
            label="Payment Terms"
            name="vendor_terms"
            value={paymentTerms}
            onChange={(e) => setPaymentTerms(e.target.value)}
          />
        </div>
        <Input
          label="Phone"
          name="vendor_phone"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Add Vendor
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function BudgetFormModal({
  open,
  onClose,
  departments,
  currency,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  departments: Department[];
  currency: string;
  onCreated: () => void;
}) {
  const [name, setName] = useState("");
  const [fiscalYear, setFiscalYear] = useState(String(new Date().getFullYear()));
  const [departmentId, setDepartmentId] = useState("");
  const [allocatedAmount, setAllocatedAmount] = useState("50000.00");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setName("");
    setDepartmentId("");
    setAllocatedAmount("50000.00");
    setError(null);
  }, [open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/procurement/budgets", {
        name: name.trim(),
        fiscal_year: Number(fiscalYear),
        department_id: departmentId || null,
        allocated_amount: Number(allocatedAmount),
        currency,
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create budget.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Allocate Procurement Budget" size="sm">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Input
          label="Budget Name"
          name="budget_name"
          required
          placeholder="IT Capital Equipment CapEx"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Fiscal Year"
            name="budget_fiscal_year"
            type="number"
            min="2020"
            max="2100"
            value={fiscalYear}
            onChange={(e) => setFiscalYear(e.target.value)}
          />
          <Input
            label={`Allocated (${currency})`}
            name="budget_amount"
            type="number"
            step="0.01"
            min="1"
            value={allocatedAmount}
            onChange={(e) => setAllocatedAmount(e.target.value)}
          />
        </div>
        <Select
          label="Department"
          name="budget_department"
          value={departmentId}
          onChange={(e) => setDepartmentId(e.target.value)}
        >
          <option value="">Organization-Wide</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </Select>
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Allocate Budget
          </Button>
        </div>
      </form>
    </Modal>
  );
}
