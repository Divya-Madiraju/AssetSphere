import { formatBytes, formatCurrency, formatStatusLabel, statusBadgeVariant } from "../lib/format";
import { formatRoleLabel, hasAnyPermission, hasPermission } from "../lib/permissions";

describe("permissions and formatters", () => {
  it("evaluates granular permissions and role labels", () => {
    const perms = ["assets:read", "assets:write"];
    expect(hasPermission(perms, "assets:write")).toBe(true);
    expect(hasPermission(perms, "finance:write")).toBe(false);
    expect(hasAnyPermission(perms, ["finance:write", "assets:read"])).toBe(true);
    expect(hasAnyPermission(undefined, ["assets:read"])).toBe(false);
    expect(formatRoleLabel("maintenance_technician")).toBe("Maintenance Technician");
  });

  it("formats currency, bytes, status labels, and badge variants", () => {
    expect(formatCurrency("12500.5", "USD")).toBe("$12,500.50");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatStatusLabel("expiring_soon")).toBe("Expiring Soon");
    expect(statusBadgeVariant("assigned")).toBe("success");
    expect(statusBadgeVariant("in_maintenance")).toBe("warning");
    expect(statusBadgeVariant("failed")).toBe("danger");
  });
});
