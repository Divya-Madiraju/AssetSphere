import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AssetScheduleModal, RunDepreciationModal } from "../components/finance/DepreciationModals";
import { DisposalCalculatorModal } from "../components/finance/DisposalCalculatorModal";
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

describe("Finance modals", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("runs depreciation batches and calculates disposal gain/loss", async () => {
    vi.mocked(apiModule.api.get).mockImplementation(async (path: string) => {
      if (path.includes("/schedule")) {
        return [
          {
            period_index: 1,
            period_date: "2026-01-01",
            opening_book_value: "12000.00",
            depreciation_expense: "200.00",
            accumulated_depreciation: "200.00",
            closing_book_value: "11800.00",
            is_posted: true,
          },
        ];
      }
      if (path.includes("/disposal-preview")) {
        return {
          asset_id: "ast-1",
          asset_tag: "AST-101",
          acquisition_cost: "12000.00",
          accumulated_depreciation: "2000.00",
          net_book_value: "10000.00",
          disposal_proceeds: "11500.00",
          gain_or_loss: "1500.00",
        };
      }
      return [];
    });
    vi.mocked(apiModule.api.post).mockResolvedValue({
      assets_processed: 4,
      entries_posted: 4,
      total_expense_posted: "800.00",
    });

    const asset = {
      id: "ast-1",
      asset_tag: "AST-101",
      name: "Industrial Compressor",
      status: "in_stock",
      useful_life_months: 60,
      depreciation_method: "straight_line",
      current_book_value: "10000.00",
    } as never;

    render(
      <div>
        <RunDepreciationModal open onClose={vi.fn()} currency="USD" onCompleted={vi.fn()} />
        <AssetScheduleModal open onClose={vi.fn()} asset={asset} currency="USD" />
        <DisposalCalculatorModal
          open
          onClose={vi.fn()}
          assets={[asset]}
          currency="USD"
          onDisposed={vi.fn()}
        />
      </div>
    );

    expect(await screen.findByText("$1,500.00")).toBeInTheDocument();
    expect(screen.getByText("$11,800.00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /post depreciation/i }));
    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/finance/depreciation-runs",
        expect.objectContaining({ through_date: expect.any(String) })
      );
    });
  });
});
