import { useCallback, useEffect, useRef, useState } from "react";
import { Download, FileText, Paperclip, Trash2, Upload } from "lucide-react";

import { Alert, EmptyState, Skeleton } from "../ui/feedback";
import { Badge, Button, Card, CardHeader, Select } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatBytes, formatDate, formatStatusLabel } from "../../lib/format";
import type { FileAttachmentItem } from "../../types";

const DEFAULT_CATEGORIES = [
  "document",
  "invoice",
  "warranty",
  "contract",
  "inspection_photo",
  "manual",
];

interface AttachmentManagerProps {
  entityType: string;
  entityId: string;
  canUpload?: boolean;
  canDelete?: boolean;
  defaultCategory?: string;
  categories?: string[];
  title?: string;
  onChanged?: () => void;
}

export function AttachmentManager({
  entityType,
  entityId,
  canUpload = true,
  canDelete = false,
  defaultCategory = "document",
  categories = DEFAULT_CATEGORIES,
  title = "Attachments & Documents",
  onChanged,
}: AttachmentManagerProps) {
  const [files, setFiles] = useState<FileAttachmentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [category, setCategory] = useState(defaultCategory);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadFiles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const items = await api.get<FileAttachmentItem[]>("/files", {
        entity_type: entityType,
        entity_id: entityId,
      });
      setFiles(items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load attachments.");
    } finally {
      setLoading(false);
    }
  }, [entityId, entityType]);

  useEffect(() => {
    void loadFiles();
  }, [loadFiles]);

  const handleUpload = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const formData = new FormData();
      formData.append("entity_type", entityType);
      formData.append("entity_id", entityId);
      formData.append("category", category);
      formData.append("file", selectedFile);

      const created = await api.upload<FileAttachmentItem>("/files", formData);
      setFiles((prev) => [created, ...prev]);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      setNotice(`Uploaded ${created.original_filename}.`);
      onChanged?.();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "File upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDownload = async (item: FileAttachmentItem) => {
    setDownloadingId(item.id);
    setError(null);
    try {
      const { blob } = await api.download(`/files/${item.id}/download`);
      const objectUrl =
        typeof URL.createObjectURL === "function" ? URL.createObjectURL(blob) : "";
      if (objectUrl) {
        const anchor = document.createElement("a");
        anchor.href = objectUrl;
        anchor.download = item.original_filename;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL?.(objectUrl);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Download failed.");
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async (item: FileAttachmentItem) => {
    setDeletingId(item.id);
    setError(null);
    setNotice(null);
    try {
      await api.delete(`/files/${item.id}`);
      setFiles((prev) => prev.filter((row) => row.id !== item.id));
      setNotice(`Removed ${item.original_filename}.`);
      onChanged?.();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed.");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <Card>
      <CardHeader
        title={title}
        subtitle={`${files.length} attached file${files.length === 1 ? "" : "s"}`}
      />
      <div className="space-y-4 p-5">
        {error && <Alert variant="error" message={error} />}
        {notice && <Alert variant="success" message={notice} />}

        {canUpload && (
          <form
            onSubmit={handleUpload}
            className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/40"
          >
            <div className="w-44">
              <Select
                label="Category"
                aria-label="Attachment category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {formatStatusLabel(cat)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="min-w-[200px] flex-1 space-y-1">
              <label
                htmlFor={`file-upload-${entityId}`}
                className="block text-xs font-medium text-slate-700 dark:text-slate-300"
              >
                Document File
              </label>
              <input
                ref={fileInputRef}
                id={`file-upload-${entityId}`}
                type="file"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="block w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-50 dark:text-slate-300 dark:file:border-slate-700 dark:file:bg-slate-800 dark:file:text-slate-200"
              />
            </div>
            <Button type="submit" size="sm" loading={uploading} disabled={!selectedFile}>
              <Upload className="h-3.5 w-3.5" />
              Upload
            </Button>
          </form>
        )}

        {loading ? (
          <div className="space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : files.length === 0 ? (
          <EmptyState
            icon={<Paperclip className="h-5 w-5" />}
            title="No documents attached"
            description="Upload invoices, warranties, manuals, or inspection evidence for audit traceability."
          />
        ) : (
          <ul className="divide-y divide-slate-200 rounded-xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
            {files.map((item) => (
              <li
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="rounded-lg bg-indigo-50 p-2 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-300">
                    <FileText className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate font-medium text-slate-900 dark:text-white">
                      {item.original_filename}
                    </p>
                    <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                      <Badge variant="info">{formatStatusLabel(item.category)}</Badge>
                      <span>{formatBytes(item.size_bytes)}</span>
                      <span>•</span>
                      <span>{formatDate(item.created_at)}</span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    loading={downloadingId === item.id}
                    onClick={() => void handleDownload(item)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download
                  </Button>
                  {canDelete && (
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      aria-label={`Delete ${item.original_filename}`}
                      loading={deletingId === item.id}
                      onClick={() => void handleDelete(item)}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                    </Button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}
