import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ExecuteInspectionModal } from "../components/inspections/InspectionModals";
import { ClaimFormModal, WarrantyFormModal } from "../components/warranties/WarrantyModals";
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

describe("Warranty and Inspection modals", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiModule.api.post).mockResolvedValue({});
  });

  it("registers warranties and executes digital inspection checklists", async () => {
    const assets = [{ id: "ast-1", asset_tag: "AST-101", name: "Robot Arm" } as never];

    render(
      <div>
        <WarrantyFormModal open onClose={vi.fn()} assets={assets} vendors={[]} onCreated={vi.fn()} />
        <ClaimFormModal open onClose={vi.fn()} warranties={[]} onCreated={vi.fn()} />
        <ExecuteInspectionModal
          open
          onClose={vi.fn()}
          onExecuted={vi.fn()}
          inspection={{
            id: "insp-1",
            inspection_number: "INSP-001",
            asset_id: "ast-1",
            template_id: "tpl-1",
            inspector_id: null,
            scheduled_date: "2026-01-20",
            due_date: null,
            completed_at: null,
            status: "scheduled",
            outcome: "pending",
            score: null,
            notes: null,
          }}
          template={{
            id: "tpl-1",
            name: "Annual Safety Audit",
            code: "SAFE-01",
            category_id: null,
            description: null,
            items: [
              {
                id: "item-1",
                order_index: 1,
                prompt: "Emergency stop responds cleanly",
                response_type: "pass_fail",
                is_required: true,
                severity_if_failed: "critical",
              },
            ],
          }}
        />
      </div>
    );

    fireEvent.change(screen.getByLabelText("Warranty Provider"), {
      target: { value: "Fanuc Care" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save warranty/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/warranties",
        expect.objectContaining({ provider_name: "Fanuc Care" })
      );
    });

    fireEvent.click(screen.getByRole("button", { name: /^fail$/i }));
    fireEvent.click(screen.getByRole("button", { name: /submit inspection results/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/inspections/insp-1/execute",
        expect.objectContaining({
          create_work_order_on_failure: true,
          results: [expect.objectContaining({ template_item_id: "item-1", passed: false })],
        })
      );
    });
  });
});
