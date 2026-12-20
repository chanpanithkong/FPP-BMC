"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { useWebAuth } from "@/components/auth-provider";
import { LanguageSwitcher } from "@/components/language-switcher";

export default function AccountPage() {
  const { user, lang, setLang, logout, tr } = useWebAuth();
  const router = useRouter();

  if (!user) {
    return (
      <div className="mx-auto max-w-md px-4 py-14 text-center text-sm text-muted-foreground">
        {tr("Please sign in to view your account.")}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground khmer-safe">{tr("My Account")}</h1>
          <p className="text-sm text-muted-foreground">{user.full_name_en} · {user.role_name_en}</p>
        </div>
        <button
          type="button"
          onClick={async () => {
            await logout();
            router.push("/");
          }}
          className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-danger/25 bg-danger-soft px-3.5 text-xs font-semibold text-danger"
        >
          <LogOut className="size-3.5" /> {tr("Sign Out")}
        </button>
      </div>

      <div className="rounded-xl border border-border bg-card p-5 space-y-3 text-sm">
        <div><span className="text-muted-foreground">{tr("Username")}:</span> {user.username}</div>
        <div><span className="text-muted-foreground">{tr("Email")}:</span> {user.email}</div>
        <div><span className="text-muted-foreground">{tr("Phone")}:</span> {user.phone}</div>
        <div className="flex items-center justify-between pt-2 border-t border-border">
          <span className="text-muted-foreground">{tr("Interface Language")}</span>
          <LanguageSwitcher lang={lang} onChange={setLang} />
        </div>
      </div>
    </div>
  );
}
