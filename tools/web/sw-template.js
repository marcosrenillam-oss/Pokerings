/* Service worker de Crónicas de la Tierra Media.
 * Caché versionada: la nueva versión prepara su caché completa (copiando lo que no cambió)
 * antes de sustituir a la anterior. Las partidas viven en localStorage y no se tocan. */
const VERSION = '__VERSION__';
const CACHE = 'ctm-' + VERSION;
const CORE = __CORE__;
const MARK = '__completo__';

const scoped = (u) => new URL(u, self.registration.scope).href;

async function oldCaches() {
  return (await caches.keys()).filter((k) => k.startsWith('ctm-') && k !== CACHE);
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    const manifest = await (await fetch(scoped('recursos.json'), { cache: 'no-store' })).json();
    // ¿la versión anterior tenía el juego completo descargado?
    let prev = null, prevManifest = null;
    for (const k of await oldCaches()) {
      const c = await caches.open(k);
      if (await c.match(scoped(MARK))) {
        prev = c;
        const r = await c.match(scoped('recursos.json'));
        if (r) prevManifest = await r.json();
        break;
      }
    }
    const prevHash = new Map((prevManifest?.archivos ?? []).map((f) => [f.u, f.h]));
    const wanted = prev ? manifest.archivos.map((f) => f) : manifest.archivos.filter((f) => CORE.includes(f.u));
    let i = 0;
    const worker = async () => {
      while (i < wanted.length) {
        const f = wanted[i++];
        const key = scoped(f.u);
        if (prev && prevHash.get(f.u) === f.h) {
          const r = await prev.match(key);
          if (r) { await cache.put(key, r); continue; }
        }
        const res = await fetch(key, { cache: 'no-store' });
        if (!res.ok) throw new Error('fallo ' + f.u);
        await cache.put(key, res);
      }
    };
    await Promise.all([worker(), worker(), worker(), worker()]);
    await cache.put(scoped('recursos.json'), new Response(JSON.stringify(manifest), { headers: { 'content-type': 'application/json' } }));
    if (prev) await cache.put(scoped(MARK), new Response(VERSION));
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const k of await oldCaches()) await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener('message', (event) => {
  if (event.data === 'activar') self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const isNav = req.mode === 'navigate';
    const key = isNav ? scoped('index.html') : url.origin + url.pathname;
    const hit = await cache.match(key);
    if (hit) return hit;
    try {
      const res = await fetch(req);
      if (res.ok && res.type === 'basic' && !isNav) {
        // copia en caché de todo lo que el juego va cargando
        cache.put(key, res.clone()).catch(() => {});
      }
      return res;
    } catch (e) {
      if (isNav) {
        const idx = await cache.match(scoped('index.html'));
        if (idx) return idx;
      }
      return new Response('Sin conexión y sin copia local de ' + url.pathname, { status: 503, headers: { 'content-type': 'text/plain; charset=utf-8' } });
    }
  })());
});
