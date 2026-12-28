import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Search } from "lucide-react";

import { Alert, EmptyState, Modal, Skeleton } from "../ui/feedback";
import { Badge, Input } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatStatusLabel } from "../../lib/format";
import type { SearchHit } from "../../types";

interface GlobalSearchResponse {
  query: string;
  total: number;
  results: SearchHit[];
}

export function GlobalSearchModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchHit[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setQuery("");
      setResults([]);
      setError(null);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      setLoading(false);
      return;
    }

    let cancelled = false;
    const timer = window.setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get<GlobalSearchResponse>("/search", {
          q: trimmed,
          limit: 15,
        });
        if (!cancelled) {
          setResults(res.results);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Search failed.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }, 200);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [open, query]);

  const handleSelect = (hit: SearchHit) => {
    navigate(hit.route);
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Global Search"
      subtitle="Search tenant assets, maintenance work orders, vendors, POs, and sites"
      size="lg"
    >
      <div className="space-y-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <Input
            autoFocus
            aria-label="Global search query"
            placeholder="Type at least 2 characters (e.g. AST-1001, ThinkPad, Dell)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="pl-9"
          />
        </div>

        {error && <Alert variant="error" message={error} />}

        {query.trim().length < 2 ? (
          <EmptyState
            icon={<Search className="h-5 w-5" />}
            title="Search across AssetSphere"
            description="Enter an asset tag, serial number, work order number, vendor code, or location."
          />
        ) : loading ? (
          <div className="space-y-2">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : results.length === 0 ? (
          <EmptyState
            icon={<Search className="h-5 w-5" />}
            title="No matching records"
            description={`No tenant records matched "${query.trim()}".`}
          />
        ) : (
          <ul className="divide-y divide-slate-200 rounded-xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
            {results.map((hit) => (
              <li key={`${hit.entity_type}-${hit.entity_id}`}>
                <button
                  type="button"
                  onClick={() => handleSelect(hit)}
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/70"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <Badge variant="info">{formatStatusLabel(hit.entity_type)}</Badge>
                      <span className="truncate text-sm font-medium text-slate-900 dark:text-white">
                        {hit.title}
                      </span>
                    </div>
                    <p className="mt-0.5 truncate text-xs text-slate-500 dark:text-slate-400">
                      {hit.subtitle}
                    </p>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-slate-400" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Modal>
  );
}
