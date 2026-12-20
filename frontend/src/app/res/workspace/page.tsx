"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { DataTable } from "@/components/data-table";
import { apiFetch } from "@/lib/api";
import { fmtKg } from "@/lib/format";
import { flatten, type Col, type Row } from "@/lib/resources";
import { Card, cn, PageHeader, Section } from "@/components/ui";

const PARTNER: Col = { key: "partner", label: "Trade partner" };
const STATUS: Col = { key: "status", label: "Status", type: "status" };

/** Held, ordered and still available amounts of one pool, drawn to the pool's limit. */
function PoolBar({ p }: { p: Row }) {
  const { tr } = useAuth();
  const parts = [["committed", "Ordered", "bg-primary"], ["held", "On hold", "bg-warning"], ["available", "Available", "bg-success/40"]] as const;
  const max = Math.max(Number(p.cap), parts.reduce((s, [k]) => s + Number(p[k]), 0), 1);
  return (
    <li className="space-y-1.5 py-3">
      <div className="flex flex-wrap justify-between gap-2 text-sm">
        <Link href={`/hvt/supply-pools?open=${p.id}`} className="font-medium hover:text-primary hover:underline">{p.code} · {p.season_label}</Link>
        <span className="text-muted-foreground tabular-nums khmer-safe">{tr("Limit")} {fmtKg(p.cap)}</span>
      </div>
      <div className="flex h-2.5 overflow-hidden rounded-full bg-muted">{parts.map(([k, , c]) => <span key={k} className={c} style={{ width: `${(Number(p[k]) / max) * 100}%` }} />)}</div>
      <div className="flex flex-wrap gap-x-4 text-xs text-muted-foreground">
        {parts.map(([k, l, c]) => <span key={k} className="inline-flex items-center gap-1.5 khmer-safe"><span className={cn("size-2 rounded-full", c)} />{tr(l)} {fmtKg(p[k])}</span>)}
        {Number(p.at_risk) > 0 && <span className="font-medium text-danger khmer-safe">{tr("At risk")} {fmtKg(p.at_risk)}</span>}
      </div>
    </li>
  );
}

export default function CommitmentReview() {
  const { t } = useAuth();
  const [d, setD] = useState<Record<string, Row[]> | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    apiFetch<Record<string, Row[]>>("/workspace/commitments")
      .then((x) => setD(Object.fromEntries(Object.entries(x).map(([k, v]) => [k, v.map((r) => ({ ...flatten(r), partner: r.my_side === "BUYER" ? r.seller_label : r.buyer_label }))]))))
      .catch((e) => setError(e.message));
  }, []);
  return (
    <div className="space-y-5">
      <PageHeader title="Commitment review" subtitle="Everything your organization has promised or is waiting for." />
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {!d && !error && <Card className="p-8 text-center text-sm text-muted-foreground">{t.common.loading}</Card>}
      {d && (
        <>
          {d.shortfalls.length > 0 && (
            <Section title="Promises at risk" flush>
              <DataTable href="/hvt/shortfalls" empty="" rows={d.shortfalls} cols={[{ key: "doc_no", label: "Number" }, { key: "order_label", label: "Order" }, { key: "promised", label: "Promised", type: "kg" }, { key: "deficit", label: "Missing", type: "kg" }, { key: "due_at", label: "Answer by", type: "datetime" }, STATUS]} />
            </Section>
          )}
          <Section title="Holds" description="Quantity reserved but not ordered yet" flush>
            <DataTable href="/res/reservations" empty="No open holds" rows={d.reservations} cols={[{ key: "doc_no", label: "Number" }, PARTNER, { key: "listing_label", label: "Listing" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "amount", label: "Total", type: "money" }, { key: "expires_at", label: "Hold ends", type: "datetime" }, STATUS]} />
          </Section>
          <Section title="Active orders" flush>
            <DataTable href="/res/orders" empty="No active orders" rows={d.orders} cols={[{ key: "doc_no", label: "Number" }, PARTNER, { key: "quantity", label: "Quantity", type: "kg" }, { key: "total", label: "Total", type: "money" }, { key: "placed_at", label: "Placed", type: "datetime" }, STATUS]} />
          </Section>
          {d.pools.length > 0 && <Section title="My supply"><ul className="divide-y divide-border">{d.pools.map((p) => <PoolBar key={p.id} p={p} />)}</ul></Section>}
        </>
      )}
    </div>
  );
}
