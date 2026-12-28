import { vi } from "vitest";
import {
  api,
  ApiError,
  buildQuery,
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  setAuthTokens,
} from "../lib/api";

describe("api client", () => {
  beforeEach(() => {
    clearAuthTokens();
    vi.restoreAllMocks();
  });

  it("builds clean query strings omitting null/undefined/empty values", () => {
    expect(buildQuery({ page: 2, search: "laptop", empty: "", missing: undefined })).toBe(
      "?page=2&search=laptop"
    );
    expect(buildQuery({})).toBe("");
  });

  it("rotates refresh token automatically on 401 and retries request once", async () => {
    setAuthTokens("expired-access", "valid-refresh-1");

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "Token expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        })
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            tokens: { access_token: "fresh-access", refresh_token: "fresh-refresh-2" },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );

    vi.stubGlobal("fetch", fetchMock);

    const res = await api.get<{ ok: boolean }>("/assets");
    expect(res.ok).toBe(true);
    expect(getAccessToken()).toBe("fresh-access");
    expect(getRefreshToken()).toBe("fresh-refresh-2");
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("throws typed ApiError with detail and validation errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            code: "validation_error",
            detail: "Validation failed",
            errors: [{ field: "body.name", message: "Too short" }],
          }),
          { status: 422, headers: { "Content-Type": "application/json" } }
        )
      )
    );

    await expect(api.post("/assets", { name: "x" })).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      code: "validation_error",
      message: "Validation failed",
    } satisfies Partial<ApiError>);
  });
});
