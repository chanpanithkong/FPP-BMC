"use client";

import React from "react";
import { Award, Check, FileText, Minus } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { downloadFile, getApiBase } from "@/lib/api";
import { fmtDate, fmtDateTime, fmtKg, fmtMoney, fmtNumber, humanize } from "@/lib/format";
import type { Col, Row } from "@/lib/resources";
import { Badge, Button, cn, statusTone } from "@/components/ui";

const QUOTED: Record<string, string> = { minimum: "Minimum order", step: "Order step", rate: "Price", budget: "Highest price", estimate: "Expected" };

export const isNumeric = (c: Col) => ["kg", "money", "number", "percent"].includes(c.type ?? "");

export function StatusBadge({ value }: { value: string }) {
  const { ts } = useAuth();
  return <Badge tone={statusTone(value)} dot>{ts(value)}</Badge>;
}

export function Photo({ id, caption, className }: { id: string; caption?: string; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`${getApiBase()}/media/${id}`} alt={caption ?? ""} loading="lazy" className={cn("rounded-lg border border-border object-cover", className)} />;
}

/** SEC-13: reviewed certificates only, always with the end date. */
export function CertificateBadges({ list }: { list: Row[] }) {
  const { tr, lang } = useAuth();
  return (
    <span className="flex flex-wrap gap-1.5">
      {list.map((b) => (
        <span key={b.scheme} title={`${b.issuer} · ${b.certificate_no}`} className="inline-flex items-center gap-1 rounded-full bg-success-soft px-2 py-0.5 text-xs font-medium text-success khmer-safe">
          <Award className="size-3.5" aria-hidden /> {b.scheme} · {tr("until {d}", { d: fmtDate(b.valid_until, lang) })}
        </span>
      ))}
    </span>
  );
}

