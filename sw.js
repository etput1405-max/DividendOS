const CACHE_NAME = "dividendos-shell-0.5.0";
const SHELL_PATHS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./assets/css/styles.css",
  "./assets/icons/dividendos.svg",
  "./assets/js/app.js",
  "./assets/js/domain/companies.mjs",
  "./assets/js/domain/portfolio.mjs",
  "./assets/js/infrastructure/repository.mjs",
  "./assets/js/infrastructure/vault.mjs",
  "./config/app.json",
  "./config/scoring.json",
  "./data/application-status.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(
      SHELL_PATHS.map((path) => new URL(path, self.registration.scope).href),
    )),
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)),
    )),
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET" || new URL(event.request.url).origin !== self.location.origin) {
    return;
  }
  const isData = /\/(?:data|config)\//.test(new URL(event.request.url).pathname);
  if (isData) {
    event.respondWith(
      fetch(event.request)
        .then((response) => {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
          return response;
        })
        .catch(() => caches.match(event.request)),
    );
    return;
  }
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request)),
  );
});
