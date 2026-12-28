import { History } from "lucide-react";

import { EmptyState } from "../ui/feedback";
import { Badge } from "../ui/primitives";
import { formatDateTime, formatStatusLabel } from "../../lib/format";
import type { AssetLifecycleEvent } from "../../types";

export function LifecycleTimeline({ events }: { events: AssetLifecycleEvent[] }) {
  if (events.length === 0) {
    return (
      <EmptyState
        icon={<History className="h-5 w-5" />}
        title="No lifecycle events recorded"
        description="Commissioning, check-outs, transfers, maintenance, and retirement appear chronologically."
      />
    );
  }

  return (
    <ol className="relative space-y-5 border-l-2 border-slate-200 pl-6 dark:border-slate-800">
      {events.map((event) => (
        <li key={event.id} className="relative">
          <span className="absolute -left-[31px] top-1 flex h-4 w-4 items-center justify-center rounded-full border-2 border-indigo-600 bg-white dark:bg-slate-900" />
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-950/60">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge variant="info">{formatStatusLabel(event.event_type)}</Badge>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
                  {event.title}
                </h4>
              </div>
              <time className="text-xs text-slate-400">{formatDateTime(event.occurred_at)}</time>
            </div>
            {event.description && (
              <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">
                {event.description}
              </p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
