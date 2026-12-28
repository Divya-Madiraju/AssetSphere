import { useCallback, useEffect, useState } from "react";
import { ScrollText } from "lucide-react";

import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, Modal } from "../components/ui/feedback";
import { Badge, Card, CardHeader, Input, Select } from "../components/ui/primitives";
import { ApiError, api } from "../lib/api";
import { formatDateTime, formatStatusLabel } from "../lib/format";
import type { AuditLogItem, PaginatedResponse } from "../types";

export function AuditLogsPage() {
  const [rows, setRows] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [entityType, setEntityType] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AuditLogItem | null>(null);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<AuditLogItem>>("/audit-logs", {
        page,
        page_size: 25,
        search: search.trim() || undefined,
        entity_type: entityType || undefined,
      });
      setRows(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load audit trail.");
    } finally {
      setLoading(false);
    }
  }, [entityType, page, search]);

  useEffect(() => {
    void loadLogs();
  }, [loadLogs]);

  const columns: ColumnDef<AuditLogItem>[] = [
    {
      key: "created_at",
      header: "Timestamp",
      render: (row) => (
        <span className="whitespace-nowrap text-xs text-slate-500 dark:text-slate-400">
          {formatDateTime(row.created_at)}
        </span>
      ),
    },
    {
      key: "actor",
      header: "Actor",
      render: (row) => (
        <span className="font-medium text-slate-900 dark:text-white">
          {row.actor_email ?? "system"}
        </span>
      ),
    },
    {
      key: "action",
      header: "Action",
      render: (row) => <Badge variant="info">{row.action}</Badge>,
    },
    {
      key: "entity_type",
      header: "Entity",
      render: (row) => <Badge variant="default">{formatStatusLabel(row.entity_type)}</Badge>,
    },
    {
      key: "summary",
      header: "Summary",
      render: (row) => (
        <span className="line-clamp-1 text-slate-700 dark:text-slate-300">{row.summary}</span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Immutable Audit Trail
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Tamper-evident record of authentication, asset lifecycle, finance, and governance events
        </p>
      </div>

      {error && <Alert variant="error" message={error} />}

      <Card>
        <CardHeader
          title="Security & Compliance Events"
          subtitle="Select any entry to inspect structured change payloads and request context"
          action={
            <div className="flex flex-wrap items-center gap-2">
              <div className="w-56">
                <Input
                  aria-label="Search audit events"
                  placeholder="Search summary or actor..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                />
              </div>
              <div className="w-44">
                <Select
                  aria-label="Filter audit entity"
                  value={entityType}
                  onChange={(e) => {
                    setEntityType(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All Entities</option>
                  <option value="asset">Asset</option>
                  <option value="work_order">Work Order</option>
                  <option value="purchase_requisition">Requisition</option>
                  <option value="purchase_order">Purchase Order</option>
                  <option value="depreciation">Depreciation</option>
                  <option value="inspection">Inspection</option>
                  <option value="warranty">Warranty</option>
                  <option value="user">User</option>
                </Select>
              </div>
            </div>
          }
        />
        <div className="p-5">
          <DataTable
            columns={columns}
            rows={rows}
            rowKey={(row) => row.id}
            loading={loading}
            emptyTitle="No audit events match"
            emptyDescription="Events appear here as actions execute across this tenant."
            page={page}
            totalPages={pages}
            totalItems={total}
            onPageChange={setPage}
            onRowClick={(row) => setSelected(row)}
          />
        </div>
      </Card>

      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={selected ? selected.action : "Audit Entry"}
        subtitle={selected ? formatDateTime(selected.created_at) : undefined}
        size="lg"
      >
        {selected && (
          <div className="space-y-4 text-sm">
            <div className="grid gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4 sm:grid-cols-2 dark:border-slate-800 dark:bg-slate-950/40">
              <div>
                <p className="text-xs text-slate-500">Actor</p>
                <p className="font-medium text-slate-900 dark:text-white">
                  {selected.actor_email ?? "System"}
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Entity Reference</p>
                <p className="font-mono text-xs text-slate-700 dark:text-slate-300">
                  {selected.entity_type} • {selected.entity_id ?? "N/A"}
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Request ID</p>
                <p className="font-mono text-xs text-slate-700 dark:text-slate-300">
                  {selected.request_id ?? "—"}
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Source IP</p>
                <p className="font-mono text-xs text-slate-700 dark:text-slate-300">
                  {selected.ip_address ?? "—"}
                </p>
              </div>
            </div>

            <div>
              <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <ScrollText className="h-3.5 w-3.5" />
                Summary
              </p>
              <p className="text-slate-800 dark:text-slate-200">{selected.summary}</p>
            </div>

            <div>
              <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                Change Metadata (JSON)
              </p>
              <pre className="max-h-64 overflow-auto rounded-xl border border-slate-200 bg-slate-950 p-4 font-mono text-xs text-emerald-300 dark:border-slate-800">
                {JSON.stringify(selected.changes_json, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
