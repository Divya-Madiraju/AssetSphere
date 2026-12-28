import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as apiModule from "../lib/api";
import { AssetDetailPage } from "../pages/AssetDetailPage";
import { AssetsPage } from "../pages/AssetsPage";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
      download: vi.fn(),
    },
  };
});

describe("AssetsPage and AssetDetailPage", () => {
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
        permissions: ["assets:read", "assets:write", "assets:transfer", "structure:read"],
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

  it("renders AssetsPage inventory rows and AssetDetailPage timeline", async () => {
    const sampleAsset = {
      id: "ast-1",
      organization_id: "o1",
      asset_tag: "AST-1001",
      serial_number: "SN-555",
      name: "Haas VF-2 CNC Mill",
      description: "5-axis milling center",
      category_id: "cat-1",
      department_id: "dept-1",
      location_id: "loc-1",
      custodian_user_id: null,
      status: "in_stock",
      condition: "good",
      manufacturer: "Haas",
      model_name: "VF-2",
      purchase_date: "2025-01-10",
      in_service_date: "2025-01-15",
      purchase_cost: "75000.00",
      salvage_value: "5000.00",
      useful_life_months: 120,
      depreciation_method: "straight_line",
      declining_factor: "2.00",
      accumulated_depreciation: "5000.00",
      current_book_value: "70000.00",
      vendor_id: null,
      purchase_order_id: null,
      qr_payload: "assetsphere://asset/ast-1",
      barcode_value: "AST-1001",
      disposed_at: null,
      disposal_method: null,
      disposal_proceeds: null,
      created_at: "2025-01-10T00:00:00Z",
      updated_at: "2026-01-10T00:00:00Z",
    };

    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/assets") {
        return { items: [sampleAsset], total: 1, page: 1, page_size: 20, pages: 1 };
      }
      if (path === "/assets/ast-1") return sampleAsset;
      if (path === "/assets/ast-1/timeline") {
        return {
          events: [
            {
              id: "ev-1",
              asset_id: "ast-1",
              event_type: "commissioned",
              title: "Asset registered into inventory",
              description: "Commissioned on Austin Plant floor",
              details_json: {},
              occurred_at: "2025-01-10T09:00:00Z",
            },
          ],
          assignments: [],
          transfers: [],
        };
      }
      return { items: [], total: 0, page: 1, page_size: 100, pages: 1 };
    });

    const { unmount } = render(
      <MemoryRouter>
        <AssetsPage />
      </MemoryRouter>
    );
    expect(await screen.findByText("Haas VF-2 CNC Mill")).toBeInTheDocument();
    expect(screen.getByText("$70,000.00")).toBeInTheDocument();
    unmount();

    render(
      <MemoryRouter initialEntries={["/assets/ast-1"]}>
        <Routes>
          <Route path="/assets/:id" element={<AssetDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("Haas VF-2 CNC Mill")).toBeInTheDocument();
    expect(screen.getByText("Asset registered into inventory")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /check out/i })).toBeInTheDocument();
  });
});
