import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { MaintenancePage } from "../pages/MaintenancePage";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
    },
  };
});

describe("MaintenancePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "tech@apex.example.com",
        full_name: "Lucas Morales",
        role: "maintenance_technician",
        job_title: "Lead Tech",
        is_active: true,
        permissions: ["maintenance:read", "maintenance:write", "maintenance:complete"],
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

  it("loads work orders and switches to Maintenance Calendar tab", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/maintenance/work-orders") {
        return {
          items: [
            {
              id: "wo-1",
              work_order_number: "WO-101",
              asset_id: "ast-1",
              schedule_id: null,
              title: "Spindle Calibration",
              description: null,
              maintenance_type: "corrective",
              priority: "high",
              status: "open",
              assigned_technician_id: null,
              scheduled_date: new Date().toISOString().slice(0, 10),
              due_date: null,
              started_at: null,
              completed_at: null,
              downtime_hours: "0",
              labor_cost: "0",
              parts_cost: "0",
              total_cost: "450.00",
              resolution_notes: null,
              created_at: "2026-01-20T00:00:00Z",
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
          pages: 1,
        };
      }
      if (path === "/maintenance/schedules") {
        return { items: [], total: 0, page: 1, page_size: 50, pages: 1 };
      }
      if (path === "/maintenance/analytics") {
        return {
          total_work_orders: 1,
          open_work_orders: 1,
          in_progress_work_orders: 0,
          completed_work_orders: 0,
          overdue_work_orders: 0,
          preventive_count: 0,
          corrective_count: 1,
          total_repair_cost: "450.00",
          total_downtime_hours: "0.0",
          avg_downtime_hours: "0.0",
        };
      }
      return { items: [], total: 0, page: 1, page_size: 100, pages: 1 };
    });

    render(<MaintenancePage />);

    expect(await screen.findByText("Spindle Calibration")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /maintenance calendar/i }));
    expect(await screen.findByText(/scheduled preventive cycles/i)).toBeInTheDocument();
  });
});
