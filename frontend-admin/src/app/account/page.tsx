"use client";

import React, { useState } from "react";
import { KeyRound, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { apiFetch } from "@/lib/api";
import { Button, Card, Input, PageHeader, Select } from "@/components/ui";

/** Connects an authenticator app. Moderation, finance and administration accounts may be required to have one. */
function TwoStep() {
  const { user, tr, refreshProfile } = useAuth();
  const [secret, setSecret] = useState("");
  const [value, setValue] = useState("");
  const [msg, setMsg] = useState("");
  const on = !!user?.mfa_enabled;
  const call = async (path: string, body?: object) => {
    setMsg("");
    try {
      const r = await apiFetch<{ secret?: string }>(`/auth/mfa/${path}`, { method: "POST", body: JSON.stringify(body ?? {}) });
      setSecret(r.secret ?? "");
      setValue("");
      if (path !== "setup") await refreshProfile();
    } catch (ex: unknown) {
      setMsg(ex instanceof Error ? ex.message : tr("Something went wrong"));
    }
  };
  return (
    <Card className="space-y-3 p-5">
      <h2 className="flex items-center gap-2 text-sm font-semibold khmer-safe"><ShieldCheck className="size-4" /> {tr("Two-step sign-in")}</h2>
      <p className="text-sm text-muted-foreground khmer-safe">{tr(on ? "On. Each sign-in asks for a code from your authenticator app." : "Off. Add a code from an authenticator app to each sign-in.")}</p>
      {!on && !secret && <Button variant="secondary" onClick={() => void call("setup")}>{tr("Connect an app")}</Button>}
      {(on || secret) && (
        <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); void call(on ? "disable" : "enable", on ? { password: value } : { code: value }); }}>
          {secret && <p className="text-sm khmer-safe">{tr("Enter this key in your authenticator app:")} <span className="font-medium break-all select-all">{secret}</span></p>}
          <label className="grid gap-1 text-xs font-medium text-muted-foreground khmer-safe">
            {tr(on ? "Your password, to switch it off" : "6-digit code from the app")}
            <Input type={on ? "password" : "text"} inputMode={on ? undefined : "numeric"} autoComplete={on ? "current-password" : "one-time-code"} value={value} onChange={(e) => setValue(e.target.value)} required />
          </label>
          <Button type="submit" variant="secondary">{tr(on ? "Switch off" : "Switch on")}</Button>
        </form>
      )}
      {msg && <p role="alert" className="text-xs text-danger khmer-safe">{msg}</p>}
    </Card>
  );
}

export default function AccountPage() {
  const { user, tr, lang, setLang } = useAuth();
  const [cur, setCur] = useState("");
  const [next, setNext] = useState("");
  const [msg, setMsg] = useState("");

  const change = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    try {
      await apiFetch("/auth/change-password", { method: "POST", body: JSON.stringify({ current_password: cur, new_password: next }) });
      setCur("");
      setNext("");
      setMsg(tr("Password changed"));
    } catch (ex: unknown) {
      setMsg(ex instanceof Error ? ex.message : "Failed");
    }
  };

  if (!user) return null;
  return (
    <div className="space-y-5">
      <PageHeader title={tr("My Account")} subtitle={`${user.full_name_en} · ${user.role_name_en}`} />
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="space-y-2 p-5 text-sm">
          <div><span className="text-muted-foreground">{tr("Username")}:</span> {user.username}</div>
          <div><span className="text-muted-foreground">{tr("E-mail")}:</span> {user.email}</div>
          <div><span className="text-muted-foreground">{tr("Phone")}:</span> {user.phone}</div>
          <label className="block pt-2 text-xs font-medium text-muted-foreground">
            {tr("Interface Language")}
            <Select value={lang} onChange={(e) => setLang(e.target.value as "en" | "km" | "zh")}>
              <option value="en">{tr("English")}</option>
              <option value="km">{tr("Khmer")}</option>
              <option value="zh">{tr("Chinese")}</option>
            </Select>
          </label>
        </Card>
        <Card className="p-5">
          <form onSubmit={change} className="space-y-3">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><KeyRound className="size-4" /> {tr("Change Password")}</h2>
            <Input type="password" placeholder="Current password" value={cur} onChange={(e) => setCur(e.target.value)} required />
            <Input type="password" placeholder="New password (8+ chars, upper, lower, digit, symbol)" value={next} onChange={(e) => setNext(e.target.value)} required />
            {msg && <p className="text-xs">{msg}</p>}
            <Button type="submit" variant="secondary">{tr("Save")}</Button>
          </form>
        </Card>
        <TwoStep />
      </div>
    </div>
  );
}
