"use client";

import React from "react";
import { WifiOff } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";

/** Tells the reader that the page shows a saved copy, and how old it is. */
export function SavedCopyNote({ at }: { at: string }) {
  const { tr, lang } = useWebAuth();
  const when = new Date(at).toLocaleString(lang === "km" ? "km-KH" : lang === "zh" ? "zh-CN" : "en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Phnom_Penh" });
  return (
    <p role="status" className="flex items-center gap-2 rounded-xl border border-warning/30 bg-warning-soft px-4 py-3 text-sm text-warning khmer-safe">
      <WifiOff className="size-4 shrink-0" />
      <span>{tr("No connection. You see the copy saved on this device at")} {when}. {tr("Quantities may have changed.")}</span>
    </p>
  );
}
