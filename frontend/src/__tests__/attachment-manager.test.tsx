import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AttachmentManager } from "../components/common/AttachmentManager";
import * as apiModule from "../lib/api";

const { api } = apiModule;

vi.mock("../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../lib/api")>("../lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      upload: vi.fn(),
      delete: vi.fn(),
      download: vi.fn(),
    },
  };
});

describe("AttachmentManager", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads attachments, uploads a document, and deletes when allowed", async () => {
    vi.mocked(api.get).mockResolvedValueOnce([
      {
        id: "f1",
        entity_type: "asset",
        entity_id: "asset-1",
        category: "invoice",
        original_filename: "dell-invoice.pdf",
        content_type: "application/pdf",
        size_bytes: 2048,
        created_at: "2026-01-15T10:00:00Z",
      },
    ]);
    vi.mocked(api.upload).mockResolvedValueOnce({
      id: "f2",
      entity_type: "asset",
      entity_id: "asset-1",
      category: "warranty",
      original_filename: "applecare.pdf",
      content_type: "application/pdf",
      size_bytes: 1024,
      created_at: "2026-01-16T10:00:00Z",
    });
    vi.mocked(api.delete).mockResolvedValueOnce({ message: "Deleted" });

    render(<AttachmentManager entityType="asset" entityId="asset-1" canUpload canDelete />);

    expect(await screen.findByText("dell-invoice.pdf")).toBeInTheDocument();

    const fileInput = screen.getByLabelText("Document File") as HTMLInputElement;
    const uploadFile = new File(["pdf-bytes"], "applecare.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [uploadFile] } });
    fireEvent.change(screen.getByLabelText("Attachment category"), {
      target: { value: "warranty" },
    });
    fireEvent.click(screen.getByRole("button", { name: /upload/i }));

    await waitFor(() => {
      expect(api.upload).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText("applecare.pdf")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Delete dell-invoice.pdf" }));
    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith("/files/f1");
    });
    await waitFor(() => {
      expect(screen.queryByText("dell-invoice.pdf")).not.toBeInTheDocument();
    });
  });
});
