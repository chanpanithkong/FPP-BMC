"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Package, ReceiptText } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";
import { apiFetch, formatUSD } from "@/lib/api";

interface OrderRow {
  id: string;
  doc_no: string;
  status: string;
  created_at: string;
}

interface ReservationRow {
  id: string;
  doc_no: string;
  status: string;
  quantity: number;
  rate: number;
  currency: string;
}

export default function PortalPage() {
  const { user, loading, tr } = useWebAuth();
  const [orders, setOrders] = useState<OrderRow[]>([]);
  const [holds, setHolds] = useState<ReservationRow[]>([]);

  useEffect(() => {
    if (!user) return;
    apiFetch<OrderRow[]>("/orders?page_size=20").then((r) => setOrders(Array.isArray(r) ? r : [])).catch(() => null);
    apiFetch<ReservationRow[]>("/reservations?page_size=20").then((r) => setHolds(Array.isArray(r) ? r : [])).catch(() => null);
  }, [user]);

  if (loading) return <div className="mx-auto max-w-5xl p-8 text-sm text-muted-foreground">{tr("Loading...")}</div>;

  if (!user) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-bold text-foreground khmer-safe">{tr("Sign in to manage your trades")}</h1>
        <p className="text-sm text-muted-foreground khmer-safe">
          {tr("Reserve produce, track advance orders, review farm purchase agreements, and monitor deliveries.")}
        </p>
        <Link href="/login" className="inline-flex h-10 items-center rounded-xl bg-primary px-6 text-sm font-semibold text-primary-foreground">
          {tr("Sign In")}
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground khmer-safe">{tr("My Trades")}</h1>
        <p className="text-sm text-muted-foreground khmer-safe">{tr("Your active reservations and purchase orders.")}</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-foreground">
            <Package className="size-4 text-primary" /> {tr("Active Reservations")}
          </h2>
          <div className="divide-y divide-border text-xs">
            {holds.map((h) => (
              <div key={h.id} className="flex items-center justify-between py-2.5">
                <div>
                  <p className="font-mono font-semibold text-foreground">{h.doc_no}</p>
                  <p className="text-muted-foreground tabular-nums">{h.quantity} kg · {formatUSD(h.rate)}</p>
                </div>
                <span className="rounded-full border border-info/25 bg-info-soft px-2.5 py-0.5 font-semibold text-info">{tr(h.status)}</span>
              </div>
            ))}
            {holds.length === 0 && <p className="py-6 text-center text-muted-foreground">{tr("No reservations yet.")}</p>}
          </div>
        </section>

        <section className="rounded-xl border border-border bg-card p-5 space-y-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-foreground">
            <ReceiptText className="size-4 text-primary" /> {tr("Orders")}
          </h2>
          <div className="divide-y divide-border text-xs">
            {orders.map((o) => (
              <div key={o.id} className="flex items-center justify-between py-2.5">
                <p className="font-mono font-semibold text-foreground">{o.doc_no}</p>
                <span className="rounded-full border border-success/25 bg-success-soft px-2.5 py-0.5 font-semibold text-success">{tr(o.status)}</span>
              </div>
            ))}
            {orders.length === 0 && <p className="py-6 text-center text-muted-foreground">{tr("No orders yet.")}</p>}
          </div>
        </section>
      </div>
    </div>
  );
}
