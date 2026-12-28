import { useState, type FormEvent } from "react";
import { Shield, UserPlus } from "lucide-react";

import { Alert, Modal } from "../ui/feedback";
import { Badge, Button, Card, CardHeader, Input, Select } from "../ui/primitives";
import { ApiError, api } from "../../lib/api";
import { formatRoleLabel } from "../../lib/permissions";
import type { RoleDefinition, UserRecord } from "../../types";

export function UsersRolesTab({
  users,
  roles,
  canManageUsers,
  onChanged,
}: {
  users: UserRecord[];
  roles: RoleDefinition[];
  canManageUsers: boolean;
  onChanged: () => void;
}) {
  const [createOpen, setCreateOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("viewer");
  const [jobTitle, setJobTitle] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreateUser = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post("/users", {
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role,
        job_title: jobTitle.trim() || null,
      });
      setCreateOpen(false);
      setEmail("");
      setFullName("");
      setPassword("");
      setJobTitle("");
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to provision user.");
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (target: UserRecord) => {
    setError(null);
    try {
      await api.patch(`/users/${target.id}`, { is_active: !target.is_active });
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update user status.");
    }
  };

  const handleRoleChange = async (target: UserRecord, nextRole: string) => {
    setError(null);
    try {
      await api.patch(`/users/${target.id}`, { role: nextRole });
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update user role.");
    }
  };

  return (
    <div className="space-y-6">
      {error && <Alert variant="error" message={error} />}

      <Card>
        <CardHeader
          title="Organization Directory"
          subtitle={`${users.length} provisioned member(s)`}
          action={
            canManageUsers && (
              <Button type="button" size="sm" onClick={() => setCreateOpen(true)}>
                <UserPlus className="h-4 w-4" />
                Provision User
              </Button>
            )
          }
        />
        <div className="overflow-x-auto p-5">
          <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
            <thead className="text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 text-left">User</th>
                <th className="py-2 text-left">Role</th>
                <th className="py-2 text-left">Job Title</th>
                <th className="py-2 text-left">Status</th>
                {canManageUsers && <th className="py-2 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-3">
                    <p className="font-medium text-slate-900 dark:text-white">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="py-3">
                    {canManageUsers ? (
                      <select
                        aria-label={`Role for ${u.email}`}
                        value={u.role}
                        onChange={(e) => void handleRoleChange(u, e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
                      >
                        {(roles.length > 0
                          ? roles
                          : [
                              { role: "org_admin", label: "Organization Admin" },
                              { role: "asset_manager", label: "Asset Manager" },
                              { role: "finance_manager", label: "Finance Manager" },
                              { role: "procurement_officer", label: "Procurement Officer" },
                              { role: "maintenance_technician", label: "Maintenance Technician" },
                              { role: "inspector", label: "Inspector" },
                              { role: "viewer", label: "Viewer" },
                            ]
                        ).map((r) => (
                          <option key={r.role} value={r.role}>
                            {r.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <Badge variant="info">{formatRoleLabel(u.role)}</Badge>
                    )}
                  </td>
                  <td className="py-3 text-slate-600 dark:text-slate-300">{u.job_title ?? "—"}</td>
                  <td className="py-3">
                    <Badge variant={u.is_active ? "success" : "danger"}>
                      {u.is_active ? "Active" : "Suspended"}
                    </Badge>
                  </td>
                  {canManageUsers && (
                    <td className="py-3 text-right">
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        onClick={() => void handleToggleActive(u)}
                      >
                        {u.is_active ? "Deactivate" : "Reactivate"}
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <CardHeader
          title="RBAC Role Permission Matrix"
          subtitle="Granular permissions enforced on every tenant API route"
        />
        <div className="grid gap-4 p-5 md:grid-cols-2">
          {roles.map((r) => (
            <div
              key={r.role}
              className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 dark:border-slate-800 dark:bg-slate-950/40"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-900 dark:text-white">
                  <Shield className="h-4 w-4 text-indigo-500" />
                  {r.label}
                </span>
                <Badge variant="default">{r.permissions.length} perms</Badge>
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{r.description}</p>
              <div className="mt-2.5 flex flex-wrap gap-1">
                {r.permissions.slice(0, 8).map((perm) => (
                  <span
                    key={perm}
                    className="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700"
                  >
                    {perm}
                  </span>
                ))}
                {r.permissions.length > 8 && (
                  <span className="px-1 text-[10px] text-slate-400">
                    +{r.permissions.length - 8} more
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Provision Organization User" size="sm">
        <form onSubmit={handleCreateUser} className="space-y-4">
          <Input
            label="Full Name"
            name="user_full_name"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
          <Input
            label="Work Email"
            name="user_email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <Input
            label="Temporary Password"
            name="user_password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Select label="Role" name="user_role" value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="org_admin">Organization Admin</option>
              <option value="asset_manager">Asset Manager</option>
              <option value="finance_manager">Finance Manager</option>
              <option value="procurement_officer">Procurement Officer</option>
              <option value="maintenance_technician">Maintenance Technician</option>
              <option value="inspector">Inspector</option>
              <option value="viewer">Viewer</option>
            </Select>
            <Input
              label="Job Title"
              name="user_job_title"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={saving}>
              Create User
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
