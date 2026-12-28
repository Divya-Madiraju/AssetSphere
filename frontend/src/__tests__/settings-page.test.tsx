import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import * as ThemeContextModule from "../context/ThemeContext";
import * as apiModule from "../lib/api";
import { SettingsPage } from "../pages/SettingsPage";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
      put: vi.fn(),
      delete: vi.fn(),
    },
  };
});

describe("SettingsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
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
        permissions: ["users:read", "users:manage", "structure:read", "structure:write", "org:settings"],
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

  it("switches across Profile, Users & RBAC, and Structure tabs", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path === "/organizations/current") {
        return {
          id: "o1",
          name: "Apex Global Manufacturing",
          slug: "apex-manufacturing",
          domain: null,
          currency: "USD",
          timezone: "UTC",
          fiscal_year_start_month: 1,
          is_active: true,
          settings_json: {},
          created_at: "2026-01-01T00:00:00Z",
          updated_at: "2026-01-01T00:00:00Z",
        };
      }
      if (path === "/auth/roles") return [];
      return { items: [], total: 0, page: 1, page_size: 100, pages: 1 };
    });

    render(<SettingsPage />);

    expect(await screen.findByText("Change Account Password")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /users & rbac/i }));
    expect(await screen.findByText("RBAC Role Permission Matrix")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /organization structure/i }));
    expect(await screen.findByText("Asset Categories")).toBeInTheDocument();
  });
});
