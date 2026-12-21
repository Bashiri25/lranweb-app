/**
 * Central API client for the frontend.
 *
 * No endpoint is defined here. The backend base URL and authentication
 * strategy are supplied by the application when the integration is ready.
 */
export class ApiError extends Error {
  constructor(message, { status = 0, code = "API_ERROR", details = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function createApiClient({
  baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "",
  getAccessToken = async () => null,
  fetchImpl = globalThis.fetch,
} = {}) {
  const normalizedBaseUrl = baseUrl.replace(/\/$/, "");

  async function request(path, options = {}) {
    if (!normalizedBaseUrl) {
      throw new ApiError("نشانی سرویس هنوز پیکربندی نشده است.", {
        code: "API_NOT_CONFIGURED",
      });
    }

    if (typeof path !== "string" || !path.startsWith("/")) {
      throw new ApiError("مسیر درخواست باید با / شروع شود.", {
        code: "INVALID_API_PATH",
      });
    }

    const token = await getAccessToken();
    const headers = new Headers(options.headers || {});
    if (!headers.has("Accept")) headers.set("Accept", "application/json");
    if (options.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    if (token) headers.set("Authorization", `Bearer ${token}`);

    let response;
    try {
      response = await fetchImpl(`${normalizedBaseUrl}${path}`, {
        ...options,
        headers,
        credentials: options.credentials || "include",
      });
    } catch {
      throw new ApiError("ارتباط با سرویس برقرار نشد.", {
        code: "NETWORK_ERROR",
      });
    }

    if (response.status === 204) return null;

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json().catch(() => null)
      : await response.text().catch(() => "");

    if (!response.ok) {
      throw new ApiError(
        payload?.message || "درخواست با خطا روبه‌رو شد.",
        {
          status: response.status,
          code: payload?.code || "HTTP_ERROR",
          details: payload,
        }
      );
    }

    return payload;
  }

  return {
    request,
    get: (path, options = {}) => request(path, { ...options, method: "GET" }),
    post: (path, body, options = {}) =>
      request(path, { ...options, method: "POST", body: JSON.stringify(body) }),
    put: (path, body, options = {}) =>
      request(path, { ...options, method: "PUT", body: JSON.stringify(body) }),
    patch: (path, body, options = {}) =>
      request(path, { ...options, method: "PATCH", body: JSON.stringify(body) }),
    delete: (path, options = {}) => request(path, { ...options, method: "DELETE" }),
  };
}
