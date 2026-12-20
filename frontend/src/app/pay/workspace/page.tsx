"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/components/auth-provider";
import { StatusBadge } from "@/components/cell";
import { DataTable } from "@/components/data-table";
import { RecordPicker } from "@/components/record-picker";
import { apiFetch } from "@/lib/api";
import { fmtKg, fmtMoney } from "@/lib/format";
import type { Row } from "@/lib/resources";
import { PageHeader, Section } from "@/components/ui";

function Facts({ rows }: { rows: { label: string; value: string }[] }) {
  const { tr } = useAuth();
  return (
    <dl className="grid grid-cols-2 gap-x-8 gap-y-3 sm:grid-cols-3 lg:grid-cols-6">
      {rows.map((r) => (
        <div key={r.label}>
          <dt className="text-xs text-muted-foreground khmer-safe">{tr(r.label)}</dt>
          <dd className="mt-0.5 font-medium tabular-nums">{r.value}</dd>
        </div>
      ))}
    </dl>
  );
}

/** UI-PAY-05: what was ordered, delivered and accepted next to what was asked, paid and refunded. */
function Reconciliation() {
  const id = useSearchParams().get("order_id") ?? "";
  const [d, setD] = useState<Row | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setD(null);
    setError("");
    if (id) apiFetch<Row>(`/workspace/reconciliation?order_id=${id}`).then(setD).catch((e) => setError(e.message));
  }, [id]);
  return (
    <div className="space-y-5">
      <PageHeader title="Trade reconciliation" subtitle="Weights and money of one order, side by side." />
      <RecordPicker label="Order" path="/orders" param="order_id" value={id} text={(r) => `${r.doc_no}, ${r.seller_label} / ${r.buyer_label}`} />
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {d && (
        <>
          <Section title="Weight" description={`${d.seller_label} → ${d.buyer_label}`} actions={<StatusBadge value={d.status} />}>
            <Facts rows={[{ label: "Ordered", value: fmtKg(d.original) }, { label: "Agreed now", value: fmtKg(d.agreed) }, { label: "Delivered", value: fmtKg(d.delivered) }, { label: "Accepted", value: fmtKg(d.accepted) }, { label: "Rejected", value: fmtKg(d.rejected) }, { label: "Undecided", value: fmtKg(d.pending) }]} />
          </Section>
          <Section title="Money">
            <Facts rows={[{ label: "Produce value", value: fmtMoney(d.merchandise, d.currency) }, { label: "Freight", value: fmtMoney(d.freight, d.currency) }, { label: "Received", value: fmtMoney(d.received, d.currency) }, { label: "Refunded", value: fmtMoney(d.refunded, d.currency) }, { label: "Unused deposit", value: fmtMoney(d.unused_deposit, d.currency) }]} />
          </Section>
          <Section title="Payment requests" flush>
            <DataTable href="/pay/intents" empty="No payment requests" rows={d.intents} cols={[{ key: "doc_no", label: "Number" }, { key: "purpose", label: "Purpose", type: "code" }, { key: "amount", label: "Amount", type: "money" }, { key: "expires_at", label: "Pay before", type: "datetime" }, { key: "status", label: "Status", type: "status" }]} />
          </Section>
          <Section title="Payments" flush>
            <DataTable href="/pay/payments" empty="No payments" rows={d.payments} cols={[{ key: "transfer_ref", label: "Transfer reference" }, { key: "purpose", label: "Purpose", type: "code" }, { key: "amount", label: "Amount", type: "money" }, { key: "confirmed_at", label: "Confirmed", type: "datetime" }, { key: "state", label: "Status", type: "status" }]} />
          </Section>
          <Section title="Invoices" flush>
            <DataTable href="/pay/invoices" empty="No invoices" rows={d.invoices ?? []} cols={[{ key: "doc_no", label: "Number" }, { key: "accepted_qty", label: "Accepted", type: "kg" }, { key: "due", label: "To pay", type: "money" }, { key: "outstanding", label: "Outstanding", type: "money" }, { key: "status", label: "Status", type: "status" }]} />
          </Section>
          {(d.refunds ?? []).length > 0 && (
            <Section title="Refunds" flush>
              <DataTable href="/pay/refunds" empty="" rows={d.refunds} cols={[{ key: "doc_no", label: "Number" }, { key: "reason", label: "Reason" }, { key: "amount", label: "Amount", type: "money" }, { key: "status", label: "Status", type: "status" }]} />
            </Section>
          )}
        </>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <Suspense>
      <Reconciliation />
    </Suspense>
  );
}
