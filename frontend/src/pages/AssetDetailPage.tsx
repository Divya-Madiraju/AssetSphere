import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArchiveX,
  ArrowLeft,
  ArrowLeftRight,
  Edit3,
  QrCode,
  UserCheck,
  UserMinus,
} from "lucide-react";

import { AssetCodeModal } from "../components/assets/AssetCodeModal";
import { AssetFormModal } from "../components/assets/AssetFormModal";
import {
  AssetCheckinModal,
  AssetCheckoutModal,
  AssetRetireModal,
  AssetTransferModal,
} from "../components/assets/AssetWorkflowModals";
import { LifecycleTimeline } from "../components/assets/LifecycleTimeline";
import { AttachmentManager } from "../components/common/AttachmentManager";
import { Alert, Skeleton, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, CardHeader, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import {
  formatCurrency,
  formatDate,
  formatDateTime,
  formatStatusLabel,
  statusBadgeVariant,
} from "../lib/format";
import type {
  Asset,
  AssetCategory,
  AssetTimelineResponse,
  Department,
  Location,
  PaginatedResponse,
  UserRecord,
} from "../types";

export function AssetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user, can } = useAuth();
  const currency = user?.currency ?? "USD";

  const [asset, setAsset] = useState<Asset | null>(null);
  const [timeline, setTimeline] = useState<AssetTimelineResponse>({
    events: [],
    assignments: [],
    transfers: [],
  });
  const [categories, setCategories] = useState<AssetCategory[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  const [users, setUsers] = useState<UserRecord[]>([]);
  const [activeTab, setActiveTab] = useState("timeline");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modal, setModal] = useState<
    "edit" | "checkout" | "checkin" | "transfer" | "retire" | "codes" | null
  >(null);

  const loadAll = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const [assetRes, timelineRes] = await Promise.all([
        api.get<Asset>(`/assets/${id}`),
        api.get<AssetTimelineResponse>(`/assets/${id}/timeline`),
      ]);
      setAsset(assetRes);
      setTimeline(timelineRes);

      const [cats, depts, locs, orgUsers] = await Promise.all([
        can("structure:read")
          ? api
              .get<PaginatedResponse<AssetCategory>>("/categories", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Department>>("/departments", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Location>>("/locations", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("users:read")
          ? api
              .get<PaginatedResponse<UserRecord>>("/users", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
      ]);

      setCategories(cats);
      setDepartments(depts);
      setLocations(locs);
      setUsers(orgUsers);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load asset profile.");
    } finally {
      setLoading(false);
    }
  }, [can, id]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-44 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  if (error || !asset) {
    return <Alert variant="error" message={error ?? "Asset not found."} />;
  }

  const categoryName = categories.find((c) => c.id === asset.category_id)?.name ?? "Uncategorized";
  const deptName = departments.find((d) => d.id === asset.department_id)?.name ?? "Unassigned";
  const locName = locations.find((l) => l.id === asset.location_id)?.name ?? "Unlocated";
  const custodian = users.find((u) => u.id === asset.custodian_user_id)?.full_name ?? "Unassigned";
  const isTerminal = asset.status === "retired" || asset.status === "disposed";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/assets"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Assets Inventory
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {asset.name}
            </h1>
            <Badge variant={statusBadgeVariant(asset.status)}>
              {formatStatusLabel(asset.status)}
            </Badge>
            <Badge variant="default">{formatStatusLabel(asset.condition)}</Badge>
          </div>
          <p className="mt-1 font-mono text-xs text-slate-500">
            Tag: {asset.asset_tag} • Serial: {asset.serial_number ?? "N/A"} • {categoryName}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="secondary" size="sm" onClick={() => setModal("codes")}>
            <QrCode className="h-4 w-4" />
            QR & Barcode
          </Button>
          {can("assets:write") && (
            <Button type="button" variant="secondary" size="sm" onClick={() => setModal("edit")}>
              <Edit3 className="h-4 w-4" />
              Edit
            </Button>
          )}
          {can("assets:transfer") && !isTerminal && asset.status !== "assigned" && (
            <Button type="button" size="sm" onClick={() => setModal("checkout")}>
              <UserCheck className="h-4 w-4" />
              Check Out
            </Button>
          )}
          {can("assets:transfer") && asset.status === "assigned" && (
            <Button type="button" size="sm" onClick={() => setModal("checkin")}>
              <UserMinus className="h-4 w-4" />
              Check In
            </Button>
          )}
          {can("assets:transfer") && !isTerminal && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => setModal("transfer")}
            >
              <ArrowLeftRight className="h-4 w-4" />
              Transfer
            </Button>
          )}
          {can("assets:dispose") && !isTerminal && (
            <Button type="button" variant="danger" size="sm" onClick={() => setModal("retire")}>
              <ArchiveX className="h-4 w-4" />
              Retire
            </Button>
          )}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Purchase Cost"
          value={formatCurrency(asset.purchase_cost, currency)}
          hint={`Salvage ${formatCurrency(asset.salvage_value, currency)}`}
        />
        <StatCard
          label="Current Book Value"
          value={formatCurrency(asset.current_book_value, currency)}
          hint={`Accum. Depr. ${formatCurrency(asset.accumulated_depreciation, currency)}`}
        />
        <StatCard
          label="Location & Department"
          value={locName}
          hint={`Dept: ${deptName}`}
        />
        <StatCard
          label="Active Custodian"
          value={custodian}
          hint={`Method: ${formatStatusLabel(asset.depreciation_method)} (${asset.useful_life_months}m)`}
        />
      </div>

      <Card>
        <CardHeader title="Asset Specifications & History" />
        <div className="px-5 pt-2">
          <Tabs
            activeTab={activeTab}
            onChange={setActiveTab}
            tabs={[
              { id: "timeline", label: "Lifecycle Timeline", badge: timeline.events.length },
              { id: "specs", label: "Specifications" },
              { id: "attachments", label: "Documents & Attachments" },
            ]}
          />
        </div>
        <div className="p-5">
          {activeTab === "timeline" && <LifecycleTimeline events={timeline.events} />}

          {activeTab === "specs" && (
            <dl className="grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <dt className="text-xs text-slate-500">Manufacturer / Model</dt>
                <dd className="mt-1 font-medium text-slate-900 dark:text-white">
                  {[asset.manufacturer, asset.model_name].filter(Boolean).join(" • ") || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Purchase Date</dt>
                <dd className="mt-1 font-medium text-slate-900 dark:text-white">
                  {formatDate(asset.purchase_date)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">In-Service Date</dt>
                <dd className="mt-1 font-medium text-slate-900 dark:text-white">
                  {formatDate(asset.in_service_date)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Barcode Identifier</dt>
                <dd className="mt-1 font-mono text-xs text-slate-800 dark:text-slate-200">
                  {asset.barcode_value}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Last Updated</dt>
                <dd className="mt-1 font-medium text-slate-900 dark:text-white">
                  {formatDateTime(asset.updated_at)}
                </dd>
              </div>
              <div className="sm:col-span-2 lg:col-span-3">
                <dt className="text-xs text-slate-500">Notes</dt>
                <dd className="mt-1 text-slate-700 dark:text-slate-300">
                  {asset.description ?? "No description recorded."}
                </dd>
              </div>
            </dl>
          )}

          {activeTab === "attachments" && (
            <AttachmentManager
              entityType="asset"
              entityId={asset.id}
              canUpload={can("files:write")}
              canDelete={can("files:write")}
            />
          )}
        </div>
      </Card>

      <AssetFormModal
        open={modal === "edit"}
        onClose={() => setModal(null)}
        initialAsset={asset}
        categories={categories}
        departments={departments}
        locations={locations}
        onSaved={() => void loadAll()}
      />
      <AssetCheckoutModal
        open={modal === "checkout"}
        onClose={() => setModal(null)}
        asset={asset}
        users={users}
        onCompleted={() => void loadAll()}
      />
      <AssetCheckinModal
        open={modal === "checkin"}
        onClose={() => setModal(null)}
        asset={asset}
        locations={locations}
        onCompleted={() => void loadAll()}
      />
      <AssetTransferModal
        open={modal === "transfer"}
        onClose={() => setModal(null)}
        asset={asset}
        locations={locations}
        departments={departments}
        users={users}
        onCompleted={() => void loadAll()}
      />
      <AssetRetireModal
        open={modal === "retire"}
        onClose={() => setModal(null)}
        asset={asset}
        onCompleted={() => void loadAll()}
      />
      <AssetCodeModal
        open={modal === "codes"}
        onClose={() => setModal(null)}
        assetId={asset.id}
        assetTag={asset.asset_tag}
        assetName={asset.name}
        barcodeValue={asset.barcode_value}
        qrPayload={asset.qr_payload}
      />
    </div>
  );
}
