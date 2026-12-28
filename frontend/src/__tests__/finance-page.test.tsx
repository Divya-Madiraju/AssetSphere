import { fireEvent, render, screen } from "@testing-library/react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { FinancePage } from "../pages/FinancePage";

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
      post: vi.fn(),
      download: vi.fn(),
    },
  };
});

describe("FinancePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "finance@apex.example.com",
        full_name: "David Chen",
        role: "finance_manager",
        job_title: "Controller",
        is_active: true,
        permissions: ["finance:read", "finance:write", "assets:read", "reports:export", "analytics:read"],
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
  });

  it("renders valuation KPIs, monthly depreciation trend, and opens asset schedule modal", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/finance/summary") {
        return {
          active_asset_count: 3,
          disposed_asset_count: 1,
          total_acquisition_cost: "60000.00",
          total_accumulated_depreciation: "12000.00",
          total_net_book_value: "48000.00",
          total_disposal_proceeds: "3500.00",
          net_disposal_gain_loss: "500.00",
        };
      }
      if (path === "/assets") {
        return {
          items: [
            {
              id: "ast-1",
              asset_tag: "AST-1001",
              name: "Forklift X",
              status: "in_stock",
              useful_life_months: 60,
              depreciation_method: "straight_line",
              purchase_cost: "20000.00",
              accumulated_depreciation: "4000.00",
              current_book_value: "16000.00",
            },
          ],
          total: 1,
          page: 1,
          page_size: 100,
          pages: 1,
        };
      }
      if (path.includes("/schedule")) {
        return [
          {
            period_index: 1,
            period_date: "2026-01-01",
            opening_book_value: "20000.00",
            depreciation_expense: "300.00",
            accumulated_depreciation: "300.00",
            closing_book_value: "19700.00",
            is_posted: true,
          },
        ];
      }
      if (path === "/analytics/overview") {
        return { monthly_trends: [{ month: "2026-01", depreciation_expense: "1500.00" }] };
      }
      return { items: [], total: 0, page: 1, page_size: 50, pages: 1 };
    });

    render(<FinancePage />);

    expect(await screen.findByText("$48,000.00")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Forklift X"));
    expect(await screen.findByText("Depreciation Schedule — AST-1001")).toBeInTheDocument();
  });
});
