/*
 * AEGIS — cópia sem internet (D22). Só é instalado se ela ligar “Funcionar sem internet” no cofre.
 * Guarda apenas os arquivos do site e conteúdos públicos (rede, mitos, catálogo, mapa).
 * Nunca guarda a conversa (/api/session/*), o console da banca (/api/demo/*) nem nada do cofre.
 */
const CACHE = "aegis-offline-v1";
const SHELL = ["/", "/cofre", "/mapa", "/ajuda", "/icon.svg", "/caderno.svg", "/caderno.webmanifest"];
const STATIC = [/^\/_next\/static\//, /^\/geo\//, /^\/anim\//, /^\/maplibre\//, /\.(?:svg|woff2|pbf)$/];
const PUBLIC_API = new Set(["/api/rede", "/api/mitos", "/api/help"]);

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => Promise.all(SHELL.map((url) => cache.add(new Request(url, { cache: "reload" })).catch(() => undefined))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

async function networkFirst(request, key) {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) await cache.put(key ?? request, response.clone());
    return response;
  } catch (error) {
    const hit = (await cache.match(key ?? request)) ?? (request.mode === "navigate" ? await cache.match("/") : undefined);
    if (hit) return hit;
    throw error;
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(request);
  if (hit) return hit;
  const response = await fetch(request);
  if (response.ok) await cache.put(request, response.clone());
  return response;
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  const path = url.pathname;
  if (path.startsWith("/api/")) {
    if (PUBLIC_API.has(path)) event.respondWith(networkFirst(request, path));
    return; // conversa e console: sempre direto na rede, nunca em cache
  }
  if (path.startsWith("/demo")) return;
  if (request.mode === "navigate") {
    if (SHELL.includes(path)) event.respondWith(networkFirst(request, path));
    else event.respondWith(fetch(request).catch(async () => (await caches.match("/")) ?? Response.error()));
    return;
  }
  if (STATIC.some((re) => re.test(path))) event.respondWith(cacheFirst(request));
});
