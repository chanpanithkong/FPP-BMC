"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Activity, BarChart3, CalendarDays, Gauge, Plus, Store, TrendingUp } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch, formatUSD } from "@/lib/api";
import { Donut, TrendChart } from "@/components/charts";
import { DashboardSkeleton } from "@/components/skeletons";
import { fmtDateTime, fmtKg, humanize } from "@/lib/format";
import { Button, Card, cn, PageHeader, StatCard } from "@/components/ui";

type Period = "TODAY" | "7D" | "MTD" | "YTD";
const PERIODS: Period[] = ["TODAY", "7D", "MTD", "YTD"];

interface Kpi {
  key: string;
  label: string;
  value: number;
  format?: "number" | "usd" | "percent" | "kg";
  href?: string;
}

interface Summary {
  period?: Period;
  kpis: Kpi[];
  series: Record<string, string | number>[];
  revenue_series?: Record<string, string | number>[];
  mix?: { name: string; value: number }[];
  recent_activity: { action: string; entity_type: string; entity_id: string; created_at: string }[];
}

function fmt(k: Kpi) {
  if (k.format === "usd") return formatUSD(k.value);
  if (k.format === "kg") return fmtKg(k.value);
  if (k.format === "percent") return `${k.value.toFixed(1)}%`;
  return k.value.toLocaleString("en-US");
}

export default function DashboardPage() {
  const { user, t, tr, lang, can } = useAuth();
  const [period, setPeriod] = useState<Period>("YTD");
  const [data, setData] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");

  useEffect(() => {
    setLoading(true);
    setErr("");
    apiFetch<Summary>(`/dashboard/summary?period=${period}`)
      .then(setData)
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  }, [period]);

  if (loading && !data) {
    return <DashboardSkeleton />;
  }

  const displayName = user ? (lang === "km" && user.full_name_km ? user.full_name_km : user.full_name_en) : "";
  const totalMix = (data?.mix ?? []).reduce((s, d) => s + d.value, 0);

  return (
    <div className="space-y-5">
      <PageHeader
        title={displayName ? `${tr("Welcome")}, ${displayName}` : t.nav.dashboard}
        subtitle={tr("Key figures and recent activity")}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <div role="group" aria-label={tr("Period")} className="inline-flex h-9 items-center rounded-lg border border-border bg-card p-0.5">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPeriod(p)}
                  className={cn(
                    "h-8 cursor-pointer rounded-md px-2.5 text-xs font-semibold whitespace-nowrap transition-colors",
                    period === p ? "bg-primary text-primary-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  {p}
                </button>
              ))}
            </div>
            {can("listings", "view") && (
              <Link href="/mkt/listings?create=1">
                <Button className="h-9 whitespace-nowrap">
                  <Plus className="size-4" /> {tr("New listing")}
                </Button>
              </Link>
            )}
            {can("governance", "view") && (
              <Link href="/reports">
                <Button variant="secondary" className="h-9 whitespace-nowrap">
                  <BarChart3 className="size-4" /> {tr("Reports")}
                </Button>
              </Link>
            )}
          </div>
        }
      />

      {err && <Card className="border-danger/25 bg-danger-soft p-4 text-sm text-danger">{err}</Card>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(data?.kpis ?? []).map((k) => (
          <Link key={k.key} href={k.href ?? "/"} className="rounded-xl focus-visible:ring-2 focus-visible:ring-ring">
            <StatCard label={k.label} value={fmt(k)} icon={<Gauge className="size-4" />} />
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {(data?.series ?? []).length > 0 && (
          <Card className="p-5 lg:col-span-2">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold khmer-safe">
              <CalendarDays className="size-4 text-primary" /> {tr("Expected harvest by month")}
            </h2>
            <TrendChart data={data!.series} xKey="label" format={fmtKg} series={[{ key: "expected_kg", label: tr("Expected harvest (kg)") }]} />
          </Card>
        )}

        {(data?.mix ?? []).length > 0 && (
          <Card className="p-5">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold khmer-safe">
              <Store className="size-4 text-primary" /> {tr("Active listings by crop")}
            </h2>
            <Donut data={data!.mix!} centre={String(totalMix)} sub={tr("Published listings")} />
          </Card>
        )}
      </div>

      {(data?.revenue_series ?? []).length > 0 && (
        <Card className="p-5">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold khmer-safe">
            <TrendingUp className="size-4 text-primary" /> {tr("Settlement volume")} ({period})
          </h2>
          <TrendChart
            data={data!.revenue_series!}
            xKey="label"
            format={formatUSD}
            series={[
              { key: "invoiced_usd", label: tr("Invoiced (USD)") },
              { key: "collected_usd", label: tr("Collected (USD)") },
            ]}
          />
        </Card>
      )}

      <Card className="p-5">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold khmer-safe">
          <Activity className="size-4 text-primary" /> {tr("Recent Activity")}
        </h2>
        <ul className="divide-y divide-border text-sm">
          {(data?.recent_activity ?? []).map((a, i) => (
            <li key={i} className="flex items-center justify-between gap-4 py-2.5">
              <span>
                <b className="font-medium khmer-safe">{tr(humanize(a.action))}</b> · <span className="khmer-safe">{tr(a.entity_type)}</span>
              </span>
              <span className="text-xs tabular-nums text-muted-foreground">{fmtDateTime(a.created_at, lang)}</span>
            </li>
          ))}
          {data && data.recent_activity.length === 0 && <li className="py-6 text-center text-muted-foreground">{t.common.empty}</li>}
        </ul>
      </Card>
    </div>
  );
}
