import { useEffect, useState, type FormEvent } from "react";
import { Plus, Trash2 } from "lucide-react";

import { Alert } from "../ui/feedback";
import { Badge, Button, Card, CardHeader, Input, Select } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatStatusLabel } from "../../lib/format";
import type { AssetCategory, Department, Location, Organization } from "../../types";

export function StructureTab({
  departments,
  locations,
  categories,
  canWrite,
  onChanged,
}: {
  departments: Department[];
  locations: Location[];
  categories: AssetCategory[];
  canWrite: boolean;
  onChanged: () => void;
}) {
  const [deptName, setDeptName] = useState("");
  const [deptCode, setDeptCode] = useState("");
  const [locName, setLocName] = useState("");
  const [locCode, setLocCode] = useState("");
  const [catName, setCatName] = useState("");
  const [catCode, setCatCode] = useState("");
  const [catMethod, setCatMethod] = useState<"straight_line" | "declining_balance">(
    "straight_line"
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const addDepartment = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post("/departments", { name: deptName.trim(), code: deptCode.trim() });
      setDeptName("");
      setDeptCode("");
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add department.");
    } finally {
      setBusy(false);
    }
  };

  const addLocation = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post("/locations", { name: locName.trim(), code: locCode.trim() });
      setLocName("");
      setLocCode("");
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add location.");
    } finally {
      setBusy(false);
    }
  };

  const addCategory = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post("/categories", {
        name: catName.trim(),
        code: catCode.trim(),
        default_depreciation_method: catMethod,
      });
      setCatName("");
      setCatCode("");
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add category.");
    } finally {
      setBusy(false);
    }
  };

  const removeItem = async (path: string) => {
    setError(null);
    try {
      await api.delete(path);
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed.");
    }
  };

  return (
    <div className="space-y-6">
      {error && <Alert variant="error" message={error} />}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader title="Departments" subtitle={`${departments.length} cost centers`} />
          <div className="space-y-4 p-5">
            {canWrite && (
              <form onSubmit={addDepartment} className="flex gap-2">
                <Input
                  aria-label="Department name"
                  required
                  placeholder="Name"
                  value={deptName}
                  onChange={(e) => setDeptName(e.target.value)}
                />
                <div className="w-24">
                  <Input
                    aria-label="Department code"
                    required
                    placeholder="Code"
                    value={deptCode}
                    onChange={(e) => setDeptCode(e.target.value)}
                  />
                </div>
                <Button type="submit" size="sm" loading={busy} aria-label="Add department">
                  <Plus className="h-4 w-4" />
                </Button>
              </form>
            )}
            <ul className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
              {departments.map((d) => (
                <li key={d.id} className="flex items-center justify-between py-2">
                  <span>
                    {d.name} <Badge variant="default">{d.code}</Badge>
                  </span>
                  {canWrite && (
                    <button
                      type="button"
                      aria-label={`Delete department ${d.name}`}
                      onClick={() => void removeItem(`/departments/${d.id}`)}
                      className="text-slate-400 hover:text-rose-500"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </Card>

        <Card>
          <CardHeader title="Locations" subtitle={`${locations.length} facilities`} />
          <div className="space-y-4 p-5">
            {canWrite && (
              <form onSubmit={addLocation} className="flex gap-2">
                <Input
                  aria-label="Location name"
                  required
                  placeholder="Facility"
                  value={locName}
                  onChange={(e) => setLocName(e.target.value)}
                />
                <div className="w-24">
                  <Input
                    aria-label="Location code"
                    required
                    placeholder="Code"
                    value={locCode}
                    onChange={(e) => setLocCode(e.target.value)}
                  />
                </div>
                <Button type="submit" size="sm" loading={busy} aria-label="Add location">
                  <Plus className="h-4 w-4" />
                </Button>
              </form>
            )}
            <ul className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
              {locations.map((l) => (
                <li key={l.id} className="flex items-center justify-between py-2">
                  <span>
                    {l.name} <Badge variant="default">{l.code}</Badge>
                  </span>
                  {canWrite && (
                    <button
                      type="button"
                      aria-label={`Delete location ${l.name}`}
                      onClick={() => void removeItem(`/locations/${l.id}`)}
                      className="text-slate-400 hover:text-rose-500"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </Card>

        <Card>
          <CardHeader title="Asset Categories" subtitle={`${categories.length} classes`} />
          <div className="space-y-4 p-5">
            {canWrite && (
              <form onSubmit={addCategory} className="space-y-2">
                <div className="flex gap-2">
                  <Input
                    aria-label="Category name"
                    required
                    placeholder="Category"
                    value={catName}
                    onChange={(e) => setCatName(e.target.value)}
                  />
                  <div className="w-24">
                    <Input
                      aria-label="Category code"
                      required
                      placeholder="Code"
                      value={catCode}
                      onChange={(e) => setCatCode(e.target.value)}
                    />
                  </div>
                </div>
                <div className="flex gap-2">
                  <div className="flex-1">
                    <Select
                      aria-label="Category default depreciation method"
                      value={catMethod}
                      onChange={(e) =>
                        setCatMethod(e.target.value as "straight_line" | "declining_balance")
                      }
                    >
                      <option value="straight_line">Straight-Line</option>
                      <option value="declining_balance">Declining Balance</option>
                    </Select>
                  </div>
                  <Button type="submit" size="sm" loading={busy} aria-label="Add category">
                    <Plus className="h-4 w-4" />
                  </Button>
                </div>
              </form>
            )}
            <ul className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
              {categories.map((c) => (
                <li key={c.id} className="flex items-center justify-between py-2">
                  <div>
                    <p className="font-medium text-slate-900 dark:text-white">{c.name}</p>
                    <p className="text-[11px] text-slate-400">
                      {c.code} • {formatStatusLabel(c.default_depreciation_method)}
                    </p>
                  </div>
                  {canWrite && (
                    <button
                      type="button"
                      aria-label={`Delete category ${c.name}`}
                      onClick={() => void removeItem(`/categories/${c.id}`)}
                      className="text-slate-400 hover:text-rose-500"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </Card>
      </div>
    </div>
  );
}

export function OrganizationSettingsTab({
  organization,
  canEdit,
  onSaved,
}: {
  organization: Organization | null;
  canEdit: boolean;
  onSaved: () => void;
}) {
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [timezone, setTimezone] = useState("UTC");
  const [fiscalMonth, setFiscalMonth] = useState("1");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!organization) return;
    setName(organization.name);
    setDomain(organization.domain ?? "");
    setCurrency(organization.currency);
    setTimezone(organization.timezone);
    setFiscalMonth(String(organization.fiscal_year_start_month));
  }, [organization]);

  if (!organization) return null;

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await api.patch("/organizations/current", {
        name: name.trim(),
        domain: domain.trim() || null,
        currency,
        timezone: timezone.trim(),
        fiscal_year_start_month: Number(fiscalMonth),
      });
      setNotice("Organization profile saved.");
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save organization settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <CardHeader
        title="Organization & Tenant Preferences"
        subtitle={`Tenant Slug: ${organization.slug}`}
      />
      <form onSubmit={handleSave} className="space-y-4 p-5">
        {error && <Alert variant="error" message={error} />}
        {notice && <Alert variant="success" message={notice} />}
        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Organization Name"
            name="org_name"
            disabled={!canEdit}
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            label="Corporate Domain"
            name="org_domain"
            disabled={!canEdit}
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          <Select
            label="Base Currency"
            name="org_currency"
            disabled={!canEdit}
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
          >
            <option value="USD">USD ($)</option>
            <option value="EUR">EUR (€)</option>
            <option value="GBP">GBP (£)</option>
            <option value="INR">INR (₹)</option>
          </Select>
          <Input
            label="Timezone"
            name="org_timezone"
            disabled={!canEdit}
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
          />
          <Input
            label="Fiscal Year Start Month"
            name="org_fiscal_month"
            type="number"
            min="1"
            max="12"
            disabled={!canEdit}
            value={fiscalMonth}
            onChange={(e) => setFiscalMonth(e.target.value)}
          />
        </div>
        {canEdit && (
          <div className="flex justify-end">
            <Button type="submit" loading={saving}>
              Save Organization Settings
            </Button>
          </div>
        )}
      </form>
    </Card>
  );
}
