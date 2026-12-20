"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { StatusBadge } from "@/components/cell";
import { apiFetch } from "@/lib/api";
import { fmtDate, fmtKg, localDay, monthName } from "@/lib/format";
import { PROVINCES, type Row } from "@/lib/resources";
import { Card, cn, Input, PageHeader, Select } from "@/components/ui";

const DAY = 86400_000;
const at = (d: string) => Date.parse(`${d}T00:00:00Z`);
const BAR: Record<string, string> = { GROWING: "bg-info", READY: "bg-success", NEEDS_UPDATE: "bg-warning", HARVESTED: "bg-muted-foreground" };

export default function HarvestCalendar() {
  const { tr, lang, activeOrg } = useAuth();
  const [start, setStart] = useState(() => localDay(-30));
  const [months, setMonths] = useState("4");
  const [crop, setCrop] = useState("");
  const [province, setProvince] = useState("");
  const [mine, setMine] = useState(false);
  const [rows, setRows] = useState<Row[] | null>(null);
  const [crops, setCrops] = useState<[string, string][]>([]);
  const [error, setError] = useState("");

  const from = at(start || localDay());
  const to = from + Number(months) * 30 * DAY;

  useEffect(() => {
    const q = new URLSearchParams({ start: new Date(from).toISOString().slice(0, 10), end: new Date(to).toISOString().slice(0, 10), mine: String(mine) });
    if (crop) q.set("crop_id", crop);
    if (province) q.set("province", province);
    apiFetch<Row[]>(`/workspace/harvest-calendar?${q}`)
      .then((d) => {
        setRows(d);
        setError("");
        setCrops((old) => [...new Map([...old, ...d.map((r): [string, string] => [r.crop_name_en, r.crop_name_km])])].sort());
      })
      .catch((e) => setError(e.message));
  }, [from, to, crop, province, mine]);

  const ticks = useMemo(() => {
    const out: { left: number; label: string }[] = [];
    const d = new Date(from);
    d.setUTCDate(1);
    for (d.setUTCMonth(d.getUTCMonth() + 1); d.getTime() < to; d.setUTCMonth(d.getUTCMonth() + 1))
      out.push({ left: ((d.getTime() - from) / (to - from)) * 100, label: `${monthName(d.getUTCMonth(), lang)} ${String(d.getUTCFullYear()).slice(2)}` });
    return out;
  }, [from, to, lang]);
  const pos = (ms: number) => Math.min(100, Math.max(0, ((ms - from) / (to - from)) * 100));
  const today = pos(at(localDay()));

  return (
    <div className="space-y-5">
      <PageHeader title="Harvest calendar" subtitle="Expected harvest windows, with what is ready and what needs an update." />
      <Card className="p-4">
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <div className="w-44"><Input type="date" aria-label={tr("From")} value={start} onChange={(e) => setStart(e.target.value)} /></div>
          <div className="w-36"><Select aria-label={tr("Period")} value={months} onChange={(e) => setMonths(e.target.value)}>{["2", "4", "7"].map((m) => <option key={m} value={m}>{tr("{n} months", { n: m })}</option>)}</Select></div>
          <div className="w-44"><Select aria-label={tr("Crop")} value={crop} onChange={(e) => setCrop(e.target.value)}><option value="">{tr("All crops")}</option>{crops.map(([en, km]) => <option key={en} value={en}>{lang === "km" ? km : en}</option>)}</Select></div>
          <div className="w-48"><Select aria-label={tr("Province")} value={province} onChange={(e) => setProvince(e.target.value)}><option value="">{tr("All provinces")}</option>{PROVINCES.map((p) => <option key={p} value={p}>{tr(p)}</option>)}</Select></div>
          {activeOrg?.can_sell && (
            <label className="flex cursor-pointer items-center gap-2 text-sm khmer-safe"><input type="checkbox" className="accent-primary" checked={mine} onChange={(e) => setMine(e.target.checked)} />{tr("My farms only")}</label>
          )}
          <div className="ml-auto flex flex-wrap gap-2">{Object.keys(BAR).map((s) => <StatusBadge key={s} value={s} />)}</div>
        </div>
        {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
        <div className="overflow-x-auto">
          <div className="min-w-[760px]">
            <div className="grid grid-cols-[16rem_1fr] text-xs text-muted-foreground">
              <span />
              <div className="relative h-5">{ticks.map((x) => <span key={x.label} className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: `${x.left}%` }}>{x.label}</span>)}</div>
            </div>
            <ul className="divide-y divide-border border-t border-border">
              {(rows ?? []).map((r) => {
                const left = pos(at(r.start_on));
                const width = Math.max(1.5, pos(at(r.end_on) + DAY) - left);
                return (
                  <li key={r.id} className="grid grid-cols-[16rem_1fr] items-center py-2.5">
                    <div className="min-w-0 pr-3">
                      <Link href={`/hvt/forecasts?open=${r.id}`} className="block truncate text-sm font-medium hover:text-primary hover:underline khmer-safe">{lang === "km" ? r.crop_name_km : r.crop_name_en} {r.variety}</Link>
                      <p className="truncate text-xs text-muted-foreground khmer-safe">{r.farm_name}, {r.public_area}</p>
                    </div>
                    <div className="relative h-9">
                      {ticks.map((x) => <span key={x.label} aria-hidden className="absolute inset-y-0 w-px bg-border" style={{ left: `${x.left}%` }} />)}
                      <span aria-hidden className="absolute inset-y-0 w-px bg-primary/60" style={{ left: `${today}%` }} />
                      <span className={cn("absolute top-0 h-2.5 rounded-full", BAR[r.state])} style={{ left: `${left}%`, width: `${width}%` }} />
                      <span className={cn("absolute top-3.5 text-xs whitespace-nowrap text-muted-foreground tabular-nums", left > 60 && "-translate-x-full")} style={{ left: `${left > 60 ? left + width : left}%` }}>
                        {fmtDate(r.start_on, lang)} – {fmtDate(r.end_on, lang)} · {tr("{q} available", { q: fmtKg(r.available) })}
                      </span>
                    </div>
                  </li>
                );
              })}
            </ul>
            {rows?.length === 0 && <p className="py-12 text-center text-sm text-muted-foreground khmer-safe">{tr("No harvest is expected in this period")}</p>}
          </div>
        </div>
      </Card>
    </div>
  );
}
