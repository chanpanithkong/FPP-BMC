"use client";

import React, { useEffect, useRef, useState } from "react";
import { Check, ChevronDown } from "lucide-react";
import type { Lang } from "@/lib/i18n";
import { cn, Tooltip } from "@/components/ui";

function FlagGB({ className = "h-3.5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 60 36" className={cn("shrink-0 rounded-[2px] ring-1 ring-black/10", className)} aria-hidden="true">
      <rect width="60" height="36" fill="#012169" />
      <path d="M0,0 L60,36 M60,0 L0,36" stroke="#fff" strokeWidth="6" />
      <path d="M0,0 L60,36 M60,0 L0,36" stroke="#C8102E" strokeWidth="3.2" />
      <path d="M30,0 V36 M0,18 H60" stroke="#fff" strokeWidth="10" />
      <path d="M30,0 V36 M0,18 H60" stroke="#C8102E" strokeWidth="6" />
    </svg>
  );
}

function FlagKH({ className = "h-3.5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 60 36" className={cn("shrink-0 rounded-[2px] ring-1 ring-black/10", className)} aria-hidden="true">
      <rect width="60" height="36" fill="#032EA1" />
      <rect y="9" width="60" height="18" fill="#E00025" />
      <path d="M22,24 H38 V22 H36 V16 L34,14 V12 L30,10 L26,12 V14 L24,16 V22 H22 Z" fill="#fff" />
    </svg>
  );
}

function FlagCN({ className = "h-3.5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 60 36" className={cn("shrink-0 rounded-[2px] ring-1 ring-black/10", className)} aria-hidden="true">
      <rect width="60" height="36" fill="#DE2910" />
      <polygon points="10,5 11.4,9.2 15.8,9.2 12.2,11.8 13.6,16 10,13.4 6.4,16 7.8,11.8 4.2,9.2 8.6,9.2" fill="#FFDE00" />
      <circle cx="19" cy="6" r="1.2" fill="#FFDE00" />
      <circle cx="22" cy="9.5" r="1.2" fill="#FFDE00" />
      <circle cx="22" cy="14" r="1.2" fill="#FFDE00" />
      <circle cx="19" cy="17.5" r="1.2" fill="#FFDE00" />
    </svg>
  );
}

const OPTIONS: { code: Lang; short: string; label: string; Flag: React.FC<{ className?: string }> }[] = [
  { code: "en", short: "EN", label: "English", Flag: FlagGB },
  { code: "km", short: "KM", label: "ខ្មែរ", Flag: FlagKH },
  { code: "zh", short: "ZH", label: "中文", Flag: FlagCN },
];

export function LanguageSwitcher({
  lang,
  onChange,
  compact = false,
  className,
}: {
  lang: Lang;
  onChange: (l: Lang) => void;
  compact?: boolean;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [open]);

  const active = OPTIONS.find((o) => o.code === lang) ?? OPTIONS[0];
  const ActiveFlag = active.Flag;

  return (
    <div className={cn("relative shrink-0", className)} ref={ref}>
      <Tooltip content={active.label} side="bottom">
        <button
          type="button"
          aria-haspopup="listbox"
          aria-expanded={open}
          aria-label="Language"
          onClick={() => setOpen((v) => !v)}
          className={cn(
            "flex h-10 cursor-pointer items-center gap-2 whitespace-nowrap rounded-full border border-border bg-card px-3 text-xs font-semibold text-foreground shadow-[0_1px_2px_0_rgb(0_0_0/0.04)] transition-colors hover:border-primary/35 hover:bg-accent/60",
            open && "border-primary/40 bg-accent/60",
            compact && "h-9 px-2.5"
          )}
        >
          <ActiveFlag />
          <span className="tracking-wide">{active.short}</span>
          <ChevronDown className={cn("size-3.5 text-muted-foreground transition-transform duration-150", open && "rotate-180 text-foreground")} />
        </button>
      </Tooltip>
      {open && (
        <div
          role="listbox"
          aria-label="Select language"
          className="absolute right-0 z-[130] mt-2 w-40 overflow-hidden rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-xl"
        >
          {OPTIONS.map((opt) => {
            const Icon = opt.Flag;
            const selected = opt.code === lang;
            return (
              <button
                key={opt.code}
                type="button"
                role="option"
                aria-selected={selected}
                onClick={() => {
                  onChange(opt.code);
                  setOpen(false);
                }}
                className={cn(
                  "flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-xs font-medium transition-colors",
                  selected ? "bg-accent text-accent-foreground" : "text-foreground hover:bg-accent/60"
                )}
              >
                <Icon />
                <span className="flex-1 khmer-safe">{opt.label}</span>
                {selected && <Check className="size-3.5 text-primary" />}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
