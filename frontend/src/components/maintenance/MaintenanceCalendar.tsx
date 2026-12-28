import { useMemo, useState } from "react";
import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";

import { Badge, Button, Card, CardHeader } from "../ui/primitives";
import type { MaintenanceSchedule, WorkOrder } from "../../types";

interface CalendarEventItem {
  id: string;
  date: string;
  title: string;
  kind: "schedule" | "work_order";
  status: string;
  workOrder?: WorkOrder;
}

export function MaintenanceCalendar({
  workOrders,
  schedules,
  onSelectWorkOrder,
}: {
  workOrders: WorkOrder[];
  schedules: MaintenanceSchedule[];
  onSelectWorkOrder?: (wo: WorkOrder) => void;
}) {
  const [cursor, setCursor] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });

  const year = cursor.getFullYear();
  const month = cursor.getMonth();
  const monthLabel = cursor.toLocaleDateString("en-US", { month: "long", year: "numeric" });

  const eventsByDate = useMemo(() => {
    const map = new Map<string, CalendarEventItem[]>();
    const push = (item: CalendarEventItem) => {
      const list = map.get(item.date) ?? [];
      list.push(item);
      map.set(item.date, list);
    };

    for (const wo of workOrders) {
      const dateStr = wo.scheduled_date ?? wo.due_date;
      if (dateStr) {
        push({
          id: `wo-${wo.id}`,
          date: dateStr,
          title: `${wo.work_order_number}: ${wo.title}`,
          kind: "work_order",
          status: wo.status,
          workOrder: wo,
        });
      }
    }
    for (const sched of schedules) {
      if (sched.is_active && sched.next_due_date) {
        push({
          id: `sc-${sched.id}`,
          date: sched.next_due_date,
          title: `PM: ${sched.title}`,
          kind: "schedule",
          status: "scheduled",
        });
      }
    }
    return map;
  }, [schedules, workOrders]);

  const firstWeekday = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const cells: Array<number | null> = [
    ...Array.from({ length: firstWeekday }, () => null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ];

  return (
    <Card>
      <CardHeader
        title="Maintenance Calendar"
        subtitle="Scheduled preventive cycles and work order target dates"
        action={
          <div className="flex items-center gap-2">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              aria-label="Previous month"
              onClick={() => setCursor(new Date(year, month - 1, 1))}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <span className="inline-flex min-w-[140px] items-center justify-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200">
              <CalendarDays className="h-3.5 w-3.5 text-indigo-500" />
              {monthLabel}
            </span>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              aria-label="Next month"
              onClick={() => setCursor(new Date(year, month + 1, 1))}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        }
      />
      <div className="p-4">
        <div className="grid grid-cols-7 gap-2 text-center text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
            <div key={d} className="py-1">
              {d}
            </div>
          ))}
        </div>
        <div className="mt-1 grid grid-cols-7 gap-2">
          {cells.map((day, idx) => {
            if (day === null) {
              return <div key={`empty-${idx}`} className="min-h-[88px] rounded-xl bg-slate-50/40 dark:bg-slate-950/20" />;
            }
            const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
            const dayEvents = eventsByDate.get(iso) ?? [];
            return (
              <div
                key={iso}
                className="min-h-[88px] rounded-xl border border-slate-200 bg-white p-2 dark:border-slate-800 dark:bg-slate-950/50"
              >
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  {day}
                </span>
                <div className="mt-1 space-y-1">
                  {dayEvents.slice(0, 3).map((ev) => (
                    <button
                      key={ev.id}
                      type="button"
                      disabled={!ev.workOrder}
                      onClick={() => ev.workOrder && onSelectWorkOrder?.(ev.workOrder)}
                      className="block w-full truncate text-left"
                    >
                      <Badge
                        variant={ev.kind === "schedule" ? "info" : "warning"}
                        className="w-full justify-start truncate text-[10px]"
                      >
                        {ev.title}
                      </Badge>
                    </button>
                  ))}
                  {dayEvents.length > 3 && (
                    <p className="text-[10px] text-slate-400">+{dayEvents.length - 3} more</p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </Card>
  );
}
