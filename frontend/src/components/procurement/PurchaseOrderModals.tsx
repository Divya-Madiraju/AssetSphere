import { useEffect, useState, type FormEvent } from "react";
import { PackageCheck } from "lucide-react";

import { AttachmentManager } from "../common/AttachmentManager";
import { Alert, Modal } from "../ui/feedback";
import { Badge, Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatCurrency, formatStatusLabel, statusBadgeVariant } from "../../lib/format";
import type {
  Department,
  Location,
  ProcurementBudget,
  PurchaseOrder,
  PurchaseRequisition,
  Vendor,
} from "../../types";

export function CreatePurchaseOrderModal({
  open,
  onClose,
  vendors,
  approvedRequisitions,
  budgets,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  vendors: Vendor[];
  approvedRequisitions: PurchaseRequisition[];
  budgets: ProcurementBudget[];
  onCreated: () => void;
}) {
  const [vendorId, setVendorId] = useState("");
  const [requisitionId, setRequisitionId] = useState("");
  const [budgetId, setBudgetId] = useState("");
  const [orderDate, setOrderDate] = useState("");
  const [expectedDate, setExpectedDate] = useState("");
  const [itemName, setItemName] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [unitPrice, setUnitPrice] = useState("1000.00");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setVendorId("");
    setRequisitionId("");
    setBudgetId("");
    setOrderDate(new Date().toISOString().slice(0, 10));
    setExpectedDate("");
    setItemName("");
    setQuantity("1");
    setUnitPrice("1000.00");
    setNotes("");
    setError(null);
  }, [open]);

  useEffect(() => {
    if (open && !vendorId && vendors[0]?.id) setVendorId(vendors[0].id);
    if (open && !budgetId && budgets[0]?.id) setBudgetId(budgets[0].id);
  }, [budgetId, budgets, open, vendorId, vendors]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/procurement/purchase-orders", {
        vendor_id: vendorId,
        requisition_id: requisitionId || null,
        budget_id: budgetId || null,
        order_date: orderDate,
        expected_delivery_date: expectedDate || null,
        notes: notes.trim() || null,
        items: requisitionId
          ? []
          : [
              {
                item_name: itemName.trim(),
                quantity: Number(quantity),
                unit_price: Number(unitPrice),
              },
            ],
      });
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to issue PO.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Issue Purchase Order" size="md">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}
        <div className="grid gap-3 sm:grid-cols-2">
          <Select
            label="Supplier / Vendor"
            name="po_vendor_id"
            required
            value={vendorId}
            onChange={(e) => setVendorId(e.target.value)}
          >
            <option value="">Select vendor...</option>
            {vendors.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name} ({v.code})
              </option>
            ))}
          </Select>
          <Select
            label="Approved Requisition (Optional)"
            name="po_req_id"
            value={requisitionId}
            onChange={(e) => setRequisitionId(e.target.value)}
          >
            <option value="">Direct PO (enter item below)</option>
            {approvedRequisitions.map((r) => (
              <option key={r.id} value={r.id}>
                {r.req_number} — {r.title}
              </option>
            ))}
          </Select>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Order Date"
            name="po_order_date"
            type="date"
            required
            value={orderDate}
            onChange={(e) => setOrderDate(e.target.value)}
          />
          <Input
            label="Expected Delivery"
            name="po_expected_date"
            type="date"
            value={expectedDate}
            onChange={(e) => setExpectedDate(e.target.value)}
          />
          <Select
            label="Budget"
            name="po_budget_id"
            value={budgetId}
            onChange={(e) => setBudgetId(e.target.value)}
          >
            <option value="">No budget</option>
            {budgets.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </Select>
        </div>

        {!requisitionId && (
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="sm:col-span-2">
              <Input
                label="Item Name"
                name="po_item_name"
                required={!requisitionId}
                placeholder="Dell PowerEdge Rack Server"
                value={itemName}
                onChange={(e) => setItemName(e.target.value)}
              />
            </div>
            <Input
              label="Qty"
              name="po_qty"
              type="number"
              min="1"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
            />
            <Input
              label="Unit Cost"
              name="po_unit_price"
              type="number"
              step="0.01"
              min="0"
              value={unitPrice}
              onChange={(e) => setUnitPrice(e.target.value)}
            />
          </div>
        )}

        <Textarea
          label="PO Notes"
          name="po_notes"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} disabled={!vendorId}>
            Issue PO
          </Button>
        </div>
      </form>
    </Modal>
  );
}

