import { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, LayoutGrid } from "lucide-react";

import { Alert, Modal } from "../ui/feedback";
import { Button } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type { DashboardPreference } from "../../types";

export interface DashboardWidgetDef {
  id: string;
  label: string;
  description: string;
}

export const DASHBOARD_WIDGET_DEFS: DashboardWidgetDef[] = [
  {
    id: "kpi_cards",
    label: "Executive KPI Summary",
    description: "Asset portfolio count, net book value, utilization, and repair spend.",
  },
  {
    id: "monthly_trends",
    label: "Monthly Financial & Maintenance Trends",
    description: "6-month area chart comparing depreciation, maintenance, and procurement spend.",
  },
  {
    id: "category_breakdown",
    label: "Asset Value by Category",
    description: "Net book value and acquisition cost distributed across asset categories.",
  },
  {
    id: "status_distribution",
    label: "Portfolio Lifecycle Status",
    description: "Share of assets assigned, in stock, in maintenance, retired, or disposed.",
  },
  {
    id: "maintenance_health",
    label: "Maintenance & Inspection Operations",
    description: "Open work orders, overdue tasks, inspection compliance, and downtime.",
  },
  {
    id: "warranty_alerts",
    label: "Warranty & Procurement Snapshot",
    description: "Expiring warranties/contracts and active budget allocation status.",
  },
];

export const DEFAULT_DASHBOARD_WIDGETS = DASHBOARD_WIDGET_DEFS.map((w) => w.id);

const LEGACY_WIDGET_ALIASES: Record<string, string> = {
  kpi_summary: "kpi_cards",
  depreciation_trend: "monthly_trends",
  procurement_spend: "category_breakdown",
  asset_status_distribution: "status_distribution",
  maintenance_expenditure: "maintenance_health",
  warranty_expirations: "warranty_alerts",
};

export function normalizeWidgetIds(raw?: string[]): string[] {
  if (!raw || raw.length === 0) return DEFAULT_DASHBOARD_WIDGETS;
  const known = new Set(DEFAULT_DASHBOARD_WIDGETS);
  const resolved: string[] = [];
  for (const id of raw) {
    const mapped = LEGACY_WIDGET_ALIASES[id] ?? id;
    if (known.has(mapped) && !resolved.includes(mapped)) {
      resolved.push(mapped);
    }
  }
  return resolved.length > 0 ? resolved : DEFAULT_DASHBOARD_WIDGETS;
}

export function WidgetCustomizerModal({
  open,
  onClose,
  activeWidgets,
  theme,
  onSaved,
}: {
  open: boolean;
  onClose: () => void;
  activeWidgets: string[];
  theme: "light" | "dark";
  onSaved: (nextWidgets: string[]) => void;
}) {
  const [order, setOrder] = useState<string[]>(DEFAULT_DASHBOARD_WIDGETS);
  const [enabled, setEnabled] = useState<Set<string>>(new Set(DEFAULT_DASHBOARD_WIDGETS));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    const validActive = activeWidgets.filter((id) =>
      DASHBOARD_WIDGET_DEFS.some((w) => w.id === id)
    );
    const remaining = DEFAULT_DASHBOARD_WIDGETS.filter((id) => !validActive.includes(id));
    setOrder([...validActive, ...remaining]);
    setEnabled(new Set(validActive.length > 0 ? validActive : DEFAULT_DASHBOARD_WIDGETS));
    setError(null);
  }, [activeWidgets, open]);

  const toggle = (id: string) => {
    setEnabled((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const move = (index: number, delta: -1 | 1) => {
    const target = index + delta;
    if (target < 0 || target >= order.length) return;
    setOrder((prev) => {
      const copy = [...prev];
      const [item] = copy.splice(index, 1);
      copy.splice(target, 0, item);
      return copy;
    });
  };

  const handleSave = async () => {
    const selected = order.filter((id) => enabled.has(id));
    if (selected.length === 0) {
      setError("Select at least one dashboard widget.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api.put<DashboardPreference>("/users/me/dashboard-preferences", {
        layout_config: { widgets: selected },
        default_theme: theme,
      });
      onSaved(selected);
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save dashboard preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Customize Dashboard Layout"
      subtitle="Toggle visibility and reorder cards saved to your user profile"
      size="md"
    >
      <div className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <ul className="space-y-2">
          {order.map((id, index) => {
            const def = DASHBOARD_WIDGET_DEFS.find((item) => item.id === id);
            if (!def) return null;
            const checked = enabled.has(id);
            return (
              <li
                key={id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 dark:border-slate-800 dark:bg-slate-950/40"
              >
                <label className="flex flex-1 cursor-pointer items-start gap-3">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggle(id)}
                    className="mt-1 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-white">
                      {def.label}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">{def.description}</p>
                  </div>
                </label>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    aria-label={`Move ${def.label} up`}
                    disabled={index === 0}
                    onClick={() => move(index, -1)}
                    className="rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700 disabled:opacity-30 dark:hover:bg-slate-800"
                  >
                    <ArrowUp className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label={`Move ${def.label} down`}
                    disabled={index === order.length - 1}
                    onClick={() => move(index, 1)}
                    className="rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700 disabled:opacity-30 dark:hover:bg-slate-800"
                  >
                    <ArrowDown className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>

        <div className="flex items-center justify-between border-t border-slate-200 pt-4 dark:border-slate-800">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => {
              setOrder(DEFAULT_DASHBOARD_WIDGETS);
              setEnabled(new Set(DEFAULT_DASHBOARD_WIDGETS));
            }}
          >
            <LayoutGrid className="h-3.5 w-3.5" />
            Reset Defaults
          </Button>
          <div className="flex gap-2">
            <Button type="button" variant="secondary" onClick={onClose}>
              Cancel
            </Button>
            <Button type="button" loading={saving} onClick={() => void handleSave()}>
              Save Layout
            </Button>
          </div>
        </div>
      </div>
    </Modal>
  );
}
