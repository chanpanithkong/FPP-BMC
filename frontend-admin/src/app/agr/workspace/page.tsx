"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/components/auth-provider";
import { StatusBadge, Terms } from "@/components/cell";
import { DataTable } from "@/components/data-table";
import { RecordPicker } from "@/components/record-picker";
import { apiFetch, downloadFile } from "@/lib/api";
import { fmtDateTime, humanize } from "@/lib/format";
import type { Row } from "@/lib/resources";
import { Button, PageHeader, Section } from "@/components/ui";

/** UI-AGR-05: one agreement with every signature, change, installment and action. */
function AgreementHistory() {
  const { tr, lang } = useAuth();
  const id = useSearchParams().get("id") ?? "";
  const [d, setD] = useState<{ g: Row; signed: Row[]; changes: Row[]; parts: Row[]; log: Row[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setD(null);
    setError("");
    if (!id) return;
    const linked = (path: string) => apiFetch<Row[]>(`/${path}?agreement_id=${id}&page_size=100`);
    Promise.all([apiFetch<Row>(`/agreements/${id}`), linked("acceptances"), linked("amendments"), linked("schedules"), apiFetch<Row[]>(`/agreements/${id}/history`)])
      .then(([g, signed, changes, parts, log]) => setD({ g, signed, changes, parts, log }))
      .catch((e) => setError(e.message));
  }, [id]);
  return (
    <div className="space-y-5">
      <PageHeader title="Agreement history" subtitle="Terms, signatures, changes and installments of one agreement." />
      <RecordPicker label="Agreement" path="/agreements" param="id" value={id} text={(r) => `${r.doc_no}, ${r.seller_label} / ${r.buyer_label}`} />
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {d && (
        <>
          <Section title="Terms in force" actions={<div className="flex items-center gap-2"><StatusBadge value={d.g.status} /><Button size="sm" variant="outline" onClick={() => void downloadFile(`/agreements/${id}/document`, `${d.g.doc_no}.pdf`).catch((e) => setError(e.message))}>{tr("Agreement (PDF)")}</Button></div>}>
            <p className="mb-3 text-sm text-muted-foreground khmer-safe">{d.g.seller_label} → {d.g.buyer_label} · {tr("Revision")} {d.g.revision}</p>
            <Terms t={d.g.terms} />
          </Section>
          <Section title="Signatures" flush>
            <DataTable href="/agr/acceptances" empty="Not signed yet" rows={d.signed} cols={[{ key: "party_label", label: "Organization" }, { key: "actor_label", label: "Signed by" }, { key: "revision", label: "Revision", type: "number" }, { key: "method", label: "Method", type: "code" }, { key: "accepted_at", label: "Signed at", type: "datetime" }, { key: "state", label: "Status", type: "status" }]} />
          </Section>
          <Section title="Amendments" flush>
            <DataTable href="/agr/amendments" empty="No changes proposed" rows={d.changes} cols={[{ key: "doc_no", label: "Number" }, { key: "reason", label: "Reason" }, { key: "effects", label: "Changes", type: "changes" }, { key: "value_change", label: "Value change", type: "money" }, { key: "status", label: "Status", type: "status" }]} />
          </Section>
          <Section title="Installments" flush>
            <DataTable href="/agr/schedules" empty="Delivered in one part" rows={d.parts} cols={[{ key: "window_start", label: "Delivery from", type: "datetime" }, { key: "window_end", label: "Delivery to", type: "datetime" }, { key: "qty", label: "Quantity", type: "kg" }, { key: "state", label: "Status", type: "status" }]} />
          </Section>
          <Section title="History">
            <ol className="space-y-1.5 text-sm">
              {d.log.map((h, i) => (
                <li key={i} className="flex flex-wrap gap-x-3">
                  <span className="whitespace-nowrap text-muted-foreground tabular-nums">{fmtDateTime(h.at, lang)}</span>
                  <span className="font-medium khmer-safe">{tr(humanize(h.action))}</span>
                  {h.role_code && <span className="text-muted-foreground khmer-safe">{tr(humanize(h.role_code))}</span>}
                  {h.reason && <span>{h.reason}</span>}
                </li>
              ))}
            </ol>
          </Section>
        </>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <Suspense>
      <AgreementHistory />
    </Suspense>
  );
}
