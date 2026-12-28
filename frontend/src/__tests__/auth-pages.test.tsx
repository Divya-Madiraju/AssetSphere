import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import * as AuthContextModule from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";

describe("Auth pages", () => {
  it("submits credentials on LoginPage including quick-fill preset", async () => {
    const login = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: null,
      loading: false,
      login,
      register: vi.fn(),
      logout: vi.fn(),
      refreshProfile: vi.fn(),
      switchOrganization: vi.fn(),
      can: () => false,
    });

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/dashboard" element={<span>Dashboard Home</span>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText("Quick-fill demo role"), {
      target: { value: "admin@apex.example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith("admin@apex.example.com", "AssetSphere#2026");
    });
  });

  it("auto-slugifies organization name and registers workspace on RegisterPage", async () => {
    const register = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      register,
      logout: vi.fn(),
      refreshProfile: vi.fn(),
      switchOrganization: vi.fn(),
      can: () => false,
    });

    render(
      <MemoryRouter initialEntries={["/register"]}>
        <Routes>
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/dashboard" element={<span>Dashboard Home</span>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText("Organization Name"), {
      target: { value: "Vertex Aero Systems" },
    });
    expect(screen.getByLabelText("Tenant Slug")).toHaveValue("vertex-aero-systems");

    fireEvent.change(screen.getByLabelText("Administrator Name"), {
      target: { value: "Jordan Hayes" },
    });
    fireEvent.change(screen.getByLabelText("Administrator Email"), {
      target: { value: "jordan@vertex.example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "StrongPass#2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: /create workspace/i }));

    await waitFor(() => {
      expect(register).toHaveBeenCalledWith({
        organization_name: "Vertex Aero Systems",
        organization_slug: "vertex-aero-systems",
        currency: "USD",
        full_name: "Jordan Hayes",
        email: "jordan@vertex.example.com",
        password: "StrongPass#2026",
      });
    });
  });
});
