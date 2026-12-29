import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeAll, describe, expect, it, vi } from "vitest";

import {
  CategoryBreakdownChart,
  MonthlyTrendsChart,
  StatusDistributionChart,
} from "../components/dashboard/DashboardCharts";
import {
  normalizeWidgetIds,
  WidgetCustomizerModal,
} from "../components/dashboard/WidgetCustomizerModal";
import * as apiModule from "../lib/api";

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
      put: vi.fn(),
    },
  };
});

describe("Dashboard widgets and charts", () => {
  it("renders charts and persists widget layout customization", async () => {
    vi.mocked(apiModule.api.put).mockResolvedValueOnce({
      user_id: "u1",
      organization_id: "o1",
      layout_config: { widgets: ["monthly_trends"] },
      default_theme: "light",
      updated_at: "2026-01-20T00:00:00Z",
    });
    const onSaved = vi.fn();
    const onClose = vi.fn();

    render(
      <div>
        <MonthlyTrendsChart
          currency="USD"
          trends={[
            {
              month: "2026-01",
              depreciation_expense: "1500.00",
              maintenance_cost: "450.00",
              downtime_hours: "4.0",
              procurement_spend: "2200.00",
            },
          ]}
        />
        <CategoryBreakdownChart
          currency="USD"
          buckets={[
            {
              label: "Laptops",
              count: 4,
              total_cost: "8000.00",
              net_book_value: "6500.00",
            },
          ]}
        />
        <StatusDistributionChart
          buckets={[{ label: "assigned", count: 5, total_cost: "5000", net_book_value: "4000" }]}
        />
        <WidgetCustomizerModal
          open
          onClose={onClose}
          activeWidgets={["kpi_cards", "monthly_trends"]}
          theme="light"
          onSaved={onSaved}
        />
      </div>
    );

    expect(normalizeWidgetIds(["kpi_summary", "depreciation_trend"])).toEqual([
      "kpi_cards",
      "monthly_trends",
    ]);

    expect(screen.getByText("Monthly Financial & Operational Spend")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Asset Value by Category" })).toBeInTheDocument();
    expect(screen.getByText("Asset Lifecycle Distribution")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /save layout/i }));

    await waitFor(() => {
      expect(apiModule.api.put).toHaveBeenCalledWith("/users/me/dashboard-preferences", {
        layout_config: { widgets: ["kpi_cards", "monthly_trends"] },
        default_theme: "light",
      });
      expect(onSaved).toHaveBeenCalledWith(["kpi_cards", "monthly_trends"]);
      expect(onClose).toHaveBeenCalled();
    });
  });
});
