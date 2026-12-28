import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { WarrantiesPage } from "../pages/WarrantiesPage";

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

describe("WarrantiesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "assets@apex.example.com",
        full_name: "Elena Rostova",
        role: "asset_manager",
        job_title: "Head of Asset Ops",
        is_active: true,
        permissions: ["warranties:read", "warranties:write"],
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

  it("displays warranty summary, active policies, and contract renewal view", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/warranties/summary") {
        return {
          total_warranties: 3,
          active_warranties: 2,
          expiring_soon_warranties: 1,
          expired_warranties: 0,
          total_contracts: 1,
          expiring_soon_contracts: 0,
          open_claims: 1,
          total_recovered_amount: "950.00",
        };
      }
      if (path === "/warranties") {
        return {
          items: [
            {
              id: "w1",
              asset_id: "ast-1",
              vendor_id: null,
              provider_name: "Dell ProSupport",
              warranty_type: "manufacturer",
              policy_number: "POL-100",
              start_date: "2025-01-01",
              end_date: "2027-01-01",
              status: "active",
              coverage_details: null,
            },
          ],
          total: 1,
          page: 1,
          page_size: 50,
          pages: 1,
        };
      }
      if (path === "/warranties/contracts") {
        return {
          items: [
            {
              id: "c1",
              contract_number: "CON-101",
              vendor_id: "v1",
              title: "Annual CNC Maintenance SLA",
              contract_type: "sla",
              start_date: "2025-01-01",
              end_date: "2026-12-31",
              annual_value: "6000.00",
              auto_renew: true,
              renewal_notice_days: 30,
              status: "active",
              terms_summary: null,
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

    render(<WarrantiesPage />);

    expect(await screen.findByText("Dell ProSupport")).toBeInTheDocument();
    expect(screen.getByText("$950.00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^vendor contracts/i }));
    expect(await screen.findByText("Annual CNC Maintenance SLA")).toBeInTheDocument();
  });
});
