"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LogIn, Mail, MapPin, Moon, Phone, Sprout, Sun, User } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";
import { LanguageSwitcher } from "@/components/language-switcher";
import { apiFetch, type StorefrontData } from "@/lib/api";

export function MarketplaceShell({ children }: { children: React.ReactNode }) {
  const { user, lang, setLang, tr, operator, setOperator } = useWebAuth();
  const pathname = usePathname();
  const [dark, setDark] = useState(false);

  useEffect(() => {
    setDark(document.documentElement.getAttribute("data-theme") === "dark");
    if (!operator) {
      apiFetch<StorefrontData>("/public/storefront?limit=1")
        .then((d) => {
          if (d?.operator) setOperator(d.operator);
        })
        .catch(() => null);
    }
  }, [operator, setOperator]);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    const val = next ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", val);
    try {
      localStorage.setItem("kf_web_theme", val);
    } catch {
      // ignore
    }
  };

  const navLinks = [
    { href: "/", label: "Marketplace" },
    { href: "/search", label: "Browse Produce" },
    { href: "/prices", label: "Market Prices" },
    { href: "/portal", label: "My Trades" },
  ];

  const orgName = operator ? (lang === "km" && operator.org_name_km ? operator.org_name_km : operator.org_name_en) : "KampuFarm";

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="sticky top-0 z-40 border-b border-border bg-card/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 lg:px-8">
          <Link href="/" className="flex shrink-0 items-center gap-2.5 whitespace-nowrap">
            <span className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground shadow-sm">
              <Sprout className="size-5" />
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-bold tracking-tight text-foreground khmer-safe">{orgName}</span>
              <span className="block text-[11px] text-muted-foreground khmer-safe">{tr("Agricultural Marketplace")}</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            {navLinks.map((n) => {
              const active = pathname === n.href;
              return (
                <Link
                  key={n.href}
                  href={n.href}
                  className={`whitespace-nowrap shrink-0 rounded-lg px-3 py-2 text-xs font-semibold transition-colors khmer-safe ${
                    active ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  {tr(n.label)}
                </Link>
              );
            })}
          </nav>

          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={tr("Toggle theme")}
              className="grid size-9 shrink-0 cursor-pointer place-items-center rounded-full border border-border bg-card text-muted-foreground hover:border-primary/40 hover:text-foreground"
            >
              {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
            </button>
            <LanguageSwitcher lang={lang} onChange={setLang} />
            {user ? (
              <Link
                href="/account"
                className="flex h-9 shrink-0 items-center gap-2 whitespace-nowrap rounded-full border border-border bg-card px-3 text-xs font-semibold text-foreground hover:border-primary/40 hover:bg-accent/50"
              >
                <User className="size-3.5 text-primary" />
                <span className="hidden sm:inline khmer-safe">{user.full_name_en}</span>
              </Link>
            ) : (
              <Link
                href="/login"
                className="flex h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full bg-primary px-3.5 text-xs font-semibold text-primary-foreground shadow-sm hover:bg-primary/90"
              >
                <LogIn className="size-3.5" />
                <span className="khmer-safe">{tr("Sign In")}</span>
              </Link>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="mt-12 border-t border-border bg-card">
        <div className="mx-auto grid max-w-7xl grid-cols-1 gap-6 px-4 py-8 text-xs text-muted-foreground md:grid-cols-3 lg:px-8">
          <div className="space-y-2">
            <p className="text-sm font-bold text-foreground khmer-safe">{orgName}</p>
            <p className="khmer-safe">{tr("Verified farm-to-buyer produce discovery, advance reservations, and transparent price bulletins.")}</p>
          </div>
          <div className="space-y-1.5">
            <p className="font-semibold text-foreground">{tr("Contact")}</p>
            {operator?.address && (
              <p className="flex items-center gap-2"><MapPin className="size-3.5 text-primary" /> {operator.address}</p>
            )}
            {operator?.phone && (
              <p className="flex items-center gap-2"><Phone className="size-3.5 text-primary" /> {operator.phone}</p>
            )}
            {operator?.email && (
              <p className="flex items-center gap-2"><Mail className="size-3.5 text-primary" /> {operator.email}</p>
            )}
          </div>
          <div className="space-y-1.5">
            {operator?.exchange_rate_khr && (
              <>
                <p className="font-semibold text-foreground khmer-safe">{tr("Exchange Rate")}</p>
                <p className="tabular-nums">$1 USD = ៛{Math.round(operator.exchange_rate_khr).toLocaleString("en-US")}</p>
              </>
            )}
            <p className="pt-1">© {new Date().getFullYear()} {orgName}</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
