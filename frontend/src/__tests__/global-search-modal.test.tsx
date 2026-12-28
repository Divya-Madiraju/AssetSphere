import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GlobalSearchModal } from "../components/layout/GlobalSearchModal";
import * as apiModule from "../lib/api";

const { api } = apiModule;

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
    },
  };
});

describe("GlobalSearchModal", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("queries the search API and navigates to the selected result route", async () => {
    vi.mocked(api.get).mockResolvedValueOnce({
      query: "AST-1001",
      total: 1,
      results: [
        {
          entity_type: "asset",
          entity_id: "asset-1001",
          title: "AST-1001 — ThinkPad X1 Carbon",
          subtitle: "Laptops • Assigned",
          route: "/assets/asset-1001",
        },
      ],
    });
    const onClose = vi.fn();

    render(
      <MemoryRouter initialEntries={["/"]}>
        <GlobalSearchModal open onClose={onClose} />
        <Routes>
          <Route path="/" element={<span>Home</span>} />
          <Route path="/assets/:id" element={<span>Asset Detail View</span>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText("Global search query"), {
      target: { value: "AST-1001" },
    });

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/search", { q: "AST-1001", limit: 15 });
    });

    const resultButton = await screen.findByText("AST-1001 — ThinkPad X1 Carbon");
    fireEvent.click(resultButton);

    await waitFor(() => {
      expect(screen.getByText("Asset Detail View")).toBeInTheDocument();
      expect(onClose).toHaveBeenCalled();
    });
  });
});
