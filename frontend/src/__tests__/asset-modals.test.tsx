import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AssetFormModal } from "../components/assets/AssetFormModal";
import { BulkImportModal } from "../components/assets/BulkImportModal";
import * as apiModule from "../lib/api";

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      post: vi.fn(),
      patch: vi.fn(),
      upload: vi.fn(),
    },
  };
});

describe("Asset modals", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("registers a new asset via AssetFormModal and uploads CSV via BulkImportModal", async () => {
    vi.mocked(apiModule.api.post).mockResolvedValueOnce({
      id: "ast-1",
      asset_tag: "AST-2045",
      name: "Precision Lathe",
    });
    vi.mocked(apiModule.api.upload).mockResolvedValueOnce({
      created_count: 2,
      skipped_count: 0,
      created_tags: ["AST-1", "AST-2"],
      errors: [],
    });

    const onSaved = vi.fn();
    const onImported = vi.fn();

    render(
      <div>
        <AssetFormModal
          open
          onClose={vi.fn()}
          categories={[]}
          departments={[]}
          locations={[]}
          onSaved={onSaved}
        />
        <BulkImportModal open onClose={vi.fn()} onImported={onImported} />
      </div>
    );

    fireEvent.change(screen.getByLabelText("Asset Name"), {
      target: { value: "Precision Lathe" },
    });
    fireEvent.click(screen.getByRole("button", { name: /register asset/i }));

    await waitFor(() => {
      expect(apiModule.api.post).toHaveBeenCalledWith(
        "/assets",
        expect.objectContaining({ name: "Precision Lathe" })
      );
      expect(onSaved).toHaveBeenCalled();
    });

    const csvFile = new File(["asset_tag,name\nAST-1,Laptop\n"], "assets.csv", {
      type: "text/csv",
    });
    fireEvent.change(screen.getByLabelText("CSV File"), { target: { files: [csvFile] } });
    fireEvent.click(screen.getByRole("button", { name: /run import/i }));

    await waitFor(() => {
      expect(apiModule.api.upload).toHaveBeenCalledTimes(1);
      expect(onImported).toHaveBeenCalled();
    });
  });
});
