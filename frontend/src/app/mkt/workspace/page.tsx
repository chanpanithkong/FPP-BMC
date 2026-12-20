"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { BadgeCheck, BellPlus, Search, Sprout } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Photo, StatusBadge } from "@/components/cell";
import { ResourceForm } from "@/components/resource-form";
import { useCtx } from "@/components/resource-page";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { fmtDate, fmtKg, fmtMoney, localDay } from "@/lib/format";
import { UNIT } from "@/lib/resource-kit";
import { PROVINCES, RESOURCES, type Row } from "@/lib/resources";
import { Button, Card, Input, PageHeader, Select } from "@/components/ui";

type F = Record<string, string>;
const EMPTY: F = { crop_id: "", province: "", quantity: "", harvest_from: "", harvest_to: "", max_price: "", currency: "", grade: "", fulfillment: "", stage: "" };

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  const { tr } = useAuth();
  return (
    <label className="grid gap-1.5 text-xs font-medium text-muted-foreground khmer-safe">
      {tr(label)}
      {children}
    </label>
  );
}

function ListingCard({ x, highlight, onReserve }: { x: Row; highlight: boolean; onReserve: (x: Row) => void }) {
  const { tr, lang, can } = useAuth();
  const name = lang === "km" && x.crop_name_km ? x.crop_name_km : x.crop_name_en;
  return (
    <Card className={`flex flex-col overflow-hidden ${highlight ? "ring-2 ring-primary/50" : ""}`}>
      {x.photos?.[0] ? (
        <Photo id={x.photos[0].id} caption={x.photos[0].caption} className="h-40 w-full rounded-none border-0" />
      ) : (
        <div className="grid h-24 place-items-center bg-accent/60 text-primary"><Sprout className="size-8" /></div>
      )}
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h3 className="font-semibold text-foreground khmer-safe">{x.headline}</h3>
            <p className="text-sm text-muted-foreground khmer-safe">{name} {x.variety} · {tr("Grade")} {x.grade}</p>
          </div>
          <StatusBadge value={x.stage} />
        </div>
        <p className="text-lg font-semibold tabular-nums">{fmtMoney(x.rate, x.currency)} <span className="text-sm font-normal text-muted-foreground">/kg</span></p>
        <dl className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-sm">
          <dt className="text-muted-foreground khmer-safe">{tr("Available")}</dt><dd className="text-right tabular-nums">{fmtKg(x.available)}</dd>
          <dt className="text-muted-foreground khmer-safe">{tr("Minimum order")}</dt><dd className="text-right tabular-nums">{fmtKg(x.minimum)}</dd>
          <dt className="text-muted-foreground khmer-safe">{tr("Harvest")}</dt><dd className="text-right tabular-nums">{fmtDate(x.harvest_from, lang)} – {fmtDate(x.harvest_to, lang)}</dd>
        </dl>
        <p className="flex items-center gap-1.5 text-sm text-muted-foreground khmer-safe">
          {x.farm_verified && <BadgeCheck className="size-4 shrink-0 text-success" aria-label={tr("Verified")} />}
          {x.farm_name}, {x.public_area}
        </p>
        <div className="mt-auto flex flex-wrap gap-2 pt-1">
          {!x.is_mine && can("orders", "create") && <Button size="sm" onClick={() => onReserve(x)}>{tr("Reserve")}</Button>}
          {!x.is_mine && can("negotiations", "create") && <Link href={`/neg/offers?create=1&listing_id=${x.id}`}><Button size="sm" variant="outline">{tr("Make an offer")}</Button></Link>}
          <Link href={`/mkt/listings?open=${x.id}`}><Button size="sm" variant="ghost">{tr("Details")}</Button></Link>
        </div>
      </div>
    </Card>
  );
}

