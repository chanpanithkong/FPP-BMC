"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/components/auth-provider";
import { CertificateBadges } from "@/components/cell";
import { DataTable } from "@/components/data-table";
import { RecordPicker } from "@/components/record-picker";
import { apiFetch, newOperationKey } from "@/lib/api";
import { fmtDate, fmtDateTime, fmtKg } from "@/lib/format";
import type { Row } from "@/lib/resources";
import { useBarcodeScanner } from "@/lib/use-barcode-scanner";
import { PageHeader, Section } from "@/components/ui";

/** UI-LOT-05: from a package back to the farm, with public names only. */
function Trace() {
  const { tr, lang } = useAuth();
  const router = useRouter();
  const id = useSearchParams().get("id") ?? "";
  const [d, setD] = useState<Row | null>(null);
  const [error, setError] = useState("");
  const [scanned, setScanned] = useState("");

  useBarcodeScanner((code) => {
    setScanned(code);
    apiFetch<{ id: string }[]>(`/lots?q=${encodeURIComponent(code)}&page_size=1`)
      .then((rows) => {
        if (rows?.[0]?.id) router.push(`/lot/workspace?id=${rows[0].id}`);
        else setError(`${tr("Lot not found")}: ${code}`);
      })
      .catch(() => null);
  });
  useEffect(() => {
    setD(null);
    setError("");
    if (id) apiFetch<Row>(`/lot-links/${id}/trace`, { method: "POST", headers: { "Idempotency-Key": newOperationKey() }, body: "{}" }).then(setD).catch((e) => setError(e.message));
  }, [id]);
  const steps: [string, string, string][] = d
    ? [
        [tr("Farm"), `${d.farm.display_name}${d.farm.verified ? " ✓" : ""}`, d.farm.public_area ?? d.farm.province],
        [tr("Season"), d.season.doc_no, `${tr("Planted on")} ${fmtDate(d.season.planted_on, lang)}`],
        [tr("Crop"), `${lang === "km" ? d.crop.name_km : d.crop.name_en} ${d.crop.variety}`, `${tr("Grade")} ${d.grade}${d.crop.grade_spec ? `: ${d.crop.grade_spec}` : ""}`],
        [tr("Picked on"), fmtDate(d.harvest_on, lang), d.weighed ? `${tr("Weighed")} ${fmtKg(d.weighed.net)}, ${fmtDateTime(d.weighed.at, lang)}` : ""],
        ...(d.path as Row[]).slice().reverse().map((p, i): [string, string, string] => [i === 0 ? tr("Harvest lot") : tr("Package"), p.lot_code, fmtKg(p.weight)]),
      ]
    : [];
  return (
    <div className="space-y-5">
      <PageHeader title="Trace a lot" subtitle="From a package back to the season and the farm." />
      <RecordPicker label="Lot" path="/lots" param="id" value={id} text={(r) => `${r.lot_code}, ${r.grade}, ${r.measured} kg`} />
      {scanned && <p className="text-xs text-muted-foreground">{tr("Last barcode scan")}: <span className="font-mono font-semibold">{scanned}</span></p>}
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {d && (
        <>
          <Section title="Origin">
            <ol className="space-y-4 border-l-2 border-primary/30 pl-5">
              {steps.map(([k, main, sub], i) => (
                <li key={i} className="relative">
                  <span className="absolute top-1.5 -left-[27px] size-3 rounded-full border-2 border-card bg-primary" />
                  <p className="text-xs text-muted-foreground khmer-safe">{k}</p>
                  <p className="font-medium khmer-safe">{main}</p>
                  {sub && <p className="text-sm text-muted-foreground khmer-safe">{sub}</p>}
                </li>
              ))}
            </ol>
            {d.badges?.length > 0 && <div className="mt-4"><CertificateBadges list={d.badges} /></div>}
          </Section>
          <Section title="Shipments" flush>
            <DataTable empty="Not shipped yet" rows={d.shipments} cols={[{ key: "doc_no", label: "Shipment" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "dispatched_at", label: "Left the farm", type: "datetime" }, { key: "delivered_at", label: "Delivered", type: "datetime" }, { key: "status", label: "Status", type: "status" }]} />
          </Section>
          <Section title="Weight history" flush>
            <DataTable empty="No movements" rows={d.events} cols={[{ key: "at", label: "Time", type: "datetime" }, { key: "lot_code", label: "Lot" }, { key: "reason", label: "Reason", type: "code" }, { key: "custody", label: "Held by", type: "code" }, { key: "delta", label: "Change", type: "kg" }]} />
          </Section>
        </>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <Suspense>
      <Trace />
    </Suspense>
  );
}
