"use client";

import React, { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { ApiError, apiFetch, apiFetchPage, newOperationKey } from "@/lib/api";
import { toLocalInput } from "@/lib/format";
import { isOffline, saveOptions, savedOptions } from "@/lib/offline";
import { MapPicker } from "@/components/map-picker";
import type { Ctx, Field, Ref, Row } from "@/lib/resources";
import { Button, Input, Modal, Select } from "@/components/ui";

type Values = Record<string, string | boolean | string[] | File | null>;
type Opt = { value: string; label: string };

function useRefOptions(ref: Ref | undefined, ctx: Ctx): Opt[] | null {
  const [rows, setRows] = useState<Opt[] | null>(null);
  const owner = `${ctx.userId}_${ctx.orgId}`;
  useEffect(() => {
    if (!ref) return;
    let live = true;
    const q = new URLSearchParams({ page_size: "100", ...(ref.params ?? {}) });
    apiFetchPage<Row>(`${ref.path}?${q}`)
      .then((d) => {
        const options = d.data.filter((r) => !ref.keep || ref.keep(r, ctx)).map((r) => ({ value: String(r[ref.value ?? "id"]), label: ref.label(r) }));
        if (ref.offline) saveOptions(owner, ref.path, options);
        if (live) setRows(options);
      })
      .catch((e) => live && setRows(ref.offline && isOffline(e) ? savedOptions<Opt>(owner, ref.path) : []));
    return () => {
      live = false;
    };
    // The config objects are module constants, so the path identifies the request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ref?.path, ctx.orgId]);
  return rows;
}

function FieldInput({ f, value, onChange, ctx, all, setMany }: { f: Field; value: Values[string]; onChange: (v: Values[string]) => void; ctx: Ctx; all: Values; setMany: (v: Values) => void }) {
  const { tr } = useAuth();
  const loaded = useRefOptions(f.ref, ctx);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const text = typeof value === "string" ? value : "";
  const id = `f-${f.name}`;

  switch (f.type) {
    case "select":
    case "ref": {
      const options = f.ref ? loaded : f.options ?? [];
      return (
        <>
          <Select id={id} aria-label={tr(f.label)} value={text} onChange={(e) => onChange(e.target.value)} disabled={options === null}>
            <option value="">{options === null ? tr("Loading data...") : tr("Select...")}</option>
            {(options ?? []).map((o) => (
              <option key={o.value} value={o.value}>
                {f.ref ? o.label : tr(o.label)}
              </option>
            ))}
          </Select>
          {options?.length === 0 && <p className="text-xs text-warning khmer-safe">{tr("Nothing to choose from yet")}</p>}
        </>
      );
    }
    case "refs": {
      const options = f.ref ? loaded : f.options ?? [];
      const list = Array.isArray(value) ? value : [];
      if (options === null) return <p className="text-sm text-muted-foreground khmer-safe">{tr("Loading data...")}</p>;
      return (
        <div className="max-h-44 space-y-1 overflow-y-auto rounded-lg border border-input bg-card p-2.5">
          {options.map((o) => (
            <label key={o.value} className="flex cursor-pointer items-center gap-2 text-sm khmer-safe">
              <input type="checkbox" className="accent-primary" checked={list.includes(o.value)} onChange={(e) => onChange(e.target.checked ? [...list, o.value] : list.filter((x) => x !== o.value))} />
              {f.ref ? o.label : tr(o.label)}
            </label>
          ))}
        </div>
      );
    }
    case "textarea":
    case "grades":
    case "criteria":
      return (
        <textarea
          id={id}
          rows={3}
          required={f.required}
          value={text}
          onChange={(e) => onChange(e.target.value)}
          className="w-full rounded-lg border border-input bg-card px-3 py-2 text-sm text-foreground shadow-sm focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/25 focus-visible:outline-none"
        />
      );
    case "pin":
      return <MapPicker lat={String(all.latitude ?? "")} lng={String(all.longitude ?? "")} onPick={(latitude, longitude) => setMany({ latitude, longitude })} />;
    case "file":
      return <input id={id} type="file" accept="image/png,image/jpeg" required={f.required} onChange={(e) => onChange(e.target.files?.[0] ?? null)} className="text-sm" />;
    case "evidence":
      return (
        <div className="flex items-center gap-2">
          <input
            id={id}
            type="file"
            accept="image/png,image/jpeg,application/pdf"
            required={f.required && !text}
            className="text-sm"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              const body = new FormData();
              body.append("file", file);
              setBusy(true);
              setNote("");
              try {
                onChange((await apiFetch<{ ref: string }>("/evidence", { method: "POST", body })).ref);
                setNote(tr("Uploaded"));
              } catch (err) {
                onChange("");
                setNote(err instanceof Error ? err.message : tr("Upload failed"));
              } finally {
                setBusy(false);
              }
            }}
          />
          {busy && <Loader2 className="size-4 animate-spin" />}
          <span className="text-xs text-muted-foreground khmer-safe">{note}</span>
        </div>
      );
    default:
      return (
        <Input
          id={id}
          type={f.type === "date" ? "date" : f.type === "datetime" ? "datetime-local" : "text"}
          inputMode={f.type === "number" ? "decimal" : undefined}
          required={f.required}
          value={text}
          onChange={(e) => onChange(e.target.value)}
        />
      );
  }
}

function initialValue(f: Field, row: Row | undefined, preset: Record<string, string>): Values[string] {
  const given = f.fresh ? undefined : row?.[f.name];
  if (given !== undefined && given !== null) {
    if (f.type === "datetime") return toLocalInput(given);
    if (f.type === "grades") return Object.entries(given as Record<string, string>).map(([k, v]) => `${k}: ${v}`).join("\n");
    if (f.type === "criteria") return (given as Row[]).map((c) => `${c.name}: ${c.limit}`).join("\n");
    return Array.isArray(given) ? given.map(String) : typeof given === "boolean" ? given : String(given);
  }
  if (preset[f.name]) return f.type === "refs" ? [preset[f.name]] : preset[f.name];
  if (row && !f.fresh) return f.type === "refs" ? [] : "";
  const d = typeof f.default === "function" ? f.default() : f.default;
  return d ?? (f.type === "refs" ? [] : f.type === "file" ? null : "");
}

function toBody(fields: Field[], v: Values, clearEmpty: boolean): Row {
  const out: Row = {};
  for (const f of fields) {
    if (f.type === "pin") continue; // it only fills other fields
    let x: unknown = v[f.name];
    if (f.type === "grades" && typeof x === "string") {
      x = Object.fromEntries(x.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => [l.split(":")[0].trim(), l.includes(":") ? l.slice(l.indexOf(":") + 1).trim() : l]));
    } else if (f.type === "criteria" && typeof x === "string") {
      const lines = x.split("\n").map((l) => l.trim()).filter(Boolean);
      x = lines.length ? lines.map((l) => ({ name: l.split(":")[0].trim(), limit: l.includes(":") ? l.slice(l.indexOf(":") + 1).trim() : l })) : "";
    } else if (f.type === "datetime" && x) {
      x = `${x}:00+07:00`; // typed as Phnom Penh time
    } else if (typeof x === "string") {
      x = x.trim();
    }
    if (x === "" || x === null || x === undefined) {
      if (!clearEmpty || f.required || f.to) continue;
      x = null;
    }
    const path = (f.to ?? f.name).split(".");
    let at = out;
    for (const p of path.slice(0, -1)) at = at[p] ??= {};
    at[path[path.length - 1]] = x;
  }
  return out;
}