function Discovery() {
  const { tr, lang, can } = useAuth();
  const ctx = useCtx();
  const router = useRouter();
  const params = useSearchParams();
  const wanted = params.get("listing");
  const saved = params.get("search");
  const [f, setF] = useState<F>(EMPTY);
  const [sort, setSort] = useState("harvest");
  const [crops, setCrops] = useState<Row[]>([]);
  const [bulletins, setBulletins] = useState<Row[]>([]);
  const [results, setResults] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  const [reserve, setReserve] = useState<Row | null>(null);
  const [watch, setWatch] = useState(false);
  const set = (k: string) => (e: { target: { value: string } }) => setF((s) => ({ ...s, [k]: e.target.value }));
  const canSearch = can("listings", "manage");

  const run = useCallback(
    async (filters: F, order: string) => {
      setError("");
      try {
        if (canSearch) {
          const body = { filters: Object.fromEntries(Object.entries(filters).filter(([, v]) => v)), sort_order: order };
          setResults((await apiFetch<{ results: Row[] }>("/searches/run", { method: "POST", body: JSON.stringify(body) })).results);
        } else {
          setResults((await apiFetchPage<Row>("/listings?status=PUBLISHED&page_size=100")).data);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [canSearch]
  );

  useEffect(() => {
    apiFetchPage<Row>("/crops?page_size=100").then((d) => setCrops(d.data.filter((c) => c.state === "PUBLISHED"))).catch(() => undefined);
    if (can("demand")) apiFetchPage<Row>("/price-bulletins?page_size=100").then((d) => setBulletins(d.data)).catch(() => undefined);
  }, [can]);

  // First view: a saved search, one shared listing, or everything on sale. Browsing alone is not stored as a search.
  useEffect(() => {
    (async () => {
      if (saved) {
        const s = await apiFetch<Row>(`/searches/${saved}`);
        const next = { ...EMPTY, ...Object.fromEntries(Object.entries(s.filters as Row).map(([k, v]) => [k, String(v)])) };
        setF(next);
        setSort(s.sort_order);
        await run(next, s.sort_order);
      } else if (wanted) {
        setResults([await apiFetch<Row>(`/listings/${wanted}`)]);
      } else {
        setResults((await apiFetchPage<Row>("/listings?status=PUBLISHED&page_size=100")).data.filter((x) => Number(x.available) > 0));
      }
    })().catch((e) => setError(e.message));
  }, [saved, wanted, run]);

  const prices = bulletins.filter((b) => b.median && (!f.crop_id || b.crop_id === f.crop_id) && (!f.province || b.area === f.province)).slice(0, 4);

  return (
    <div className="space-y-5">
      <PageHeader title="Find produce" subtitle="Search harvests across farms by crop, date, place and price." />
      <Card className="p-4">
        <form className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5" onSubmit={(e) => { e.preventDefault(); void run(f, sort); }}>
          <Field label="Crop">
            <Select value={f.crop_id} onChange={set("crop_id")}>
              <option value="">{tr("All crops")}</option>
              {crops.map((c) => <option key={c.id} value={c.id}>{`${lang === "km" ? c.name_km : c.name_en} ${c.variety}`}</option>)}
            </Select>
          </Field>
          <Field label="Province">
            <Select value={f.province} onChange={set("province")}><option value="">{tr("All provinces")}</option>{PROVINCES.map((p) => <option key={p} value={p}>{tr(p)}</option>)}</Select>
          </Field>
          <Field label="Quantity (kg)"><Input inputMode="decimal" value={f.quantity} onChange={set("quantity")} /></Field>
          <Field label="Harvest from"><Input type="date" value={f.harvest_from} onChange={set("harvest_from")} /></Field>
          <Field label="Harvest to"><Input type="date" value={f.harvest_to} onChange={set("harvest_to")} /></Field>
          <Field label="Highest price per kg"><Input inputMode="decimal" value={f.max_price} onChange={(e) => setF((s) => ({ ...s, max_price: e.target.value, currency: s.currency || "USD" }))} /></Field>
          <Field label="Currency"><Select value={f.currency} onChange={set("currency")}><option value="">{tr("Any")}</option><option>USD</option><option>KHR</option></Select></Field>
          <Field label="Harvest stage">
            <Select value={f.stage} onChange={set("stage")}><option value="">{tr("Any")}</option><option value="GROWING">{tr("Growing")}</option><option value="READY">{tr("Ready")}</option><option value="AVAILABLE">{tr("In stock")}</option></Select>
          </Field>
          <Field label="Order by">
            <Select value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="harvest">{tr("Earliest harvest")}</option><option value="price">{tr("Lowest price")}</option><option value="-price">{tr("Highest price")}</option><option value="-available">{tr("Largest quantity")}</option><option value="newest">{tr("Newest listing")}</option>
            </Select>
          </Field>
          <div className="flex items-end gap-2">
            <Button type="submit" className="flex-1" disabled={!canSearch}><Search className="size-4" /> {tr("Search")}</Button>
            {can("listings", "create") && !ctx.canSell && (
              <Button type="button" variant="outline" tooltip={tr("Alert me about new matches")} aria-label={tr("Alert me about new matches")} onClick={() => setWatch(true)}><BellPlus className="size-4" /></Button>
            )}
          </div>
        </form>
        {prices.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-x-6 gap-y-1 border-t border-border pt-3 text-sm khmer-safe">
            <span className="font-medium">{tr("Market price")}</span>
            {prices.map((b) => (
              <Link key={b.id} href={`/src/price-bulletins?open=${b.id}`} className="text-muted-foreground hover:text-foreground">
                {b.crop_label} {b.grade}, {tr(b.area)}: <b className="text-foreground tabular-nums">{fmtMoney(b.median, b.currency)}/kg</b> ({fmtDate(b.period_on, lang)})
              </Link>
            ))}
          </div>
        )}
      </Card>
      {error && <p role="alert" className="rounded-lg bg-danger-soft px-3.5 py-2.5 text-sm text-danger khmer-safe">{error}</p>}
      {results && results.length === 0 && !error && <Card className="p-10 text-center text-sm text-muted-foreground khmer-safe">{tr("No produce matches. Widen the dates or the price, or save an alert.")}</Card>}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {(results ?? []).map((x) => <ListingCard key={x.id} x={x} highlight={x.id === wanted} onReserve={setReserve} />)}
      </div>
      {reserve && (
        <ResourceForm
          title={reserve.headline}
          fields={[UNIT, { name: "quantity", label: "Quantity", type: "number", required: true, default: reserve.minimum }]}
          note="The quantity is held for a few minutes while you place the order"
          submitLabel="Reserve"
          ctx={ctx}
          onClose={() => setReserve(null)}
          send={async (body, key) => {
            const r = await apiFetch<Row>("/reservations", { method: "POST", headers: { "Idempotency-Key": key }, body: JSON.stringify({ listing_id: reserve.id, ...(body as Row) }) });
            router.push(`/res/reservations?open=${r.id}`);
          }}
        />
      )}
      {watch && (
        <ResourceForm
          title="New watchlist"
          fields={RESOURCES["mkt/watchlists"].create!.fields}
          preset={{ crop_id: f.crop_id, area: f.province, earliest: f.harvest_from || localDay(), latest: f.harvest_to || localDay(90), min_qty: f.quantity || "500", max_price: f.max_price, currency: f.currency || "USD" }}
          submitLabel="Save"
          ctx={ctx}
          onClose={() => setWatch(false)}
          send={async (body, key) => {
            const w = await apiFetch<Row>("/watchlists", { method: "POST", headers: { "Idempotency-Key": key }, body: JSON.stringify(body) });
            router.push(`/mkt/watchlists?open=${w.id}`);
          }}
        />
      )}
    </div>
  );
}

export default function Page() {
  return <Suspense><Discovery /></Suspense>;
}
