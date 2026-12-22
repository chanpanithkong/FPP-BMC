// Telegram passes its signed launch data in the address hash (#tgWebAppData=...). No external script is needed.
const KEY = "tg.data";

/** Call once on load, before any redirect drops the hash. */
export function keepTelegramData() {
  const raw = new URLSearchParams(window.location.hash.slice(1)).get("tgWebAppData");
  if (raw) sessionStorage.setItem(KEY, raw);
}

/** Empty outside Telegram; the server then asks to open the page from the bot. */
export const telegramData = () => (typeof window === "undefined" ? "" : sessionStorage.getItem(KEY) ?? "");
