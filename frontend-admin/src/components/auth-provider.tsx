"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ApiError, apiFetch, clearTokens, getAccessToken, getActiveOrg, ORG_KEY, PROFILE_KEY, setTokens } from "@/lib/api";
import { isOffline } from "@/lib/offline";
import { keepTelegramData } from "@/lib/telegram";
import { DICTIONARY, Lang, setCurrentLang, translate, tStatus } from "@/lib/i18n";

/** An organization the signed-in user may act for (GET /memberships/mine). `code` is its kind. */
export interface OrgOption {
  id: string;
  code: string;
  name_en: string;
  name_km?: string;
  role_code: string;
  active: boolean;
  verified: boolean;
  can_sell: boolean;
}

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  full_name_en: string;
  full_name_km?: string;
  phone: string;
  role_code: string;
  role_name_en: string;
  role_name_km?: string;
  home_role_code?: string;
  organization_id?: string | null;
  verified?: boolean;
  preferred_lang: Lang;
  mfa_enabled?: boolean;
  permissions: Record<string, Record<string, boolean>>;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  lang: Lang;
  setLang: (l: Lang) => void;
  /** Riel for one dollar; null when no rate is in force */
  exchangeRate: number | null;
  setExchangeRate: (r: number | null) => void;
  orgs: OrgOption[];
  activeOrg: OrgOption | null;
  setActiveOrg: (id: string) => Promise<void>;
  t: (typeof DICTIONARY)["en"] | (typeof DICTIONARY)["km"] | (typeof DICTIONARY)["zh"];
  tr: (text: string, vars?: Record<string, string | number | null | undefined>) => string;
  ts: (status: string) => string;
  can: (module: string, action?: string) => boolean;
  login: (username: string, password: string, totpCode?: string) => Promise<boolean>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  // The server renders Khmer, so the saved language is applied after the first render.
  const [lang, setLangState] = useState<Lang>("km");
  const [langReady, setLangReady] = useState(false);
  const [exchangeRate, setExchangeRate] = useState<number | null>(null);
  const [orgs, setOrgs] = useState<OrgOption[]>([]);
  const pathname = usePathname();
  useEffect(keepTelegramData, []);
  useEffect(() => {
    // Only on https or localhost, and not in development, where files change without a new name.
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => null);
  }, []);
  const router = useRouter();

  const loadAuxContext = useCallback(async () => {
    try {
      const [settings, mine] = await Promise.all([
        apiFetch<{ exchange_rate_khr: number | null }>("/settings/public"),
        apiFetch<OrgOption[]>("/memberships/mine").catch(() => []),
      ]);
      setExchangeRate(settings?.exchange_rate_khr ?? null);
      setOrgs(Array.isArray(mine) ? mine : []);
      return Array.isArray(mine) ? mine : [];
    } catch {
      return [];
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<UserProfile>("/auth/me").catch((e) => {
        // The stored organization is no longer open to this user: fall back to the default one.
        if (!(e instanceof ApiError) || e.code !== "MANDATE_INVALID" || !getActiveOrg()) throw e;
        localStorage.removeItem(ORG_KEY);
        return apiFetch<UserProfile>("/auth/me");
      });
      setUser(me);
      if (me.preferred_lang === "km" || me.preferred_lang === "en" || me.preferred_lang === "zh") {
        setLangState(me.preferred_lang);
      }
      const mine = await loadAuxContext();
      localStorage.setItem(PROFILE_KEY, JSON.stringify({ me, mine }));
    } catch (e) {
      const copy = isOffline(e) ? localStorage.getItem(PROFILE_KEY) : null;
      if (copy) {
        const { me, mine } = JSON.parse(copy) as { me: UserProfile; mine: OrgOption[] };
        setUser(me);
        setOrgs(mine);
        return;
      }
      if (!isOffline(e)) clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [loadAuxContext]);

  const setActiveOrg = useCallback(
    async (id: string) => {
      localStorage.setItem(ORG_KEY, id);
      await refreshProfile(); // duties and permissions follow the selected organization
    },
    [refreshProfile]
  );

  useEffect(() => {
    const cookieMatch = typeof document !== "undefined" ? document.cookie.match(/(?:^|;\s*)kf_admin_locale=(en|km|zh)/) : null;
    const saved = cookieMatch?.[1] || localStorage.getItem("kf_admin_lang");
    if (saved === "km" || saved === "en" || saved === "zh") setLangState(saved);
    setLangReady(true);
  }, []);

  useEffect(() => {
    if (!langReady) return;
    setCurrentLang(lang);
    try {
      localStorage.setItem("kf_admin_lang", lang);
      document.cookie = `kf_admin_locale=${lang}; path=/; samesite=lax`;
    } catch {
      // ignore
    }
  }, [lang, langReady]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  useEffect(() => {
    const isPublic = pathname === "/login" || pathname === "/reset-password" || pathname.startsWith("/p/");
    if (!loading && !user && !isPublic) {
      sessionStorage.setItem("kf_admin_next", window.location.pathname + window.location.search + window.location.hash); // chat links survive the sign-in
      router.replace("/login");
    }
  }, [loading, user, pathname, router]);

  const setLang = async (l: Lang) => {
    setLangState(l);
    setCurrentLang(l);
    if (user) {
      try {
        await apiFetch("/auth/me/language", {
          method: "PATCH",
          body: JSON.stringify({ preferred_lang: l }),
        });
      } catch {
        // non-blocking
      }
    }
  };

  const tr = useCallback(
    (text: string, vars?: Record<string, string | number | null | undefined>) => translate(text, lang, vars),
    [lang]
  );

  const ts = useCallback((status: string) => tStatus(status, lang), [lang]);

  const can = useCallback(
    (module: string, action = "view"): boolean => {
      if (!user) return false;
      if (user.role_code === "SUPER_ADMIN") return true;
      const mod = user.permissions?.[module];
      if (!mod) return false;
      const key = `can_${action}`;
      return Boolean(mod[key]);
    },
    [user]
  );

  const login = async (username: string, password: string, totpCode?: string): Promise<boolean> => {
    localStorage.removeItem(ORG_KEY);
    const res = await apiFetch<{
      mfa_required?: boolean;
      access_token?: string;
      refresh_token?: string;
      user?: UserProfile;
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, ...(totpCode ? { totp_code: totpCode } : {}) }),
    });
    if (res.mfa_required) {
      return true;
    }
    if (res.access_token && res.refresh_token && res.user) {
      setTokens(res.access_token, res.refresh_token);
      await refreshProfile();
      const next = sessionStorage.getItem("kf_admin_next") ?? "/";
      sessionStorage.removeItem("kf_admin_next");
      router.push(next.startsWith("/") && !next.startsWith("//") ? next : "/");
    }
    return false;
  };

  const logout = async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    clearTokens();
    setUser(null);
    setOrgs([]);
    router.push("/login");
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        lang,
        setLang,
        exchangeRate,
        setExchangeRate,
        orgs,
        activeOrg: orgs.find((o) => o.id === user?.organization_id) ?? null,
        setActiveOrg,
        t: DICTIONARY[lang],
        tr,
        ts,
        can,
        login,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
