import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, ClipboardCheck, Plus, Trash2, XCircle } from "lucide-react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type {
  Asset,
  AssetCategory,
  InspectionRecord,
  InspectionTemplate,
  UserRecord,
} from "../../types";

interface TemplateDraftItem {
  prompt: string;
  severity_if_failed: "low" | "medium" | "high" | "critical";
}

export function TemplateFormModal({
  open,
  onClose,
  categories,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  categories: AssetCategory[];
  onCreated: () => void;
}) {
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [items, setItems] = useState<TemplateDraftItem[]>([
    { prompt: "Verify emergency stop switch and guards", severity_if_failed: "high" },
  ]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setName("");
    setCode("");
    setCategoryId("");
    setItems([
      { prompt: "Verify emergency stop switch and guards", severity_if_failed: "high" },
    ]);
    setError(null);
  }, [open]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/inspections/templates", {
        name: name.trim(),
        code: code.trim(),
        category_id: categoryId || null,
        items: items.map((item, idx) => ({
          order_index: idx + 1,
          prompt: item.prompt.trim(),
          response_type: "pass_fail",
          is_required: true,
          severity_if_failed: item.severity_if_failed,
        })),
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save checklist template.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Create Digital Inspection Template" size="lg">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Template Name"
            name="tpl_name"
            required
            placeholder="CNC Safety & Calibration"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            label="Template Code"
            name="tpl_code"
            required
            placeholder="INSP-CNC"
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <Select
            label="Asset Category"
            name="tpl_category"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-2 rounded-xl border border-slate-200 p-3 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Checklist Questions
            </span>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() =>
                setItems((prev) => [...prev, { prompt: "", severity_if_failed: "medium" }])
              }
            >
              <Plus className="h-3.5 w-3.5" />
              Add Check
            </Button>
          </div>

          {items.map((item, idx) => (
            <div key={idx} className="grid items-end gap-2 sm:grid-cols-12">
              <div className="sm:col-span-7">
                <Input
                  label={idx === 0 ? "Inspection Check" : undefined}
                  name={`tpl_prompt_${idx}`}
                  required
                  value={item.prompt}
                  onChange={(e) =>
                    setItems((prev) =>
                      prev.map((row, i) => (i === idx ? { ...row, prompt: e.target.value } : row))
                    )
                  }
                />
              </div>
              <div className="sm:col-span-3">
                <Select
                  label={idx === 0 ? "Failure Severity" : undefined}
                  name={`tpl_sev_${idx}`}
                  value={item.severity_if_failed}
                  onChange={(e) =>
                    setItems((prev) =>
                      prev.map((row, i) =>
                        i === idx
                          ? {
                              ...row,
                              severity_if_failed: e.target.value as
                                | "low"
                                | "medium"
                                | "high"
                                | "critical",
                            }
                          : row
                      )
                    )
                  }
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </Select>
              </div>
              <div className="sm:col-span-2">
                {items.length > 1 && (
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => setItems((prev) => prev.filter((_, i) => i !== idx))}
                  >
                    <Trash2 className="h-4 w-4 text-rose-500" />
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            Save Template
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function ScheduleInspectionModal({
  open,
  onClose,
  assets,
  templates,
  inspectors,
  onScheduled,
}: {
  open: boolean;
  onClose: () => void;
  assets: Asset[];
  templates: InspectionTemplate[];
  inspectors: UserRecord[];
  onScheduled: () => void;
}) {
  const [assetId, setAssetId] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [inspectorId, setInspectorId] = useState("");
  const [scheduledDate, setScheduledDate] = useState(new Date().toISOString().slice(0, 10));
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setAssetId("");
    setTemplateId("");
    setInspectorId("");
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !assetId && assets[0]?.id) setAssetId(assets[0].id);
    if (open && !templateId && templates[0]?.id) setTemplateId(templates[0].id);
  }, [assetId, assets, open, templateId, templates]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/inspections", {
        asset_id: assetId,
        template_id: templateId,
        inspector_id: inspectorId || null,
        scheduled_date: scheduledDate,
        notes: notes.trim() || null,
      });
      onScheduled();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to schedule inspection.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Schedule Asset Inspection" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <Select
          label="Asset"
          name="insp_asset_id"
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
        <Select
          label="Checklist Template"
          name="insp_template_id"
          required
          value={templateId}
          onChange={(e) => setTemplateId(e.target.value)}
        >
          <option value="">Select checklist...</option>
          {templates.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name} ({t.items.length} checks)
            </option>
          ))}
        </Select>
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Scheduled Date"
            name="insp_date"
            type="date"
            required
            value={scheduledDate}
            onChange={(e) => setScheduledDate(e.target.value)}
          />
          <Select
            label="Assigned Inspector"
            name="insp_user"
            value={inspectorId}
            onChange={(e) => setInspectorId(e.target.value)}
          >
            <option value="">Unassigned</option>
            {inspectors.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
          </Select>
        </div>
        <Textarea label="Inspection Scope" name="insp_notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!assetId || !templateId}>
            Schedule Inspection
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function ExecuteInspectionModal({
  open,
  onClose,
  inspection,
  template,
  onExecuted,
}: {
  open: boolean;
  onClose: () => void;
  inspection: InspectionRecord | null;
  template: InspectionTemplate | null;
  onExecuted: () => void;
}) {
  const [answers, setAnswers] = useState<Record<string, { passed: boolean; notes: string }>>({});
  const [createWo, setCreateWo] = useState(true);
  const [overallNotes, setOverallNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !template) return;
    const init: Record<string, { passed: boolean; notes: string }> = {};
    for (const item of template.items) {
      init[item.id] = { passed: true, notes: "" };
    }
    setAnswers(init);
    setCreateWo(true);
    setOverallNotes("");
    setError(null);
  }, [open, template]);

  if (!inspection || !template) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.post(`/inspections/${inspection.id}/execute`, {
        notes: overallNotes.trim() || null,
        create_work_order_on_failure: createWo,
        results: template.items.map((item) => ({
          template_item_id: item.id,
          passed: answers[item.id]?.passed ?? true,
          response_value: answers[item.id]?.passed ? "pass" : "fail",
          notes: answers[item.id]?.notes.trim() || null,
        })),
      });
      onExecuted();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit inspection.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`Execute Checklist — ${inspection.inspection_number}`}
      subtitle={template.name}
      size="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
          {template.items.map((item) => {
            const state = answers[item.id] ?? { passed: true, notes: "" };
            return (
              <div key={item.id} className="space-y-2 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-white">
                      {item.order_index}. {item.prompt}
                    </p>
                    <p className="text-xs text-slate-400">
                      Failure severity: {item.severity_if_failed}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant={state.passed ? "primary" : "secondary"}
                      onClick={() =>
                        setAnswers((prev) => ({
                          ...prev,
                          [item.id]: { ...state, passed: true },
                        }))
                      }
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Pass
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={!state.passed ? "danger" : "secondary"}
                      onClick={() =>
                        setAnswers((prev) => ({
                          ...prev,
                          [item.id]: { ...state, passed: false },
                        }))
                      }
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Fail
                    </Button>
                  </div>
                </div>
                {!state.passed && (
                  <Input
                    aria-label={`Finding notes for ${item.prompt}`}
                    placeholder="Describe observed defect..."
                    value={state.notes}
                    onChange={(e) =>
                      setAnswers((prev) => ({
                        ...prev,
                        [item.id]: { ...state, notes: e.target.value },
                      }))
                    }
                  />
                )}
              </div>
            );
          })}
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
          <input
            type="checkbox"
            checked={createWo}
            onChange={(e) => setCreateWo(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Automatically generate corrective maintenance work order if any item fails
        </label>

        <Textarea
          label="Inspector Summary Notes"
          name="exec_notes"
          rows={2}
          value={overallNotes}
          onChange={(e) => setOverallNotes(e.target.value)}
        />

        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            <ClipboardCheck className="h-4 w-4" />
            Submit Inspection Results
          </Button>
        </div>
      </form>
    </Modal>
  );
}
