"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, Coins, Database, Download, HardDrive, Save, ScrollText, ShieldCheck, Users } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch, downloadFile } from "@/lib/api";
import { Badge, Button, Card, cn, Input, PageHeader, Select, StatCard } from "@/components/ui";
import { Retention } from "@/components/settings/retention";
import { ExchangeRates } from "@/components/settings/exchange-rates";
import { RbacMatrixPanel } from "@/components/settings/rbac-matrix-panel";

interface Settings {
  org_name_en: string;
  org_name_km: string;
  address: string;
  phone: string;
  email: string;
  vat_tin?: string;
  default_lang: "en" | "km" | "zh";
  exchange_rate_khr: number | null;
  vat_rate_pct: number;
  khr_rounding_step: number;
  number_prefixes: Record<string, string>;
}

interface SystemHealth {
  version: string;
  environment: string;
  timezone: string;
  checked_at: string;
  counts: Record<string, number>;
  integrations: { name: string; status: string; detail: string }[];
  backup: { status: string; files: number; latest_file: string | null; latest_at: string | null; latest_size_bytes: number };
  recent_jobs: { job_name: string; status: string; summary: string; ran_at: string }[];
}

type Tab = "profile" | "rbac" | "system" | "audit";

export default function SettingsPage() {
  const { tr, can, user, setExchangeRate } = useAuth();
  const [tab, setTab] = useState<Tab>("profile");
  const [s, setS] = useState<Settings | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [msg, setMsg] = useState("");
  const editable = can("settings", "update");

  useEffect(() => {
    apiFetch<Settings>("/settings").then(setS).catch((e) => setMsg(e.message));
    apiFetch<SystemHealth>("/system/health").then(setHealth).catch(() => null);
  }, []);

  if (!s) return <div className="text-sm text-muted-foreground">{msg || tr("Loading data...")}</div>;

  const field = (key: keyof Settings, label: string, type = "text") => (
    <label className="text-xs font-medium text-muted-foreground khmer-safe">
      {tr(label)}
      <Input
        type={type}
        disabled={!editable}
        value={String(s[key] ?? "")}
        onChange={(e) => setS({ ...s, [key]: type === "number" ? Number(e.target.value) : e.target.value })}
      />
    </label>
  );

  const save = async () => {
    setMsg("");
    try {
      const { org_name_en, org_name_km, address, phone, email, vat_tin, default_lang, vat_rate_pct, khr_rounding_step, number_prefixes } = s;
      setS(await apiFetch<Settings>("/settings", { method: "PATCH", body: JSON.stringify({ org_name_en, org_name_km, address, phone, email, vat_tin, default_lang, vat_rate_pct, khr_rounding_step, number_prefixes }) }));
      setMsg(tr("Settings saved"));
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : tr("Save failed"));
    }
  };

  const exportBackup = async () => {
    try {
      await downloadFile("/system/backup/export", "kampufarm_snapshot.json");
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : tr("Export failed"));
    }
  };

  const tabs: { id: Tab; label: string; icon: React.FC<{ className?: string }> }[] = [
    { id: "profile", label: "Profile & Currency", icon: Building2 },
    { id: "rbac", label: "RBAC Matrix", icon: ShieldCheck },
    { id: "system", label: "System & Backup", icon: Database },
    { id: "audit", label: "Users & Audit", icon: ScrollText },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title={tr("Settings")}
        subtitle={tr("Organisation profile, localisation, currency, RBAC and system health")}
        action={
          tab === "profile" && editable ? (
            <Button variant="secondary" onClick={save} className="h-9">
              <Save className="h-4 w-4" /> {tr("Save")}
            </Button>
          ) : tab === "system" && editable ? (
            <Button variant="secondary" onClick={exportBackup} className="h-9">
              <Download className="h-4 w-4" /> {tr("Export Snapshot")}
            </Button>
          ) : undefined
        }
      />

      {/* Top KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label={tr("Active FX Rate")} value={s.exchange_rate_khr ? `៛${Math.round(s.exchange_rate_khr).toLocaleString("en-US")}` : "—"} icon={<Coins className="size-4" />} />
        <StatCard label={tr("Registered Users")} value={String(health?.counts?.users ?? "—")} icon={<Users className="size-4" />} />
        <StatCard label={tr("Published Listings")} value={String(health?.counts?.listings ?? "—")} icon={<Building2 className="size-4" />} />
        <StatCard label={tr("Backup Archives")} value={String(health?.backup?.files ?? 0)} icon={<HardDrive className="size-4" />} />
      </div>

      {/* Categorized Icon Tab Rail */}
      <div className="flex flex-wrap items-center gap-2 border-b border-border pb-3">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={cn(
                "flex h-9 cursor-pointer items-center gap-2 rounded-lg border px-3.5 text-xs font-semibold whitespace-nowrap transition-colors",
                active
                  ? "border-primary bg-primary text-primary-foreground shadow-sm"
                  : "border-border bg-card text-muted-foreground hover:bg-accent hover:text-foreground"
              )}
            >
              <Icon className="size-3.5" />
              <span className="khmer-safe">{tr(t.label)}</span>
            </button>
          );
        })}
      </div>

      {msg && <Card className="border-success/25 bg-success-soft p-3 text-sm text-success">{msg}</Card>}

      {tab === "profile" && (
        <div className="space-y-5">
          <Card className="p-5">
            <h2 className="mb-3 text-sm font-semibold">{tr("Organisation Profile")}</h2>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {field("org_name_en", "Organisation Name (EN)")}
              {field("org_name_km", "Organisation Name (KM)")}
              {field("address", "Address")}
              {field("phone", "Phone")}
              {field("email", "E-mail", "email")}
              {field("vat_tin", "VAT TIN")}
            </div>
          </Card>
          <Card className="p-5">
            <h2 className="mb-3 text-sm font-semibold">{tr("Localisation & Currency")}</h2>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
              <label className="text-xs font-medium text-muted-foreground">
                {tr("Default Language")}
                <Select disabled={!editable} value={s.default_lang} onChange={(e) => setS({ ...s, default_lang: e.target.value as "en" | "km" | "zh" })}>
                  <option value="en">{tr("English")}</option>
                  <option value="km">{tr("Khmer")}</option>
                  <option value="zh">{tr("Chinese")}</option>
                </Select>
              </label>
              {field("vat_rate_pct", "VAT Rate (%)", "number")}
              {field("khr_rounding_step", "KHR Rounding Step", "number")}
            </div>
          </Card>
          <ExchangeRates
            editable={editable || user?.role_code === "FINANCE_OFFICER"}
            onChange={() => void apiFetch<Settings>("/settings/public").then((r) => {
              setExchangeRate(r.exchange_rate_khr);
              setS((old) => old && { ...old, exchange_rate_khr: r.exchange_rate_khr });
            })}
          />
          <Card className="p-5">
            <h2 className="mb-3 text-sm font-semibold">{tr("Document Number Prefixes")}</h2>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {Object.entries(s.number_prefixes || {}).map(([k, v]) => (
                <label key={k} className="text-xs font-medium text-muted-foreground">
                  {k}
                  <Input disabled={!editable} value={v} onChange={(e) => setS({ ...s, number_prefixes: { ...s.number_prefixes, [k]: e.target.value } })} />
                </label>
              ))}
              {Object.keys(s.number_prefixes || {}).length === 0 && (
                <p className="col-span-full text-sm text-muted-foreground">{tr("No numbered documents configured yet.")}</p>
              )}
            </div>
          </Card>
        </div>
      )}

      {tab === "rbac" && <RbacMatrixPanel />}

      {tab === "system" && (
        <div className="space-y-5">
          <Card className="p-5">
            <h2 className="mb-3 text-sm font-semibold">{tr("Infrastructure & Integrations")}</h2>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
              {(health?.integrations ?? []).map((item) => (
                <div key={item.name} className="flex items-start justify-between gap-3 rounded-xl border border-border bg-background/60 p-3.5">
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-foreground">{item.name}</p>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">{item.detail}</p>
                  </div>
                  <Badge tone={item.status === "HEALTHY" ? "emerald" : item.status === "DEGRADED" ? "rose" : "amber"}>
                    {item.status}
                  </Badge>
                </div>
              ))}
            </div>
          </Card>
          <Retention editable={editable} />
          <Card className="p-5">
            <h2 className="mb-3 text-sm font-semibold">{tr("Database Row Counts")}</h2>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {Object.entries(health?.counts ?? {}).map(([k, v]) => (
                <div key={k} className="rounded-lg border border-border bg-background/60 p-3">
                  <p className="text-[11px] capitalize text-muted-foreground">{tr(k.replace(/_/g, " "))}</p>
                  <p className="mt-1 text-lg font-bold tabular-nums text-foreground">{v.toLocaleString("en-US")}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {tab === "audit" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Card className="p-5 space-y-3">
            <h2 className="text-sm font-semibold">{tr("Users & Accounts")}</h2>
            <p className="text-xs text-muted-foreground">{tr("Manage operator accounts, staff roles, and account activation.")}</p>
            <Link href="/users">
              <Button variant="secondary" className="h-9">{tr("Open Users & Roles")}</Button>
            </Link>
          </Card>
          <Card className="p-5 space-y-3">
            <h2 className="text-sm font-semibold">{tr("Immutable Audit Trail")}</h2>
            <p className="text-xs text-muted-foreground">{tr("Inspect every state change, approval, override, and login event.")}</p>
            <Link href="/audit-logs">
              <Button variant="secondary" className="h-9">{tr("Open Audit Log")}</Button>
            </Link>
          </Card>
        </div>
      )}
    </div>
  );
}
