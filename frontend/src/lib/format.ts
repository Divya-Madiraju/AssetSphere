export function formatCurrency(value: string | number | null | undefined, currency = "USD"): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return `$0.00`;
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(num);
  } catch {
    return `${currency} ${num.toFixed(2)}`;
  }
}

export function formatNumber(value: string | number | null | undefined, decimals = 0): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return "0";
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatStatusLabel(status: string): string {
  return status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export type BadgeVariant = "default" | "success" | "warning" | "danger" | "info";

export function statusBadgeVariant(status: string): BadgeVariant {
  switch (status) {
    case "assigned":
    case "active":
    case "completed":
    case "approved":
    case "received":
    case "passed":
    case "verified":
    case "resolved":
    case "repaired_replaced":
    case "excellent":
    case "good":
      return "success";
    case "in_stock":
    case "scheduled":
    case "issued":
    case "submitted":
    case "under_review":
    case "info":
      return "info";
    case "in_maintenance":
    case "in_inspection":
    case "partially_received":
    case "expiring_soon":
    case "passed_with_findings":
    case "on_hold":
    case "fair":
    case "high":
    case "warning":
      return "warning";
    case "disposed":
    case "retired":
    case "lost":
    case "expired":
    case "rejected":
    case "failed":
    case "cancelled":
    case "critical":
    case "damaged":
    case "beyond_repair":
      return "danger";
    default:
      return "default";
  }
}
