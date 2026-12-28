import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Lock, ShieldCheck } from "lucide-react";

import { Alert } from "../components/ui/feedback";
import { Button, Card, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";

const DEMO_ACCOUNTS = [
  { label: "Organization Admin — Apex Manufacturing", email: "admin@apex.example.com" },
  { label: "Asset Manager — Apex Manufacturing", email: "assets@apex.example.com" },
  { label: "Finance Manager — Apex Manufacturing", email: "finance@apex.example.com" },
  { label: "Procurement Officer — Apex Manufacturing", email: "procurement@apex.example.com" },
  { label: "Maintenance Technician — Apex Manufacturing", email: "tech@apex.example.com" },
  { label: "Compliance Inspector — Apex Manufacturing", email: "inspector@apex.example.com" },
  { label: "Viewer — Apex Manufacturing", email: "viewer@apex.example.com" },
  { label: "Super Admin — Multi-Tenant Platform", email: "superadmin@assetsphere.example.com" },
];

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const targetRoute =
    (location.state as { from?: { pathname?: string } } | null)?.from?.pathname || "/dashboard";

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(email.trim(), password);
      navigate(targetRoute, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Invalid email or password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 via-white to-indigo-50 px-4 py-12 dark:from-slate-950 dark:via-slate-900 dark:to-indigo-950/30">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/20">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Sign in to AssetSphere
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Enterprise Asset Lifecycle, Maintenance & Financial Platform
          </p>
        </div>

        <Card className="p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <Alert variant="error" message={error} />}

            <Select
              label="Quick-Fill Seeded Role (Demo Tenant)"
              aria-label="Quick-fill demo role"
              defaultValue=""
              onChange={(e) => {
                if (!e.target.value) return;
                setEmail(e.target.value);
                setPassword("AssetSphere#2026");
              }}
            >
              <option value="">Choose a role preset...</option>
              {DEMO_ACCOUNTS.map((acct) => (
                <option key={acct.email} value={acct.email}>
                  {acct.label}
                </option>
              ))}
            </Select>

            <Input
              label="Work Email"
              name="email"
              type="email"
              required
              autoComplete="email"
              placeholder="admin@apex.example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <Input
              label="Password"
              name="password"
              type="password"
              required
              autoComplete="current-password"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <Button type="submit" className="w-full" loading={submitting}>
              <Lock className="h-4 w-4" />
              Sign In
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-slate-500 dark:text-slate-400">
            Need a dedicated tenant workspace?{" "}
            <Link
              to="/register"
              className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
            >
              Provision new organization
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
