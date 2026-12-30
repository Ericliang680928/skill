// 有網路就用最新版，沒網路就用上次存下的版本。只快取程式檔，不碰帳本資料。
const NAME = "my-cfo-app-v1";
const FILES = ["./", "manifest.webmanifest", "icons/icon.svg", "icons/icon-180.png", "icons/icon-512.png"];
self.addEventListener("install", e => e.waitUntil(caches.open(NAME).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil((async () => {
  // 同一個網域可能還有別的 App，只清自己的舊版
  for (const k of await caches.keys()) if (k.startsWith("my-cfo-app-") && k !== NAME) await caches.delete(k);
  await self.clients.claim();
})()));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(NAME);
    try {
      const r = await fetch(e.request);
      if (r.ok) e.waitUntil(cache.put(e.request, r.clone()));
      return r;
    } catch {
      return (await cache.match(e.request, { ignoreSearch: true })) || (e.request.mode === "navigate" && await cache.match("./")) || Response.error();
    }
  })());
});
