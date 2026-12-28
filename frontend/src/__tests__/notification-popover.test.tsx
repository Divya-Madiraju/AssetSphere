import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NotificationPopover } from "../components/layout/NotificationPopover";
import * as apiModule from "../lib/api";

const { api } = apiModule;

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

describe("NotificationPopover", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("displays unread badge and allows marking all notifications read", async () => {
    vi.mocked(api.get).mockImplementation(async (path: string) => {
      if (path === "/notifications/unread-count") {
        return { unread_count: 2 };
      }
      if (path === "/notifications") {
        return {
          items: [
            {
              id: "n1",
              category: "warranty",
              severity: "warning",
              title: "Warranty expiring soon",
              message: "Laptop AST-1001 warranty expires in 14 days.",
              entity_type: "asset",
              entity_id: "a1",
              is_read: false,
              created_at: "2026-01-20T09:00:00Z",
            },
          ],
          total: 1,
          page: 1,
          page_size: 8,
          pages: 1,
        };
      }
      return {};
    });
    vi.mocked(api.post).mockResolvedValueOnce({ count: 2 });

    render(
      <MemoryRouter>
        <NotificationPopover />
      </MemoryRouter>
    );

    expect(await screen.findByTestId("notification-badge")).toHaveTextContent("2");

    fireEvent.click(screen.getByRole("button", { name: "Open notifications" }));
    expect(await screen.findByText("Warranty expiring soon")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /mark all read/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/notifications/read-all");
      expect(screen.queryByTestId("notification-badge")).not.toBeInTheDocument();
    });
  });
});
