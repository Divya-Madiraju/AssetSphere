import { useState, type FormEvent } from "react";
import { KeyRound, LogOut, Moon, Sun } from "lucide-react";

import { Alert } from "../ui/feedback";
import { Button, Card, CardHeader, Input } from "../ui/primitives";
import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";
import { ApiError, api } from "../../lib/api";

export function ProfileSecurityTab() {
  const { user, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setNotice("Password updated cleanly. Other refresh sessions have been revoked.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update password.");
    } finally {
      setSaving(false);
    }
  };

  const handleThemeSelect = async (next: "light" | "dark") => {
    setTheme(next);
    try {
      await api.put("/users/me/dashboard-preferences", {
        layout_config: {},
        default_theme: next,
      });
    } catch {
      // Theme persists locally even if preference endpoint is unreachable
    }
  };

  const handleRevokeAll = async () => {
    setError(null);
    try {
      await api.post("/auth/logout-all");
      await logout();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not revoke active sessions.");
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader
          title="Change Account Password"
          subtitle={`Signed in as ${user?.email ?? "authenticated user"}`}
        />
        <form onSubmit={handlePasswordChange} className="space-y-4 p-5">
          {error && <Alert variant="error" message={error} />}
          {notice && <Alert variant="success" message={notice} />}
          <Input
            label="Current Password"
            name="current_password"
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <Input
            label="New Password"
            name="new_password"
            type="password"
            required
            minLength={10}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          <div className="flex justify-end">
            <Button type="submit" loading={saving}>
              <KeyRound className="h-4 w-4" />
              Update Password
            </Button>
          </div>
        </form>
      </Card>

      <div className="space-y-6">
        <Card>
          <CardHeader title="Interface Appearance" subtitle="Light & Dark Theme preference" />
          <div className="flex gap-3 p-5">
            <Button
              type="button"
              variant={theme === "light" ? "primary" : "secondary"}
              onClick={() => void handleThemeSelect("light")}
            >
              <Sun className="h-4 w-4" />
              Light Mode
            </Button>
            <Button
              type="button"
              variant={theme === "dark" ? "primary" : "secondary"}
              onClick={() => void handleThemeSelect("dark")}
            >
              <Moon className="h-4 w-4" />
              Dark Mode
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Active Sessions"
            subtitle="Revoke all refresh tokens across every device"
          />
          <div className="p-5">
            <Button type="button" variant="danger" onClick={() => void handleRevokeAll()}>
              <LogOut className="h-4 w-4" />
              Sign Out All Devices
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
