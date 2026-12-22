"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { BadgeCheck, Calendar, MapPin, Search } from "lucide-react";
import { SavedCopyNote } from "@/components/saved-copy-note";
import { SupplyMap } from "@/components/supply-map";
import { useWebAuth } from "@/components/auth-provider";
import { fetchCatalogue, formatKHR, formatPrice, type StorefrontData, type SupplyPin } from "@/lib/api";

function SearchInner() {
  const { tr, lang } = useWebAuth();
  const params = useSearchParams();
  const [q, setQ] = useState(params.get("q") || "");
  const [province, setProvince] = useState(params.get("province") || "");
  const [cropId, setCropId] = useState(params.get("crop_id") || "");
  const [stage, setStage] = useState(params.get("stage") || "");
  const [data, setData] = useState<StorefrontData | null>(null);
  const [pins, setPins] = useState<SupplyPin[]>([]);
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    fetchCatalogue<{ pins: SupplyPin[]; refreshed_at: string }>("/public/map", "map").then((r) => setPins(r.data.pins)).catch(() => null);
  }, []);

  useEffect(() => {
    const qs = new URLSearchParams();
    qs.set("limit", "48");
    if (q.trim()) qs.set("q", q.trim());
    if (province) qs.set("province", province);
    if (cropId) qs.set("crop_id", cropId);
    if (stage) qs.set("stage", stage);
    let live = true;
    // Typing waits a moment, and only the newest answer is shown.
    const id = setTimeout(() => {
      fetchCatalogue<StorefrontData>(`/public/storefront?${qs}`, [province, cropId, stage, q.trim()].some(Boolean) ? null : "search")
        .then((r) => {
          if (!live) return;
          setData(r.data);
          setSaved(r.saved);
          setErr("");
        })
        .catch((e) => live && setErr(e.message));
    }, 250);
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [q, province, cropId, stage]);

  const fx = data?.operator?.exchange_rate_khr;

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 lg:px-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-foreground khmer-safe">{tr("Browse Produce")}</h1>
        <p className="text-sm text-muted-foreground khmer-safe">{tr("Filter live verified farm supply by crop, province, and harvest readiness stage.")}</p>
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-border bg-card p-4 md:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={tr("Search listings...")}
            className="h-10 w-full rounded-lg border border-input bg-background pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={cropId}
          onChange={(e) => setCropId(e.target.value)}
          className="h-10 rounded-lg border border-input bg-background px-3 text-sm"
        >
          <option value="">{tr("All Crops")}</option>
          {(data?.crops ?? []).map((c) => (
            <option key={c.id} value={c.id}>
              {lang === "km" && c.name_km ? c.name_km : c.name_en} ({c.variety})
            </option>
          ))}
        </select>
        <select
          value={province}
          onChange={(e) => setProvince(e.target.value)}
          className="h-10 rounded-lg border border-input bg-background px-3 text-sm"
        >
          <option value="">{tr("All Provinces")}</option>
          {[...new Set([...pins.map((p) => p.province), ...(province ? [province] : [])])].sort().map((p) => (
            <option key={p} value={p}>{tr(p)}</option>
          ))}
        </select>
        <select
          value={stage}
          onChange={(e) => setStage(e.target.value)}
          className="h-10 rounded-lg border border-input bg-background px-3 text-sm"
        >
          <option value="">{tr("All Stages")}</option>
          <option value="AVAILABLE">{tr("AVAILABLE")}</option>
          <option value="READY">{tr("READY")}</option>
          <option value="GROWING">{tr("GROWING")}</option>
        </select>
      </div>

      {err && <p role="alert" className="rounded-xl border border-danger/25 bg-danger-soft p-4 text-sm text-danger khmer-safe">{tr(err)}</p>}
      {saved && data && <SavedCopyNote at={data.refreshed_at} />}
      {pins.length > 0 && <SupplyMap pins={pins} selected={province} onSelect={setProvince} />}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {(data?.listings ?? []).map((item) => (
          <div key={item.id} className="flex flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="rounded-full border border-success/25 bg-success-soft px-2.5 py-0.5 font-semibold text-success">
                  {tr(item.stage)}
                </span>
                <span className="font-mono text-muted-foreground">{item.doc_no}</span>
              </div>
              <h3 className="text-sm font-bold text-foreground khmer-safe">{item.headline}</h3>
              <p className="text-xs text-muted-foreground">
                {lang === "km" && item.crop_name_km ? item.crop_name_km : item.crop_name_en} · {item.variety}
              </p>
              <div className="flex gap-4 text-xs text-muted-foreground">
                <span className="inline-flex items-center gap-1"><MapPin className="size-3.5 text-primary" /> {tr(item.province)}</span>
                <span className="inline-flex items-center gap-1"><Calendar className="size-3.5 text-primary" /> {item.harvest_from}</span>
              </div>
              <p className="text-xs text-muted-foreground">
                {item.farm_name} {item.farm_verified && <BadgeCheck className="inline size-3.5 text-success" />}
              </p>
            </div>
            <div className="mt-4 flex items-end justify-between border-t border-border pt-3">
              <div>
                <p className="font-bold tabular-nums text-foreground">{formatPrice(item.rate, item.currency)} / {item.unit}</p>
                <p className="text-[11px] tabular-nums text-muted-foreground">{item.currency === "USD" && fx ? `${formatKHR(item.rate, fx)} · ` : ""}{Math.round(item.available)} {item.unit}</p>
              </div>
              <Link href={`/portal?listing=${item.id}`} className="inline-flex h-8 items-center rounded-lg bg-primary px-3 text-xs font-semibold text-primary-foreground">
                {tr("Reserve")}
              </Link>
            </div>
          </div>
        ))}
        {data && data.listings.length === 0 && (
          <div className="col-span-full rounded-xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
            {tr("No listings match your filters.")}
          </div>
        )}
      </div>
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-muted-foreground">...</div>}>
      <SearchInner />
    </Suspense>
  );
}
