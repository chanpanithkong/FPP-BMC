import type { Lang } from "@/lib/i18n";

// Business dates and times are shown in Phnom Penh time (SRS LOC-03), whatever the device is set to.
const ZONE = "Asia/Phnom_Penh";
// Many browsers ship without Khmer date names, so the months are written here.
const KM_MONTHS = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា", "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"];

/** 0-based month number as a short name */
export function monthName(index: number, lang: Lang): string {
  return lang === "km" ? KM_MONTHS[index] : new Date(Date.UTC(2026, index, 15)).toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
}

function dayText(d: Date, lang: Lang): string {
  const part = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "numeric", year: "numeric", timeZone: ZONE }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${part.day} ${monthName(Number(part.month) - 1, lang)} ${part.year}`;
}

/** "HOUSEHOLD_FARMER" -> "Household farmer" */
export function humanize(code: string): string {
  const s = code.replaceAll("_", " ").toLowerCase();
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function fmtNumber(v: unknown, digits = 3): string {
  const n = Number(v);
  return Number.isFinite(n) ? n.toLocaleString("en-US", { maximumFractionDigits: digits }) : String(v ?? "");
}

export function fmtKg(v: unknown): string {
  return `${fmtNumber(v)} kg`;
}

/** Prices keep up to four decimals: 0.485 USD/kg must not be shown as 0.49. */
export function fmtMoney(v: unknown, currency?: unknown): string {
  const n = Number(v);
  if (!Number.isFinite(n)) return String(v ?? "");
  if (currency === "KHR") return `៛${n.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
  return `$${n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`;
}

export function fmtDate(v: unknown, lang: Lang): string {
  if (!v) return "";
  const s = String(v);
  const d = new Date(s.length === 10 ? `${s}T12:00:00+07:00` : s);
  return Number.isNaN(d.getTime()) ? s : dayText(d, lang);
}

export function fmtDateTime(v: unknown, lang: Lang): string {
  if (!v) return "";
  const d = new Date(String(v));
  return Number.isNaN(d.getTime())
    ? String(v)
    : `${dayText(d, lang)}, ${d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: ZONE })}`;
}

/** Value for <input type="datetime-local"> in Phnom Penh time. */
export function toLocalInput(v: unknown): string {
  const d = new Date(String(v ?? ""));
  if (Number.isNaN(d.getTime())) return "";
  return new Date(d.getTime() + 7 * 3600_000).toISOString().slice(0, 16);
}

/** Today in Phnom Penh, optionally shifted by whole days, as YYYY-MM-DD. */
export function localDay(shift = 0): string {
  return new Date(Date.now() + 7 * 3600_000 + shift * 86400_000).toISOString().slice(0, 10);
}
