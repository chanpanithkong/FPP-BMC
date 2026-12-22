"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch, newOperationKey } from "@/lib/api";
import { fmtNumber } from "@/lib/format";
import { Button, Card, Input } from "@/components/ui";

interface Line { kind: string; days: number | null; due: number; kept_for_cases: number }

const NAMES: { kind: string; label: string; note: string }[] = [
  { kind: "sign_ins", label: "Sign-in history", note: "Who signed in, when and from where" },
  { kind: "sessions", label: "Ended sessions", note: "Sign-ins that can no longer be used" },
  { kind: "notifications", label: "Read notifications", note: "Unread ones always stay" },
];

/** SEC-23: periods are off until set. Records of an open case always stay. */
export function Retention({ editable }: { editable: boolean }) {
  const { tr } = useAuth();
  const [lines, setLines] = useState<Line[] | null>(null);
  const [days, setDays] = useState<Record<string, string>>({});
  const [reason, setReason] = useState("");
  const [checked, setChecked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const show = (rows: Line[]) => {
    setLines(rows);
    setDays(Object.fromEntries(rows.map((r) => [r.kind, r.days ? String(r.days) : ""])));
  };
  useEffect(() => {
    apiFetch<Line[]>("/settings/retention").then(show).catch((e) => setError(e.message));
  }, []);

  const send = async (save: boolean) => {
    setBusy(true);
    setError("");
    setMessage("");
    const body = Object.fromEntries(NAMES.map(({ kind }) => [kind, days[kind] ? Number(days[kind]) : null]));
    try {
      if (save) {
        show(await apiFetch<Line[]>("/settings/retention", { method: "PUT", headers: { "Idempotency-Key": newOperationKey() }, body: JSON.stringify({ ...body, reason }) }));
        setReason("");
        setChecked(false);
        setMessage(tr("Saved. The clean-up runs once a day."));
      } else {
        setLines(await apiFetch<Line[]>("/settings/retention/preview", { method: "POST", headers: { "Idempotency-Key": newOperationKey() }, body: JSON.stringify(body) }));
        setChecked(true);
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="p-5">
      <h2 className="text-sm font-semibold khmer-safe">{tr("Clean-up of old records")}</h2>
      <p className="mb-3 text-xs text-muted-foreground khmer-safe">{tr("Deleted records cannot be brought back. Trades, payments, files and the audit log are never deleted, and everything about an open dispute or complaint stays.")}</p>
      {error && <p role="alert" className="mb-3 text-sm text-danger khmer-safe">{error}</p>}
      {message && <p role="status" className="mb-3 text-sm text-success khmer-safe">{message}</p>}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {NAMES.map(({ kind, label, note }) => {
          const line = lines?.find((l) => l.kind === kind);
          return (
            <label key={kind} className="text-xs font-medium text-muted-foreground khmer-safe">
              {tr(label)}: {tr("delete after (days)")}
              <Input type="number" min={30} max={3650} disabled={!editable} placeholder={tr("Keep for ever")} value={days[kind] ?? ""} onChange={(e) => { setDays({ ...days, [kind]: e.target.value }); setChecked(false); }} />
              <span className="mt-1 block font-normal">{tr(note)}</span>
              {line?.days && <span className="mt-1 block font-normal text-foreground">{tr("{n} to delete, {k} kept for open cases", { n: fmtNumber(line.due), k: fmtNumber(line.kept_for_cases) })}</span>}
            </label>
          );
        })}
      </div>
      {editable && (
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <Button size="sm" variant="secondary" disabled={busy} onClick={() => void send(false)}>{tr("Show what would be deleted")}</Button>
          {checked && (
            <>
              <label className="min-w-60 flex-1 text-xs font-medium text-muted-foreground khmer-safe">
                {tr("Reason")}
                <Input value={reason} onChange={(e) => setReason(e.target.value)} />
              </label>
              <Button size="sm" disabled={busy || reason.trim().length < 3} onClick={() => void send(true)}>{tr("Save periods")}</Button>
            </>
          )}
        </div>
      )}
    </Card>
  );
}
