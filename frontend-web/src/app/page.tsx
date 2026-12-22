"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BadgeCheck, Calendar, Gavel, MapPin, Search, ShieldCheck, Sprout, Store, TrendingUp } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";
import { fetchCatalogue, formatKHR, formatPrice, formatUSD, type StorefrontData } from "@/lib/api";
import { SavedCopyNote } from "@/components/saved-copy-note";
import { StorefrontSkeleton } from "@/components/skeletons";

function stageBadge(stage: string) {
  if (stage === "AVAILABLE") return "border-success/25 bg-success-soft text-success";
  if (stage === "READY") return "border-info/25 bg-info-soft text-info";
  return "border-warning/30 bg-warning-soft text-warning";
}

export default function HomePage() {
  const { tr, lang, setOperator } = useWebAuth();
  const router = useRouter();
  const [data, setData] = useState<StorefrontData | null>(null);
  const [q, setQ] = useState("");
  const [err, setErr] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetchCatalogue<StorefrontData>("/public/storefront?limit=12", "home")
      .then(({ data: d, saved: old }) => {
        setData(d);
        setSaved(old);
        if (d?.operator) setOperator(d.operator);
      })
      .catch((e) => setErr(e.message));
  }, [setOperator]);

  if (!data && !err) return <StorefrontSkeleton />;

  const fx = data?.operator?.exchange_rate_khr;

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-8 lg:px-8">
      {/* Hero */}
      <section className="rounded-2xl border border-border bg-gradient-to-br from-primary/12 via-card to-accent/40 p-6 sm:p-10">
        <div className="max-w-3xl space-y-4">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-success/25 bg-success-soft px-3 py-1 text-xs font-semibold text-success">
            <ShieldCheck className="size-3.5" /> {tr("Verified Farm-to-Buyer Marketplace")}
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-4xl khmer-safe">
            {tr("Source verified Cambodian harvests directly from farms and cooperatives")}
          </h1>
          <p className="text-sm text-muted-foreground khmer-safe">
            {tr("Browse live growing, harvest-ready, and physically available produce with transparent market price bulletins and atomic reservations.")}
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              router.push(`/search${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`);
            }}
            className="flex flex-col gap-2 pt-2 sm:flex-row"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-muted-foreground" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={tr("Search crop, variety, province, or listing code...")}
                className="h-11 w-full rounded-xl border border-input bg-card pl-10 pr-4 text-sm text-foreground shadow-sm focus:border-ring focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="h-11 shrink-0 cursor-pointer rounded-xl bg-primary px-6 text-sm font-semibold text-primary-foreground shadow-sm hover:bg-primary/90 whitespace-nowrap"
            >
              {tr("Find Produce")}
            </button>
          </form>
        </div>
      </section>

      {err && <div className="rounded-xl border border-danger/25 bg-danger-soft p-4 text-sm text-danger khmer-safe">{tr(err)}</div>}
      {saved && data && <SavedCopyNote at={data.refreshed_at} />}

      {/* Live Marketplace KPIs */}
      {data && (
        <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            { label: "Active Listings", val: data.stats.active_listings, icon: Store },
            { label: "Verified Farms", val: data.stats.verified_farms, icon: BadgeCheck },
            { label: "Active Crops", val: data.stats.active_crops, icon: Sprout },
            { label: "Provinces Covered", val: data.stats.provinces_covered, icon: MapPin },
          ].map((k) => {
            const Icon = k.icon;
            return (
              <div key={k.label} className="rounded-xl border border-border bg-card p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span className="khmer-safe">{tr(k.label)}</span>
                  <Icon className="size-4 text-primary" />
                </div>
                <p className="mt-2 text-2xl font-bold tabular-nums text-foreground">{k.val.toLocaleString("en-US")}</p>
              </div>
            );
          })}
        </section>
      )}

      {/* Trending Provinces (Ranked Live by Supply) */}
      {(data?.trending_provinces ?? []).length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-foreground khmer-safe">{tr("Active Producing Provinces")}</h2>
            <Link href="/search" className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline">
              {tr("View all")} <ArrowRight className="size-3.5" />
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {data!.trending_provinces.map((p) => (
              <Link
                key={p.province}
                href={`/search?province=${encodeURIComponent(p.province)}`}
                className="rounded-xl border border-border bg-card p-3.5 transition-colors hover:border-primary/40 hover:bg-accent/40"
              >
                <p className="font-semibold text-foreground khmer-safe">{tr(p.province)}</p>
                <p className="mt-1 text-xs tabular-nums text-muted-foreground">
                  {p.listing_count} {tr("listings")} · {Math.round(p.available_kg).toLocaleString("en-US")} kg
                </p>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Live Produce Listings */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-foreground khmer-safe">{tr("Live Produce Listings")}</h2>
          <Link href="/search" className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline">
            {tr("Browse all listings")} <ArrowRight className="size-3.5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {(data?.listings ?? []).map((item) => (
            <div key={item.id} className="flex flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-sm transition-shadow hover:shadow-md">
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${stageBadge(item.stage)}`}>
                    {tr(item.stage)}
                  </span>
                  <span className="font-mono text-[11px] text-muted-foreground">{item.doc_no}</span>
                </div>
                <h3 className="text-sm font-bold text-foreground khmer-safe">{item.headline}</h3>
                <p className="text-xs text-muted-foreground khmer-safe">
                  {lang === "km" && item.crop_name_km ? item.crop_name_km : item.crop_name_en} · {item.variety} · {tr("Grade")} {item.grade}
                </p>
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                  <span className="inline-flex items-center gap-1"><MapPin className="size-3.5 text-primary" /> {tr(item.province)}</span>
                  <span className="inline-flex items-center gap-1"><Calendar className="size-3.5 text-primary" /> {item.harvest_from}</span>
                </div>
                <p className="text-xs text-muted-foreground">
                  {item.farm_name} {item.farm_verified && <BadgeCheck className="inline size-3.5 text-success" />}
                </p>
              </div>
              <div className="mt-4 flex items-end justify-between border-t border-border pt-3">
                <div>
                  <p className="text-base font-bold tabular-nums text-foreground">
                    {formatPrice(item.rate, item.currency)} <span className="text-xs font-normal text-muted-foreground">/ {item.unit}</span>
                  </p>
                  <p className="text-[11px] tabular-nums text-muted-foreground">
                    {item.currency === "USD" && fx ? `${formatKHR(item.rate, fx)} · ` : ""}{Math.round(item.available).toLocaleString("en-US")} {item.unit}
                  </p>
                </div>
                <Link
                  href={`/portal?listing=${item.id}`}
                  className="inline-flex h-8 items-center rounded-lg bg-primary px-3 text-xs font-semibold text-primary-foreground hover:bg-primary/90 whitespace-nowrap"
                >
                  {tr("Reserve")}
                </Link>
              </div>
            </div>
          ))}
          {(data?.listings ?? []).length === 0 && (
            <div className="col-span-full rounded-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
              {tr("No published produce listings available right now.")}
            </div>
          )}
        </div>
      </section>

      {/* Price Bulletins & Auctions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-foreground">
              <TrendingUp className="size-4 text-primary" /> {tr("Verified Market Price Bulletins")}
            </h2>
            <Link href="/prices" className="text-xs font-semibold text-primary hover:underline">{tr("View all")}</Link>
          </div>
          <div className="divide-y divide-border text-xs">
            {(data?.price_bulletins ?? []).slice(0, 5).map((b) => (
              <div key={b.id} className="flex items-center justify-between py-2.5">
                <div>
                  <p className="font-semibold text-foreground khmer-safe">
                    {lang === "km" && b.crop_name_km ? b.crop_name_km : b.crop_name_en} ({b.grade})
                  </p>
                  <p className="text-muted-foreground">{b.area} · {b.sample_count} {tr("samples")}</p>
                </div>
                <p className="font-mono font-bold tabular-nums text-foreground">
                  {b.median !== null ? `${formatUSD(b.median)}/${b.unit}` : "—"}
                </p>
              </div>
            ))}
            {(data?.price_bulletins ?? []).length === 0 && (
              <p className="py-4 text-center text-muted-foreground">{tr("No published bulletins yet.")}</p>
            )}
          </div>
        </section>

        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-foreground">
              <Gavel className="size-4 text-primary" /> {tr("Open Harvest Auctions")}
            </h2>
            <Link href="/prices" className="text-xs font-semibold text-primary hover:underline">{tr("View all")}</Link>
          </div>
          <div className="divide-y divide-border text-xs">
            {(data?.auctions ?? []).map((a) => (
              <div key={a.id} className="flex items-center justify-between py-2.5">
                <div>
                  <p className="font-semibold text-foreground khmer-safe">{a.headline}</p>
                  <p className="text-muted-foreground">{a.doc_no} · {a.province}</p>
                </div>
                <p className="font-mono font-bold tabular-nums text-primary">{formatUSD(a.minimum_rate)}</p>
              </div>
            ))}
            {(data?.auctions ?? []).length === 0 && (
              <p className="py-4 text-center text-muted-foreground">{tr("No open auctions right now.")}</p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
