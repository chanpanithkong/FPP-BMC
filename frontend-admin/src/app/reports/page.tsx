"use client";

import React, { useEffect, useMemo, useState } from "react";
import { BookOpen, CheckCircle2, Download, FileSpreadsheet, FileText, Play, Search } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch, downloadFile } from "@/lib/api";
import { fmtDateTime, fmtMoney } from "@/lib/format";
import { Badge, Button, Card, cn, Input, PageHeader } from "@/components/ui";

interface CatalogueItem {
  id: string;
  code: string;
  title: string;
  columns: string[];
  public: boolean;
}

interface SavedReport {
  id: string;
  report_code: string;
  title: string;
  cutoff: string;
  row_count: number;
  scope: string;
}

interface JournalData {
  entries: { ref: string; date: string; description: string; order: string; account: string; account_name: string; debit: string | null; credit: string | null; currency: string }[];
  totals: { currency: string; debit: string; credit: string; balanced: boolean }[];
  balanced: boolean;
  entry_count: number;
}

export default function ReportsPage() {
  const { tr, lang } = useAuth();
  const [mode, setMode] = useState<"explorer" | "journal">("explorer");
  const [catalogue, setCatalogue] = useState<CatalogueItem[]>([]);
  const [saved, setSaved] = useState<SavedReport[]>([]);
  const [journal, setJournal] = useState<JournalData | null>(null);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");

  const loadAll = async () => {
    const [cat, reps, jr] = await Promise.all([
      apiFetch<CatalogueItem[]>("/workspace/report-catalogue").catch(() => []),
      apiFetch<SavedReport[]>("/reports?page_size=30").catch(() => []),
      apiFetch<JournalData>("/reports/journal").catch(() => null),
    ]);
    setCatalogue(Array.isArray(cat) ? cat : []);
    setSaved(Array.isArray(reps) ? reps : []);
    setJournal(jr);
  };

  useEffect(() => {
    loadAll().catch(() => null);
  }, []);

  const filteredCat = useMemo(
    () => catalogue.filter((c) => `${c.code} ${c.title}`.toLowerCase().includes(q.toLowerCase())),
    [catalogue, q]
  );

  const runReport = async (code: string) => {
    setBusy(code);
    setMsg("");
    try {
      await apiFetch("/reports/run", { method: "POST", body: JSON.stringify({ report_code: code }) });
      setMsg(`${tr("Report generated")}: ${code}`);
      await loadAll();
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : tr("Failed to run report"));
    } finally {
      setBusy("");
    }
  };

  const exportSaved = async (id: string, code: string, format: "PDF" | "XLSX" | "CSV") => {
    setBusy(`${id}-${format}`);
    setMsg("");
    try {
      const exp = await apiFetch<{ id: string }>(`/reports/${id}/export`, {
        method: "POST",
        body: JSON.stringify({ format }),
      });
      await downloadFile(`/exports/${exp.id}/download`, `${code.toLowerCase()}.${format.toLowerCase()}`);
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : tr("Export failed"));
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title={tr("Reports & Accounting Journal")}
        subtitle={tr("Run SRS operational reports with reproducible cutoffs or inspect double-entry ledger balances")}
        action={
          <div className="inline-flex h-9 items-center rounded-lg border border-border bg-card p-0.5">
            <button
              type="button"
              onClick={() => setMode("explorer")}
              className={cn(
                "flex h-8 cursor-pointer items-center gap-1.5 rounded-md px-3 text-xs font-semibold whitespace-nowrap transition-colors",
                mode === "explorer" ? "bg-primary text-primary-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <FileText className="size-3.5" /> {tr("Report Explorer")}
            </button>
            <button
              type="button"
              onClick={() => setMode("journal")}
              className={cn(
                "flex h-8 cursor-pointer items-center gap-1.5 rounded-md px-3 text-xs font-semibold whitespace-nowrap transition-colors",
                mode === "journal" ? "bg-primary text-primary-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <BookOpen className="size-3.5" /> {tr("Double-Entry Journal")}
            </button>
          </div>
        }
      />

      {msg && <Card className="border-info/25 bg-info-soft p-3 text-xs font-medium text-info">{msg}</Card>}

      {mode === "explorer" ? (
        <div className="space-y-5">
          <Card className="p-4 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="relative w-full max-w-sm">
                <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder={tr("Search reports...")}
                  className="pl-9"
                />
              </div>
              <span className="text-xs text-muted-foreground tabular-nums">
                {filteredCat.length} {tr("available reports")}
              </span>
            </div>

            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
              {filteredCat.map((item) => (
                <div key={item.code} className="flex flex-col justify-between gap-3 rounded-xl border border-border bg-background/60 p-4">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="blue">{item.code}</Badge>
                      {item.public && <Badge tone="emerald">{tr("Market")}</Badge>}
                    </div>
                    <h3 className="mt-2 text-sm font-semibold text-foreground khmer-safe">{tr(item.title)}</h3>
                    <p className="mt-1 text-xs text-muted-foreground line-clamp-2">{item.columns.join(" · ")}</p>
                  </div>
                  <Button
                    variant="secondary"
                    className="h-8 w-full text-xs"
                    disabled={busy === item.code}
                    onClick={() => runReport(item.code)}
                  >
                    <Play className="size-3.5" /> {busy === item.code ? tr("Running...") : tr("Run Report")}
                  </Button>
                </div>
              ))}
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-border px-4 py-3">
              <h2 className="text-sm font-semibold text-foreground">{tr("Recent Generated Reports")}</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left">
                    <th className="px-4 py-2.5 font-semibold">{tr("Code")}</th>
                    <th className="px-4 py-2.5 font-semibold">{tr("Title")}</th>
                    <th className="px-4 py-2.5 font-semibold">{tr("Cutoff")}</th>
                    <th className="px-4 py-2.5 text-right font-semibold">{tr("Rows")}</th>
                    <th className="px-4 py-2.5 text-right font-semibold">{tr("Export")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {saved.map((r) => (
                    <tr key={r.id} className="hover:bg-accent/25">
                      <td className="px-4 py-2.5 font-mono font-semibold">{r.report_code}</td>
                      <td className="px-4 py-2.5 khmer-safe">{tr(r.title)}</td>
                      <td className="px-4 py-2.5 tabular-nums text-muted-foreground">{fmtDateTime(r.cutoff, lang)}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums">{r.row_count}</td>
                      <td className="px-4 py-2.5 text-right whitespace-nowrap space-x-1.5">
                        <Button variant="secondary" className="h-7 px-2.5 text-[11px]" onClick={() => exportSaved(r.id, r.report_code, "PDF")}>
                          <Download className="size-3" /> PDF
                        </Button>
                        <Button variant="secondary" className="h-7 px-2.5 text-[11px]" onClick={() => exportSaved(r.id, r.report_code, "XLSX")}>
                          <FileSpreadsheet className="size-3" /> XLSX
                        </Button>
                      </td>
                    </tr>
                  ))}
                  {saved.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">
                        {tr("No reports generated yet. Run any report above.")}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      ) : (
        <Card className="overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3.5">
            <div className="flex items-center gap-3">
              <h2 className="text-sm font-semibold text-foreground">{tr("Double-Entry Trial Balance")}</h2>
              {journal && (
                <Badge tone={journal.balanced ? "emerald" : "rose"}>
                  <CheckCircle2 className="mr-1 inline size-3" />
                  {journal.balanced ? tr("BALANCED") : tr("UNBALANCED")}
                </Badge>
              )}
            </div>
            {journal && (
              <div className="flex flex-wrap items-center gap-4 text-xs tabular-nums">
                {journal.totals.map((t) => (
                  <span key={t.currency}>{t.currency} · {tr("Total Debit")}: <b className="text-foreground">{fmtMoney(t.debit, t.currency)}</b> · {tr("Total Credit")}: <b className="text-foreground">{fmtMoney(t.credit, t.currency)}</b></span>
                ))}
              </div>
            )}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-border bg-muted/40 text-left">
                  <th className="px-4 py-2.5 font-semibold">{tr("Reference")}</th>
                  <th className="px-4 py-2.5 font-semibold">{tr("Date")}</th>
                  <th className="px-4 py-2.5 font-semibold">{tr("Account")}</th>
                  <th className="px-4 py-2.5 font-semibold">{tr("Description")}</th>
                  <th className="px-4 py-2.5 text-right font-semibold">{tr("Debit")}</th>
                  <th className="px-4 py-2.5 text-right font-semibold">{tr("Credit")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(journal?.entries ?? []).map((e, idx) => (
                  <tr key={idx} className="hover:bg-accent/25">
                    <td className="px-4 py-2 font-mono">{e.ref}</td>
                    <td className="px-4 py-2 tabular-nums text-muted-foreground">{fmtDateTime(e.date, lang)}</td>
                    <td className="px-4 py-2 font-medium">{e.account} · {tr(e.account_name)}</td>
                    <td className="px-4 py-2 text-muted-foreground">{e.description}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{e.debit ? fmtMoney(e.debit, e.currency) : "—"}</td>
                    <td className="px-4 py-2 text-right font-mono tabular-nums">{e.credit ? fmtMoney(e.credit, e.currency) : "—"}</td>
                  </tr>
                ))}
                {(journal?.entries ?? []).length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-muted-foreground">
                      {tr("No posted journal entries yet.")}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
