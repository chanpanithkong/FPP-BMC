"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Sprout, BellRing, CalendarDays, Handshake, LockKeyhole, Boxes, Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Button, Input } from "@/components/ui";
import { apiFetch } from "@/lib/api";

// Demo accounts shown on the login page — keep in sync with backend app/services/seed.py SEED_USERS.
const DEMO_ACCOUNTS = [
  { label: "Farmer", role: "Sok Lina Family Farm", u: "farmer", p: "Farmer@2026!" },
  { label: "Cooperative agent", role: "Phnom Srok Fruit Cooperative", u: "coop", p: "Coop@2026!" },
  { label: "Buyer", role: "Dara Fresh Wholesale", u: "buyer", p: "Buyer@2026!" },
  { label: "Household buyer", role: "Buys for the family", u: "household", p: "Household@2026!" },
  { label: "Marketplace moderator", role: "Reviews evidence and prices", u: "moderator", p: "Moderator@2026!" },
  { label: "Second moderator", role: "Decides appeals", u: "moderator2", p: "Moderator@2026!" },
  { label: "Platform administrator", role: "Users and organizations", u: "platform", p: "Platform@2026!" },
  { label: "Quality inspector", role: "Grading", u: "inspector", p: "Inspector@2026!" },
  { label: "Dispatcher", role: "Collection and delivery", u: "dispatcher", p: "Dispatcher@2026!" },
  { label: "Delivery driver", role: "Assigned trips", u: "driver", p: "Driver@2026!" },
  { label: "Finance officer", role: "Deposits and settlement", u: "finance", p: "Finance@2026!" },
  { label: "Marketplace auditor", role: "Read-only review", u: "auditor", p: "Auditor@2026!" },
  { label: "Super Admin", role: "Full System", u: "admin", p: "Admin@2026!" },
  // __DEMO_ACCOUNTS__
];

// Feature highlights on the login hero — rewrite from the SRS "Product Functions Summary" (Section 6.2).
const FEATURES = [
  { icon: CalendarDays, title: "Plan around the harvest", text: "See what is growing, when it will be picked and how much is still free." },
  { icon: Handshake, title: "Reserve before harvest", text: "Hold quantity, make an offer or bid, then order at an agreed price." },
  { icon: Boxes, title: "No crop sold twice", text: "Every listing of a season draws on one shared supply." },
  { icon: BellRing, title: "Told when dates change", text: "Buyers hear when a harvest is ready, moves or falls short." },
];

