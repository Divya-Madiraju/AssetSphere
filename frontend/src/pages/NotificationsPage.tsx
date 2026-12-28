import { useCallback, useEffect, useState } from "react";
import { Bell, Check, CheckCheck } from "lucide-react";

import { Alert, EmptyState, Skeleton } from "../components/ui/feedback";
import { Badge, Button, Card, CardHeader, Select } from "../components/ui/primitives";
import { ApiError, api } from "../lib/api";
import { formatDateTime, formatStatusLabel } from "../lib/format";
import type { NotificationItem, PaginatedResponse } from "../types";

const SEVERITY_TONE = {
  info: "info",
  warning: "warning",
  critical: "danger",
} as const;

export function NotificationsPage() {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [markingAll, setMarkingAll] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<NotificationItem>>("/notifications", {
        page,
        page_size: 20,
        unread_only: unreadOnly,
        category: category || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load notifications.");
    } finally {
      setLoading(false);
    }
  }, [category, page, unreadOnly]);

  useEffect(() => {
    void loadNotifications();
  }, [loadNotifications]);

  const handleMarkRead = async (item: NotificationItem) => {
    setBusyId(item.id);
    setError(null);
    try {
      await api.post<NotificationItem>(`/notifications/${item.id}/read`);
      setItems((prev) =>
        prev.map((row) => (row.id === item.id ? { ...row, is_read: true } : row))
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not mark notification read.");
    } finally {
      setBusyId(null);
    }
  };

  const handleMarkAllRead = async () => {
    setMarkingAll(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.post<{ count: number }>("/notifications/read-all");
      setNotice(`Marked ${res.count} notification${res.count === 1 ? "" : "s"} as read.`);
      await loadNotifications();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to mark all read.");
    } finally {
      setMarkingAll(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Notification Center
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Maintenance reminders, warranty expiration warnings, and approval alerts
          </p>
        </div>
        <Button type="button" loading={markingAll} onClick={() => void handleMarkAllRead()}>
          <CheckCheck className="h-4 w-4" />
          Mark All Read
        </Button>
      </div>

      {error && <Alert variant="error" message={error} />}
      {notice && <Alert variant="success" message={notice} />}

      <Card>
        <CardHeader
          title="Alert Stream"
          subtitle={`${total} matching notification${total === 1 ? "" : "s"}`}
          action={
            <div className="flex flex-wrap items-center gap-3">
              <div className="w-44">
                <Select
                  aria-label="Filter notification category"
                  value={category}
                  onChange={(e) => {
                    setCategory(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All Categories</option>
                  <option value="maintenance">Maintenance</option>
                  <option value="warranty">Warranty & Contracts</option>
                  <option value="procurement">Procurement</option>
                  <option value="inspection">Inspections</option>
                  <option value="asset">Asset Lifecycle</option>
                </Select>
              </div>
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={unreadOnly}
                  onChange={(e) => {
                    setUnreadOnly(e.target.checked);
                    setPage(1);
                  }}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                Unread only
              </label>
            </div>
          }
        />

        <div className="p-5">
          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : items.length === 0 ? (
            <EmptyState
              icon={<Bell className="h-5 w-5" />}
              title="No notifications match filters"
              description="Try clearing the category or unread filter to inspect earlier alerts."
            />
          ) : (
            <ul className="divide-y divide-slate-200 rounded-xl border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
              {items.map((item) => (
                <li
                  key={item.id}
                  className={`flex flex-wrap items-start justify-between gap-4 px-4 py-4 ${
                    item.is_read ? "opacity-75" : "bg-indigo-50/30 dark:bg-indigo-950/20"
                  }`}
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={SEVERITY_TONE[item.severity]}>
                        {formatStatusLabel(item.severity)}
                      </Badge>
                      <Badge variant="default">{formatStatusLabel(item.category)}</Badge>
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                        {item.title}
                      </h3>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-300">{item.message}</p>
                    <p className="text-xs text-slate-400 dark:text-slate-500">
                      {formatDateTime(item.created_at)}
                    </p>
                  </div>
                  {!item.is_read && (
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      loading={busyId === item.id}
                      onClick={() => void handleMarkRead(item)}
                    >
                      <Check className="h-3.5 w-3.5" />
                      Mark Read
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          )}

          {pages > 1 && (
            <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
              <span>
                Page {page} of {pages}
              </span>
              <div className="flex gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={page >= pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
