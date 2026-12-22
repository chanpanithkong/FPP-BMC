const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("kf_web_access_token");
}

export function setTokens(access: string, refresh?: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("kf_web_access_token", access);
  if (refresh) localStorage.setItem("kf_web_refresh_token", refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("kf_web_access_token");
  localStorage.removeItem("kf_web_refresh_token");
  localStorage.removeItem("kf_web_org");
}

export function formatUSD(amount: number | string | null | undefined): string {
  const n = Number(amount ?? 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(n) ? n : 0);
}

/** Empty when no exchange rate is in force: an old rate is never shown (LOC-06). */
export function formatKHR(amountUsd: number | string | null | undefined, rate: number | null | undefined): string {
  if (!rate) return "";
  const n = Math.round((Number(amountUsd ?? 0) * rate) / 100) * 100;
  return `៛${new Intl.NumberFormat("en-US").format(Number.isFinite(n) ? n : 0)}`;
}

/** A price in its own currency. */
export function formatPrice(amount: number | string | null | undefined, currency: string): string {
  return currency === "KHR" ? `៛${new Intl.NumberFormat("en-US").format(Number(amount ?? 0))}` : formatUSD(amount);
}

class OfflineError extends Error {}

export function isOffline(e: unknown): boolean {
  return e instanceof OfflineError;
}

export async function apiFetch<T = unknown>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const org = typeof window !== "undefined" ? localStorage.getItem("kf_web_org") : null;
  if (org) headers.set("X-Org-Id", org);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new OfflineError("No connection. Check the network and try again.");
  }
  if ([502, 503, 504].includes(res.status)) throw new OfflineError("The service is not available right now. Please try again soon.");
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(json?.error?.message || `Request failed (${res.status})`);
  }
  return (json.data !== undefined ? json.data : json) as T;
}

export interface StorefrontOperator {
  org_name_en: string;
  org_name_km: string;
  address: string;
  phone: string;
  email: string;
  exchange_rate_khr: number | null;
  vat_rate_pct: number;
}

export interface StorefrontListing {
  id: string;
  doc_no: string;
  headline: string;
  mode: string;
  grade: string;
  grade_label?: string | null;
  rate: number;
  currency: string;
  minimum: number;
  step: number;
  available: number;
  unit: string;
  stage: "AVAILABLE" | "READY" | "GROWING";
  harvest_from: string;
  harvest_to: string;
  ready_on?: string | null;
  province: string;
  public_area?: string | null;
  farm_name: string;
  farm_verified: boolean;
  crop_id: string;
  crop_name_en: string;
  crop_name_km: string;
  variety: string;
  expires_at: string;
  photo_count: number;
}

export interface StorefrontData {
  refreshed_at: string;
  operator: StorefrontOperator;
  stats: {
    active_listings: number;
    available_listings: number;
    verified_farms: number;
    active_crops: number;
    provinces_covered: number;
    open_auctions: number;
    open_requests: number;
  };
  listings: StorefrontListing[];
  trending_provinces: { province: string; listing_count: number; available_kg: number; crop_count: number }[];
  crops: { id: string; name_en: string; name_km: string; variety: string; base_unit: string; listing_count: number }[];
  price_bulletins: { id: string; crop_name_en: string; crop_name_km: string; variety: string; area: string; grade: string; median: number | null; currency: string; unit: string; sample_count: number; period_on: string }[];
  auctions: { id: string; doc_no: string; listing_id: string; headline: string; crop_name_en: string; crop_name_km: string; province: string; minimum_rate: number; increment: number; currency: string; closes_at: string }[];
}

export interface SupplyPin {
  province: string;
  latitude: number;
  longitude: number;
  listing_count: number;
  available_kg: number;
  crop_count: number;
}

/**
 * Public catalogue data with a saved copy for weak connections (SRS 12.4). `saved` is true when the copy from this device is shown;
 * its `refreshed_at` tells the reader how old it is. Only public data is stored. A filtered search has no `name` and is not saved.
 */
export async function fetchCatalogue<T extends { refreshed_at: string }>(path: string, name: string | null): Promise<{ data: T; saved: boolean }> {
  const key = `kf_web_copy_${name}`;
  try {
    const data = await apiFetch<T>(path);
    try {
      if (name) localStorage.setItem(key, JSON.stringify(data));
    } catch {
      // the copy is optional
    }
    return { data, saved: false };
  } catch (e) {
    const copy = name && isOffline(e) ? localStorage.getItem(key) : null;
    if (!copy) throw e;
    return { data: JSON.parse(copy) as T, saved: true };
  }
}