/** Create / edit / action form. One operation key is reused only when the same command is retried after a lost connection. */
export function ResourceForm({
  title,
  fields,
  row,
  preset = {},
  note,
  submitLabel,
  danger,
  asForm,
  clearEmpty = false,
  ctx,
  send,
  onClose,
}: {
  title: string;
  fields: Field[];
  row?: Row;
  preset?: Record<string, string>;
  note?: string;
  submitLabel: string;
  danger?: boolean;
  asForm?: boolean;
  clearEmpty?: boolean;
  ctx: Ctx;
  send: (body: Row | FormData, operationKey: string) => Promise<void>;
  onClose: () => void;
}) {
  const { tr, t } = useAuth();
  const [values, setValues] = useState<Values>(() => Object.fromEntries(fields.map((f) => [f.name, initialValue(f, row, preset)])));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const op = useRef<{ command: string; key: string } | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const asked = fields.filter((f) => !f.show || f.show(values as Row));
    const missing = asked.filter((f) => f.required && (Array.isArray(values[f.name]) ? (values[f.name] as string[]).length === 0 : !values[f.name]));
    if (missing.length) {
      setError(`${tr("Please fill in")}: ${missing.map((f) => tr(f.label)).join(", ")}`);
      return;
    }
    const plain = toBody(asked, values, clearEmpty);
    let body: Row | FormData = plain;
    if (asForm) {
      body = new FormData();
      for (const [k, v] of Object.entries(plain)) body.append(k, v as string | Blob);
    }
    const command = JSON.stringify(plain);
    if (op.current?.command !== command) op.current = { command, key: newOperationKey() };
    setBusy(true);
    setError("");
    try {
      await send(body, op.current.key);
    } catch (err) {
      if (!(err instanceof ApiError) || err.status !== 0) op.current = null;
      setError(err instanceof Error ? err.message : tr("Something went wrong"));
      setBusy(false);
    }
  };

  return (
    <Modal open onClose={onClose} title={title} maxWidth="max-w-xl">
      <form onSubmit={submit} className="space-y-4">
        {note && <p className="rounded-lg bg-muted/60 px-3.5 py-2.5 text-sm text-muted-foreground khmer-safe">{tr(note)}</p>}
        {fields.filter((f) => !f.show || f.show(values as Row)).map((f) => (
          <div key={f.name} className="grid gap-1.5">
            <label htmlFor={`f-${f.name}`} className="text-sm font-medium khmer-safe">
              {tr(f.label)}
              {f.required && <span className="text-danger"> *</span>}
            </label>
            <FieldInput f={f} ctx={ctx} value={values[f.name]} onChange={(v) => setValues((s) => ({ ...s, [f.name]: v }))} all={values} setMany={(v) => setValues((s) => ({ ...s, ...v }))} />
            {f.hint && <p className="text-xs text-muted-foreground khmer-safe">{tr(f.hint)}</p>}
          </div>
        ))}
        {error && <div role="alert" className="rounded-lg border border-danger/20 bg-danger-soft/70 px-3.5 py-2.5 text-sm text-danger khmer-safe">{error}</div>}
        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="outline" onClick={onClose}>{t.common.cancel}</Button>
          <Button type="submit" variant={danger ? "danger" : "primary"} disabled={busy}>
            {busy && <Loader2 className="size-4 animate-spin" />}
            {tr(submitLabel)}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
