import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, CheckCheck, ExternalLink } from "lucide-react";

import { Badge, Button } from "../ui/primitives";
import { api } from "../../lib/api";
import { formatDateTime, formatStatusLabel } from "../../lib/format";
import type { NotificationItem, PaginatedResponse } from "../../types";

const SEVERITY_TONE = {
  info: "info",
  warning: "warning",
  critical: "danger",
} as const;

export function NotificationPopover() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const loadUnreadCount = useCallback(async () => {
    try {
      const res = await api.get<{ unread_count: number }>("/notifications/unread-count");
      setUnreadCount(res.unread_count);
    } catch {
      // Unread polling should degrade silently when session expires or network blips
    }
  }, []);

  const loadRecent = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<PaginatedResponse<NotificationItem>>("/notifications", {
        page: 1,
        page_size: 8,
      });
      setItems(res.items);
      const unread = res.items.filter((item) => !item.is_read).length;
      if (unread > unreadCount) {
        setUnreadCount(unread);
      }
    } finally {
      setLoading(false);
    }
  }, [unreadCount]);

  useEffect(() => {
    void loadUnreadCount();
  }, [loadUnreadCount]);

  useEffect(() => {
    if (!open) return;
    void loadRecent();
  }, [open, loadRecent]);

  useEffect(() => {
    if (!open) return;
    const handleOutsideClick = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [open]);

  const handleMarkRead = async (note: NotificationItem) => {
    if (!note.is_read) {
      await api.post<NotificationItem>(`/notifications/${note.id}/read`);
      setItems((prev) =>
        prev.map((row) => (row.id === note.id ? { ...row, is_read: true } : row))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    }
  };

  const handleMarkAllRead = async () => {
    await api.post<{ count: number }>("/notifications/read-all");
    setItems((prev) => prev.map((row) => ({ ...row, is_read: true })));
    setUnreadCount(0);
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        aria-label="Open notifications"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="relative rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
      >
        <Bell className="h-5 w-5" />
        {unreadCount > 0 && (
          <span
            data-testid="notification-badge"
            className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white"
          >
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Recent notifications"
          className="absolute right-0 z-40 mt-2 w-80 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl sm:w-96 dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <div>
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Notifications
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {unreadCount} unread alert{unreadCount === 1 ? "" : "s"}
              </p>
            </div>
            {unreadCount > 0 && (
              <Button type="button" size="sm" variant="ghost" onClick={handleMarkAllRead}>
                <CheckCheck className="h-3.5 w-3.5" />
                Mark all read
              </Button>
            )}
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
            {loading ? (
              <p className="px-4 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
                Loading notifications...
              </p>
            ) : items.length === 0 ? (
              <p className="px-4 py-6 text-center text-xs text-slate-500 dark:text-slate-400">
                You are caught up. No recent alerts.
              </p>
            ) : (
              items.map((note) => (
                <button
                  key={note.id}
                  type="button"
                  onClick={() => void handleMarkRead(note)}
                  className={`flex w-full items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                    note.is_read ? "opacity-70" : "bg-indigo-50/30 dark:bg-indigo-950/20"
                  }`}
                >
                  <span
                    className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                      note.is_read ? "bg-transparent" : "bg-indigo-600 dark:bg-indigo-400"
                    }`}
                  />
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-xs font-semibold text-slate-900 dark:text-white">
                        {note.title}
                      </span>
                      <Badge variant={SEVERITY_TONE[note.severity]}>
                        {formatStatusLabel(note.severity)}
                      </Badge>
                    </div>
                    <p className="line-clamp-2 text-xs text-slate-600 dark:text-slate-300">
                      {note.message}
                    </p>
                    <p className="text-[11px] text-slate-400 dark:text-slate-500">
                      {formatDateTime(note.created_at)}
                    </p>
                  </div>
                </button>
              ))
            )}
          </div>

          <div className="border-t border-slate-200 bg-slate-50/70 px-4 py-2.5 dark:border-slate-800 dark:bg-slate-950/40">
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                navigate("/notifications");
              }}
              className="flex w-full items-center justify-center gap-1.5 text-xs font-medium text-indigo-600 hover:text-indigo-700 dark:text-indigo-400 dark:hover:text-indigo-300"
            >
              <span>Open Notification Center</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
