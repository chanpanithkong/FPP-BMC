"use client";

import React, { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/components/auth-provider";
import { apiFetchPage } from "@/lib/api";
import type { Row } from "@/lib/resources";
import { Card, Select } from "@/components/ui";

/** Chooses the record that a workspace page shows. The choice lives in the address, so it can be linked. */
export function RecordPicker({ label, path, param, value, text }: { label: string; path: string; param: string; value: string; text: (r: Row) => string }) {
  const { tr } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [rows, setRows] = useState<Row[] | null>(null);
  useEffect(() => {
    apiFetchPage<Row>(`${path}?page_size=100`).then((d) => setRows(d.data)).catch(() => setRows([]));
  }, [path]);
  return (
    <Card className="p-4">
      <label className="grid max-w-md gap-1.5 text-sm font-medium khmer-safe">
        {tr(label)}
        <Select value={value} disabled={!rows} onChange={(e) => router.replace(e.target.value ? `${pathname}?${param}=${e.target.value}` : pathname)}>
          <option value="">{rows ? tr("Select...") : tr("Loading data...")}</option>
          {(rows ?? []).map((r) => <option key={r.id} value={r.id}>{text(r)}</option>)}
        </Select>
      </label>
      {rows?.length === 0 && <p className="mt-2 text-sm text-muted-foreground khmer-safe">{tr("Nothing to choose from yet")}</p>}
    </Card>
  );
}