export function GoodsReceiptModal({
  open,
  onClose,
  po,
  currency,
  locations,
  departments,
  canWrite,
  onReceived,
}: {
  open: boolean;
  onClose: () => void;
  po: PurchaseOrder | null;
  currency: string;
  locations: Location[];
  departments: Department[];
  canWrite: boolean;
  onReceived: () => void;
}) {
  const [locationId, setLocationId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [commissionAssets, setCommissionAssets] = useState(true);
  const [quantities, setQuantities] = useState<Record<string, string>>({});
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !po) return;
    setLocationId("");
    setDepartmentId("");
    setCommissionAssets(true);
    const initialQty: Record<string, string> = {};
    for (const item of po.items) {
      const remaining = Math.max(0, item.quantity_ordered - item.quantity_received);
      initialQty[item.id] = String(remaining);
    }
    setQuantities(initialQty);
    setNotes("");
    setError(null);
  }, [open, po]);

  useEffect(() => {
    if (open && !locationId && locations[0]?.id) setLocationId(locations[0].id);
    if (open && !departmentId && departments[0]?.id) setDepartmentId(departments[0].id);
  }, [departmentId, departments, locationId, locations, open]);

  if (!po) return null;

  const hasRemaining = po.items.some((i) => i.quantity_ordered > i.quantity_received);

  const handleReceive = async (e: FormEvent) => {
    e.preventDefault();
    const lines = po.items
      .map((item) => ({
        po_item_id: item.id,
        quantity_received: Number(quantities[item.id] ?? 0),
      }))
      .filter((line) => line.quantity_received > 0);
    if (lines.length === 0) {
      setError("Enter at least one received quantity greater than 0.");
      return;
    }

    setSaving(true);
    setError(null);
    try {
      await api.post(`/procurement/purchase-orders/${po.id}/receive`, {
        location_id: locationId || null,
        department_id: departmentId || null,
        commission_assets: commissionAssets,
        notes: notes.trim() || null,
        lines,
      });
      onReceived();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Goods receipt failed.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`${po.po_number} — Goods Receipt & Commissioning`}
      subtitle={`Order Total: ${formatCurrency(po.total_amount, currency)}`}
      size="lg"
    >
      <div className="space-y-5">
        {error && <Alert variant="error" message={error} />}

        <div className="flex items-center gap-2">
          <Badge variant={statusBadgeVariant(po.status)}>{formatStatusLabel(po.status)}</Badge>
        </div>

        <form onSubmit={handleReceive} className="space-y-4">
          <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
            <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
                <tr>
                  <th className="px-4 py-2 text-left">Item</th>
                  <th className="px-4 py-2 text-right">Ordered</th>
                  <th className="px-4 py-2 text-right">Received</th>
                  <th className="px-4 py-2 text-right">Receive Now</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {po.items.map((item) => {
                  const maxRem = Math.max(0, item.quantity_ordered - item.quantity_received);
                  return (
                    <tr key={item.id}>
                      <td className="px-4 py-2 font-medium text-slate-900 dark:text-white">
                        {item.item_name}
                      </td>
                      <td className="px-4 py-2 text-right">{item.quantity_ordered}</td>
                      <td className="px-4 py-2 text-right">{item.quantity_received}</td>
                      <td className="px-4 py-2 text-right">
                        <input
                          type="number"
                          min="0"
                          max={maxRem}
                          disabled={maxRem === 0 || !canWrite}
                          value={quantities[item.id] ?? "0"}
                          onChange={(e) =>
                            setQuantities((prev) => ({ ...prev, [item.id]: e.target.value }))
                          }
                          className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-right text-sm dark:border-slate-700 dark:bg-slate-950"
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {canWrite && hasRemaining && (
            <>
              <div className="grid gap-3 sm:grid-cols-2">
                <Select
                  label="Commission Location"
                  name="gr_location"
                  value={locationId}
                  onChange={(e) => setLocationId(e.target.value)}
                >
                  <option value="">Unlocated</option>
                  {locations.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.name}
                    </option>
                  ))}
                </Select>
                <Select
                  label="Commission Department"
                  name="gr_department"
                  value={departmentId}
                  onChange={(e) => setDepartmentId(e.target.value)}
                >
                  <option value="">Unassigned</option>
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Select>
              </div>
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={commissionAssets}
                  onChange={(e) => setCommissionAssets(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                Automatically register & commission received units into Asset Inventory
              </label>
              <Textarea
                label="Receiving Notes"
                name="gr_notes"
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
              <div className="flex justify-end">
                <Button type="submit" loading={saving}>
                  <PackageCheck className="h-4 w-4" />
                  Record Goods Receipt
                </Button>
              </div>
            </>
          )}
        </form>

        <AttachmentManager
          entityType="purchase_order"
          entityId={po.id}
          title="Invoices & Packing Slips"
          defaultCategory="invoice"
          canUpload={canWrite}
        />
      </div>
    </Modal>
  );
}
