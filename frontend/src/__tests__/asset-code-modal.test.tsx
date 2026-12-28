import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AssetCodeModal } from "../components/assets/AssetCodeModal";
import * as apiModule from "../lib/api";

const { api } = apiModule;

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      download: vi.fn(),
    },
  };
});

describe("AssetCodeModal", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads and renders SVG QR code and Code128 barcode previews", async () => {
    const svgMock = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"></svg>';
    vi.mocked(api.download).mockResolvedValue({
      blob: new Blob([svgMock], { type: "image/svg+xml" }),
      text: svgMock,
      contentType: "image/svg+xml",
    });

    render(
      <AssetCodeModal
        open
        onClose={vi.fn()}
        assetId="asset-1"
        assetTag="AST-1001"
        assetName="MacBook Pro 16"
        barcodeValue="BC-AST-1001"
        qrPayload="assetsphere://asset/asset-1"
      />
    );

    await waitFor(() => {
      expect(api.download).toHaveBeenCalledWith("/assets/asset-1/qr");
      expect(api.download).toHaveBeenCalledWith("/assets/asset-1/barcode");
    });

    expect(await screen.findByAltText("QR code for AST-1001")).toBeInTheDocument();
    expect(await screen.findByAltText("Code128 barcode for AST-1001")).toBeInTheDocument();
  });
});
