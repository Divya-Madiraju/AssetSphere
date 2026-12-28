import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { UsersRolesTab } from "../components/settings/UsersRolesTab";
import * as apiModule from "../lib/api";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      post: vi.fn(),
      patch: vi.fn(),
    },
  };
});

describe("UsersRolesTab", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiModule.api.post).mockResolvedValue({});
    vi.mocked(apiModule.api.patch).mockResolvedValue({});
  });

  it("creates users and updates RBAC role assignments", async () => {
    const onChanged = vi.fn();
    render(
      <UsersRolesTab
        canManageUsers
        onChanged={onChanged}
        roles={[
          {
            role: "asset_manager",
            label: "Asset Manager",
            description: "Full asset custody",
            permissions: ["assets:read", "assets:write"],
          },
          {
            role: "viewer",
            label: "Viewer",
            description: "Read-only observer",
            permissions: ["assets:read"],
          },
        ]}
        users={[
          {
            id: "u1",
            organization_id: "o1",
            email: "noah@apex.example.com",
            full_name: "Noah Bennett",
            role: "viewer",
            job_title: "Analyst",
            phone: null,
            is_active: true,
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          },
        ]}
      />
    );

    expect(screen.getByText("Noah Bennett")).toBeInTheDocument();
    expect(screen.getByText("2 perms")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Role for noah@apex.example.com"), {
      target: { value: "asset_manager" },
    });

    await waitFor(() => {
      expect(apiModule.api.patch).toHaveBeenCalledWith("/users/u1", { role: "asset_manager" });
    });

    fireEvent.click(screen.getByRole("button", { name: /provision user/i }));
    fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Aria Lin" } });
    fireEvent.change(screen.getByLabelText("Work Email"), {
      target: { value: "aria@apex.example.com" },
    });
    fireEvent.change(screen.getByLabelText("Temporary Password"), {
      target: { value: "TempPass#2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: /create user/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/users",
        expect.objectContaining({ email: "aria@apex.example.com" })
      );
    });
  });
});
