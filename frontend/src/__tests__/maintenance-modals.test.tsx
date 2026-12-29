import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ScheduleModal } from "../components/maintenance/ScheduleModal";
import { CreateWorkOrderModal, WorkOrderDetailModal } from "../components/maintenance/WorkOrderModals";
import * as apiModule from "../lib/api";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
    },
  };
});

describe("Maintenance modals", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("creates schedules, logs service updates, and completes work orders", async () => {
    vi.mocked(apiModule.api.get).mockResolvedValue([]);
    vi.mocked(apiModule.api.post).mockResolvedValue({});

    const assets = [
      {
        id: "ast-1",
        asset_tag: "AST-101",
        name: "Generator",
      } as never,
    ];

    render(
      <div>
        <CreateWorkOrderModal
          open
          onClose={vi.fn()}
          assets={assets}
          technicians={[]}
          onCreated={vi.fn()}
        />
        <ScheduleModal
          open
          onClose={vi.fn()}
          assets={assets}
          technicians={[]}
          onCreated={vi.fn()}
        />
        <WorkOrderDetailModal
          open
          onClose={vi.fn()}
          currency="USD"
          canWrite
          canComplete
          onUpdated={vi.fn()}
          workOrder={{
            id: "wo-1",
            work_order_number: "WO-1001",
            asset_id: "ast-1",
            schedule_id: null,
            title: "Oil Filter Change",
            description: null,
            maintenance_type: "preventive",
            priority: "high",
            status: "open",
            assigned_technician_id: null,
            scheduled_date: null,
            due_date: null,
            started_at: null,
            completed_at: null,
            downtime_hours: "0",
            labor_cost: "0",
            parts_cost: "0",
            total_cost: "0",
            resolution_notes: null,
            created_at: "2026-01-20T00:00:00Z",
          }}
        />
      </div>
    );

    expect(await screen.findByText("WO-1001 — Oil Filter Change")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Schedule Title"), {
      target: { value: "Quarterly PM" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save schedule/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/maintenance/schedules",
        expect.objectContaining({ title: "Quarterly PM" })
      );
    });

    fireEvent.change(screen.getByLabelText("Resolution Summary"), {
      target: { value: "Replaced oil filter and pressure tested" },
    });
    fireEvent.click(screen.getByRole("button", { name: /complete work order/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/maintenance/work-orders/wo-1/complete",
        expect.objectContaining({
          resolution_notes: "Replaced oil filter and pressure tested",
        })
      );
    });
  });

  it("preserves user-typed work order fields when asset lookups load asynchronously", () => {
    const { rerender } = render(
      <CreateWorkOrderModal open onClose={vi.fn()} assets={[]} technicians={[]} onCreated={vi.fn()} />
    );

    const input = screen.getByLabelText("Work Order Title") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "Keep this title" } });

    rerender(
      <CreateWorkOrderModal
        open
        onClose={vi.fn()}
        assets={[{ id: "ast-9", asset_tag: "AST-9", name: "Pump" } as never]}
        technicians={[]}
        onCreated={vi.fn()}
      />
    );

    expect(screen.getByLabelText("Work Order Title")).toHaveValue("Keep this title");
  });
});
