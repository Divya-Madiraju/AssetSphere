import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeAll, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as ThemeContextModule from "../context/ThemeContext";
import * as apiModule from "../lib/api";
import { DashboardPage } from "../pages/DashboardPage";

beforeAll(() => {
  if (!("ResizeObserver" in globalThis)) {
    globalThis.ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    } as unknown as typeof ResizeObserver;
  }
});

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      put: vi.fn(),
    },
  };
});

describe("DashboardPage", () => {
  it("fetches enterprise KPIs and renders configured dashboard cards", async () => {
    vi.spyOn(ThemeContextModule, "useTheme").mockReturnValue({
      theme: "light",
      setTheme: vi.fn(),
      toggleTheme: vi.fn(),
    });
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "admin@apex.example.com",
        full_name: "Marcus Vance",
        role: "org_admin",
        job_title: "VP Infrastructure",
        is_active: true,
        permissions: [
          "analytics:read",
          "maintenance:read",
          "warranties:read",
          "inspections:read",
          "assets:read",
        ],
        last_login_at: null,
      },
      loading: false,
      login: vi.fn(),
      register: vi.fn(),
      logout: vi.fn(),
      refreshProfile: vi.fn(),
      switchOrganization: vi.fn(),
      can: () => true,
    });

    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/analytics/overview") {
        return {
          total_asset_count: 14,
          total_acquisition_cost: "180000.00",
          total_accumulated_depreciation: "32000.00",
          total_net_book_value: "148000.00",
          total_maintenance_cost: "4500.00",
          total_downtime_hours: "12.5",
          utilization: {
            total_assets: 14,
            assigned_count: 9,
            in_stock_count: 4,
            in_maintenance_count: 1,
            retired_or_disposed_count: 0,
            utilization_rate_pct: "64.3",
            availability_rate_pct: "92.9",
          },
          procurement: {
            total_allocated: "250000.00",
            total_committed: "45000.00",
            total_spent: "90000.00",
            total_po_count: 5,
            open_po_count: 2,
          },
          by_category: [{ label: "CNC", count: 3, total_cost: "90000", net_book_value: "75000" }],
          by_location: [],
          by_department: [],
          by_status: [{ label: "assigned", count: 9, total_cost: "120000", net_book_value: "95000" }],
          monthly_trends: [
            {
              month: "2026-01",
              depreciation_expense: "2400.00",
              maintenance_cost: "650.00",
              downtime_hours: "2.0",
              procurement_spend: "12000.00",
            },
          ],
        };
      }
      if (path === "/users/me/dashboard-preferences") {
        return {
          user_id: "u1",
          organization_id: "o1",
          layout_config: { widgets: ["kpi_cards", "monthly_trends", "warranty_alerts"] },
          default_theme: "light",
          updated_at: "2026-01-20T00:00:00Z",
        };
      }
      if (path === "/maintenance/analytics") {
        return {
          total_work_orders: 4,
          open_work_orders: 2,
          in_progress_work_orders: 1,
          completed_work_orders: 1,
          overdue_work_orders: 0,
          preventive_count: 3,
          corrective_count: 1,
          total_repair_cost: "4500.00",
          total_downtime_hours: "12.5",
          avg_downtime_hours: "3.1",
        };
      }
      if (path === "/warranties/summary") {
        return {
          total_warranties: 6,
          active_warranties: 5,
          expiring_soon_warranties: 1,
          expired_warranties: 0,
          total_contracts: 3,
          expiring_soon_contracts: 1,
          open_claims: 1,
          total_recovered_amount: "1200.00",
        };
      }
      if (path === "/inspections/compliance") {
        return {
          total_inspections: 8,
          completed_inspections: 7,
          passed_count: 6,
          passed_with_findings_count: 1,
          failed_count: 0,
          overdue_count: 0,
          compliance_rate_pct: "100.0",
          open_corrective_actions: 1,
        };
      }
      return null;
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    expect(await screen.findByText("Enterprise Command Center")).toBeInTheDocument();
    expect(screen.getByText("$148,000.00")).toBeInTheDocument();
    expect(screen.getByText("Monthly Financial & Operational Spend")).toBeInTheDocument();
  });
});
