/** Descarga completa para jugar sin conexión, con progreso, reintento y verificación. */

interface Manifest { version: string; total: number; archivos: { u: string; b: number; h: string }[] }

const BASE = new URL('./', document.baseURI).href;
const MARK = '__completo__';

export interface OfflineState {
  soportado: boolean;
  activo: boolean;      // hay un service worker controlando la página
  listo: boolean;       // todos los archivos del manifiesto verificados en caché
  version?: string;
  total?: number;
  actualizacion: boolean;
}

let reg: ServiceWorkerRegistration | null = null;

export async function registerSW(onUpdate: () => void): Promise<void> {
  if (!('serviceWorker' in navigator) || import.meta.env.DEV) return;
  try {
    reg = await navigator.serviceWorker.register(BASE + 'sw.js', { scope: BASE });
    const check = () => { if (reg?.waiting && navigator.serviceWorker.controller) onUpdate(); };
    check();
    reg.addEventListener('updatefound', () => {
      const w = reg!.installing;
      w?.addEventListener('statechange', () => { if (w.state === 'installed') check(); });
    });
    navigator.serviceWorker.addEventListener('controllerchange', () => onUpdate());
    // busca versiones nuevas al volver a la app
    document.addEventListener('visibilitychange', () => { if (!document.hidden) reg?.update().catch(() => {}); });
  } catch { /* sin service worker: se juega en línea */ }
}

export function applyUpdate() {
  if (!reg?.waiting) return;
  navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), { once: true });
  reg.waiting.postMessage('activar');
}

async function manifest(): Promise<Manifest> {
  const r = await fetch(BASE + 'recursos.json');
  if (!r.ok) throw new Error('No se pudo leer la lista de archivos');
  return r.json();
}

async function waitController(ms = 8000): Promise<boolean> {
  if (navigator.serviceWorker?.controller) return true;
  if (!('serviceWorker' in navigator)) return false;
  return new Promise((res) => {
    const t = setTimeout(() => res(!!navigator.serviceWorker.controller), ms);
    navigator.serviceWorker.addEventListener('controllerchange', () => { clearTimeout(t); res(true); }, { once: true });
  });
}

export async function offlineState(): Promise<OfflineState> {
  const soportado = 'serviceWorker' in navigator && 'caches' in window && !import.meta.env.DEV;
  const st: OfflineState = { soportado, activo: !!navigator.serviceWorker?.controller, listo: false, actualizacion: !!reg?.waiting };
  if (!soportado) return st;
  try {
    const m = await manifest();
    st.version = m.version;
    st.total = m.total;
    if (!st.activo) return st;
    const c = await caches.open('ctm-' + m.version);
    st.listo = !!(await c.match(BASE + MARK)) && (await verify(m, c)).length === 0;
  } catch { /* sin datos */ }
  return st;
}

/** Archivos del manifiesto que faltan en la caché o no coinciden en tamaño. */
async function verify(m: Manifest, c: Cache): Promise<string[]> {
  const missing: string[] = [];
  for (const f of m.archivos) {
    const r = await c.match(BASE + f.u);
    if (!r) { missing.push(f.u); continue; }
    // el tamaño real del cuerpo (content-length puede venir comprimido o faltar)
    const size = (await r.blob()).size;
    if (size !== f.b) missing.push(f.u);
  }
  return missing;
}

export class SpaceError extends Error {
  constructor(public needed: number, public free: number) { super('Espacio insuficiente'); }
}

export async function downloadAll(onProgress: (doneBytes: number, totalBytes: number, files: number, total: number) => void): Promise<void> {
  if (!(await waitController())) throw new Error('El modo sin conexión aún no está activo. Recarga la página e inténtalo de nuevo.');
  const m = await manifest();
  const c = await caches.open('ctm-' + m.version);
  // espacio necesario
  const pending: typeof m.archivos = [];
  for (const f of m.archivos) if (!(await c.match(BASE + f.u))) pending.push(f);
  const need = pending.reduce((a, f) => a + f.b, 0);
  try {
    const est = await navigator.storage?.estimate?.();
    if (est?.quota != null && est.usage != null) {
      const free = est.quota - est.usage;
      if (free < need * 1.15) throw new SpaceError(need, free);
    }
    await navigator.storage?.persist?.();
  } catch (e) { if (e instanceof SpaceError) throw e; }
  let done = m.total - need, files = m.archivos.length - pending.length;
  onProgress(done, m.total, files, m.archivos.length);
  let i = 0;
  const errors: string[] = [];
  const worker = async () => {
    while (i < pending.length) {
      const f = pending[i++];
      let ok = false;
      for (let attempt = 0; attempt < 3 && !ok; attempt++) {
        try {
          const res = await fetch(BASE + f.u, { cache: 'no-store' });
          if (!res.ok) throw new Error(String(res.status));
          await c.put(BASE + f.u, res);
          ok = true;
        } catch (e: any) {
          if (e?.name === 'QuotaExceededError') throw new SpaceError(need, 0);
          await new Promise((r) => setTimeout(r, 400 * (attempt + 1)));
        }
      }
      if (!ok) errors.push(f.u);
      done += f.b;
      files++;
      onProgress(done, m.total, files, m.archivos.length);
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  if (errors.length) throw new Error(`No se pudieron descargar ${errors.length} archivos. Comprueba la conexión y reintenta.`);
  const missing = await verify(m, c);
  if (missing.length) throw new Error(`Faltan ${missing.length} archivos tras la verificación. Reintenta.`);
  await c.put(BASE + MARK, new Response(m.version));
}

export const mb = (b: number) => (b / 1048576).toFixed(1).replace('.', ',') + ' MB';