export default function LoginPage() {
  const { login, lang, setLang, tr } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [mfaRequired, setMfaRequired] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [demo, setDemo] = useState(false);

  useEffect(() => {
    apiFetch<{ demo_accounts: boolean }>("/auth/sign-in-options").then((d) => setDemo(d.demo_accounts)).catch(() => undefined);
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const needsMfa = await login(username, password, mfaRequired ? totpCode : undefined);
      if (needsMfa) {
        setMfaRequired(true);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[1.1fr_1fr]">
      <aside className="relative hidden overflow-hidden bg-[linear-gradient(150deg,oklch(0.3_0.06_175),oklch(0.22_0.045_195))] p-12 text-white lg:flex lg:flex-col">
        <div aria-hidden className="absolute -top-24 -left-24 size-96 rounded-full bg-[oklch(0.6_0.12_165)] opacity-25 blur-3xl" />
        <div aria-hidden className="absolute -right-20 bottom-0 size-80 rounded-full bg-[oklch(0.75_0.13_80)] opacity-20 blur-3xl" />
        <div aria-hidden className="absolute inset-0 bg-[radial-gradient(circle_at_1px_1px,rgb(255_255_255/0.06)_1px,transparent_0)] [background-size:22px_22px]" />

        <div className="relative flex items-center gap-3">
          <span className="relative grid size-10 place-items-center rounded-xl bg-white/12 ring-1 ring-white/20 backdrop-blur">
            <Sprout className="size-5" />
            <span className="absolute -right-0.5 -bottom-0.5 size-3 rounded-full border-2 border-[oklch(0.28_0.055_180)] bg-[oklch(0.78_0.13_80)]" />
          </span>
          <div>
            <p className="font-semibold tracking-tight">KF</p>
            <p className="text-xs text-white/60 khmer-safe">{tr("KampuFarm")}</p>
          </div>
        </div>

        <div className="relative mt-auto max-w-lg">
          <h2 className="text-3xl leading-tight font-semibold tracking-tight khmer-safe">
            {tr("Trade tomorrow's harvest with confidence today.")}
          </h2>
          <ul className="mt-8 grid gap-5">
            {FEATURES.map((f) => (
              <li key={f.title} className="flex gap-3">
                <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-white/10 ring-1 ring-white/15">
                  <f.icon className="size-4" />
                </span>
                <span>
                  <span className="block text-sm font-medium khmer-safe">{tr(f.title)}</span>
                  <span className="block text-sm text-white/65 khmer-safe">{tr(f.text)}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
        <p className="relative mt-12 text-xs text-white/45 khmer-safe">
          {tr("Based on KF SRS")}
        </p>
      </aside>

      <main className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-sm">
          <div className="mb-6 flex justify-end gap-1 text-xs">
            {(["en", "km"] as const).map((l) => (
              <button
                key={l}
                type="button"
                onClick={() => setLang(l)}
                aria-pressed={lang === l}
                className={`cursor-pointer rounded-full border px-3 py-1 transition-colors ${
                  lang === l
                    ? "border-primary bg-primary/10 text-primary font-medium"
                    : "border-border text-muted-foreground hover:text-foreground"
                }`}
              >
                {l === "en" ? "English" : "ខ្មែរ"}
              </button>
            ))}
          </div>

          <div className="mb-8 lg:hidden">
            <p className="text-lg font-semibold">KF</p>
            <p className="text-sm text-muted-foreground khmer-safe">{tr("KampuFarm")}</p>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-foreground khmer-safe">{tr("Welcome back")}</h1>
          <p className="mt-1 mb-7 text-sm text-muted-foreground khmer-safe">{tr("Sign in to continue.")}</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg border border-danger/20 bg-danger-soft/70 px-3.5 py-2.5 text-sm text-danger">
                {error}
              </div>
            )}
            <div className="grid gap-1.5">
              <label className="text-sm font-medium khmer-safe">{tr("Username")}</label>
              <Input
                className="h-10"
                autoComplete="username"
                autoFocus
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>
            <div className="grid gap-1.5">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium khmer-safe">{tr("Password")}</label>
                <Link href="/reset-password" className="text-xs font-medium text-primary hover:underline khmer-safe">
                  {tr("Forgot password?")}
                </Link>
              </div>
              <Input
                className="h-10"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            {mfaRequired && (
              <div className="grid gap-1.5">
                <label className="text-sm font-medium khmer-safe">{tr("Authenticator Code (6 digits)")}</label>
                <Input
                  className="h-10 font-mono tracking-widest"
                  inputMode="numeric"
                  maxLength={6}
                  placeholder="123456"
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value)}
                  required
                />
              </div>
            )}
            <Button type="submit" className="h-10 w-full khmer-safe" disabled={submitting}>
              {submitting ? <Loader2 className="size-4 animate-spin" /> : <LockKeyhole className="size-4" />}
              {tr("Sign in")}
            </Button>
          </form>

          {demo && <div className="mt-6 border-t border-border pt-4">
            <p className="mb-2.5 text-[11px] font-semibold tracking-wider text-muted-foreground uppercase khmer-safe">
              {tr("Demo accounts")}
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.u}
                  type="button"
                  onClick={() => {
                    setUsername(acc.u);
                    setPassword(acc.p);
                  }}
                  className={`cursor-pointer rounded-lg border px-2.5 py-1.5 text-left transition-colors ${
                    username === acc.u
                      ? "border-primary/40 bg-accent text-accent-foreground"
                      : "border-border bg-card text-foreground hover:bg-muted/50"
                  }`}
                >
                  <div className="text-xs font-medium khmer-safe">{tr(acc.label)}</div>
                  <div className="text-[10.5px] text-muted-foreground khmer-safe">{tr(acc.role)}</div>
                </button>
              ))}
            </div>
          </div>}

          <p className="mt-6 border-t border-border pt-4 text-xs text-muted-foreground khmer-safe">
            {tr("Sign-in activity, failed attempts and lockouts are audited.")}
          </p>
        </div>
      </main>
    </div>
  );
}
