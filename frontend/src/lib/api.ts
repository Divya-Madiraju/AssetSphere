const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "/api/v1";

const ACCESS_TOKEN_KEY = "assetsphere_access_token";
const REFRESH_TOKEN_KEY = "assetsphere_refresh_token";
const ACTIVE_ORG_KEY = "assetsphere_active_org_id";

export class ApiError extends Error {
  status: number;
  code: string;
  errors?: Array<{ field: string; message: string }>;

  constructor(
    message: string,
    status: number,
    code = "api_error",
    errors?: Array<{ field: string; message: string }>
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.errors = errors;
  }
}

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setAuthTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearAuthTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(ACTIVE_ORG_KEY);
}

export function getActiveOrganizationId(): string | null {
  return localStorage.getItem(ACTIVE_ORG_KEY);
}

export function setActiveOrganizationId(orgId: string | null): void {
  if (orgId) {
    localStorage.setItem(ACTIVE_ORG_KEY, orgId);
  } else {
    localStorage.removeItem(ACTIVE_ORG_KEY);
  }
}

let refreshInFlight: Promise<boolean> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export function registerSessionExpiredHandler(cb: (() => void) | null): void {
  onSessionExpiredCallback = cb;
}

async function attemptTokenRefresh(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;

  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  refreshInFlight = (async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) {
        clearAuthTokens();
        onSessionExpiredCallback?.();
        return false;
      }
      const data = (await response.json()) as {
        tokens: { access_token: string; refresh_token: string };
      };
      setAuthTokens(data.tokens.access_token, data.tokens.refresh_token);
      return true;
    } catch {
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export function buildQuery(params?: Record<string, string | number | boolean | null | undefined>): string {
  if (!params) return "";
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

async function request<T>(
  path: string,
  options: RequestInit & { skipAuthRefresh?: boolean } = {}
): Promise<T> {
  const { skipAuthRefresh, headers: customHeaders, ...rest } = options;
  const headers = new Headers(customHeaders);

  const token = getAccessToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const orgId = getActiveOrganizationId();
  if (orgId && !headers.has("X-Organization-ID")) {
    headers.set("X-Organization-ID", orgId);
  }
  if (!(rest.body instanceof FormData) && rest.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...rest, headers });

  if (response.status === 401 && !skipAuthRefresh) {
    const refreshed = await attemptTokenRefresh();
    if (refreshed) {
      return request<T>(path, { ...options, skipAuthRefresh: true });
    }
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    let code = "http_error";
    let errors: Array<{ field: string; message: string }> | undefined;
    try {
      const errBody = (await response.json()) as {
        detail?: string;
        code?: string;
        errors?: Array<{ field: string; message: string }>;
      };
      if (errBody.detail) detail = errBody.detail;
      if (errBody.code) code = errBody.code;
      if (errBody.errors) errors = errBody.errors;
    } catch {
      // Non-JSON error response
    }
    throw new ApiError(detail, response.status, code, errors);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

async function downloadRaw(
  path: string,
  skipAuthRefresh = false
): Promise<{ blob: Blob; text: string; contentType: string }> {
  const headers = new Headers();
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const orgId = getActiveOrganizationId();
  if (orgId) headers.set("X-Organization-ID", orgId);

  const response = await fetch(`${API_BASE_URL}${path}`, { headers });
  if (response.status === 401 && !skipAuthRefresh) {
    const refreshed = await attemptTokenRefresh();
    if (refreshed) return downloadRaw(path, true);
  }
  if (!response.ok) {
    throw new ApiError(`Download failed (${response.status})`, response.status);
  }
  const contentType = response.headers.get("Content-Type") || "application/octet-stream";
  const blob = await response.blob();
  const text = contentType.includes("svg") || contentType.includes("text") ? await blob.text() : "";
  return { blob, text, contentType };
}

export const api = {
  get: <T>(path: string, params?: Record<string, string | number | boolean | null | undefined>) =>
    request<T>(`${path}${buildQuery(params)}`, { method: "GET" }),
  post: <T>(path: string, body?: unknown, skipAuthRefresh = false) =>
    request<T>(path, {
      method: "POST",
      body: body !== undefined ? JSON.stringify(body) : undefined,
      skipAuthRefresh,
    }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "PATCH",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
  put: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "PUT",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  upload: <T>(path: string, formData: FormData) =>
    request<T>(path, { method: "POST", body: formData }),
  download: (path: string) => downloadRaw(path),
};
