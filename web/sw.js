const CACHE = "domain-sentinel-shell-v3";
const SHELL = ["/", "/assets/styles.css", "/assets/app.js", "/assets/manifest.webmanifest", "/assets/icon.svg"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))));
  self.clients.claim();
});
self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/domains") || url.pathname.startsWith("/notifications") || url.pathname.startsWith("/watchlist") || url.pathname.startsWith("/evidence") || url.pathname.startsWith("/agent")) return;
  event.respondWith(caches.match(event.request).then(cached => cached || fetch(event.request).then(response => {
    if (response.ok && (url.pathname === "/" || url.pathname.startsWith("/assets/"))) {
      const copy = response.clone();
      caches.open(CACHE).then(cache => cache.put(event.request, copy));
    }
    return response;
  })));
});
