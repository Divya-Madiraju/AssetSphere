import { useCallback, useEffect, useState } from "react";
import { CalendarPlus, CheckCircle2, ClipboardCheck, ListChecks } from "lucide-react";

import {
  ExecuteInspectionModal,
  ScheduleInspectionModal,
  TemplateFormModal,
} from "../components/inspections/InspectionModals";
import { DataTable, type ColumnDef } from "../components/ui/DataTable";
import { Alert, Tabs } from "../components/ui/feedback";
import { Badge, Button, Card, StatCard } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import { formatDate, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import type {
  Asset,
  AssetCategory,
  CorrectiveAction,
  InspectionCompliance,
  InspectionRecord,
  InspectionTemplate,
  PaginatedResponse,
  UserRecord,
} from "../types";

export function InspectionsPage() {
  const { can } = useAuth();

  const [tab, setTab] = useState("inspections");
  const [compliance, setCompliance] = useState<InspectionCompliance | null>(null);
  const [inspections, setInspections] = useState<InspectionRecord[]>([]);
  const [templates, setTemplates] = useState<InspectionTemplate[]>([]);
  const [actions, setActions] = useState<CorrectiveAction[]>([]);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [categories, setCategories] = useState<AssetCategory[]>([]);
  const [users, setUsers] = useState<UserRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modal, setModal] = useState<"template" | "schedule" | null>(null);
  const [executeTarget, setExecuteTarget] = useState<InspectionRecord | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [compRes, inspRes, tplRes, caRes, assetItems, catItems, userItems] =
        await Promise.all([
          api.get<InspectionCompliance>("/inspections/compliance"),
          api.get<PaginatedResponse<InspectionRecord>>("/inspections", {
            page: 1,
            page_size: 50,
          }),
          api.get<InspectionTemplate[]>("/inspections/templates"),
          api.get<PaginatedResponse<CorrectiveAction>>("/inspections/corrective-actions", {
            page: 1,
            page_size: 50,
          }),
          can("assets:read")
            ? api
                .get<PaginatedResponse<Asset>>("/assets", { page: 1, page_size: 100 })
                .then((r) => r.items)
                .catch(() => [])
            : Promise.resolve([]),
          can("structure:read")
            ? api
                .get<PaginatedResponse<AssetCategory>>("/categories", {
                  page: 1,
                  page_size: 100,
                })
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
      setCompliance(compRes);
      setInspections(inspRes.items);
      setTemplates(tplRes);
      setActions(caRes.items);
      setAssets(assetItems);
      setCategories(catItems);
      setUsers(userItems);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load inspections workspace.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleAdvanceAction = async (item: CorrectiveAction, nextStatus: string) => {
    setError(null);
    try {
      await api.patch(`/inspections/corrective-actions/${item.id}`, { status: nextStatus });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update corrective action.");
    }
  };

  const assetById = Object.fromEntries(assets.map((a) => [a.id, a]));
  const templateById = Object.fromEntries(templates.map((t) => [t.id, t]));

  const inspColumns: ColumnDef<InspectionRecord>[] = [
    {
      key: "inspection_number",
      header: "Inspection #",
      render: (r) => (
        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
          {r.inspection_number}
        </span>
      ),
    },
    {
      key: "asset_id",
      header: "Asset",
      render: (r) => assetById[r.asset_id]?.name ?? r.asset_id.slice(0, 8),
    },
    {
      key: "template_id",
      header: "Checklist",
      render: (r) => templateById[r.template_id]?.name ?? "Checklist",
    },
    { key: "scheduled_date", header: "Scheduled", render: (r) => formatDate(r.scheduled_date) },
    {
      key: "score",
      header: "Score",
      align: "right",
      render: (r) => (r.score ? `${r.score}%` : "—"),
    },
    {
      key: "outcome",
      header: "Outcome",
      render: (r) => (
        <Badge variant={statusBadgeVariant(r.outcome)}>{formatStatusLabel(r.outcome)}</Badge>
      ),
    },
  ];

  const tplColumns: ColumnDef<InspectionTemplate>[] = [
    {
      key: "code",
      header: "Code",
      render: (t) => <span className="font-mono text-xs font-semibold">{t.code}</span>,
    },
    { key: "name", header: "Checklist Name", render: (t) => <span className="font-medium">{t.name}</span> },
    {
      key: "items",
      header: "Checks",
      align: "right",
      render: (t) => `${t.items.length} item(s)`,
    },
  ];

  const actionColumns: ColumnDef<CorrectiveAction>[] = [
    { key: "title", header: "Defect / Finding", render: (c) => <span className="font-medium">{c.title}</span> },
    {
      key: "severity",
      header: "Severity",
      render: (c) => (
        <Badge variant={statusBadgeVariant(c.severity)}>{formatStatusLabel(c.severity)}</Badge>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (c) => (
        <Badge variant={statusBadgeVariant(c.status)}>{formatStatusLabel(c.status)}</Badge>
      ),
    },
    {
      key: "actions",
      header: "Advance",
      align: "right",
      render: (c) =>
        can("inspections:execute") && c.status !== "verified" ? (
          <Button
            type="button"
            size="sm"
            variant="secondary"
            onClick={(e) => {
              e.stopPropagation();
              const next =
                c.status === "open"
                  ? "in_progress"
                  : c.status === "in_progress"
                    ? "resolved"
                    : "verified";
              void handleAdvanceAction(c, next);
            }}
          >
            Mark {c.status === "open" ? "In Progress" : c.status === "in_progress" ? "Resolved" : "Verified"}
          </Button>
        ) : null,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Safety & Quality Inspections
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Digital inspection checklists, pass/fail scoring, defect logging, and corrective actions
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {can("inspections:write") && (
            <>
              <Button type="button" variant="secondary" onClick={() => setModal("template")}>
                <ListChecks className="h-4 w-4" />
                New Checklist Template
              </Button>
              <Button type="button" onClick={() => setModal("schedule")}>
                <CalendarPlus className="h-4 w-4" />
                Schedule Inspection
              </Button>
            </>
          )}
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      {compliance && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Compliance Rate"
            value={`${compliance.compliance_rate_pct}%`}
            hint={`${compliance.completed_inspections} of ${compliance.total_inspections} completed`}
            icon={<CheckCircle2 className="h-5 w-5" />}
          />
          <StatCard
            label="Passed Cleanly"
            value={compliance.passed_count}
            hint={`${compliance.passed_with_findings_count} passed with findings`}
            icon={<ClipboardCheck className="h-5 w-5" />}
          />
          <StatCard
            label="Failed / Overdue"
            value={`${compliance.failed_count} / ${compliance.overdue_count}`}
            hint="Trigger corrective maintenance"
          />
          <StatCard
            label="Open Corrective Actions"
            value={compliance.open_corrective_actions}
            hint="Defect findings awaiting verification"
          />
        </div>
      )}

      <Card>
        <div className="px-5 pt-3">
          <Tabs
            activeTab={tab}
            onChange={setTab}
            tabs={[
              { id: "inspections", label: "Inspections", badge: inspections.length },
              { id: "templates", label: "Checklist Templates", badge: templates.length },
              { id: "actions", label: "Corrective Actions", badge: actions.length },
            ]}
          />
        </div>
        <div className="p-5">
          {tab === "inspections" && (
            <DataTable
              columns={inspColumns}
              rows={inspections}
              rowKey={(i) => i.id}
              loading={loading}
              onRowClick={(row) => {
                if (can("inspections:execute") && row.status !== "completed") {
                  setExecuteTarget(row);
                }
              }}
            />
          )}
          {tab === "templates" && (
            <DataTable
              columns={tplColumns}
              rows={templates}
              rowKey={(t) => t.id}
              loading={loading}
            />
          )}
          {tab === "actions" && (
            <DataTable
              columns={actionColumns}
              rows={actions}
              rowKey={(a) => a.id}
              loading={loading}
            />
          )}
        </div>
      </Card>

      <TemplateFormModal
        open={modal === "template"}
        onClose={() => setModal(null)}
        categories={categories}
        onCreated={() => void loadData()}
      />
      <ScheduleInspectionModal
        open={modal === "schedule"}
        onClose={() => setModal(null)}
        assets={assets}
        templates={templates}
        inspectors={users}
        onScheduled={() => void loadData()}
      />
      <ExecuteInspectionModal
        open={Boolean(executeTarget)}
        onClose={() => setExecuteTarget(null)}
        inspection={executeTarget}
        template={executeTarget ? (templateById[executeTarget.template_id] ?? null) : null}
        onExecuted={() => void loadData()}
      />
    </div>
  );
}
