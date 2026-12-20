"use client";

import React from "react";
import { cn } from "@/components/ui";

export function SkeletonBox({ className }: { className?: string }) {
  return <div className={cn("skeleton-shimmer rounded-lg", className)} aria-hidden="true" />;
}

export function DashboardSkeleton() {
  return (
    <div className="space-y-5" aria-busy="true" aria-label="Loading dashboard">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-2">
          <SkeletonBox className="h-7 w-56" />
          <SkeletonBox className="h-4 w-72" />
        </div>
        <div className="flex items-center gap-2">
          <SkeletonBox className="h-9 w-48 rounded-full" />
          <SkeletonBox className="h-9 w-28" />
        </div>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="rounded-xl border border-border bg-card p-4 space-y-3">
            <SkeletonBox className="h-3.5 w-28" />
            <SkeletonBox className="h-8 w-32" />
            <SkeletonBox className="h-3 w-20" />
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-border bg-card p-5 lg:col-span-2 space-y-3">
          <SkeletonBox className="h-5 w-48" />
          <SkeletonBox className="h-64 w-full" />
        </div>
        <div className="rounded-xl border border-border bg-card p-5 space-y-3">
          <SkeletonBox className="h-5 w-36" />
          <SkeletonBox className="h-64 w-full" />
        </div>
      </div>
    </div>
  );
}

export function TableSkeleton({ rows = 6 }: { rows?: number }) {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Loading records">
      <div className="flex items-center justify-between gap-3">
        <SkeletonBox className="h-7 w-48" />
        <SkeletonBox className="h-9 w-32" />
      </div>
      <div className="rounded-xl border border-border bg-card p-4 space-y-3">
        <SkeletonBox className="h-9 w-72" />
        <div className="space-y-2 pt-2">
          {Array.from({ length: rows }).map((_, i) => (
            <SkeletonBox key={i} className="h-10 w-full" />
          ))}
        </div>
      </div>
    </div>
  );
}
