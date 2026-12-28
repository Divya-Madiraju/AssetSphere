import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Plus, QrCode, Upload } from "lucide-react";

import { AssetCodeModal } from "../components/assets/AssetCodeModal";
import { AssetFormModal } from "../components/assets/AssetFormModal";
import { BulkImportModal } from "../components/assets/BulkImportModal";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert } from "../components/ui/feedback";
import { Badge, Button, Card, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatCurrency, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import type {
  Asset,
  AssetCategory,
  Department,
  Location,
  PaginatedResponse,
} from "../types";

export function AssetsPage() {
  const { user, can } = useAuth();
  const navigate = useNavigate();
  const currency = user?.currency ?? "USD";

  const [assets, setAssets] = useState<Asset[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [categories, setCategories] = useState<AssetCategory[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);

  const [createOpen, setCreateOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [codeAsset, setCodeAsset] = useState<Asset | null>(null);

  const loadLookups = useCallback(async () => {
    if (!can("structure:read")) return;
    try {
      const [cats, depts, locs] = await Promise.all([
        api.get<PaginatedResponse<AssetCategory>>("/categories", { page: 1, page_size: 100 }),
        api.get<PaginatedResponse<Department>>("/departments", { page: 1, page_size: 100 }),
        api.get<PaginatedResponse<Location>>("/locations", { page: 1, page_size: 100 }),
      ]);
      setCategories(cats.items);
      setDepartments(depts.items);
      setLocations(locs.items);
    } catch {
      // Optional filters degrade cleanly
    }
  }, [can]);

  const loadAssets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<Asset>>("/assets", {
        page,
        page_size: 20,
        search: search.trim() || undefined,
        status: statusFilter || undefined,
        category_id: categoryFilter || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
      });
      setAssets(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load assets.");
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, page, search, sortBy, sortOrder, statusFilter]);

  useEffect(() => {
    void loadLookups();
  }, [loadLookups]);

  useEffect(() => {
    void loadAssets();
  }, [loadAssets]);

  const handleSort = (column: string) => {
    if (sortBy === column) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(column);
      setSortOrder("asc");
    }
  };

  const handleExportCsv = async () => {
    try {
      const { blob } = await api.download("/assets/export/csv");
      if (typeof URL.createObjectURL === "function") {
        const href = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = href;
        link.download = "assets-export.csv";
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL?.(href);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV export failed.");
    }
  };

  const categoryNameById = Object.fromEntries(categories.map((c) => [c.id, c.name]));
  const locationNameById = Object.fromEntries(locations.map((l) => [l.id, l.name]));

  const columns: ColumnDef<Asset>[] = [
    {
      key: "asset_tag",
      header: "Asset Tag",
      sortable: true,
      render: (row) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {row.asset_tag}
        </span>
      ),
    },
    {
      key: "name",
      header: "Asset Name",
      sortable: true,
      render: (row) => (
        <div>
          <p className="font-medium text-slate-900 dark:text-white">{row.name}</p>
          <p className="text-xs text-slate-500">
            {[row.manufacturer, row.model_name].filter(Boolean).join(" ") ||
              row.serial_number ||
              "—"}
          </p>
        </div>
      ),
    },
    {
      key: "category_id",
      header: "Category",
      render: (row) => (
        <span className="text-slate-600 dark:text-slate-300">
          {(row.category_id && categoryNameById[row.category_id]) || "—"}
        </span>
      ),
    },
    {
      key: "location_id",
      header: "Location",
      render: (row) => (
        <span className="text-slate-600 dark:text-slate-300">
          {(row.location_id && locationNameById[row.location_id]) || "—"}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      sortable: true,
      render: (row) => (
        <Badge variant={statusBadgeVariant(row.status)}>{formatStatusLabel(row.status)}</Badge>
      ),
    },
    {
      key: "current_book_value",
      header: "Book Value",
      sortable: true,
      align: "right",
      render: (row) => (
        <span className="font-medium text-slate-900 dark:text-white">
          {formatCurrency(row.current_book_value, currency)}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Labels",
      align: "right",
      render: (row) => (
        <Button
          type="button"
          size="sm"
          variant="ghost"
          aria-label={`View QR and barcode for ${row.asset_tag}`}
          onClick={(e) => {
            e.stopPropagation();
            setCodeAsset(row);
          }}
        >
          <QrCode className="h-4 w-4" />
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Assets Inventory
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Track physical assets, QR/Code128 labels, custodians, transfers, and book valuation
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="secondary" onClick={() => void handleExportCsv()}>
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
          {can("assets:import") && (
            <Button type="button" variant="secondary" onClick={() => setImportOpen(true)}>
              <Upload className="h-4 w-4" />
              Bulk Import
            </Button>
          )}
          {can("assets:write") && (
            <Button type="button" onClick={() => setCreateOpen(true)}>
              <Plus className="h-4 w-4" />
              Register Asset
            </Button>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      <Card>
        <CardHeader
          title="Asset Registry"
          subtitle={`${total} asset${total === 1 ? "" : "s"} in tenant repository`}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <div className="w-56">
                <Input
                  aria-label="Search assets"
                  placeholder="Search tag, serial, or name..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                />
              </div>
              <div className="w-40">
                <Select
                  aria-label="Filter status"
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All Statuses</option>
                  <option value="in_stock">In Stock</option>
                  <option value="assigned">Assigned</option>
                  <option value="in_maintenance">In Maintenance</option>
                  <option value="in_inspection">In Inspection</option>
                  <option value="retired">Retired</option>
                  <option value="disposed">Disposed</option>
                </Select>
              </div>
              {categories.length > 0 && (
                <div className="w-44">
                  <Select
                    aria-label="Filter category"
                    value={categoryFilter}
                    onChange={(e) => {
                      setCategoryFilter(e.target.value);
                      setPage(1);
                    }}
                  >
                    <option value="">All Categories</option>
                    {categories.map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name}
                      </option>
                    ))}
                  </Select>
                </div>
              )}
            </div>
          }
        />
        <div className="p-5">
          <DataTable
            columns={columns}
            rows={assets}
            rowKey={(row) => row.id}
            loading={loading}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            page={page}
            totalPages={pages}
            totalItems={total}
            onPageChange={setPage}
            onRowClick={(row) => navigate(`/assets/${row.id}`)}
          />
        </div>
      </Card>

      <AssetFormModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        categories={categories}
        departments={departments}
        locations={locations}
        onSaved={() => void loadAssets()}
      />

      <BulkImportModal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        onImported={() => void loadAssets()}
      />

      {codeAsset && (
        <AssetCodeModal
          open={Boolean(codeAsset)}
          onClose={() => setCodeAsset(null)}
          assetId={codeAsset.id}
          assetTag={codeAsset.asset_tag}
          assetName={codeAsset.name}
          barcodeValue={codeAsset.barcode_value}
          qrPayload={codeAsset.qr_payload}
        />
      )}
    </div>
  );
}
