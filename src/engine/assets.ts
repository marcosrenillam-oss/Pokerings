/** Carga de recursos relativa a la base del despliegue (funciona bajo subruta). */
const BASE = new URL('./', document.baseURI).href;

export function url(path: string): string {
  return BASE + 'assets/' + path.replace(/^\/+/, '');
}

const images = new Map<string, Promise<HTMLImageElement>>();
const jsons = new Map<string, Promise<unknown>>();

export function loadImage(path: string): Promise<HTMLImageElement> {
  let p = images.get(path);
  if (!p) {
    p = new Promise((resolve, reject) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => resolve(img);
      img.onerror = () => {
        images.delete(path);
        reject(new Error('No se pudo cargar ' + path));
      };
      img.src = url(path);
    });
    images.set(path, p);
  }
  return p;
}

export function loadJSON<T>(path: string): Promise<T> {
  let p = jsons.get(path);
  if (!p) {
    p = fetch(url(path)).then((r) => {
      if (!r.ok) throw new Error('No se pudo cargar ' + path);
      return r.json();
    });
    p.catch(() => jsons.delete(path));
    jsons.set(path, p);
  }
  return p as Promise<T>;
}

/** Imagen ya resuelta (o null si aún no se cargó). */
const ready = new Map<string, HTMLImageElement>();
export function getImage(path: string): HTMLImageElement | null {
  const r = ready.get(path);
  if (r) return r;
  loadImage(path).then((img) => ready.set(path, img)).catch(() => {});
  return null;
}
