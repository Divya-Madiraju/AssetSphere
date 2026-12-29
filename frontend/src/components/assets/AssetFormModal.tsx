import { useEffect, useState, type FormEvent } from "react";

import { Alert, Modal } from "../ui/feedback";
import { Button, Input, Select, Textarea } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import type {
  Asset,
  AssetCategory,
  AssetCondition,
  Department,
  Location,
} from "../../types";

export function AssetFormModal({
  open,
  onClose,
  initialAsset,
  categories,
  departments,
  locations,
  onSaved,
}: {
  open: boolean;
  onClose: () => void;
  initialAsset?: Asset | null;
  categories: AssetCategory[];
  departments: Department[];
  locations: Location[];
  onSaved: (asset: Asset) => void;
}) {
  const isEdit = Boolean(initialAsset);
  const [name, setName] = useState("");
  const [assetTag, setAssetTag] = useState("");
  const [serialNumber, setSerialNumber] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [locationId, setLocationId] = useState("");
  const [manufacturer, setManufacturer] = useState("");
  const [modelName, setModelName] = useState("");
  const [condition, setCondition] = useState<AssetCondition>("good");
  const [purchaseDate, setPurchaseDate] = useState("");
  const [inServiceDate, setInServiceDate] = useState("");
  const [purchaseCost, setPurchaseCost] = useState("0.00");
  const [salvageValue, setSalvageValue] = useState("0.00");
  const [usefulLifeMonths, setUsefulLifeMonths] = useState("60");
  const [depreciationMethod, setDepreciationMethod] = useState<"straight_line" | "declining_balance">(
    "straight_line"
  );
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    if (initialAsset) {
      setName(initialAsset.name);
      setAssetTag(initialAsset.asset_tag);
      setSerialNumber(initialAsset.serial_number ?? "");
      setCategoryId(initialAsset.category_id ?? "");
      setDepartmentId(initialAsset.department_id ?? "");
      setLocationId(initialAsset.location_id ?? "");
      setManufacturer(initialAsset.manufacturer ?? "");
      setModelName(initialAsset.model_name ?? "");
      setCondition(initialAsset.condition);
      setPurchaseDate(initialAsset.purchase_date ?? "");
      setInServiceDate(initialAsset.in_service_date ?? "");
      setPurchaseCost(initialAsset.purchase_cost);
      setSalvageValue(initialAsset.salvage_value);
      setUsefulLifeMonths(String(initialAsset.useful_life_months));
      setDepreciationMethod(initialAsset.depreciation_method);
      setDescription(initialAsset.description ?? "");
    } else {
      setName("");
      setAssetTag("");
      setSerialNumber("");
      setCategoryId("");
      setDepartmentId("");
      setLocationId("");
      setManufacturer("");
      setModelName("");
      setCondition("good");
      setPurchaseDate(new Date().toISOString().slice(0, 10));
      setInServiceDate(new Date().toISOString().slice(0, 10));
      setPurchaseCost("1500.00");
      setSalvageValue("150.00");
      setUsefulLifeMonths("48");
      setDepreciationMethod("straight_line");
      setDescription("");
    }
  }, [initialAsset, open]);

  useEffect(() => {
    if (open && !initialAsset && !categoryId && categories[0]?.id) {
      setCategoryId(categories[0].id);
    }
  }, [categories, categoryId, initialAsset, open]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const saved = isEdit && initialAsset
        ? await api.patch<Asset>(`/assets/${initialAsset.id}`, {
            name: name.trim(),
            serial_number: serialNumber.trim() || null,
            category_id: categoryId || null,
            department_id: departmentId || null,
            location_id: locationId || null,
            manufacturer: manufacturer.trim() || null,
            model_name: modelName.trim() || null,
            condition,
            purchase_date: purchaseDate || null,
            in_service_date: inServiceDate || null,
            salvage_value: Number(salvageValue),
            useful_life_months: Number(usefulLifeMonths),
            depreciation_method: depreciationMethod,
            description: description.trim() || null,
          })
        : await api.post<Asset>("/assets", {
            asset_tag: assetTag.trim() || null,
            serial_number: serialNumber.trim() || null,
            name: name.trim(),
            description: description.trim() || null,
            category_id: categoryId || null,
            department_id: departmentId || null,
            location_id: locationId || null,
            condition,
            manufacturer: manufacturer.trim() || null,
            model_name: modelName.trim() || null,
            purchase_date: purchaseDate || null,
            in_service_date: inServiceDate || null,
            purchase_cost: Number(purchaseCost),
            salvage_value: Number(salvageValue),
            useful_life_months: Number(usefulLifeMonths),
            depreciation_method: depreciationMethod,
          });
      onSaved(saved);
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save asset.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEdit ? `Edit Asset — ${initialAsset?.asset_tag}` : "Register Enterprise Asset"}
      subtitle="Capture technical specifications, custody hierarchy, and depreciation basis"
      size="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error" message={error} />}

        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Asset Name"
            name="name"
            required
            placeholder="CNC Precision Mill"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            label="Asset Tag (Auto if blank)"
            name="asset_tag"
            disabled={isEdit}
            placeholder="AST-2045"
            value={assetTag}
            onChange={(e) => setAssetTag(e.target.value)}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <Select
            label="Category"
            name="category_id"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
          >
            <option value="">Uncategorized</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </Select>
          <Select
            label="Department"
            name="department_id"
            value={departmentId}
            onChange={(e) => setDepartmentId(e.target.value)}
          >
            <option value="">Unassigned</option>
            {departments.map((dept) => (
              <option key={dept.id} value={dept.id}>
                {dept.name}
              </option>
            ))}
          </Select>
          <Select
            label="Location"
            name="location_id"
            value={locationId}
            onChange={(e) => setLocationId(e.target.value)}
          >
            <option value="">Unlocated</option>
            {locations.map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name}
              </option>
            ))}
          </Select>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <Input
            label="Serial Number"
            name="serial_number"
            value={serialNumber}
            onChange={(e) => setSerialNumber(e.target.value)}
          />
          <Input
            label="Manufacturer"
            name="manufacturer"
            value={manufacturer}
            onChange={(e) => setManufacturer(e.target.value)}
          />
          <Input
            label="Model"
            name="model_name"
            value={modelName}
            onChange={(e) => setModelName(e.target.value)}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <Input
            label="Purchase Cost"
            name="purchase_cost"
            type="number"
            step="0.01"
            min="0"
            disabled={isEdit}
            value={purchaseCost}
            onChange={(e) => setPurchaseCost(e.target.value)}
          />
          <Input
            label="Salvage Value"
            name="salvage_value"
            type="number"
            step="0.01"
            min="0"
            value={salvageValue}
            onChange={(e) => setSalvageValue(e.target.value)}
          />
          <Input
            label="Useful Life (Months)"
            name="useful_life_months"
            type="number"
            min="1"
            max="600"
            value={usefulLifeMonths}
            onChange={(e) => setUsefulLifeMonths(e.target.value)}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-4">
          <Select
            label="Depreciation Method"
            name="depreciation_method"
            value={depreciationMethod}
            onChange={(e) =>
              setDepreciationMethod(e.target.value as "straight_line" | "declining_balance")
            }
          >
            <option value="straight_line">Straight-Line</option>
            <option value="declining_balance">Declining Balance</option>
          </Select>
          <Select
            label="Condition"
            name="condition"
            value={condition}
            onChange={(e) => setCondition(e.target.value as AssetCondition)}
          >
            <option value="excellent">Excellent</option>
            <option value="good">Good</option>
            <option value="fair">Fair</option>
            <option value="poor">Poor</option>
            <option value="damaged">Damaged</option>
          </Select>
          <Input
            label="Purchase Date"
            name="purchase_date"
            type="date"
            value={purchaseDate}
            onChange={(e) => setPurchaseDate(e.target.value)}
          />
          <Input
            label="In-Service Date"
            name="in_service_date"
            type="date"
            value={inServiceDate}
            onChange={(e) => setInServiceDate(e.target.value)}
          />
        </div>

        <Textarea
          label="Technical Notes"
          name="description"
          rows={2}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4 dark:border-slate-800">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            {isEdit ? "Save Changes" : "Register Asset"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
