"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CloudOff, Send, Trash2 } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { fmtDate, fmtDateTime, humanize } from "@/lib/format";
import { DRAFTS_CHANGED, dropDraft, loadDrafts, rememberNewest, sendDrafts, type FieldDraft } from "@/lib/offline";
import { Badge, Button, Card } from "@/components/ui";

/** Updates saved on this device. They are sent when the connection returns; a season that changed meanwhile asks first. */
export function FieldDrafts({ owner, userId, onSent }: { owner: string; userId: string; onSent: () => void }) {
  const { tr, lang } = useAuth();
  const [drafts, setDrafts] = useState<FieldDraft[]>([]);
  const [busy, setBusy] = useState(false);

  const send = useCallback(
    async (confirmed?: string) => {
      setBusy(true);
      try {
        if (await sendDrafts(owner, userId, confirmed)) onSent();
        await rememberNewest(owner).catch(() => null);
      } finally {
        setBusy(false);
      }
    },
    [owner, userId, onSent]
  );

  useEffect(() => {
    const show = () => setDrafts(loadDrafts(owner));
    const online = () => void send();
    show();
    online();
    window.addEventListener(DRAFTS_CHANGED, show);
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener(DRAFTS_CHANGED, show);
      window.removeEventListener("online", online);
    };
  }, [owner, send]);

  if (!drafts.length) return null;
  return (
    <Card className="border-warning/30 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-semibold khmer-safe"><CloudOff className="size-4 text-warning" /> {tr("Saved on this device")} ({drafts.length})</h2>
          <p className="mt-0.5 text-xs text-muted-foreground khmer-safe">{tr("These updates are sent when the connection returns. Keep this page open or open it again later.")}</p>
        </div>
        {drafts.some((d) => d.state === "WAITING") && (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => void send()}><Send className="size-3.5" /> {tr("Send now")}</Button>
        )}
      </div>
      <ul className="mt-3 divide-y divide-border">
        {drafts.map((d) => (
          <li key={d.key} className="flex flex-wrap items-start justify-between gap-3 py-3 text-sm">
            <div className="min-w-0 space-y-1">
              <p className="font-medium khmer-safe">{d.season_label}</p>
              <p className="text-muted-foreground khmer-safe">{fmtDate(d.body.observed_on, lang)} · {tr(humanize(d.body.stage))}{d.body.note ? ` · ${d.body.note}` : ""}</p>
              {d.state === "CONFLICT" && (
                <div className="text-warning khmer-safe">
                  <p>{tr("This season has newer updates on the server. Compare them, then send or delete yours.")}</p>
                  <ul className="mt-1 list-disc pl-5">
                    {(d.newer ?? []).map((o) => <li key={o.id}>{fmtDate(o.observed_on, lang)} · {tr(humanize(o.stage))}{o.note ? ` · ${o.note}` : ""} ({fmtDateTime(o.submitted_at, lang)})</li>)}
                  </ul>
                </div>
              )}
              {d.state === "REFUSED" && <p role="alert" className="text-danger khmer-safe">{d.error}</p>}
            </div>
            <div className="flex items-center gap-2">
              {d.state === "WAITING" ? <Badge tone="amber">{tr("Waiting to send")}</Badge> : (
                <Button size="sm" disabled={busy} onClick={() => void send(d.key)}>{tr(d.state === "CONFLICT" ? "Send mine too" : "Try again")}</Button>
              )}
              <Button size="sm" variant="ghost" disabled={busy} aria-label={tr("Delete draft")} tooltip={tr("Delete draft")} onClick={() => dropDraft(owner, d.key)}><Trash2 className="size-4" /></Button>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
