// Field updates written without a connection (SRS 12.4). Drafts stay on this device, per user and organization, until the server has them.
import { ApiError, apiFetch, apiFetchPage } from "@/lib/api";
import type { Row } from "@/lib/resource-kit";

export interface FieldDraft {
  /** Local id. It is also the Idempotency-Key, so sending again after a lost answer never records the update twice. */
  key: string;
  body: Row;
  season_label: string;
  /** Newest update of the season that this device knew when the draft was written; null when it knew none */
  base: string | null;
  saved_at: string;
  state: "WAITING" | "CONFLICT" | "REFUSED";
  /** Updates that reached the server after `base` */
  newer?: Row[];
  error?: string;
}

function read<T>(key: string, empty: T): T {
  try {
    return (JSON.parse(localStorage.getItem(key) ?? "null") as T) ?? empty;
  } catch {
    return empty;
  }
}

export const isOffline = (e: unknown) => e instanceof ApiError && (e.status === 0 || [502, 503, 504].includes(e.status));

// ---------------------------------------------------------------- choices of a form, kept for later use without a connection
export const saveOptions = (owner: string, path: string, options: unknown) => localStorage.setItem(`kf_options_${owner}_${path}`, JSON.stringify(options));
export const savedOptions = <T>(owner: string, path: string) => read<T[]>(`kf_options_${owner}_${path}`, []);

// ---------------------------------------------------------------- drafts
const draftsKey = (owner: string) => `kf_drafts_${owner}`;
const newestKey = (owner: string) => `kf_newest_${owner}`;
export const DRAFTS_CHANGED = "kf-drafts";

export const loadDrafts = (owner: string) => read<FieldDraft[]>(draftsKey(owner), []);

function change(owner: string, edit: (all: FieldDraft[]) => FieldDraft[]) {
  localStorage.setItem(draftsKey(owner), JSON.stringify(edit(loadDrafts(owner)))); // throws when the device is full, so a draft is never lost silently
  window.dispatchEvent(new Event(DRAFTS_CHANGED));
}

export const dropDraft = (owner: string, key: string) => change(owner, (all) => all.filter((d) => d.key !== key));

export function addDraft(owner: string, key: string, body: Row, seasonLabel: string) {
  const base = read<Record<string, string>>(newestKey(owner), {})[body.season_id] ?? null;
  change(owner, (all) => [...all.filter((d) => d.key !== key), { key, body, season_label: seasonLabel, base, saved_at: new Date().toISOString(), state: "WAITING" }]);
}

/** Remembers the newest update of each season while there is a connection. */
export async function rememberNewest(owner: string) {
  const { data } = await apiFetchPage<Row>("/observations?page_size=100");
  const newest: Record<string, string> = {};
  for (const o of data) newest[o.season_id] ??= o.id;
  localStorage.setItem(newestKey(owner), JSON.stringify(newest));
}

/** What others recorded for this season after the draft was started. An identical entry of the same person is this draft itself, already received. */
async function newerThan(d: FieldDraft, userId: string): Promise<Row[]> {
  const { data } = await apiFetchPage<Row>(`/observations?season_id=${d.body.season_id}&page_size=50`);
  const known = data.findIndex((o) => o.id === d.base);
  return (known < 0 ? data : data.slice(0, known)).filter(
    (o) => !(o.actor_id === userId && o.stage === d.body.stage && String(o.observed_on).slice(0, 10) === d.body.observed_on && (o.note ?? "") === (d.body.note ?? ""))
  );
}

let sending = false;

/**
 * Sends what waits on this device. A draft whose season changed on the server is held back until the person confirms it (`confirmed`).
 * Returns how many updates the server received.
 */
export async function sendDrafts(owner: string, userId: string, confirmed?: string): Promise<number> {
  if (sending) return 0;
  sending = true;
  let sent = 0;
  try {
    for (const { key } of loadDrafts(owner)) {
      const d = loadDrafts(owner).find((x) => x.key === key); // the one before may have moved its base
      if (!d) continue;
      const mark = (part: Partial<FieldDraft>) => change(owner, (all) => all.map((x) => (x.key === d.key ? { ...x, ...part } : x)));
      if (confirmed ? d.key !== confirmed : d.state !== "WAITING") continue;
      try {
        const newer = confirmed ? [] : await newerThan(d, userId);
        if (newer.length) {
          mark({ state: "CONFLICT", newer: newer.slice(0, 5) });
          continue;
        }
        const saved = await apiFetch<Row>("/observations/record", { method: "POST", headers: { "Idempotency-Key": d.key }, body: JSON.stringify(d.body) });
        dropDraft(owner, d.key);
        // The next draft of the same season builds on this one.
        change(owner, (all) => all.map((x) => (x.body.season_id === d.body.season_id && x.base === d.base ? { ...x, base: saved.id } : x)));
        sent += 1;
      } catch (e) {
        // No connection, a busy server or an ended session: the draft simply keeps waiting.
        if (isOffline(e) || (e instanceof ApiError && [401, 429].includes(e.status))) break;
        mark({ state: "REFUSED", error: e instanceof Error ? e.message : String(e) });
      }
    }
  } finally {
    sending = false;
  }
  return sent;
}
