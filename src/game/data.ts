import { loadJSON } from '../engine/assets';
import type { SceneData, SpriteMeta } from '../engine/types';

export interface ZoneInfo {
  nombre: string;
  grupo: string;
  pos: [number, number];
  bioma: string;
  salidas: string[];
  interiores: [string, string][];
  reparto: string[];
  musica: string;
}

export interface WorldInfo {
  zonas: Record<string, ZoneInfo>;
  conexiones: [string, string][];
  personajes: Record<string, string>;
}

export interface SceneIndexEntry { json: string; zona: string; tipo: 'exterior' | 'interior'; nombre: string; verificada: boolean }

export const db = {
  mundo: null as unknown as WorldInfo,
  sprites: null as unknown as SpriteMeta,
  escenas: {} as Record<string, SceneIndexEntry>,
};

export async function loadDatabase() {
  const [m, s, e] = await Promise.all([
    loadJSON<WorldInfo>('data/mundo.json'),
    loadJSON<SpriteMeta>('data/sprites.json'),
    loadJSON<Record<string, SceneIndexEntry>>('data/escenas.json'),
  ]);
  db.mundo = m;
  db.sprites = s;
  db.escenas = e;
}

export function hasScene(id: string) { return !!db.escenas[id]; }

export async function loadScene(id: string): Promise<SceneData> {
  const e = db.escenas[id];
  if (!e) throw new Error('Escena desconocida: ' + id);
  return loadJSON<SceneData>(e.json);
}

export function spriteName(key: string): string {
  return db.sprites.reparto[key]?.nombre ?? key;
}

/** Generador pseudoaleatorio determinista (mismas posiciones en cada visita). */
export function rng(seed: string) {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) { h ^= seed.charCodeAt(i); h = Math.imul(h, 16777619); }
  return () => {
    h += 0x6d2b79f5;
    let t = h;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
