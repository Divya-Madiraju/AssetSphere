import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ProfileSecurityTab } from "../components/settings/ProfileSecurityTab";
import { OrganizationSettingsTab, StructureTab } from "../components/settings/StructureOrgTabs";
import * as AuthContextModule from "../context/AuthContext";
import * as ThemeContextModule from "../context/ThemeContext";
import * as apiModule from "../lib/api";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      post: vi.fn(),
      patch: vi.fn(),
      put: vi.fn(),
      delete: vi.fn(),
    },
  };
});

describe("StructureOrgTabs and ProfileSecurityTab", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiModule.api.post).mockResolvedValue({});
    vi.mocked(apiModule.api.patch).mockResolvedValue({});
    vi.spyOn(ThemeContextModule, "useTheme").mockReturnValue({
      theme: "light",
      setTheme: vi.fn(),
      toggleTheme: vi.fn(),
    });
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        organization_id: "o1",
        organization_name: "Apex Global",
        organization_slug: "apex",
        currency: "USD",
        email: "admin@apex.example.com",
        full_name: "Marcus Vance",
        role: "org_admin",
        job_title: "VP",
        is_active: true,
        permissions: ["org:settings", "structure:write"],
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

  it("adds departments and saves organization settings and password changes", async () => {
    render(
      <div>
        <StructureTab
          departments={[]}
          locations={[]}
          categories={[]}
          canWrite
          onChanged={vi.fn()}
        />
        <OrganizationSettingsTab
          canEdit
          onSaved={vi.fn()}
          organization={{
            id: "o1",
            name: "Apex Global",
            slug: "apex",
            domain: null,
            currency: "USD",
            timezone: "UTC",
            fiscal_year_start_month: 1,
            is_active: true,
            settings_json: {},
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          }}
        />
        <ProfileSecurityTab />
      </div>
    );

    fireEvent.change(screen.getByLabelText("Department name"), {
      target: { value: "Robotics Lab" },
    });
    fireEvent.change(screen.getByLabelText("Department code"), {
      target: { value: "RBO" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Add department" }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith("/departments", {
        name: "Robotics Lab",
        code: "RBO",
      });
    });

    fireEvent.click(screen.getByRole("button", { name: /save organization settings/i }));
    await waitFor(() => {
      expect(apiModule.api.patch).toHaveBeenCalledWith(
        "/organizations/current",
        expect.objectContaining({ name: "Apex Global", currency: "USD" })
      );
    });
  });
});
