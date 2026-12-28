import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GoodsReceiptModal } from "../components/procurement/PurchaseOrderModals";
import { CreateRequisitionModal, RequisitionDetailModal } from "../components/procurement/RequisitionModals";
import { BudgetFormModal, VendorFormModal } from "../components/procurement/VendorBudgetModals";
import * as apiModule from "../lib/api";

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

describe("Procurement modals", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiModule.api.get).mockResolvedValue([]);
    vi.mocked(apiModule.api.post).mockResolvedValue({});
  });

  it("creates budgets, approves requisitions, and receives purchase orders", async () => {
    render(
      <div>
        <VendorFormModal open onClose={vi.fn()} onCreated={vi.fn()} />
        <BudgetFormModal open onClose={vi.fn()} departments={[]} currency="USD" onCreated={vi.fn()} />
        <CreateRequisitionModal
          open
          onClose={vi.fn()}
          categories={[]}
          departments={[]}
          budgets={[]}
          onCreated={vi.fn()}
        />
        <RequisitionDetailModal
          open
          onClose={vi.fn()}
          currency="USD"
          canWrite
          canApprove
          onUpdated={vi.fn()}
          requisition={{
            id: "req-1",
            req_number: "REQ-001",
            title: "Server Refresh",
            department_id: null,
            budget_id: null,
            status: "submitted",
            priority: "high",
            needed_by_date: null,
            total_estimated_amount: "4500.00",
            justification: null,
            rejection_reason: null,
            items: [
              {
                id: "ri-1",
                category_id: null,
                item_name: "Rack Server",
                quantity: 1,
                unit_price: "4500.00",
                line_total: "4500.00",
              },
            ],
            created_at: "2026-01-20T00:00:00Z",
          }}
        />
        <GoodsReceiptModal
          open
          onClose={vi.fn()}
          currency="USD"
          locations={[]}
          departments={[]}
          canWrite
          onReceived={vi.fn()}
          po={{
            id: "po-1",
            po_number: "PO-001",
            vendor_id: "v-1",
            requisition_id: "req-1",
            budget_id: null,
            status: "issued",
            order_date: "2026-01-20",
            expected_delivery_date: null,
            total_amount: "4500.00",
            created_at: "2026-01-20T00:00:00Z",
            items: [
              {
                id: "poi-1",
                category_id: null,
                item_name: "Rack Server",
                quantity_ordered: 1,
                quantity_received: 0,
                unit_price: "4500.00",
                line_total: "4500.00",
              },
            ],
          }}
        />
      </div>
    );

    expect(await screen.findByText("REQ-001 — Server Refresh")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /approve requisition/i }));
    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/procurement/requisitions/req-1/decide",
        expect.objectContaining({ decision: "approve" })
      );
    });

    fireEvent.click(screen.getByRole("button", { name: /record goods receipt/i }));
    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/procurement/purchase-orders/po-1/receive",
        expect.objectContaining({ commission_assets: true })
      );
    });
  });
});
