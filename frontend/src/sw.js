/// <reference lib="webworker" />
/* Service worker do Racha (vite-plugin-pwa em modo injectManifest).
 *
 * - App shell pré-cacheado: abre sem rede.
 * - GET da API em NetworkFirst: online sempre busca dado novo; offline mostra o último visto.
 * - Mutações nunca passam por cache; a fila offline vive na página (IndexedDB), ver src/lib/fila.js.
 * - Web Share Target: recebe o extrato compartilhado e entrega para a tela de importação.
 */
import { CacheableResponsePlugin } from "workbox-cacheable-response";
import { ExpirationPlugin } from "workbox-expiration";
import { cleanupOutdatedCaches, createHandlerBoundToURL, precacheAndRoute } from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { NetworkFirst } from "workbox-strategies";

const API = new URL(import.meta.env.VITE_API_URL || "/api", self.location.origin);
const CACHE_API = "racha-api-v1";
const CACHE_COMPARTILHADO = "racha-compartilhado";
const LIMITE_ARQUIVO = 5 * 1024 * 1024;

precacheAndRoute(self.__WB_MANIFEST);
cleanupOutdatedCaches();

if (import.meta.env.PROD) {
  registerRoute(
    new NavigationRoute(createHandlerBoundToURL("index.html"), {
      denylist: [/^\/api\//, /^\/compartilhar/, /^\/docs/, /^\/calendario\//],
    }),
  );
}

/** Chamada à API: GET autenticado indo para a origem da API (dev: outra porta; produção: /api). */
function ehLeituraDaApi({ url, request }) {
  if (request.method !== "GET" || !request.headers.has("Authorization")) return false;
  const mesmaOrigemApi = url.origin === self.location.origin && url.pathname.startsWith("/api/");
  return mesmaOrigemApi || url.origin !== self.location.origin || url.origin === API.origin;
}

registerRoute(
  ehLeituraDaApi,
  new NetworkFirst({
    cacheName: CACHE_API,
    networkTimeoutSeconds: 4,
    plugins: [
      new CacheableResponsePlugin({ statuses: [200] }),
      new ExpirationPlugin({ maxEntries: 200, maxAgeSeconds: 7 * 24 * 60 * 60 }),
    ],
  }),
);

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.origin !== self.location.origin || url.pathname !== "/compartilhar") return;
  event.respondWith(receberCompartilhado(event.request));
});

async function receberCompartilhado(request) {
  try {
    const form = await request.formData();
    const arquivo = form.get("arquivo");
    if (arquivo && typeof arquivo !== "string" && arquivo.size <= LIMITE_ARQUIVO) {
      const cache = await caches.open(CACHE_COMPARTILHADO);
      await cache.put(
        "/compartilhado/arquivo",
        new Response(arquivo, {
          headers: { "Content-Type": arquivo.type || "application/octet-stream", "X-Nome": encodeURIComponent(arquivo.name) },
        }),
      );
      return Response.redirect("/importar?compartilhado=1", 303);
    }
  } catch {
    /* cai no redirecionamento de erro abaixo */
  }
  return Response.redirect("/importar?compartilhado=erro", 303);
}

self.addEventListener("message", (event) => {
  if (event.data?.tipo === "ATUALIZAR") self.skipWaiting();
  if (event.data?.tipo === "LIMPAR_DADOS") {
    event.waitUntil(Promise.all([caches.delete(CACHE_API), caches.delete(CACHE_COMPARTILHADO)]));
  }
});

// ---------- Web Push ----------
self.addEventListener("push", (event) => {
  let dados = { titulo: "Racha", corpo: "", url: "/", tag: undefined };
  try {
    dados = { ...dados, ...event.data.json() };
  } catch {
    /* payload vazio ou texto: mostra o padrão */
  }
  event.waitUntil(
    self.registration.showNotification(dados.titulo, {
      body: dados.corpo,
      icon: "/icons/icon-192.png",
      badge: "/icons/icon-192.png",
      tag: dados.tag, // mesma chave substitui a notificação anterior em vez de empilhar
      data: { url: dados.url },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const destino = new URL(event.notification.data?.url || "/", self.location.origin).href;
  event.waitUntil(
    (async () => {
      const janelas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      const aberta = janelas.find((j) => j.url.startsWith(self.location.origin));
      if (aberta) {
        await aberta.focus();
        return aberta.navigate(destino);
      }
      return self.clients.openWindow(destino);
    })(),
  );
});
