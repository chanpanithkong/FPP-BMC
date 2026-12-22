import { getCurrentLang, translate } from "@/lib/i18n";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export function getApiBase(): string {
  return API_BASE;
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("kf_admin_access_token");
}

export function setTokens(access: string, refresh?: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("kf_admin_access_token", access);
  if (refresh) localStorage.setItem("kf_admin_refresh_token", refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("kf_admin_access_token");
  localStorage.removeItem("kf_admin_refresh_token");
  localStorage.removeItem(PROFILE_KEY);
  localStorage.removeItem(ORG_KEY);
}

/** Copy of the signed-in user's profile, so the field screens open without a connection. Signing out removes it. */
export const PROFILE_KEY = "kf_admin_profile";

/** Organization the user is acting for. The server checks the membership on every request. */
export const ORG_KEY = "kf_admin_org";

export function getActiveOrg(): string {
  return typeof window === "undefined" ? "" : localStorage.getItem(ORG_KEY) || "";
}

export function newOperationKey(): string {
  // randomUUID only exists on secure origins; the app may be opened over plain http on a LAN.
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}

function authHeaders(): Record<string, string> {
  const h: Record<string, string> = {};
  const token = getAccessToken();
  const org = getActiveOrg();
  if (token) h.Authorization = `Bearer ${token}`;
  if (org) h["X-Org-Id"] = org;
  return h;
}

interface ErrorBody {
  code?: string;
  message?: string;
  message_km?: string;
  details?: unknown;
}

function toApiError(status: number, err: ErrorBody | undefined): ApiError {
  const km = getCurrentLang() === "km";
  let message = (km && err?.message_km) || err?.message || `Request failed (${status})`;
  // Field errors from request validation: name the fields instead of a generic sentence.
  if (Array.isArray(err?.details)) {
    const fields = (err.details as { field?: string; message_en?: string; message_km?: string }[])
      .filter((d) => d?.field)
      .map((d) => `${String(d.field).replace(/^body\./, "").replaceAll("_", " ")}: ${km ? d.message_km : d.message_en}`);
    if (fields.length) message = fields.join(" · ");
  }
  return new ApiError(status, err?.code || "ERR_API", message, err?.details);
}

export function formatUSD(amount: number | string | null | undefined): string {
  const num = Number(amount ?? 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(num) ? num : 0);
}

export function formatKHR(amountUsd: number | string | null | undefined, rate: number | null | undefined): string {
  if (!rate) return "";
  const num = Number(amountUsd ?? 0) * rate;
  const rounded = Math.round(num / 100) * 100;
  return `៛${new Intl.NumberFormat("en-US").format(Number.isFinite(rounded) ? rounded : 0)}`;
}

export function formatKHRDirect(amountKhr: number | string | null | undefined): string {
  const num = Math.round(Number(amountKhr ?? 0));
  return `៛${new Intl.NumberFormat("en-US").format(Number.isFinite(num) ? num : 0)}`;
}

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;
  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

/** A lost connection becomes an ApiError with status 0. */
async function request(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new ApiError(0, "ERR_NETWORK", translate("No connection. Check the network and try again."));
  }
}

/** Null when the session is really over. A lost connection throws, so nobody is signed out by a weak network. */
async function tryRefresh(): Promise<string | null> {
  const refresh = typeof window !== "undefined" ? localStorage.getItem("kf_admin_refresh_token") : null;
  if (!refresh) return null;
  const res = await request(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });
  if (res.status >= 500) throw new ApiError(res.status, "ERR_API", translate("The service is not available right now. Please try again soon."));
  if (!res.ok) return null;
  const json = await res.json().catch(() => null);
  const newAccess = json?.data?.access_token;
  if (!newAccess) return null;
  setTokens(newAccess, json.data.refresh_token);
  return newAccess;
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {},
  retry = true
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  for (const [k, v] of Object.entries(authHeaders())) headers.set(k, v);
  if (options.method && options.method !== "GET" && !headers.has("Idempotency-Key")) {
    headers.set("Idempotency-Key", newOperationKey());
  }

  const res = await request(`${API_BASE}${path}`, { ...options, headers });

  if (res.status === 401 && retry && !path.startsWith("/auth/login")) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return apiFetch<T>(path, { ...options, headers }, false);
    }
    clearTokens();
    if (typeof window !== "undefined" && window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
  }

  const text = await res.text();
  let json: Record<string, unknown> = {};
  try {
    json = text ? JSON.parse(text) : {};
  } catch {
    throw new ApiError(res.status, "ERR_PARSE", text || "Unexpected server response");
  }

  if (!res.ok) {
    throw toApiError(res.status, json?.error as ErrorBody | undefined);
  }

  return (json.data !== undefined ? json.data : json) as T;
}

export async function downloadFile(path: string, filename: string) {
  let res = await request(`${API_BASE}${path}`, { headers: authHeaders() });
  if (res.status === 401 && (await tryRefresh())) res = await request(`${API_BASE}${path}`, { headers: authHeaders() });
  if (!res.ok) throw toApiError(res.status, (await res.json().catch(() => ({})))?.error);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
}

/** For server-paginated list endpoints that return { data, meta } (see backend services/common.paginate). */
export async function apiFetchPage<T = unknown>(path: string): Promise<{ data: T[]; meta: PageMeta }> {
  let res = await request(`${API_BASE}${path}`, { headers: authHeaders() });
  if (res.status === 401 && (await tryRefresh())) res = await request(`${API_BASE}${path}`, { headers: authHeaders() });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw toApiError(res.status, json?.error);
  }
  return { data: (json.data ?? []) as T[], meta: (json.meta ?? { page: 1, page_size: 25, total: (json.data ?? []).length }) as PageMeta };
}
