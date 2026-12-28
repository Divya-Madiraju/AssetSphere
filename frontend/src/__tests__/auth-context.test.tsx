import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { AuthProvider, useAuth } from "../context/AuthContext";
import { clearAuthTokens, getAccessToken } from "../lib/api";

function AuthHarness() {
  const { user, login, logout, can } = useAuth();
  return (
    <div>
      <span data-testid="email">{user?.email ?? "signed-out"}</span>
      <span data-testid="can-write">{String(can("assets:write"))}</span>
      <button type="button" onClick={() => void login("admin@apex.example.com", "Secret123!")}>
        Sign In
      </button>
      <button type="button" onClick={() => void logout()}>
        Sign Out
      </button>
    </div>
  );
}

describe("AuthContext", () => {
  beforeEach(() => {
    clearAuthTokens();
    vi.restoreAllMocks();
  });

  it("handles login, permission checks, and logout token cleanup", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            tokens: { access_token: "acc-1", refresh_token: "ref-1", token_type: "bearer", expires_in: 900 },
            user: {
              id: "u1",
              organization_id: "o1",
              organization_name: "Apex",
              organization_slug: "apex",
              currency: "USD",
              email: "admin@apex.example.com",
              full_name: "Marcus",
              role: "org_admin",
              job_title: null,
              is_active: true,
              permissions: ["assets:read", "assets:write"],
              last_login_at: null,
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ message: "Logged out" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );

    vi.stubGlobal("fetch", fetchMock);

    render(
      <AuthProvider>
        <AuthHarness />
      </AuthProvider>
    );

    expect(screen.getByTestId("email")).toHaveTextContent("signed-out");
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Sign In" }));
    });

    await waitFor(() => {
      expect(screen.getByTestId("email")).toHaveTextContent("admin@apex.example.com");
    });
    expect(screen.getByTestId("can-write")).toHaveTextContent("true");
    expect(getAccessToken()).toBe("acc-1");

    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Sign Out" }));
    });
    await waitFor(() => {
      expect(screen.getByTestId("email")).toHaveTextContent("signed-out");
    });
    expect(getAccessToken()).toBeNull();
  });
});
