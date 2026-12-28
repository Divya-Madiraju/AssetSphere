import { Link, Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";
import { Alert, Skeleton } from "../ui/feedback";
import { Button } from "../ui/primitives";

export function ProtectedRoute({ permission }: { permission?: string }) {
  const { user, loading, can } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl space-y-4 p-8">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (permission && !can(permission)) {
    return (
      <div className="mx-auto max-w-xl py-12">
        <Alert
          variant="warning"
          title="Insufficient permissions"
          message={`Your role does not include "${permission}". Contact an Organization Admin if you require access.`}
          action={
            <Link to="/dashboard">
              <Button size="sm" variant="secondary">
                Back to Dashboard
              </Button>
            </Link>
          }
        />
      </div>
    );
  }

  return <Outlet />;
}
