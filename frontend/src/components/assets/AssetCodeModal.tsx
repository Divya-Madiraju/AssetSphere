import { useEffect, useState } from "react";
import { Download, Printer, QrCode } from "lucide-react";

import { Alert, Modal, Skeleton } from "../ui/feedback";
import { Button } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";

function svgTextToDataUrl(svgText: string): string {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgText)}`;
}

function triggerSvgDownload(svgText: string, filename: string) {
  const href = svgTextToDataUrl(svgText);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
}

export function AssetCodeModal({
  open,
  onClose,
  assetId,
  assetTag,
  assetName,
  barcodeValue,
  qrPayload,
}: {
  open: boolean;
  onClose: () => void;
  assetId: string;
  assetTag: string;
  assetName: string;
  barcodeValue?: string;
  qrPayload?: string;
}) {
  const [qrSvg, setQrSvg] = useState<string>("");
  const [barcodeSvg, setBarcodeSvg] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !assetId) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      api.download(`/assets/${assetId}/qr`),
      api.download(`/assets/${assetId}/barcode`),
    ])
      .then(([qrRes, barcodeRes]) => {
        if (!cancelled) {
          setQrSvg(qrRes.text);
          setBarcodeSvg(barcodeRes.text);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Failed to load identification labels.");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [assetId, open]);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`Asset Labels — ${assetTag}`}
      subtitle={`${assetName}${barcodeValue ? ` • Barcode: ${barcodeValue}` : ""}`}
      size="lg"
    >
      <div className="space-y-5">
        {error && <Alert variant="error" message={error} />}

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2">
            <Skeleton className="h-56 w-full" />
            <Skeleton className="h-56 w-full" />
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            <div className="flex flex-col items-center justify-between rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-950/60">
              <div className="flex w-full items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <QrCode className="h-4 w-4" />
                  QR Identification
                </span>
                <span>{assetTag}</span>
              </div>
              <div className="my-4 flex min-h-[160px] items-center justify-center rounded-xl bg-white p-3 ring-1 ring-slate-200">
                {qrSvg && (
                  <img
                    src={svgTextToDataUrl(qrSvg)}
                    alt={`QR code for ${assetTag}`}
                    className="h-36 w-36 object-contain"
                  />
                )}
              </div>
              <div className="w-full space-y-2 text-center">
                {qrPayload && (
                  <p className="truncate font-mono text-[11px] text-slate-500 dark:text-slate-400">
                    {qrPayload}
                  </p>
                )}
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  className="w-full"
                  disabled={!qrSvg}
                  onClick={() => triggerSvgDownload(qrSvg, `${assetTag}-qr.svg`)}
                >
                  <Download className="h-3.5 w-3.5" />
                  Download QR SVG
                </Button>
              </div>
            </div>

            <div className="flex flex-col items-center justify-between rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-950/60">
              <div className="flex w-full items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                <span>Code128 Barcode</span>
                <span>{barcodeValue || assetTag}</span>
              </div>
              <div className="my-4 flex min-h-[160px] w-full items-center justify-center rounded-xl bg-white p-4 ring-1 ring-slate-200">
                {barcodeSvg && (
                  <img
                    src={svgTextToDataUrl(barcodeSvg)}
                    alt={`Code128 barcode for ${assetTag}`}
                    className="max-h-32 w-full object-contain"
                  />
                )}
              </div>
              <div className="w-full space-y-2 text-center">
                <p className="truncate text-xs text-slate-500 dark:text-slate-400">{assetName}</p>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  className="w-full"
                  disabled={!barcodeSvg}
                  onClick={() => triggerSvgDownload(barcodeSvg, `${assetTag}-barcode.svg`)}
                >
                  <Download className="h-3.5 w-3.5" />
                  Download Barcode SVG
                </Button>
              </div>
            </div>
          </div>
        )}

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4 dark:border-slate-800">
          <Button type="button" variant="secondary" onClick={() => window.print()}>
            <Printer className="h-4 w-4" />
            Print Label Sheet
          </Button>
          <Button type="button" onClick={onClose}>
            Done
          </Button>
        </div>
      </div>
    </Modal>
  );
}
