"use client";

import React from "react";
import { useWebAuth } from "@/components/auth-provider";
import type { SupplyPin } from "@/lib/api";

// Simplified outline of Cambodia (longitude, latitude) from the public-domain Natural Earth 1:110m data.
const OUTLINE: [number, number][] = [
  [102.585, 12.187], [102.348, 13.394], [102.988, 14.226], [104.281, 14.417], [105.219, 14.273], [106.044, 13.881], [106.496, 14.571], [107.383, 14.202],
  [107.615, 13.536], [107.491, 12.337], [105.811, 11.568], [106.25, 10.962], [105.2, 10.889], [104.334, 10.487], [103.497, 10.633], [103.091, 11.154],
];
const [WEST, EAST, SOUTH, NORTH, SCALE] = [102, 108, 10.1, 14.9, 100];
const FLAT = Math.cos((12.5 * Math.PI) / 180);
const x = (lon: number) => (lon - WEST) * FLAT * SCALE;
const y = (lat: number) => (NORTH - lat) * SCALE;
const kg = (n: number) => Math.round(n).toLocaleString("en-US");

/** Supply per province. Each circle stands at the centre of its province, never at a farm (SEC-19). */
export function SupplyMap({ pins, selected, onSelect }: { pins: SupplyPin[]; selected: string; onSelect: (province: string) => void }) {
  const { tr } = useWebAuth();
  const most = Math.max(1, ...pins.map((p) => p.available_kg));
  // Small circles last, so a large neighbour never hides them.
  const ordered = [...pins].sort((a, b) => b.available_kg - a.available_kg);
  return (
    <section className="rounded-xl border border-border bg-card p-4" aria-label={tr("Supply map")}>
      <h2 className="text-sm font-bold text-foreground khmer-safe">{tr("Supply map")}</h2>
      <p className="mt-0.5 text-xs text-muted-foreground khmer-safe">{tr("Circles show the kilograms available in each province. Exact farm locations are private.")}</p>
      <svg viewBox={`0 0 ${x(EAST)} ${y(SOUTH)}`} className="mt-3 h-auto max-h-[26rem] w-full" role="group">
        <polygon points={OUTLINE.map(([lon, lat]) => `${x(lon)},${y(lat)}`).join(" ")} className="fill-muted stroke-border" strokeWidth={2} strokeLinejoin="round" />
        {ordered.map((p, i) => {
          const on = selected === p.province;
          const r = 9 + 25 * Math.sqrt(p.available_kg / most);
          const label = `${tr(p.province)}: ${kg(p.available_kg)} kg, ${p.listing_count} ${tr("listings")}`;
          const pick = () => onSelect(on ? "" : p.province);
          return (
            <g
              key={p.province}
              role="button"
              tabIndex={0}
              aria-pressed={on}
              aria-label={label}
              className="cursor-pointer outline-none [&:focus-visible>circle]:stroke-ring [&:hover>circle]:fill-primary/70"
              onClick={pick}
              onKeyDown={(e) => {
                if (e.key !== "Enter" && e.key !== " ") return;
                e.preventDefault();
                pick();
              }}
            >
              <title>{label}</title>
              <circle cx={x(p.longitude)} cy={y(p.latitude)} r={r} className={on ? "fill-primary stroke-foreground" : "fill-primary/45 stroke-card"} strokeWidth={on ? 3 : 2} />
              {(i < 6 || on) && (
                <text x={x(p.longitude)} y={y(p.latitude) + r + 14} textAnchor="middle" className="pointer-events-none fill-foreground text-[13px] font-medium">{tr(p.province)}</text>
              )}
            </g>
          );
        })}
      </svg>
    </section>
  );
}