/** Renders one API value according to its column type. */
export function Cell({ col, row }: { col: Col; row: Row }) {
  const { tr, lang } = useAuth();
  const v = row[col.key];
  const none = <span className="text-muted-foreground">–</span>;
  if (v === undefined || v === null || v === "") return none;
  switch (col.type) {
    case "kg":
      return <span className="tabular-nums">{fmtKg(v)}</span>;
    case "money":
      return <span className="tabular-nums">{fmtMoney(v, row.currency)}</span>;
    case "number":
      return <span className="tabular-nums">{fmtNumber(v)}</span>;
    case "percent":
      return <span className="tabular-nums">{fmtNumber(Number(v) * 100, 1)}%</span>;
    case "date":
      return <span className="whitespace-nowrap tabular-nums">{fmtDate(v, lang)}</span>;
    case "datetime":
      return <span className="whitespace-nowrap tabular-nums">{fmtDateTime(v, lang)}</span>;
    case "status":
      return <StatusBadge value={String(v)} />;
    case "code":
      return <span className="khmer-safe">{tr(humanize(String(v)))}</span>;
    case "bool":
      return v ? <Check className="size-4 text-success" aria-label={tr("Yes")} /> : <Minus className="size-4 text-muted-foreground" aria-label={tr("No")} />;
    case "tags":
      return Array.isArray(v) && v.length ? <span className="khmer-safe">{v.map((x) => tr(/^[A-Z_]+$/.test(String(x)) ? humanize(String(x)) : String(x))).join(", ")}</span> : none;
    case "quoted":
      return <span className="tabular-nums khmer-safe">{Object.entries(v as Record<string, Row>).map(([k, q]) => `${tr(QUOTED[k] ?? humanize(k))}: ${fmtNumber(q.value)}${k === "rate" || k === "price" || k === "budget" ? ` / ${q.unit}` : ` ${q.unit}`}`).join(" · ")}</span>;
    case "grades":
      return <span>{Object.entries(v as Record<string, string>).map(([k, d]) => (d ? `${k}: ${d}` : k)).join(" · ")}</span>;
    case "evidence": {
      const ref = String(v);
      if (!ref.startsWith("evidence:")) return <span>{ref}</span>;
      const id = ref.slice("evidence:".length);
      return (
        <Button size="sm" variant="outline" onClick={() => void downloadFile(`/evidence/${id}`, "evidence").catch(() => undefined)}>
          <FileText className="size-3.5" /> {tr("Open file")}
        </Button>
      );
    }
    case "photo": {
      const list = Array.isArray(v) ? (v as Row[]) : [{ id: v, caption: row.caption }];
      if (!list.length || row.visibility === "REMOVED") return none;
      return (
        <span className="flex flex-wrap gap-2">
          {list.map((p) => <Photo key={p.id} id={p.id} caption={p.caption} className="h-14 w-20" />)}
        </span>
      );
    }
    case "filters":
      return (
        <span className="text-xs text-muted-foreground">
          {Object.entries(v as Record<string, unknown>).filter(([k]) => k !== "crop_id").map(([k, x]) => `${tr(humanize(k))}: ${x}`).join(" · ") || tr("All produce")}
        </span>
      );
    case "reasons": {
      const r = v as Row;
      return (
        <span className="text-xs leading-relaxed khmer-safe">
          {tr("Grade")} {r.product?.grade} {r.product?.grade_match ? "✓" : "✗"} · {tr("covers {p}% of the quantity", { p: r.coverage?.percent })} ·{" "}
          {fmtDate(r.timing?.harvest_from, lang)} – {fmtDate(r.timing?.harvest_to, lang)} ({tr(humanize(String(r.timing?.state ?? "")))}) · {fmtMoney(r.price?.rate, r.price?.currency)}/kg
        </span>
      );
    }
    case "label":
      return <span className="khmer-safe">{tr(String(v))}</span>;
    case "badges":
      return Array.isArray(v) && v.length ? <CertificateBadges list={v as Row[]} /> : none;
    case "text-list":
      return Array.isArray(v) && v.length ? <span className="khmer-safe">{v.join(", ")}</span> : none;
    case "criteria":
      return <ul className="space-y-0.5 text-sm">{(v as Row[]).map((c) => <li key={c.name}><span className="font-medium">{c.name}</span>: {c.limit}</li>)}</ul>;
    case "json":
      if (!Object.values(v as Row).some((x) => x !== null && x !== undefined)) return none;
      return (
        <dl className="space-y-0.5 text-xs">
          {Object.entries(v as Row).map(([k, x]) => <div key={k} className="break-all"><dt className="inline text-muted-foreground">{tr(humanize(k))}: </dt><dd className="inline">{typeof x === "object" && x !== null ? JSON.stringify(x) : String(x ?? "–")}</dd></div>)}
        </dl>
      );
    case "changes": {
      const show = (x: unknown) => (Array.isArray(x) ? x.map((c: Row) => `${c.name}: ${c.limit}`).join("; ") : String(x ?? "–"));
      return <ul className="space-y-1 text-sm">{((v as Row).changes as Row[]).map((c, i) => <li key={i} className="khmer-safe"><span className="font-medium">{tr(humanize(c.field))}</span>: {show(c.from)} → {show(c.to)}</li>)}</ul>;
    }
    case "terms":
      return <Terms t={v as Row} />;
    case "report":
      return <ReportTable cols={row.columns} rows={v as Row[]} totals={row.totals} />;
    case "lines":
      return (
        <ul className="space-y-1 text-sm">
          {(v as Row[]).map((l) => (
            <li key={l.id} className={cn("flex flex-wrap items-center gap-2", l.state === "SUPERSEDED" && "opacity-60")}>
              <span className="tabular-nums">{fmtKg(l.qty)} × {fmtMoney(l.unit_price, row.currency)} = {fmtMoney(l.amount, row.currency)}</span>
              <span className="text-muted-foreground">{l.snapshot?.headline}</span>
              <StatusBadge value={l.state} />
            </li>
          ))}
        </ul>
      );
    default:
      return <span className="khmer-safe">{String(v)}</span>;
  }
}

