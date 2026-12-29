import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "./components/layout/AppShell";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AssetDetailPage } from "./pages/AssetDetailPage";
import { AssetsPage } from "./pages/AssetsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FinancePage } from "./pages/FinancePage";
import { InspectionsPage } from "./pages/InspectionsPage";
import { LoginPage } from "./pages/LoginPage";
import { MaintenancePage } from "./pages/MaintenancePage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { ProcurementPage } from "./pages/ProcurementPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SettingsPage } from "./pages/SettingsPage";
import { WarrantiesPage } from "./pages/WarrantiesPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />

          <Route element={<ProtectedRoute permission="assets:read" />}>
            <Route path="/assets" element={<AssetsPage />} />
            <Route path="/assets/:id" element={<AssetDetailPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="maintenance:read" />}>
            <Route path="/maintenance" element={<MaintenancePage />} />
          </Route>

          <Route element={<ProtectedRoute permission="procurement:read" />}>
            <Route path="/procurement" element={<ProcurementPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="finance:read" />}>
            <Route path="/finance" element={<FinancePage />} />
          </Route>

          <Route element={<ProtectedRoute permission="warranties:read" />}>
            <Route path="/warranties" element={<WarrantiesPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="inspections:read" />}>
            <Route path="/inspections" element={<InspectionsPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="analytics:read" />}>
            <Route path="/analytics" element={<AnalyticsPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="audit:read" />}>
            <Route path="/audit-logs" element={<AuditLogsPage />} />
          </Route>

          <Route element={<ProtectedRoute permission="notifications:read" />}>
            <Route path="/notifications" element={<NotificationsPage />} />
          </Route>

          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
