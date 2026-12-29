import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  api,
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  registerSessionExpiredHandler,
  setActiveOrganizationId,
  setAuthTokens,
} from "../lib/api";
import { hasPermission } from "../lib/permissions";
import type { AuthSession, AuthenticatedUser } from "../types";

export interface RegisterPayload {
  organization_name: string;
  organization_slug: string;
  currency: string;
  full_name: string;
  email: string;
  password: string;
}

interface AuthContextValue {
  user: AuthenticatedUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  switchOrganization: (orgId: string | null) => Promise<void>;
  can: (permission: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [loading, setLoading] = useState<boolean>(Boolean(getAccessToken()));

  const refreshProfile = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await api.get<AuthenticatedUser>("/auth/me");
      setUser(profile);
    } catch {
      clearAuthTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    registerSessionExpiredHandler(() => setUser(null));
    void refreshProfile();
    return () => registerSessionExpiredHandler(null);
  }, [refreshProfile]);

  const login = useCallback(async (email: string, password: string) => {
    const session = await api.post<AuthSession>("/auth/login", { email, password }, true);
    setActiveOrganizationId(null);
    setAuthTokens(session.tokens.access_token, session.tokens.refresh_token);
    setUser(session.user);
  }, []);

  const register = useCallback(async (payload: RegisterPayload) => {
    const session = await api.post<AuthSession>("/auth/register", payload, true);
    setActiveOrganizationId(null);
    setAuthTokens(session.tokens.access_token, session.tokens.refresh_token);
    setUser(session.user);
  }, []);

  const logout = useCallback(async () => {
    const refreshToken = getRefreshToken();
    const revokePromise = getAccessToken()
      ? api.post("/auth/logout", { refresh_token: refreshToken })
      : Promise.resolve();
    clearAuthTokens();
    setUser(null);
    try {
      await revokePromise;
    } catch {
      // Ignore network errors on logout cleanup
    }
  }, []);

  const switchOrganization = useCallback(
    async (orgId: string | null) => {
      setActiveOrganizationId(orgId);
      await refreshProfile();
    },
    [refreshProfile]
  );

  const can = useCallback(
    (permission: string) => hasPermission(user?.permissions, permission),
    [user]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        refreshProfile,
        switchOrganization,
        can,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
