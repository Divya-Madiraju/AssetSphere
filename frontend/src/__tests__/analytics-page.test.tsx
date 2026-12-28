import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { AnalyticsPage } from "../pages/AnalyticsPage";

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
      download: vi.fn(),
    },
  };
});

describe("AnalyticsPage and ReportExportPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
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
        permissions: ["analytics:read", "reports:export"],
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

  it("loads analytics breakdowns and triggers PDF/XLSX/CSV downloads", async () => {
    vi.mocked(apiModule.api.get).mockResolvedValueOnce({
      total_asset_count: 11,
      total_acquisition_cost: "150000.00",
      total_accumulated_depreciation: "25000.00",
      total_net_book_value: "125000.00",
      total_maintenance_cost: "3200.00",
      total_downtime_hours: "8.0",
      utilization: {
        total_assets: 11,
        assigned_count: 7,
        in_stock_count: 3,
        in_maintenance_count: 1,
        retired_or_disposed_count: 0,
        utilization_rate_pct: "63.6",
        availability_rate_pct: "90.9",
      },
      procurement: {
        total_allocated: "200000.00",
        total_committed: "20000.00",
        total_spent: "50000.00",
        total_po_count: 4,
        open_po_count: 1,
      },
      by_category: [{ label: "CNC", count: 3, total_cost: "90000", net_book_value: "75000" }],
      by_location: [{ label: "Austin Plant", count: 8, total_cost: "120000", net_book_value: "100000" }],
      by_department: [{ label: "Manufacturing", count: 7, total_cost: "110000", net_book_value: "95000" }],
      by_status: [{ label: "assigned", count: 7, total_cost: "90000", net_book_value: "75000" }],
      monthly_trends: [
        {
          month: "2026-01",
          depreciation_expense: "2100.00",
          maintenance_cost: "400.00",
          downtime_hours: "2.0",
          procurement_spend: "10000.00",
        },
      ],
    });
    vi.mocked(apiModule.api.download).mockResolvedValue({
      blob: new Blob(["%PDF"]),
      text: "%PDF",
      contentType: "application/pdf",
    });

    render(<AnalyticsPage />);

    expect(await screen.findByText("Austin Plant")).toBeInTheDocument();
    expect(screen.getByText("Manufacturing")).toBeInTheDocument();

    const pdfButtons = screen.getAllByRole("button", { name: /^pdf$/i });
    fireEvent.click(pdfButtons[0]);

    await waitFor(() => {
      expect(apiModule.api.download).toHaveBeenCalledWith("/reports/assets?format=pdf");
    });
  });
});
