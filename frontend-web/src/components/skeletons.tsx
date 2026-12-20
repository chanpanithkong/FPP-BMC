"use client";

import React from "react";

export function StorefrontSkeleton() {
  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 lg:px-8" aria-busy="true">
      <div className="skeleton-shimmer h-44 w-full rounded-2xl" />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="skeleton-shimmer h-24 rounded-xl" />
        ))}
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="skeleton-shimmer h-56 rounded-xl" />
        ))}
      </div>
    </div>
  );
}
