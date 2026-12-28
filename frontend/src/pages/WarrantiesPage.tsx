import { useCallback, useEffect, useState } from "react";
import { BellRing, FileCheck2, Plus, ShieldAlert } from "lucide-react";

import {
  AdjudicateClaimModal,
  ClaimFormModal,
  ContractFormModal,
  RenewContractModal,
  WarrantyFormModal,
} from "../components/warranties/WarrantyModals";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatDate, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import type {
  Asset,
  PaginatedResponse,
  Vendor,
  VendorContract,
  Warranty,
  WarrantyClaim,
  WarrantySummary,
} from "../types";

export function WarrantiesPage() {
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [tab, setTab] = useState("warranties");
  const [summary, setSummary] = useState<WarrantySummary | null>(null);
  const [warranties, setWarranties] = useState<Warranty[]>([]);
  const [contracts, setContracts] = useState<VendorContract[]>([]);
  const [claims, setClaims] = useState<WarrantyClaim[]>([]);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [modal, setModal] = useState<"warranty" | "contract" | "claim" | null>(null);
  const [renewTarget, setRenewTarget] = useState<VendorContract | null>(null);
  const [claimTarget, setClaimTarget] = useState<WarrantyClaim | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, warRes, conRes, clmRes, assetItems, vendorItems] = await Promise.all([
        api.get<WarrantySummary>("/warranties/summary"),
        api.get<PaginatedResponse<Warranty>>("/warranties", { page: 1, page_size: 50 }),
        api.get<PaginatedResponse<VendorContract>>("/warranties/contracts", {
          page: 1,
          page_size: 50,
        }),
        api.get<PaginatedResponse<WarrantyClaim>>("/warranties/claims", {
          page: 1,
          page_size: 50,
        }),
        can("assets:read")
          ? api
              .get<PaginatedResponse<Asset>>("/assets", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("procurement:read")
          ? api
              .get<PaginatedResponse<Vendor>>("/procurement/vendors", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
      ]);
      setSummary(sumRes);
      setWarranties(warRes.items);
      setContracts(conRes.items);
      setClaims(clmRes.items);
      setAssets(assetItems);
      setVendors(vendorItems);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load warranties workspace.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSweepAlerts = async () => {
    setError(null);
    setNotice(null);
    try {
      const res = await api.post<{ count: number }>("/warranties/alerts/sweep?horizon_days=45");
      setNotice(`Expiration sweep complete: generated ${res.count} alert notification(s).`);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Expiration sweep failed.");
    }
  };

  const assetById = Object.fromEntries(assets.map((a) => [a.id, a]));
  const vendorById = Object.fromEntries(vendors.map((v) => [v.id, v.name]));

  const warrantyColumns: ColumnDef<Warranty>[] = [
    {
      key: "asset_id",
      header: "Asset",
      render: (w) => assetById[w.asset_id]?.name ?? w.asset_id.slice(0, 8),
    },
    {
      key: "provider_name",
      header: "Provider",
      render: (w) => <span className="font-medium">{w.provider_name}</span>,
    },
    {
      key: "warranty_type",
      header: "Type",
      render: (w) => formatStatusLabel(w.warranty_type),
    },
    { key: "end_date", header: "Expires", render: (w) => formatDate(w.end_date) },
    {
      key: "status",
      header: "Status",
      render: (w) => (
        <Badge variant={statusBadgeVariant(w.status)}>{formatStatusLabel(w.status)}</Badge>
      ),
    },
  ];

  const contractColumns: ColumnDef<VendorContract>[] = [
    {
      key: "contract_number",
      header: "Contract #",
      render: (c) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {c.contract_number}
        </span>
      ),
    },
    { key: "title", header: "Agreement", render: (c) => <span className="font-medium">{c.title}</span> },
    {
      key: "vendor_id",
      header: "Vendor",
      render: (c) => vendorById[c.vendor_id] ?? "Vendor",
    },
    { key: "end_date", header: "Term End", render: (c) => formatDate(c.end_date) },
    {
      key: "annual_value",
      header: "Annual Value",
      align: "right",
      render: (c) => formatCurrency(c.annual_value, currency),
    },
    {
      key: "status",
      header: "Status",
      render: (c) => (
        <Badge variant={statusBadgeVariant(c.status)}>{formatStatusLabel(c.status)}</Badge>
      ),
    },
  ];

  const claimColumns: ColumnDef<WarrantyClaim>[] = [
    {
      key: "claim_number",
      header: "Claim #",
      render: (c) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {c.claim_number}
        </span>
      ),
    },
    {
      key: "issue_description",
      header: "Issue",
      render: (c) => <span className="line-clamp-1">{c.issue_description}</span>,
    },
    { key: "claim_date", header: "Filed", render: (c) => formatDate(c.claim_date) },
    {
      key: "claimed_amount",
      header: "Claimed",
      align: "right",
      render: (c) => formatCurrency(c.claimed_amount, currency),
    },
    {
      key: "recovered_amount",
      header: "Recovered",
      align: "right",
      render: (c) => formatCurrency(c.recovered_amount, currency),
    },
    {
      key: "status",
      header: "Status",
      render: (c) => (
        <Badge variant={statusBadgeVariant(c.status)}>{formatStatusLabel(c.status)}</Badge>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Warranties, Contracts & Claims
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Track hardware coverage, SLA renewals, vendor service agreements, and warranty claims
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("warranties:write") && (
            <>
              <Button type="button" variant="secondary" onClick={() => void handleSweepAlerts()}>
                <BellRing className="h-4 w-4" />
                Sweep Expirations
              </Button>
              <Button type="button" variant="secondary" onClick={() => setModal("contract")}>
                <FileCheck2 className="h-4 w-4" />
                New Contract
              </Button>
              <Button type="button" variant="secondary" onClick={() => setModal("claim")}>
                <Plus className="h-4 w-4" />
                File Claim
              </Button>
              <Button type="button" onClick={() => setModal("warranty")}>
                <Plus className="h-4 w-4" />
                Register Warranty
              </Button>
            </>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}
      {notice && <Alert variant="success" message={notice} />}

      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Active Warranties"
            value={summary.active_warranties}
            hint={`${summary.total_warranties} total registered`}
            icon={<ShieldAlert className="h-5 w-5" />}
          />
          <StatCard
            label="Expiring Within 45d"
            value={summary.expiring_soon_warranties + summary.expiring_soon_contracts}
            hint={`${summary.expiring_soon_warranties} warranties • ${summary.expiring_soon_contracts} contracts`}
          />
          <StatCard
            label="Vendor SLA Contracts"
            value={summary.total_contracts}
            hint={`${summary.expired_warranties} expired policies`}
          />
          <StatCard
            label="Recovered via Claims"
            value={formatCurrency(summary.total_recovered_amount, currency)}
            hint={`${summary.open_claims} open claim(s)`}
          />
        </div>
      )}

      <Card>
        <div className="px-5 pt-3">
          <Tabs
            activeTab={tab}
            onChange={setTab}
            tabs={[
              { id: "warranties", label: "Warranties", badge: warranties.length },
              { id: "contracts", label: "Vendor Contracts", badge: contracts.length },
              { id: "claims", label: "Warranty Claims", badge: claims.length },
            ]}
          />
        </div>
        <div className="p-5">
          {tab === "warranties" && (
            <DataTable
              columns={warrantyColumns}
              rows={warranties}
              rowKey={(w) => w.id}
              loading={loading}
            />
          )}
          {tab === "contracts" && (
            <DataTable
              columns={contractColumns}
              rows={contracts}
              rowKey={(c) => c.id}
              loading={loading}
              onRowClick={can("warranties:write") ? setRenewTarget : undefined}
            />
          )}
          {tab === "claims" && (
            <DataTable
              columns={claimColumns}
              rows={claims}
              rowKey={(c) => c.id}
              loading={loading}
              onRowClick={can("warranties:write") ? setClaimTarget : undefined}
            />
          )}
        </div>
      </Card>

      <WarrantyFormModal
        open={modal === "warranty"}
        onClose={() => setModal(null)}
        assets={assets}
        vendors={vendors}
        onCreated={() => void loadData()}
      />
      <ContractFormModal
        open={modal === "contract"}
        onClose={() => setModal(null)}
        vendors={vendors}
        onCreated={() => void loadData()}
      />
      <RenewContractModal
        open={Boolean(renewTarget)}
        onClose={() => setRenewTarget(null)}
        contract={renewTarget}
        onRenewed={() => void loadData()}
      />
      <ClaimFormModal
        open={modal === "claim"}
        onClose={() => setModal(null)}
        warranties={warranties}
        onCreated={() => void loadData()}
      />
      <AdjudicateClaimModal
        open={Boolean(claimTarget)}
        onClose={() => setClaimTarget(null)}
        claim={claimTarget}
        onUpdated={() => void loadData()}
      />
    </div>
  );
}
