import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "../components/layout/AppShell";
import { ProtectedRoute } from "../components/layout/ProtectedRoute";
import * as AuthContextModule from "../context/AuthContext";
import * as ThemeContextModule from "../context/ThemeContext";
import * as apiModule from "../lib/api";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn().mockResolvedValue({ unread_count: 0 }),
      post: vi.fn(),
    },
  };
});

describe("Layout shell and ProtectedRoute", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiModule.api.get).mockResolvedValue({ unread_count: 0 });
    vi.spyOn(ThemeContextModule, "useTheme").mockReturnValue({
      theme: "light",
      setTheme: vi.fn(),
      toggleTheme: vi.fn(),
    });
  });

  it("filters sidebar items by permission and blocks unauthorized protected routes", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global Manufacturing",
        organization_slug: "apex-manufacturing",
        currency: "USD",
        email: "viewer@apex.example.com",
        full_name: "Noah Bennett",
        role: "viewer",
        job_title: "Operations Analyst",
        is_active: true,
        permissions: ["assets:read", "analytics:read"],
        last_login_at: null,
      },
      loading: false,
      login: vi.fn(),
      register: vi.fn(),
      logout: vi.fn(),
      refreshProfile: vi.fn(),
      switchOrganization: vi.fn(),
      can: (perm: string) => ["assets:read", "analytics:read"].includes(perm),
    });

    render(
      <MemoryRouter initialEntries={["/finance"]}>
        <Routes>
          <Route element={<AppShell />}>
            <Route element={<ProtectedRoute permission="finance:read" />}>
              <Route path="/finance" element={<span>Finance Content</span>} />
            </Route>
          </Route>
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText("Assets Inventory")).toBeInTheDocument();
    expect(screen.queryByText("Depreciation & Finance")).not.toBeInTheDocument();
    expect(screen.getByText("Insufficient permissions")).toBeInTheDocument();
    expect(screen.queryByText("Finance Content")).not.toBeInTheDocument();
  });
});
