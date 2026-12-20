"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { StatusBadge, Terms } from "@/components/cell";
import { apiFetch, newOperationKey } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import type { Row } from "@/lib/resources";
import { Button, Card, PageHeader, Section } from "@/components/ui";

/** Target of a chat link. The token stays in the address hash, so it never reaches a server log. */
export default function OpenChatLink() {
  const { tr, t, lang, can } = useAuth();
  const token = useRef("");
  const [d, setD] = useState<Row | null>(null);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const send = useCallback((path: string, body: Row) => apiFetch<Row>(`/chat-links/${path}`, { method: "POST", headers: { "Idempotency-Key": newOperationKey() }, body: JSON.stringify({ token: token.current, ...body }) }), []);
  useEffect(() => {
    token.current = window.location.hash.slice(1).split("&")[0];
    send("open", {}).then(setD).catch((e) => setError(e.message));
  }, [send]);

  const accept = async () => {
    setBusy(true);
    setError("");
    try {
      await send("accept", { digest: d!.agreement.digest, language: lang === "km" ? "km" : "en" });
      setDone(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : tr("Something went wrong"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeader title="Trade terms" subtitle="Opened from your chat link." />
      {error && <p role="alert" className="rounded-lg bg-danger-soft px-3.5 py-2.5 text-sm text-danger khmer-safe">{error}</p>}
      {!d && !error && <Card className="p-8 text-center text-sm text-muted-foreground">{t.common.loading}</Card>}
      {d && (
        <Section title={d.order_label} description={`${d.seller_label} → ${d.buyer_label}`} actions={<StatusBadge value={d.agreement?.status ?? d.order_status} />}>
          {d.agreement ? <Terms t={d.agreement.terms} /> : <p className="text-sm text-muted-foreground khmer-safe">{tr("There is no agreement for this order yet.")}</p>}
          <p className="mt-3 text-xs text-muted-foreground khmer-safe">{tr("This link ends at")} {fmtDateTime(d.expires_at, lang)}</p>
          {done && <p role="status" className="mt-4 text-sm font-medium text-success khmer-safe">{tr("You signed this revision.")}</p>}
          {!done && d.purpose === "ACCEPT_TERMS" && d.agreement?.status === "SUBMITTED" && can("agreements", "manage") && (
            <div className="mt-4 space-y-2">
              <p className="text-sm khmer-safe">{tr("You sign exactly this revision. Check quantity, price, dates and quality first.")}</p>
              <Button onClick={() => void accept()} disabled={busy}>{tr("Sign the agreement")}</Button>
            </div>
          )}
          <Link href={`/res/orders?open=${d.order_id}`} className="mt-4 inline-block text-sm font-medium text-primary hover:underline khmer-safe">{tr("Open the order")}</Link>
        </Section>
      )}
    </div>
  );
}
