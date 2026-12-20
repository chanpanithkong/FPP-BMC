"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Check, Grid3X3, List, Save, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch } from "@/lib/api";
import { Badge, Button, Card, cn, Tooltip } from "@/components/ui";

export interface Perm {
  module: string;
  can_view: boolean;
  can_create: boolean;
  can_update: boolean;
  can_delete: boolean;
  can_approve: boolean;
  can_reject: boolean;
  can_process: boolean;
  can_reverse: boolean;
  can_cancel: boolean;
  can_export: boolean;
  can_manage: boolean;
}

export interface RoleRow {
  id: string;
  code: string;
  name_en: string;
  name_km?: string;
  permissions: Perm[];
}

const FLAGS: { key: keyof Omit<Perm, "module">; short: string; label: string }[] = [
  { key: "can_view", short: "V", label: "View" },
  { key: "can_create", short: "C", label: "Create" },
  { key: "can_update", short: "U", label: "Update" },
  { key: "can_delete", short: "D", label: "Delete" },
  { key: "can_approve", short: "A", label: "Approve" },
  { key: "can_cancel", short: "X", label: "Cancel" },
  { key: "can_export", short: "E", label: "Export" },
  { key: "can_manage", short: "M", label: "Manage" },
];

function tierOf(p?: Perm): { code: "M" | "A" | "W" | "V" | "—"; cls: string; tip: string } {
  if (!p) return { code: "—", cls: "bg-muted text-muted-foreground", tip: "No access" };
  const active = FLAGS.filter((f) => p[f.key]).map((f) => f.short);
  if (active.length === 0) return { code: "—", cls: "bg-muted text-muted-foreground", tip: "No access" };
  const tip = active.join(" · ");
  if (p.can_manage) return { code: "M", cls: "border border-primary/30 bg-accent text-primary", tip };
  if (p.can_approve) return { code: "A", cls: "border border-info/30 bg-info-soft text-info", tip };
  if (p.can_create || p.can_update || p.can_delete) return { code: "W", cls: "border border-warning/30 bg-warning-soft text-warning", tip };
  return { code: "V", cls: "border border-success/25 bg-success-soft text-success", tip };
}

function coveragePct(role: RoleRow, totalModules: number): number {
  if (!totalModules) return 0;
  const active = role.permissions.filter((p) => FLAGS.some((f) => p[f.key])).length;
  return Math.round((active / totalModules) * 100);
}

