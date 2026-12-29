import { useCallback, useEffect, useState } from "react";
import { Settings } from "lucide-react";

import { ProfileSecurityTab } from "../components/settings/ProfileSecurityTab";
import { OrganizationSettingsTab, StructureTab } from "../components/settings/StructureOrgTabs";
import { UsersRolesTab } from "../components/settings/UsersRolesTab";
import { Alert, Skeleton, Tabs } from "../components/ui/feedback";
import { useAuth } from "../context/AuthContext";
import { ApiError, api } from "../lib/api";
import type {
  AssetCategory,
  Department,
  Location,
  Organization,
  PaginatedResponse,
  RoleDefinition,
  UserRecord,
} from "../types";

export function SettingsPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState("profile");
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [users, setUsers] = useState<UserRecord[]>([]);
  const [roles, setRoles] = useState<RoleDefinition[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  const [categories, setCategories] = useState<AssetCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [orgRes, roleRes, userRes, deptRes, locRes, catRes] = await Promise.all([
        api.get<Organization>("/organizations/current").catch(() => null),
        api.get<RoleDefinition[]>("/auth/roles").catch(() => []),
        can("users:read")
          ? api
              .get<PaginatedResponse<UserRecord>>("/users", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Department>>("/departments", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<Location>>("/locations", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
        can("structure:read")
          ? api
              .get<PaginatedResponse<AssetCategory>>("/categories", { page: 1, page_size: 100 })
              .then((r) => r.items)
              .catch(() => [])
          : Promise.resolve([]),
      ]);
      setOrganization(orgRes);
      setRoles(roleRes);
      setUsers(userRes);
      setDepartments(deptRes);
      setLocations(locRes);
      setCategories(catRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load settings.");
    } finally {
      setLoading(false);
    }
  }, [can]);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  const tabs = [
    { id: "profile", label: "Profile & Theme" },
    ...(can("users:read") ? [{ id: "users", label: "Users & RBAC", badge: users.length }] : []),
    ...(can("structure:read") ? [{ id: "structure", label: "Organization Structure" }] : []),
    ...(can("org:settings") ? [{ id: "organization", label: "Tenant Settings" }] : []),
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-300">
          <Settings className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Administration & Settings
          </h1>
          <p className="mt-0.5 text-sm text-slate-500 dark:text-slate-400">
            Users, roles, departments, locations, categories, tenant config, and theme
          </p>
        </div>
      </div>

      {error && <Alert variant="error" message={error} />}

      <Tabs activeTab={tab} onChange={setTab} tabs={tabs} />

      {loading ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <>
          {tab === "profile" && <ProfileSecurityTab />}
          {tab === "users" && (
            <UsersRolesTab
              users={users}
              roles={roles}
              canManageUsers={can("users:manage")}
              onChanged={() => void loadSettings()}
            />
          )}
          {tab === "structure" && (
            <StructureTab
              departments={departments}
              locations={locations}
              categories={categories}
              canWrite={can("structure:write")}
              onChanged={() => void loadSettings()}
            />
          )}
          {tab === "organization" && (
            <OrganizationSettingsTab
              organization={organization}
              canEdit={can("org:settings")}
              onSaved={() => void loadSettings()}
            />
          )}
        </>
      )}
    </div>
  );
}
