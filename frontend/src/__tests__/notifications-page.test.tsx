import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as apiModule from "../lib/api";
import { NotificationsPage } from "../pages/NotificationsPage";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
    },
  };
});

describe("NotificationsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads alerts, filters unread items, and marks individual alerts read", async () => {
    vi.mocked(apiModule.api.get).mockResolvedValue({
      items: [
        {
          id: "n1",
          category: "maintenance",
          severity: "critical",
          title: "CNC Machine PM Overdue",
          message: "Preventive maintenance schedule due for AST-1004.",
          entity_type: "work_order",
          entity_id: "wo-1",
          is_read: false,
          created_at: "2026-01-20T12:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
      pages: 1,
    });
    vi.mocked(apiModule.api.post).mockResolvedValueOnce({ id: "n1", is_read: true });

    render(<NotificationsPage />);

    expect(await screen.findByText("CNC Machine PM Overdue")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /mark read/i }));
    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith("/notifications/n1/read");
    });

    fireEvent.click(screen.getByLabelText("Unread only"));
    await waitFor(() => {
      expect(apiModule.api.get).toHaveBeenCalledWith("/notifications", {
        page: 1,
        page_size: 20,
        unread_only: true,
        category: undefined,
      });
    });
  });
});
