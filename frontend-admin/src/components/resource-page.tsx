"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Plus, RefreshCw, X } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Cell, isNumeric } from "@/components/cell";
import { ResourceForm } from "@/components/resource-form";
import { apiFetch, apiFetchPage, downloadFile } from "@/lib/api";
import { fmtDateTime, humanize } from "@/lib/format";
import { FieldDrafts } from "@/components/field-drafts";
import { addDraft, isOffline, savedOptions } from "@/lib/offline";
import type { Create } from "@/lib/resource-kit";
import { flatten, RESOURCES, type Action, type Ctx, type Row } from "@/lib/resources";
import { Button, Card, cn, Input, Modal, PageHeader, PaginationBar, Select, Th } from "@/components/ui";

export function useCtx(): Ctx {
  const { user, activeOrg } = useAuth();
  return useMemo(
    () => ({
      userId: user?.id ?? "",
      roleCode: user?.role_code ?? "",
      orgId: activeOrg?.id ?? "",
      orgKind: activeOrg?.code ?? "",
      canSell: activeOrg?.can_sell ?? false,
      staff: !activeOrg && !["FARMER", "BUYER", "COOPERATIVE_AGENT", "DELIVERY_DRIVER"].includes(user?.role_code ?? ""),
      reviewer: ["SUPER_ADMIN", "MARKETPLACE_MODERATOR"].includes(user?.role_code ?? ""),
    }),
    [user, activeOrg]
  );
}

const RESERVED = new Set(["open", "create", "q", "sort", "page"]);

