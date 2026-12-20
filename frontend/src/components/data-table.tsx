"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { Cell, isNumeric } from "@/components/cell";
import type { Col, Row } from "@/lib/resources";
import { cn, Th } from "@/components/ui";

/** Read-only table for workspace pages. With `href` the first column opens the record. */
export function DataTable({ cols, rows, href, empty }: { cols: Col[]; rows: Row[]; href?: string; empty: string }) {
  const { tr } = useAuth();
  if (!rows.length) return <p className="px-5 py-6 text-sm text-muted-foreground khmer-safe">{tr(empty)}</p>;
  return (
    <div className="overflow-x-auto px-3">
      <table className="w-full text-sm">
        <thead className="border-b border-border text-xs text-muted-foreground"><tr>{cols.map((c) => <Th key={c.key} align={isNumeric(c) ? "right" : "left"}>{c.label}</Th>)}</tr></thead>
        <tbody className="divide-y divide-border">
          {rows.map((r, n) => (
            <tr key={r.id ?? n}>
              {cols.map((c, i) => (
                <td key={c.key} className={cn("px-2 py-2.5", isNumeric(c) && "text-right")}>
                  {i === 0 && href ? <Link className="font-medium text-primary hover:underline" href={`${href}?open=${r.id}`}><Cell col={c} row={r} /></Link> : <Cell col={c} row={r} />}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
