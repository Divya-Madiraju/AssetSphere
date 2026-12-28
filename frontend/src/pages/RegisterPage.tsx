import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Building2, ShieldCheck } from "lucide-react";

import { Alert } from "../components/ui/feedback";
import { Button, Card, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";

function slugify(input: string): string {
  return input
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
}

export function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [organizationName, setOrganizationName] = useState("");
  const [organizationSlug, setOrganizationSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [currency, setCurrency] = useState("USD");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await register({
        organization_name: organizationName.trim(),
        organization_slug: (organizationSlug || slugify(organizationName)).trim(),
        currency,
        full_name: fullName.trim(),
        email: email.trim(),
        password,
      });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to register organization.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 via-white to-indigo-50 px-4 py-12 dark:from-slate-950 dark:via-slate-900 dark:to-indigo-950/30">
      <div className="w-full max-w-lg space-y-6">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/20">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Create Enterprise Tenant
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Provision an isolated organization with role-based access control
          </p>
        </div>

        <Card className="p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <Alert variant="error" message={error} />}

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Organization Name"
                name="organization_name"
                required
                placeholder="Northwind Logistics"
                value={organizationName}
                onChange={(e) => {
                  const val = e.target.value;
                  setOrganizationName(val);
                  if (!slugEdited) {
                    setOrganizationSlug(slugify(val));
                  }
                }}
              />
              <Input
                label="Tenant Slug"
                name="organization_slug"
                required
                placeholder="northwind-logistics"
                value={organizationSlug}
                onChange={(e) => {
                  setSlugEdited(true);
                  setOrganizationSlug(slugify(e.target.value));
                }}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Administrator Name"
                name="full_name"
                required
                placeholder="Alex Rivera"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
              <Select
                label="Reporting Currency"
                name="currency"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
              >
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
                <option value="GBP">GBP (£)</option>
                <option value="INR">INR (₹)</option>
              </Select>
            </div>

            <Input
              label="Administrator Email"
              name="email"
              type="email"
              required
              placeholder="alex@northwind.example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <Input
              label="Password"
              name="password"
              type="password"
              required
              minLength={10}
              placeholder="Minimum 10 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <Button type="submit" className="w-full" loading={submitting}>
              <Building2 className="h-4 w-4" />
              Create Workspace
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-slate-500 dark:text-slate-400">
            Already provisioned?{" "}
            <Link
              to="/login"
              className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
            >
              Sign in instead
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
