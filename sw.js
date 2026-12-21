const CACHE = "safeseller-v14";
const ASSETS = ["./", "./index.html", "./rules.js", "./manifest.json", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network first: the rule DB (rules.js) carries legal criteria, so an online
// visitor must get the latest copy on the first load, not the cached one.
// revalidate: GitHub Pages sends max-age=600, so a plain fetch would hand back a
// copy up to 10 minutes old; 'no-cache' always checks with ETag (304 when unchanged)
// and still falls back to the cache below when offline.
// The cache stays as the offline fallback.
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== self.location.origin) return;
  e.respondWith(
    fetch(e.request, { cache: "no-cache" })
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() =>
        caches.match(e.request, { ignoreSearch: true }).then(
          (r) => r || (e.request.mode === "navigate" ? caches.match("./index.html") : Response.error())
        )
      )
  );
});
