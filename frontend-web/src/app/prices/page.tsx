"use client";

import React, { useEffect, useState } from "react";
import { Gavel, TrendingUp } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";
import { apiFetch, formatUSD, type StorefrontData } from "@/lib/api";

export default function PricesPage() {
  const { tr, lang } = useWebAuth();
  const [data, setData] = useState<StorefrontData | null>(null);

  useEffect(() => {
    apiFetch<StorefrontData>("/public/storefront?limit=1").then(setData).catch(() => null);
  }, []);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground khmer-safe">{tr("Market Prices & Open Auctions")}</h1>
        <p className="text-sm text-muted-foreground khmer-safe">{tr("Moderator-verified median farmgate prices and active competitive bidding sessions.")}</p>
      </div>

      <section className="rounded-xl border border-border bg-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-border px-5 py-3.5">
          <TrendingUp className="size-4 text-primary" />
          <h2 className="text-sm font-bold text-foreground">{tr("Published Price Bulletins")}</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs">
            <thead>
              <tr className="border-b border-border bg-muted/40 text-left">
                <th className="px-4 py-2.5 font-semibold">{tr("Crop")}</th>
                <th className="px-4 py-2.5 font-semibold">{tr("Province")}</th>
                <th className="px-4 py-2.5 font-semibold">{tr("Grade")}</th>
                <th className="px-4 py-2.5 text-right font-semibold">{tr("Median Price")}</th>
                <th className="px-4 py-2.5 text-right font-semibold">{tr("Samples")}</th>
                <th className="px-4 py-2.5 text-right font-semibold">{tr("Date")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(data?.price_bulletins ?? []).map((b) => (
                <tr key={b.id}>
                  <td className="px-4 py-2.5 font-semibold khmer-safe">
                    {lang === "km" && b.crop_name_km ? b.crop_name_km : b.crop_name_en} ({b.variety})
                  </td>
                  <td className="px-4 py-2.5">{b.area}</td>
                  <td className="px-4 py-2.5">{b.grade}</td>
                  <td className="px-4 py-2.5 text-right font-mono font-bold tabular-nums">
                    {b.median !== null ? `${formatUSD(b.median)}/${b.unit}` : "—"}
                  </td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{b.sample_count}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-muted-foreground">{b.period_on}</td>
                </tr>
              ))}
              {(data?.price_bulletins ?? []).length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-muted-foreground">{tr("No published bulletins yet.")}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-border bg-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-border px-5 py-3.5">
          <Gavel className="size-4 text-primary" />
          <h2 className="text-sm font-bold text-foreground">{tr("Open Harvest Auctions")}</h2>
        </div>
        <div className="divide-y divide-border p-4 text-xs">
          {(data?.auctions ?? []).map((a) => (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div>
                <p className="font-semibold text-foreground khmer-safe">{a.headline}</p>
                <p className="text-muted-foreground">{a.doc_no} · {a.province}</p>
              </div>
              <div className="text-right tabular-nums">
                <p className="font-mono font-bold text-primary">{tr("Opening")}: {formatUSD(a.minimum_rate)}</p>
                <p className="text-muted-foreground">{tr("Closes")}: {new Date(a.closes_at).toLocaleString()}</p>
              </div>
            </div>
          ))}
          {(data?.auctions ?? []).length === 0 && (
            <p className="py-6 text-center text-muted-foreground">{tr("No open auctions right now.")}</p>
          )}
        </div>
      </section>
    </div>
  );
}
