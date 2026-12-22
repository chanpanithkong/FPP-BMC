import km from "@/lib/locales/km.json";
import zh from "@/lib/locales/zh.json";

export type Lang = "en" | "km" | "zh";

const KM = km as Record<string, string>;
const ZH = zh as Record<string, string>;
let current: Lang = "km"; // Khmer first (SRS 12.4)

export function setCurrentLang(l: Lang) {
  current = l;
  if (typeof document !== "undefined") {
    document.documentElement.lang = l;
  }
}

export function getCurrentLang(): Lang {
  return current;
}

export function translate(text: string, lang: Lang = current): string {
  const dict = lang === "km" ? KM : lang === "zh" ? ZH : null;
  if (!dict) return text;
  const norm = text.trim().toUpperCase().replace(/\s+/g, "_");
  return dict[text] ?? dict[text.trim()] ?? dict[norm] ?? text;
}
