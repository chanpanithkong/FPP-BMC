"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/auth-provider";
import { ResourceForm } from "@/components/resource-form";
import { useCtx } from "@/components/resource-page";
import { apiFetch } from "@/lib/api";
import { fmtDateTime, humanize } from "@/lib/format";
import type { Field, Row } from "@/lib/resource-kit";
import { Badge, Button, Card, statusTone } from "@/components/ui";

const FIELDS: Field[] = [
  { name: "rate", label: "Riel for 1 US dollar", type: "number", required: true },
  { name: "source", label: "Source", required: true, hint: "For example: National Bank of Cambodia, official rate" },
  { name: "effective_at", label: "Valid from", type: "datetime", hint: "Empty: from now" },
  { name: "expires_at", label: "Valid until", type: "datetime", hint: "Empty: until the next rate" },
  { name: "reason", label: "Note", type: "textarea" },
];

/** LOC-06: every rate has a source, a direction and a period. Signed documents keep the rate they were made with. */
export function ExchangeRates({ editable, onChange }: { editable: boolean; onChange: () => void }) {
  const { tr, lang } = useAuth();
  const ctx = useCtx();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);
  const load = useCallback(() => apiFetch<Row[]>("/settings/exchange-rates").then(setRows).catch((e) => setError(e.message)), []);
  useEffect(() => void load(), [load]);

  return (
    <Card className="p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold khmer-safe">{tr("Exchange rates")}</h2>
          <p className="text-xs text-muted-foreground khmer-safe">{tr("Orders and signed agreements keep the rate they were made with.")}</p>
        </div>
        {editable && <Button size="sm" onClick={() => setAdding(true)}>{tr("Approve new rate")}</Button>}
      </div>
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {rows && !rows.some((r) => r.state === "ACTIVE") && <p role="alert" className="mb-3 rounded-lg bg-warning-soft px-3.5 py-2.5 text-sm text-warning khmer-safe">{tr("No rate is valid now. Riel amounts are hidden until a new rate is approved.")}</p>}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="border-b border-border text-left text-xs text-muted-foreground khmer-safe">
            <tr>{["Direction", "Rate", "Source", "Valid from", "Valid until", "Status"].map((h) => <th key={h} className="px-2 py-2 font-medium">{tr(h)}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-border">
            {(rows ?? []).map((r) => (
              <tr key={r.id}>
                <td className="px-2 py-2">{r.direction}</td>
                <td className="px-2 py-2 tabular-nums">{Number(r.rate).toLocaleString("en-US")}</td>
                <td className="px-2 py-2 khmer-safe">{r.source}</td>
                <td className="px-2 py-2 whitespace-nowrap tabular-nums">{fmtDateTime(r.effective_at, lang)}</td>
                <td className="px-2 py-2 whitespace-nowrap tabular-nums">{r.expires_at ? fmtDateTime(r.expires_at, lang) : tr("Until the next rate")}</td>
                <td className="px-2 py-2"><Badge tone={statusTone(r.state)}>{tr(humanize(r.state))}</Badge></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {adding && (
        <ResourceForm
          title="Approve new rate"
          fields={FIELDS}
          submitLabel="Approve"
          ctx={ctx}
          onClose={() => setAdding(false)}
          send={async (body, key) => {
            await apiFetch("/settings/exchange-rates", { method: "POST", headers: { "Idempotency-Key": key }, body: JSON.stringify(body) });
            setAdding(false);
            await load();
            onChange();
          }}
        />
      )}
    </Card>
  );
}
