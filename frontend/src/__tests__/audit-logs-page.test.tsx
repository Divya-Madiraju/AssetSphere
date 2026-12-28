import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as apiModule from "../lib/api";
import { AuditLogsPage } from "../pages/AuditLogsPage";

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

describe("AuditLogsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads tenant audit logs and opens JSON change inspector on row click", async () => {
    vi.mocked(apiModule.api.get).mockResolvedValueOnce({
      items: [
        {
          id: "log-1",
          actor_email: "assets@apex.example.com",
          action: "asset.transferred",
          entity_type: "asset",
          entity_id: "ast-900",
          summary: "Transferred CNC Router to Austin Plant",
          changes_json: { to_location: "Austin Plant" },
          ip_address: "10.0.0.15",
          request_id: "req-123",
          created_at: "2026-01-22T14:30:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 25,
      pages: 1,
    });

    render(<AuditLogsPage />);

    const summaryCell = await screen.findByText("Transferred CNC Router to Austin Plant");
    fireEvent.click(summaryCell);

    await waitFor(() => {
      expect(screen.getByText(/"to_location": "Austin Plant"/)).toBeInTheDocument();
      expect(screen.getByText("req-123")).toBeInTheDocument();
    });
  });
});