function Detail({ id, configKey, onClose, onAction, version }: { id: string; configKey: string; onClose: () => void; onAction: (a: Action, r: Row) => void; version: number }) {
  const cfg = RESOURCES[configKey];
  const { tr, lang, can } = useAuth();
  const ctx = useCtx();
  const [row, setRow] = useState<Row | null>(null);
  const [history, setHistory] = useState<Row[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    apiFetch<Row>(`${cfg.api}/${id}`).then((r) => setRow(flatten(r))).catch((e) => setError(e.message));
    if (!cfg.noHistory) apiFetch<Row[]>(`${cfg.api}/${id}/history`).then(setHistory).catch(() => setHistory([]));
  }, [cfg, id, version]);

  const actions = row ? (cfg.actions ?? []).filter((a) => can(a.module ?? cfg.module, a.perm ?? "manage") && (!a.when || a.when(row, ctx))) : [];
  const links = row ? (cfg.links ?? []).filter((l) => can(l.module ?? cfg.module, l.perm ?? "view") && (!l.when || l.when(row, ctx))) : [];

  return (
    <Modal open onClose={onClose} title={row ? cfg.name(row) : tr(cfg.title)} maxWidth="max-w-3xl">
      {error && <p role="alert" className="text-sm text-danger khmer-safe">{error}</p>}
      {!row && !error && <p className="text-sm text-muted-foreground khmer-safe">{tr("Loading data...")}</p>}
      {row && (
        <div className="space-y-5">
          {actions.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {actions.map((a) => (
                <Button key={a.key} size="sm" variant={a.tone ?? "primary"} onClick={() => onAction(a, row)}>{tr(a.label)}</Button>
              ))}
            </div>
          )}
          <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
            {cfg.cols.map((c) => (
              <div key={c.key} className={cn("min-w-0", ["lines", "reasons", "grades", "terms", "criteria", "changes", "report", "json"].includes(c.type ?? "") && "sm:col-span-2")}>
                <dt className="text-xs text-muted-foreground khmer-safe">{tr(c.label)}</dt>
                <dd className="mt-0.5 text-sm break-words"><Cell col={c} row={row} /></dd>
              </div>
            ))}
          </dl>
          {links.length > 0 && (
            <div className="flex flex-wrap gap-x-4 gap-y-2 border-t border-border pt-4 text-sm">
              {links.map((l) =>
                l.download ? (
                  <button key={l.label} type="button" className="cursor-pointer font-medium text-primary hover:underline khmer-safe" onClick={() => void downloadFile(l.href(row), row.format ? `${row.report_label ?? "export"}.${String(row.format).toLowerCase()}` : `${row.doc_no ?? "document"}.pdf`).catch((e) => setError(e.message))}>
                    {tr(l.label)}
                  </button>
                ) : (
                  <Link key={l.label} href={l.href(row)} className="font-medium text-primary hover:underline khmer-safe">{tr(l.label)}</Link>
                )
              )}
            </div>
          )}
          {history.length > 0 && (
            <div className="border-t border-border pt-4">
              <h4 className="mb-2 text-sm font-semibold khmer-safe">{tr("History")}</h4>
              <ol className="space-y-1.5 text-sm">
                {history.map((h, i) => (
                  <li key={i} className="flex flex-wrap gap-x-3">
                    <span className="whitespace-nowrap text-muted-foreground tabular-nums">{fmtDateTime(h.at, lang)}</span>
                    <span className="font-medium khmer-safe">{tr(humanize(h.action))}</span>
                    {h.role_code && <span className="text-muted-foreground khmer-safe">{tr(humanize(h.role_code))}</span>}
                    {h.reason && <span className="khmer-safe">{h.reason}</span>}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}

export function ResourcePage({ configKey }: { configKey: string }) {
  const cfg = RESOURCES[configKey];
  const { tr, t, can } = useAuth();
  const ctx = useCtx();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const query = params.toString();

  const [rows, setRows] = useState<Row[]>([]);
  const [total, setTotal] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  const [acting, setActing] = useState<{ action: Action; row: Row } | null>(null);
  const [secret, setSecret] = useState("");
  const [text, setText] = useState(params.get("q") ?? "");

  const owner = `${ctx.userId}_${ctx.orgId}`;
  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const openId = params.get("open");
  const creating = params.get("create") === "1";
  const sort = params.get("sort") ?? "";
  const page = Math.max(1, Number(params.get("page")) || 1);
  const filters = useMemo(() => [...new URLSearchParams(query)].filter(([k]) => !RESERVED.has(k)), [query]);
  const linked = filters.filter(([k]) => !(cfg.filters ?? []).some((f) => f.name === k));

  /** The address bar holds the whole view state, so links, reload and Back all work. */
  const go = useCallback(
    (changes: Record<string, string | null>, push = false) => {
      const q = new URLSearchParams(query);
      for (const [k, v] of Object.entries(changes)) {
        if (v) q.set(k, v);
        else q.delete(k);
      }
      const url = q.size ? `${pathname}?${q}` : pathname;
      // The page itself does not change, so no request is needed and this works without a connection too.
      if (push) window.history.pushState(null, "", url);
      else window.history.replaceState(null, "", url);
    },
    [pathname, query]
  );

  const listQuery = useMemo(() => {
    const q = new URLSearchParams(creating ? [] : filters);
    if (params.get("q")) q.set("q", params.get("q")!);
    if (sort) q.set("sort", sort);
    q.set("page", String(page));
    q.set("page_size", String(pageSize));
    return q.toString();
  }, [creating, filters, params, sort, page, pageSize]);

  useEffect(() => {
    let live = true;
    setLoading(true);
    apiFetchPage<Row>(`${cfg.api}?${listQuery}`)
      .then((d) => {
        if (!live) return;
        // The inbox answers with { items, unread }.
        const list = Array.isArray(d.data) ? d.data : (d.data as { items: Row[] }).items;
        setRows(list.map(flatten));
        setTotal(Array.isArray(d.data) ? d.meta.total : list.length);
        setError("");
      })
      .catch((e) => live && setError(e.message))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [cfg, listQuery, version]);

  // Typing filters the list after a short pause.
  useEffect(() => {
    if (text === (params.get("q") ?? "")) return;
    const id = setTimeout(() => go({ q: text || null, page: null }), 350);
    return () => clearTimeout(id);
  }, [text, params, go]);

  const create = cfg.create && can(cfg.module, cfg.create.perm ?? "create") && (!cfg.create.when || cfg.create.when(ctx)) ? cfg.create : null;
  const closeCreate = () => window.history.replaceState(null, "", pathname);

  const createRow = async (c: Create, body: Row | FormData, key: string) => {
    const res = await apiFetch<Row | Row[]>(c.path ?? cfg.api, { method: "POST", headers: { "Idempotency-Key": key }, body: body instanceof FormData ? body : JSON.stringify(body) });
    setVersion((v) => v + 1);
    window.history.replaceState(null, "", !Array.isArray(res) && res?.id ? `${pathname}?open=${res.id}` : pathname);
  };

  const run = async (a: Action, r: Row, body: Row, key: string) => {
    const path = typeof a.path === "function" ? a.path(r) : a.path.replace("{id}", r.id);
    const method = a.method ?? (a.edit ? "PATCH" : "POST");
    const fixed = typeof a.fixed === "function" ? a.fixed(r) : a.fixed ?? {};
    const res = await apiFetch<Row>(path, { method, headers: { "Idempotency-Key": key }, body: JSON.stringify({ ...fixed, ...body, ...(method === "PATCH" ? { row_version: r.row_version } : {}) }) });
    setActing(null);
    setVersion((v) => v + 1);
    if (a.reveal) setSecret(a.reveal(res));
    if (a.then) router.push(a.then(res, r));
  };

  const start = (action: Action, row: Row) => setActing({ action, row });
  const table = cfg.cols.filter((c) => !c.detail);
  const pager = {
    sortKey: sort.replace(/^-/, "") || null,
    sortDir: (sort.startsWith("-") ? "desc" : "asc") as "asc" | "desc",
    toggleSort: (k: string) => go({ sort: sort === k ? `-${k}` : sort === `-${k}` ? null : k, page: null }),
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title={cfg.title}
        subtitle={cfg.purpose}
        action={
          <>
            <Button variant="outline" onClick={() => setVersion((v) => v + 1)} aria-label={tr("Refresh")} tooltip={tr("Refresh")}>
              <RefreshCw className={cn("size-4", loading && "animate-spin")} />
            </Button>
            {create && (
              <Button onClick={() => go({ create: "1", open: null })}>
                <Plus className="size-4" /> {tr(create.label)}
              </Button>
            )}
          </>
        }
      />
      {create?.offline && ctx.orgId && <FieldDrafts owner={owner} userId={ctx.userId} onSent={reload} />}
      <Card className="p-4">
        {(cfg.search || cfg.filters || linked.length > 0) && (
          <div className="mb-3 flex flex-wrap items-center gap-2">
            {cfg.search && (
              <div className="w-full sm:w-64">
                <Input placeholder="Search..." aria-label={t.common.search} value={text} onChange={(e) => setText(e.target.value)} />
              </div>
            )}
            {(cfg.filters ?? []).map((f) => (
              <div key={f.name} className="w-48">
                <Select aria-label={tr(f.label)} value={params.get(f.name) ?? ""} onChange={(e) => go({ [f.name]: e.target.value || null, page: null })}>
                  <option value="">{`${tr(f.label)}: ${tr("All")}`}</option>
                  {(f.options ?? []).map((o) => <option key={o.value} value={o.value}>{tr(o.label)}</option>)}
                </Select>
              </div>
            ))}
            {!creating && linked.length > 0 && (
              <Button size="sm" variant="ghost" onClick={() => go(Object.fromEntries(linked.map(([k]) => [k, null])))}>
                {tr("Showing linked records only")} <X className="size-3.5" />
              </Button>
            )}
          </div>
        )}
        {error && <p role="alert" className="mb-3 rounded-lg bg-danger-soft px-3.5 py-2.5 text-sm text-danger khmer-safe">{error}</p>}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-xs text-muted-foreground">
              <tr>{table.map((c) => <Th key={c.key} sortKey={c.sort ? c.key : undefined} pager={pager} align={isNumeric(c) ? "right" : "left"}>{c.label}</Th>)}</tr>
            </thead>
            <tbody className="divide-y divide-border">
              {rows.map((r) => (
                <tr key={r.id} className="cursor-pointer transition-colors hover:bg-muted/50" onClick={() => go({ open: r.id }, true)}>
                  {table.map((c, i) => (
                    <td key={c.key} className={cn("max-w-72 px-2 py-2.5 align-middle", isNumeric(c) && "text-right")}>
                      {i === 0 ? (
                        <button type="button" className="cursor-pointer text-left font-medium text-foreground hover:text-primary hover:underline" onClick={(e) => { e.stopPropagation(); go({ open: r.id }, true); }}>
                          <Cell col={c} row={r} />
                        </button>
                      ) : (
                        <Cell col={c} row={r} />
                      )}
                    </td>
                  ))}
                </tr>
              ))}
              {rows.length === 0 && !error && (
                <tr><td colSpan={table.length} className="px-2 py-12 text-center text-muted-foreground khmer-safe">{loading ? t.common.loading : t.common.empty}</td></tr>
              )}
            </tbody>
          </table>
        </div>
        {total > rows.length || page > 1 ? (
          <PaginationBar page={page} totalPages={Math.max(1, Math.ceil(total / pageSize))} totalItems={total} pageSize={pageSize} onPageChange={(p) => go({ page: p > 1 ? String(p) : null })} onPageSizeChange={setPageSize} />
        ) : null}
      </Card>

      {openId && !acting && <Detail id={openId} configKey={configKey} version={version} onClose={() => go({ open: null })} onAction={start} />}
      {creating && create && (
        <ResourceForm
          key={query}
          title={create.label}
          fields={create.fields}
          preset={Object.fromEntries(filters)}
          submitLabel="Save"
          asForm={create.form}
          ctx={ctx}
          onClose={closeCreate}
          send={async (body, key) => {
            try {
              await createRow(create, body, key);
            } catch (e) {
              // Field work continues without a connection: the entry waits on this device under the same key.
              if (!create.offline || !isOffline(e) || body instanceof FormData) throw e;
              const season = savedOptions<{ value: string; label: string }>(owner, "/seasons").find((o) => o.value === body.season_id);
              addDraft(owner, key, body, season?.label ?? "");
              closeCreate();
            }
          }}
        />
      )}
      {secret && (
        <Modal open onClose={() => setSecret("")} title="Your link" maxWidth="max-w-xl">
          <p className="mb-3 text-sm text-muted-foreground khmer-safe">{tr("Copy it now. It is not shown again.")}</p>
          <p className="rounded-lg border border-border bg-muted/50 p-3 text-sm break-all select-all">{secret}</p>
          <div className="mt-4 flex justify-end"><Button onClick={() => void navigator.clipboard.writeText(secret).then(() => setSecret(""))}>{tr("Copy and close")}</Button></div>
        </Modal>
      )}
      {acting && (
        <ResourceForm
          title={acting.action.label}
          fields={acting.action.fields ?? []}
          row={acting.action.edit ? acting.row : undefined}
          note={acting.action.note}
          submitLabel={acting.action.label}
          danger={acting.action.tone === "danger"}
          clearEmpty={acting.action.edit && acting.action.method !== "POST"}
          ctx={ctx}
          onClose={() => setActing(null)}
          send={(body, key) => run(acting.action, acting.row, body as Row, key)}
        />
      )}
    </div>
  );
}
