// Keeps the screens (not the data) on the device, so field updates can be written without a connection (SRS 12.4).
// Answers of /api are never stored here.
const CACHE = "kf-shell-1";
const START = "/crp/observations";
const LIMIT = 400;

async function keep(request, response) {
  if (response.ok && !response.redirected) {
    const cache = await caches.open(CACHE);
    await cache.put(request, response.clone());
    const keys = await cache.keys();
    await Promise.all(keys.slice(0, Math.max(0, keys.length - LIMIT)).map((k) => cache.delete(k)));
  }
  return response;
}

async function keepPage(url) {
  const page = await fetch(url);
  const html = await page.clone().text();
  await keep(url, page);
  const files = [...new Set(html.match(/\/_next\/static\/[^"'\\\s)]+/g) || [])];
  await Promise.all(files.map(async (f) => (await caches.match(f)) || keep(f, await fetch(f)).catch(() => null)));
}

self.addEventListener("install", (e) => e.waitUntil(keepPage(START).then(() => self.skipWaiting())));

self.addEventListener("activate", (e) =>
  e.waitUntil(caches.keys().then((names) => Promise.all(names.filter((n) => n.startsWith("kf-shell-") && n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim()))
);

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) return;
  if (url.pathname.startsWith("/_next/static/")) {
    // These file names change with their content, so a stored copy is always right.
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request).then((r) => keep(e.request, r))));
  } else if (e.request.mode === "navigate") {
    const path = url.pathname;
    e.respondWith(
      fetch(e.request)
        .then((r) => {
          // A new release has new file names: refresh the stored field page together with its files.
          if (path === START && r.ok) e.waitUntil(keepPage(START).catch(() => null));
          else if (r.ok) e.waitUntil(keep(path, r.clone()).catch(() => null));
          return r;
        })
        .catch(async () => (await caches.match(path)) || (await caches.match(START)) || Response.error())
    );
  }
});
