import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Boxes,
  ClipboardCheck,
  FileSpreadsheet,
  LayoutDashboard,
  ScrollText,
  Settings,
  ShieldAlert,
  ShieldCheck,
  ShoppingCart,
  Wrench,
  X,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import { formatRoleLabel } from "../../lib/permissions";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
  permission?: string;
}

const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: "Overview",
    items: [{ to: "/dashboard", label: "Dashboard", icon: LayoutDashboard }],
  },
  {
    title: "Asset Operations",
    items: [
      { to: "/assets", label: "Assets Inventory", icon: Boxes, permission: "assets:read" },
      { to: "/maintenance", label: "Maintenance", icon: Wrench, permission: "maintenance:read" },
      {
        to: "/procurement",
        label: "Procurement",
        icon: ShoppingCart,
        permission: "procurement:read",
      },
      {
        to: "/inspections",
        label: "Inspections",
        icon: ClipboardCheck,
        permission: "inspections:read",
      },
    ],
  },
  {
    title: "Finance & Governance",
    items: [
      {
        to: "/finance",
        label: "Depreciation & Finance",
        icon: FileSpreadsheet,
        permission: "finance:read",
      },
      {
        to: "/warranties",
        label: "Warranties & Contracts",
        icon: ShieldAlert,
        permission: "warranties:read",
      },
      {
        to: "/analytics",
        label: "Analytics & Reports",
        icon: BarChart3,
        permission: "analytics:read",
      },
      { to: "/audit-logs", label: "Audit Trail", icon: ScrollText, permission: "audit:read" },
      {
        to: "/notifications",
        label: "Notifications",
        icon: Bell,
        permission: "notifications:read",
      },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, can } = useAuth();

  return (
    <div className="flex h-full flex-col bg-slate-950 text-slate-200">
      <div className="flex h-16 items-center gap-3 border-b border-slate-800/80 px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-bold tracking-tight text-white">AssetSphere</p>
          <p className="truncate text-[11px] text-slate-400">
            {user?.organization_name ?? "Enterprise EAM"}
          </p>
        </div>
      </div>

      <nav aria-label="Primary navigation" className="flex-1 space-y-6 overflow-y-auto px-3 py-5">
        {NAV_GROUPS.map((group) => {
          const visible = group.items.filter(
            (item) => !item.permission || can(item.permission)
          );
          if (visible.length === 0) return null;
          return (
            <div key={group.title} className="space-y-1.5">
              <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {group.title}
              </p>
              {visible.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-indigo-600 text-white shadow-sm"
                          : "text-slate-300 hover:bg-slate-900 hover:text-white"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          );
        })}
      </nav>

      {user && (
        <div className="border-t border-slate-800/80 p-4">
          <div className="rounded-xl bg-slate-900/90 px-3 py-2.5">
            <p className="truncate text-xs font-semibold text-white">{user.full_name}</p>
            <p className="truncate text-[11px] text-slate-400">{formatRoleLabel(user.role)}</p>
          </div>
        </div>
      )}
    </div>
  );
}

export function Sidebar({
  mobileOpen,
  onCloseMobile,
}: {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  return (
    <>
      <aside className="hidden w-64 shrink-0 border-r border-slate-800 lg:block">
        <SidebarContent />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 flex w-72 max-w-[85vw] flex-col">
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation menu"
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent onNavigate={onCloseMobile} />
          </aside>
        </div>
      )}
    </>
  );
}
