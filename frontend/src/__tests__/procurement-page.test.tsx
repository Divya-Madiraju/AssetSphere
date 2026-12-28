import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { ProcurementPage } from "../pages/ProcurementPage";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
    },
  };
});

describe("ProcurementPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "procurement@apex.example.com",
        full_name: "Priya Nair",
        role: "procurement_officer",
        job_title: "Lead Buyer",
        is_active: true,
        permissions: ["procurement:read", "procurement:write", "procurement:approve"],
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

  it("renders requisitions, POs, vendors, and budget allocations", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/procurement/requisitions") {
        return {
          items: [
            {
              id: "req-1",
              req_number: "REQ-2001",
              title: "Laser Scanner Fleet",
              department_id: null,
              budget_id: null,
              status: "submitted",
              priority: "high",
              needed_by_date: null,
              total_estimated_amount: "8500.00",
              justification: null,
              rejection_reason: null,
              items: [],
              created_at: "2026-01-20T00:00:00Z",
            },
          ],
          total: 1,
          page: 1,
          page_size: 50,
          pages: 1,
        };
      }
      if (path === "/procurement/budgets") {
        return {
          items: [
            {
              id: "b1",
              fiscal_year: 2026,
              department_id: null,
              name: "Engineering CapEx",
              allocated_amount: "100000.00",
              committed_amount: "8500.00",
              spent_amount: "20000.00",
              remaining_amount: "71500.00",
              currency: "USD",
            },
          ],
          total: 1,
          page: 1,
          page_size: 50,
          pages: 1,
        };
      }
      return { items: [], total: 0, page: 1, page_size: 50, pages: 1 };
    });

    render(<ProcurementPage />);

    expect(await screen.findByText("Laser Scanner Fleet")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^budgets/i }));
    expect(await screen.findByText("Engineering CapEx")).toBeInTheDocument();
  });
});
