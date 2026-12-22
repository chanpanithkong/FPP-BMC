"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, getAccessToken, isOffline, setTokens, type StorefrontOperator } from "@/lib/api";
import { type Lang, setCurrentLang, translate } from "@/lib/i18n";

export interface WebUser {
  id: string;
  username: string;
  email: string;
  full_name_en: string;
  full_name_km?: string;
  phone: string;
  role_code: string;
  role_name_en: string;
  role_name_km?: string;
  preferred_lang: Lang;
}

interface WebAuthCtx {
  user: WebUser | null;
  loading: boolean;
  lang: Lang;
  setLang: (l: Lang) => void;
  tr: (s: string) => string;
  operator: StorefrontOperator | null;
  setOperator: (op: StorefrontOperator) => void;
  login: (username: string, password: string, totpCode?: string) => Promise<boolean>;
  logout: () => Promise<void>;
}

const Ctx = createContext<WebAuthCtx | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<WebUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [lang, setLangState] = useState<Lang>("km");
  const [operator, setOperator] = useState<StorefrontOperator | null>(null);

  useEffect(() => {
    const cookieMatch = typeof document !== "undefined" ? document.cookie.match(/(?:^|;\s*)kf_web_locale=(en|km|zh)/) : null;
    const saved = cookieMatch?.[1] || localStorage.getItem("kf_web_lang");
    if (saved === "en" || saved === "km" || saved === "zh") {
      setLangState(saved);
      setCurrentLang(saved);
    }
    const token = getAccessToken();
    if (!token) {
      setLoading(false);
      return;
    }
    apiFetch<WebUser>("/auth/me")
      .then((me) => {
        setUser(me);
        if (me.preferred_lang === "en" || me.preferred_lang === "km" || me.preferred_lang === "zh") {
          setLangState(me.preferred_lang);
          setCurrentLang(me.preferred_lang);
        }
      })
      .catch((e) => {
        if (isOffline(e)) return; // a lost connection does not sign anybody out
        clearTokens();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const setLang = useCallback(
    (l: Lang) => {
      setLangState(l);
      setCurrentLang(l);
      try {
        localStorage.setItem("kf_web_lang", l);
        document.cookie = `kf_web_locale=${l}; path=/; samesite=lax`;
      } catch {
        // ignore
      }
      if (user) {
        apiFetch("/auth/me/language", { method: "PATCH", body: JSON.stringify({ preferred_lang: l }) }).catch(() => null);
      }
    },
    [user]
  );

  const tr = useCallback((s: string) => translate(s, lang), [lang]);

  const login = async (username: string, password: string, totpCode?: string) => {
    const res = await apiFetch<{ mfa_required?: boolean; access_token?: string; refresh_token?: string; user?: WebUser }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, ...(totpCode ? { totp_code: totpCode } : {}) }),
    });
    if (res.mfa_required) return true;
    if (res.access_token && res.refresh_token && res.user) {
      setTokens(res.access_token, res.refresh_token);
      setUser(res.user);
    }
    return false;
  };

  const logout = async () => {
    await apiFetch("/auth/logout", { method: "POST" }).catch(() => null);
    clearTokens();
    setUser(null);
  };

  return (
    <Ctx.Provider value={{ user, loading, lang, setLang, tr, operator, setOperator, login, logout }}>
      {children}
    </Ctx.Provider>
  );
}

export function useWebAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useWebAuth must be used inside AuthProvider");
  return v;
}
