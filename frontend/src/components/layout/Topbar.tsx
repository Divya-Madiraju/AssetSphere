import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, LogOut, Menu, Moon, Search, Sun } from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";
import { api, getActiveOrganizationId } from "../../lib/api";
import type { Organization, PaginatedResponse } from "../../types";
import { NotificationPopover } from "./NotificationPopover";

export function Topbar({
  onOpenMobile,
  onOpenSearch,
}: {
  onOpenMobile: () => void;
  onOpenSearch: () => void;
}) {
  const navigate = useNavigate();
  const { user, can, logout, switchOrganization } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const activeOrgId = getActiveOrganizationId() ?? user?.organization_id ?? "";

  useEffect(() => {
    if (!can("orgs:manage")) return;
    api
      .get<PaginatedResponse<Organization>>("/organizations", { page: 1, page_size: 50 })
      .then((res) => setOrgs(res.items))
      .catch(() => {
        // Ignore if super-admin list is unavailable during session expiry
      });
  }, [can]);

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md sm:px-6 dark:border-slate-800 dark:bg-slate-900/90">
      <div className="flex flex-1 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobile}
          aria-label="Open navigation menu"
          className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
        >
          <Menu className="h-5 w-5" />
        </button>

        <button
          type="button"
          onClick={onOpenSearch}
          className="flex w-full max-w-md items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-500 transition-colors hover:border-indigo-300 hover:bg-white dark:border-slate-700 dark:bg-slate-950 dark:text-slate-400 dark:hover:border-slate-600"
        >
          <span className="flex items-center gap-2 truncate">
            <Search className="h-4 w-4 shrink-0" />
            <span className="truncate">Search assets, work orders, vendors, POs...</span>
          </span>
          <kbd className="hidden rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-500 sm:inline-block dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
            Ctrl K
          </kbd>
        </button>
      </div>

      <div className="flex items-center gap-2">
        {can("orgs:manage") && orgs.length > 0 && (
          <div className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 md:flex dark:border-slate-700 dark:bg-slate-950">
            <Building2 className="h-3.5 w-3.5 text-indigo-500" />
            <select
              aria-label="Active tenant organization"
              value={activeOrgId}
              onChange={(e) => {
                const next = e.target.value;
                void switchOrganization(next === user?.organization_id ? null : next);
              }}
              className="bg-transparent text-xs font-medium text-slate-700 focus:outline-none dark:text-slate-200"
            >
              {orgs.map((org) => (
                <option key={org.id} value={org.id} className="dark:bg-slate-900">
                  {org.name} ({org.currency})
                </option>
              ))}
            </select>
          </div>
        )}

        <button
          type="button"
          onClick={toggleTheme}
          aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          className="rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
        >
          {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
        </button>

        <NotificationPopover />

        <button
          type="button"
          onClick={() => {
            navigate("/login", { replace: true, state: null });
            void logout();
          }}
          aria-label="Sign out"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  );
}
