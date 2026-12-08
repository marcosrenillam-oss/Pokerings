import type { Dir } from '../engine/types';

/** Versión del esquema de partida. Subirla exige añadir una migración en migrate(). */
export const SAVE_VERSION = 2;
const SLOT_KEY = (n: number) => `ctm-partida-${n}`;
const SETTINGS_KEY = 'ctm-ajustes';
export const SLOTS = 3;

export interface QuestState { estado: 'activa' | 'hecha'; paso: number }

export interface SaveData {
  v: number;
  creada: number;
  guardada: number;
  segundos: number;
  nombre: string;
  escena: string;
  x: number;
  y: number;
  dir: Dir;
  inventario: Record<string, number>;
  misiones: Record<string, QuestState>;
  banderas: Record<string, number | boolean | string>;
  companeros: string[];
  activo: string | null;
  afinidad: Record<string, number>;
  cuaderno: Record<string, 'visto' | 'vinculo' | 'vencido'>;
  visitadas: Record<string, number>;
  animo: number;
  animoMax: number;
  valor: number;
  temple: number;
  nivel: number;
  exp: number;
  descanso: { escena: string; x: number; y: number };
}

export interface Settings {
  general: number;
  musica: number;
  efectos: number;
  reducirMovimiento: boolean;
  textoRapido: boolean;
  escalaEntera: boolean;
  ultimaRanura: number;
}

export function defaultSettings(): Settings {
  const reduce = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  return { general: 0.8, musica: 0.55, efectos: 0.8, reducirMovimiento: reduce, textoRapido: false, escalaEntera: true, ultimaRanura: 1 };
}

export function loadSettings(): Settings {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (raw) return { ...defaultSettings(), ...JSON.parse(raw) };
  } catch { /* ajustes por defecto */ }
  return defaultSettings();
}

export function saveSettings(s: Settings) {
  try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(s)); } catch { /* almacenamiento lleno */ }
}

export function newGame(nombre: string): SaveData {
  const now = Date.now();
  return {
    v: SAVE_VERSION, creada: now, guardada: now, segundos: 0, nombre,
    escena: 'hobbiton', x: 17, y: 27, dir: 's',
    inventario: { seta: 2 }, misiones: {}, banderas: {}, companeros: [], activo: null,
    afinidad: {}, cuaderno: {}, visitadas: {},
    animo: 24, animoMax: 24, valor: 5, temple: 3, nivel: 1, exp: 0,
    descanso: { escena: 'hobbiton', x: 17, y: 27 },
  };
}

/** Migraciones entre versiones de esquema: nunca se pierde una partida al actualizar la app. */
export function migrate(d: any): SaveData {
  if (!d || typeof d !== 'object') throw new Error('Partida no válida');
  if (d.v === 1) {
    // v1 -> v2: se añaden compañero activo y punto de descanso
    d.activo = d.companeros?.[0] ?? null;
    d.descanso = d.descanso ?? { escena: d.escena, x: d.x, y: d.y };
    d.v = 2;
  }
  if (d.v !== SAVE_VERSION) throw new Error('Versión de partida desconocida: ' + d.v);
  const base = newGame(d.nombre ?? 'Hobbit');
  return { ...base, ...d };
}

export function readSlot(n: number): SaveData | null {
  try {
    const raw = localStorage.getItem(SLOT_KEY(n));
    return raw ? migrate(JSON.parse(raw)) : null;
  } catch {
    return null;
  }
}

export function writeSlot(n: number, d: SaveData): boolean {
  d.guardada = Date.now();
  try {
    localStorage.setItem(SLOT_KEY(n), JSON.stringify(d));
    return true;
  } catch {
    return false;
  }
}

export function deleteSlot(n: number) { localStorage.removeItem(SLOT_KEY(n)); }

export function latestSlot(): number | null {
  let best: number | null = null, t = -1;
  for (let i = 1; i <= SLOTS; i++) {
    const d = readSlot(i);
    if (d && d.guardada > t) { t = d.guardada; best = i; }
  }
  return best;
}

export function exportSave(d: SaveData) {
  const blob = new Blob([JSON.stringify({ juego: 'cronicas-tierra-media', ...d }, null, 1)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const fecha = new Date().toISOString().slice(0, 10);
  a.download = `cronicas-${d.nombre.toLowerCase().replace(/[^a-z0-9]+/gi, '-')}-${fecha}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

export async function importSave(file: File): Promise<SaveData> {
  const txt = await file.text();
  const d = JSON.parse(txt);
  if (d.juego && d.juego !== 'cronicas-tierra-media') throw new Error('El archivo no es de este juego');
  delete d.juego;
  return migrate(d);
}

export async function requestPersistence() {
  try { await navigator.storage?.persist?.(); } catch { /* opcional */ }
}