/** The agreed terms, as both sides read and sign them. */
export function Terms({ t }: { t: Row }) {
  const { tr, lang } = useAuth();
  const km = lang === "km";
  const text: [string, unknown][] = [["Delivery place", t.location], ["Weight tolerance (%)", t.tolerance_pct], ["How quality is checked", t.inspection_method], ["If the harvest falls short", t.shortfall_remedy], ["Cancellation rule", t.cancellation], ["Note", t.notes]];
  return (
    <div className="space-y-3 rounded-lg border border-border p-3 text-sm">
      <ul className="space-y-1">
        {(t.lines as Row[]).map((l) => (
          <li key={l.line} className="khmer-safe">
            <span className="font-medium">{km ? l.crop_km : l.crop_en} {l.variety}</span>, {tr("Grade")} {l.grade}: {fmtKg(l.quantity)} × {fmtMoney(l.unit_price, t.currency)} = {fmtMoney(l.amount, t.currency)}
            <span className="block text-muted-foreground">{fmtDate(l.deliver_from, lang)} – {fmtDate(l.deliver_to, lang)} · {l.farm}</span>
          </li>
        ))}
      </ul>
      {t.exchange_rate && (
        <p className="khmer-safe">{tr("Exchange rate")}: $1 = ៛{Number(t.exchange_rate.rate).toLocaleString("en-US")} ({t.exchange_rate.source}){t.exchange_rate.expires_at ? `, ${tr("accept before")} ${fmtDateTime(t.exchange_rate.expires_at, lang)}` : ""}</p>
      )}
      <p className="khmer-safe">{tr("Deposit")}: {fmtMoney(t.deposit, t.currency)} ({fmtNumber(Number(t.deposit_rate) * 100, 0)}%)</p>
      <div>
        <p className="text-xs text-muted-foreground khmer-safe">{tr("Quality criteria")}</p>
        <ul>{(t.criteria as Row[]).map((c) => <li key={c.name}>{c.name}: {c.limit}</li>)}</ul>
      </div>
      {text.filter(([, v]) => v).map(([k, v]) => (
        <div key={k}>
          <p className="text-xs text-muted-foreground khmer-safe">{tr(k)}</p>
          <p className="khmer-safe">{String(v)}</p>
        </div>
      ))}
    </div>
  );
}

function ReportTable({ cols, rows, totals }: { cols: Row[]; rows: Row[]; totals: Row }) {
  const { tr } = useAuth();
  const [all, setAll] = React.useState(false);
  const typed = cols.map((c) => ({ key: c.key, label: c.label, type: c.type }) as Col);
  return (
    <div className="space-y-3">
      <div className="max-h-96 overflow-auto rounded-lg border border-border">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-muted text-muted-foreground"><tr>{typed.map((c) => <th key={c.key} className={cn("px-2 py-1.5 font-medium whitespace-nowrap", isNumeric(c) ? "text-right" : "text-left")}>{tr(c.label)}</th>)}</tr></thead>
          <tbody className="divide-y divide-border">
            {(all ? rows : rows.slice(0, 100)).map((r, i) => <tr key={i}>{typed.map((c) => <td key={c.key} className={cn("px-2 py-1.5", isNumeric(c) && "text-right")}><Cell col={c} row={r} /></td>)}</tr>)}
            {rows.length === 0 && <tr><td colSpan={cols.length} className="px-2 py-6 text-center text-muted-foreground khmer-safe">{tr("No records in this period")}</td></tr>}
          </tbody>
        </table>
      </div>
      {!all && rows.length > 100 && <Button size="sm" variant="outline" onClick={() => setAll(true)}>{tr("Show all rows")}</Button>}
      <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm">{Object.entries(totals).filter(([k]) => k !== "rows").map(([k, v]) => <div key={k}><dt className="inline text-muted-foreground">{tr(k)}: </dt><dd className="inline font-medium tabular-nums">{String(v ?? "–")}</dd></div>)}</dl>
    </div>
  );
}
