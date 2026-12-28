import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { InspectionsPage } from "../pages/InspectionsPage";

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

describe("InspectionsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "inspector@apex.example.com",
        full_name: "Hannah Brooks",
        role: "inspector",
        job_title: "Auditor",
        is_active: true,
        permissions: ["inspections:read", "inspections:write", "inspections:execute"],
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

  it("renders compliance metrics, templates tab, and opens inspection checklist execution", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/inspections/compliance") {
        return {
          total_inspections: 2,
          completed_inspections: 1,
          passed_count: 1,
          passed_with_findings_count: 0,
          failed_count: 0,
          overdue_count: 0,
          compliance_rate_pct: "100.0",
          open_corrective_actions: 0,
        };
      }
      if (path === "/inspections/templates") {
        return [
          {
            id: "tpl-1",
            name: "Forklift Daily Safety Check",
            code: "FLT-01",
            category_id: null,
            description: null,
            items: [
              {
                id: "item-1",
                order_index: 1,
                prompt: "Horn and backup alarm operational",
                response_type: "pass_fail",
                is_required: true,
                severity_if_failed: "high",
              },
            ],
          },
        ];
      }
      if (path === "/inspections") {
        return {
          items: [
            {
              id: "insp-1",
              inspection_number: "INSP-3001",
              asset_id: "ast-1",
              template_id: "tpl-1",
              inspector_id: null,
              scheduled_date: "2026-01-25",
              due_date: null,
              completed_at: null,
              status: "scheduled",
              outcome: "pending",
              score: null,
              notes: null,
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

    render(<InspectionsPage />);

    expect(await screen.findByText("INSP-3001")).toBeInTheDocument();
    expect(screen.getByText("100.0%")).toBeInTheDocument();

    fireEvent.click(screen.getByText("INSP-3001"));
    expect(await screen.findByText("1. Horn and backup alarm operational")).toBeInTheDocument();
  });
});