export function RbacMatrixPanel() {
  const { tr, can, lang } = useAuth();
  const [roles, setRoles] = useState<RoleRow[]>([]);
  const [view, setView] = useState<"matrix" | "editor" | "directory">("matrix");
  const [selectedId, setSelectedId] = useState<string>("");
  const [draft, setDraft] = useState<Perm[]>([]);
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const editable = can("users", "manage") || can("settings", "update");

  const load = useCallback(async () => {
    const r = await apiFetch<RoleRow[]>("/roles");
    setRoles(r);
    if (r.length && !selectedId) {
      setSelectedId(r[0].id);
      setDraft(r[0].permissions.map((p) => ({ ...p })));
    }
  }, [selectedId]);

  useEffect(() => {
    load().catch((e) => setMsg(e.message));
  }, [load]);

  const modules = useMemo(() => {
    const s = new Set<string>();
    for (const r of roles) for (const p of r.permissions) s.add(p.module);
    return [...s].sort();
  }, [roles]);

  const selectRole = (role: RoleRow) => {
    setSelectedId(role.id);
    setDraft(role.permissions.map((p) => ({ ...p })));
    setDirty(false);
    setMsg("");
  };

  const toggleFlag = (mod: string, key: keyof Omit<Perm, "module">) => {
    if (!editable) return;
    setDraft((prev) =>
      prev.map((p) => (p.module === mod ? { ...p, [key]: !p[key] } : p))
    );
    setDirty(true);
  };

  const applyPreset = (mod: string, preset: "none" | "view" | "edit" | "full") => {
    if (!editable) return;
    setDraft((prev) =>
      prev.map((p) => {
        if (p.module !== mod) return p;
        if (preset === "none") {
          return { ...p, can_view: false, can_create: false, can_update: false, can_delete: false, can_approve: false, can_reject: false, can_process: false, can_reverse: false, can_cancel: false, can_export: false, can_manage: false };
        }
        if (preset === "view") {
          return { ...p, can_view: true, can_create: false, can_update: false, can_delete: false, can_approve: false, can_cancel: false, can_export: true, can_manage: false };
        }
        if (preset === "edit") {
          return { ...p, can_view: true, can_create: true, can_update: true, can_delete: false, can_approve: false, can_cancel: false, can_export: true, can_manage: false };
        }
        return { ...p, can_view: true, can_create: true, can_update: true, can_delete: true, can_approve: true, can_reject: true, can_process: true, can_reverse: true, can_cancel: true, can_export: true, can_manage: true };
      })
    );
    setDirty(true);
  };

  const saveDraft = async () => {
    if (!selectedId) return;
    setSaving(true);
    setMsg("");
    try {
      await apiFetch(`/roles/${selectedId}/permissions`, {
        method: "PATCH",
        body: JSON.stringify({ permissions: draft }),
      });
      setDirty(false);
      setMsg(tr("Role permissions saved"));
      await load();
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : tr("Failed to save"));
    } finally {
      setSaving(false);
    }
  };

  const selectedRole = roles.find((r) => r.id === selectedId);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-lg border border-border bg-card p-0.5">
          {([
            ["matrix", "Matrix Grid", Grid3X3],
            ["editor", "Role Editor", SlidersHorizontal],
            ["directory", "Directory", List],
          ] as const).map(([id, label, Icon]) => (
            <button
              key={id}
              type="button"
              onClick={() => setView(id)}
              className={cn(
                "flex h-8 cursor-pointer items-center gap-1.5 rounded-md px-3 text-xs font-semibold whitespace-nowrap transition-colors",
                view === id ? "bg-primary text-primary-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <Icon className="size-3.5" />
              <span className="khmer-safe">{tr(label)}</span>
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1"><span className="inline-grid size-5 place-items-center rounded border border-primary/30 bg-accent font-bold text-primary">M</span> {tr("Manage")}</span>
          <span className="inline-flex items-center gap-1"><span className="inline-grid size-5 place-items-center rounded border border-info/30 bg-info-soft font-bold text-info">A</span> {tr("Approve")}</span>
          <span className="inline-flex items-center gap-1"><span className="inline-grid size-5 place-items-center rounded border border-warning/30 bg-warning-soft font-bold text-warning">W</span> {tr("Write")}</span>
          <span className="inline-flex items-center gap-1"><span className="inline-grid size-5 place-items-center rounded border border-success/25 bg-success-soft font-bold text-success">V</span> {tr("View")}</span>
        </div>
      </div>

      {msg && (
        <div className="rounded-lg border border-success/25 bg-success-soft px-3.5 py-2 text-xs font-medium text-success">
          {msg}
        </div>
      )}

      {view === "matrix" && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-border bg-muted/40">
                  <th className="sticky left-0 z-10 bg-muted/95 px-3 py-2.5 text-left font-semibold text-foreground">{tr("Module")}</th>
                  {roles.map((r) => (
                    <th key={r.id} className="px-2 py-2.5 text-center font-semibold text-foreground whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => {
                          selectRole(r);
                          setView("editor");
                        }}
                        className="cursor-pointer hover:text-primary"
                      >
                        {r.code.replace(/_/g, " ").slice(0, 12)}
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {modules.map((mod) => (
                  <tr key={mod} className="hover:bg-accent/30">
                    <td className="sticky left-0 z-10 bg-card px-3 py-2 font-medium capitalize text-foreground">{tr(mod.replace(/_/g, " "))}</td>
                    {roles.map((r) => {
                      const p = r.permissions.find((x) => x.module === mod);
                      const t = tierOf(p);
                      return (
                        <td key={r.id} className="px-2 py-1.5 text-center">
                          <Tooltip content={`${r.name_en} · ${mod}: ${t.tip}`} side="top">
                            <span className={cn("inline-grid size-6 place-items-center rounded-md text-[11px] font-bold", t.cls)}>
                              {t.code}
                            </span>
                          </Tooltip>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {view === "editor" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
          <Card className="p-3 space-y-1.5">
            <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">{tr("Roles")}</p>
            {roles.map((r) => {
              const pct = coveragePct(r, modules.length);
              const active = r.id === selectedId;
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => selectRole(r)}
                  className={cn(
                    "w-full cursor-pointer rounded-lg border px-3 py-2 text-left transition-colors",
                    active ? "border-primary/40 bg-accent/70" : "border-transparent hover:bg-muted/60"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-xs font-semibold text-foreground khmer-safe">
                      {lang === "km" && r.name_km ? r.name_km : r.name_en}
                    </span>
                    <span className="text-[11px] tabular-nums text-muted-foreground">{pct}%</span>
                  </div>
                  <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                  </div>
                </button>
              );
            })}
          </Card>

          <Card className="lg:col-span-3 overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
              <div>
                <h3 className="text-sm font-semibold text-foreground khmer-safe">
                  {selectedRole ? (lang === "km" && selectedRole.name_km ? selectedRole.name_km : selectedRole.name_en) : tr("Select a role")}
                </h3>
                <p className="text-xs text-muted-foreground">{selectedRole?.code}</p>
              </div>
              {editable && (
                <Button onClick={saveDraft} disabled={!dirty || saving} className="h-9">
                  <Save className="size-4" /> {saving ? tr("Saving...") : tr("Save Changes")}
                </Button>
              )}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40">
                    <th className="px-3 py-2 text-left font-semibold">{tr("Module")}</th>
                    {FLAGS.map((f) => (
                      <th key={f.key} className="px-1.5 py-2 text-center font-semibold">
                        <Tooltip content={tr(f.label)} side="top"><span>{f.short}</span></Tooltip>
                      </th>
                    ))}
                    <th className="px-3 py-2 text-right font-semibold">{tr("Presets")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {draft.map((p) => (
                    <tr key={p.module} className="hover:bg-accent/25">
                      <td className="px-3 py-2 font-medium capitalize text-foreground">{tr(p.module.replace(/_/g, " "))}</td>
                      {FLAGS.map((f) => {
                        const on = Boolean(p[f.key]);
                        return (
                          <td key={f.key} className="px-1 py-1.5 text-center">
                            <button
                              type="button"
                              disabled={!editable}
                              onClick={() => toggleFlag(p.module, f.key)}
                              className={cn(
                                "inline-grid size-6 cursor-pointer place-items-center rounded-md border text-[11px] font-bold transition-colors",
                                on ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:border-primary/40"
                              )}
                            >
                              {on ? <Check className="size-3.5" /> : "·"}
                            </button>
                          </td>
                        );
                      })}
                      <td className="px-3 py-1.5 text-right whitespace-nowrap">
                        {(["none", "view", "edit", "full"] as const).map((preset) => (
                          <button
                            key={preset}
                            type="button"
                            disabled={!editable}
                            onClick={() => applyPreset(p.module, preset)}
                            className="ml-1 cursor-pointer rounded border border-border bg-card px-1.5 py-0.5 text-[10px] font-medium capitalize text-muted-foreground hover:border-primary/40 hover:text-foreground"
                          >
                            {tr(preset)}
                          </button>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {view === "directory" && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {roles.map((r) => {
            const pct = coveragePct(r, modules.length);
            const manageCount = r.permissions.filter((p) => p.can_manage).length;
            const writeCount = r.permissions.filter((p) => !p.can_manage && (p.can_create || p.can_update)).length;
            const viewCount = r.permissions.filter((p) => !p.can_manage && !p.can_create && !p.can_update && p.can_view).length;
            return (
              <Card key={r.id} className="p-4 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h4 className="truncate text-sm font-semibold text-foreground khmer-safe">
                      {lang === "km" && r.name_km ? r.name_km : r.name_en}
                    </h4>
                    <p className="text-xs font-mono text-muted-foreground">{r.code}</p>
                  </div>
                  <ShieldCheck className="size-4 shrink-0 text-primary" />
                </div>
                <div className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-muted-foreground">{tr("Module coverage")}</span>
                    <span className="font-semibold tabular-nums">{pct}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5 text-xs">
                  <Badge tone="blue">{tr("Manage")}: {manageCount}</Badge>
                  <Badge tone="amber">{tr("Write")}: {writeCount}</Badge>
                  <Badge tone="emerald">{tr("View")}: {viewCount}</Badge>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
