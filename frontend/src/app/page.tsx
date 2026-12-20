"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Activity, CalendarDays, Gauge } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch, formatUSD } from "@/lib/api";
import { TrendChart } from "@/components/charts";
import { fmtDateTime, fmtKg, humanize } from "@/lib/format";
import { Card, PageHeader, StatCard } from "@/components/ui";

interface Kpi {
  key: string;
  label: string;
  value: number;
  format?: "number" | "usd" | "percent" | "kg";
  href?: string;
}

interface Summary {
  kpis: Kpi[];
  series: Record<string, string | number>[];
  recent_activity: { action: string; entity_type: string; entity_id: string; created_at: string }[];
}

function fmt(k: Kpi) {
  if (k.format === "usd") return formatUSD(k.value);
  if (k.format === "kg") return fmtKg(k.value);
  if (k.format === "percent") return `${k.value.toFixed(1)}%`;
  return k.value.toLocaleString("en-US");
}

export default function DashboardPage() {
  const { t, tr, lang } = useAuth();
  const [data, setData] = useState<Summary | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    apiFetch<Summary>("/dashboard/summary").then(setData).catch((e) => setErr(e.message));
  }, []);

  return (
    <div className="space-y-5">
      <PageHeader title={t.nav.dashboard} subtitle={tr("Key figures and recent activity")} />
      {err && <Card className="p-4 text-sm text-danger">{err}</Card>}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(data?.kpis ?? []).map((k) => (
          <Link key={k.key} href={k.href ?? "/"} className="rounded-xl focus-visible:ring-2 focus-visible:ring-ring">
            <StatCard label={k.label} value={fmt(k)} icon={<Gauge className="size-4" />} />
          </Link>
        ))}
      </div>
      {(data?.series ?? []).length > 0 && (
        <Card className="p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold khmer-safe">
            <CalendarDays className="size-4 text-primary" /> {tr("Expected harvest by month")}
          </h2>
          <TrendChart data={data!.series} xKey="label" format={fmtKg} series={[{ key: "expected_kg", label: tr("Expected harvest (kg)") }]} />
        </Card>
      )}
      <Card className="p-4">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
          <Activity className="size-4 text-primary" /> {tr("Recent Activity")}
        </h2>
        <ul className="divide-y divide-border text-sm">
          {(data?.recent_activity ?? []).map((a, i) => (
            <li key={i} className="flex items-center justify-between py-2">
              <span>
                <b className="font-medium khmer-safe">{tr(humanize(a.action))}</b> · <span className="khmer-safe">{tr(a.entity_type)}</span>
              </span>
              <span className="text-xs text-muted-foreground">{fmtDateTime(a.created_at, lang)}</span>
            </li>
          ))}
          {data && data.recent_activity.length === 0 && <li className="py-6 text-center text-muted-foreground">{t.common.empty}</li>}
        </ul>
      </Card>
    </div>
  );
}
