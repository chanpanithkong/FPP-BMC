"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Sprout } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";

export default function LoginPage() {
  const { login, tr } = useWebAuth();
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [mfa, setMfa] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      const needMfa = await login(username, password, mfa ? totp : undefined);
      if (needMfa) {
        setMfa(true);
      } else {
        router.push("/portal");
      }
    } catch (ex: unknown) {
      setErr(ex instanceof Error ? ex.message : tr("Sign in failed"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14">
      <div className="rounded-2xl border border-border bg-card p-6 shadow-sm space-y-5">
        <div className="flex items-center gap-3">
          <span className="grid size-10 place-items-center rounded-xl bg-primary text-primary-foreground">
            <Sprout className="size-5" />
          </span>
          <div>
            <h1 className="text-lg font-bold text-foreground khmer-safe">{tr("Marketplace Sign In")}</h1>
            <p className="text-xs text-muted-foreground khmer-safe">{tr("Sign in as a buyer, farmer, or cooperative member")}</p>
          </div>
        </div>

        <form onSubmit={submit} className="space-y-3">
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder={tr("Username")}
            required
            className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={tr("Password")}
            required
            className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm"
          />
          {mfa && (
            <input
              value={totp}
              onChange={(e) => setTotp(e.target.value)}
              placeholder={tr("6-digit authenticator code")}
              required
              className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm"
            />
          )}
          {err && <p className="rounded-lg border border-danger/25 bg-danger-soft px-3 py-2 text-xs text-danger">{err}</p>}
          <button
            type="submit"
            disabled={busy}
            className="h-10 w-full cursor-pointer rounded-lg bg-primary text-sm font-semibold text-primary-foreground hover:bg-primary/90"
          >
            {busy ? tr("Signing in...") : tr("Sign In")}
          </button>
        </form>
      </div>
    </div>
  );
}
