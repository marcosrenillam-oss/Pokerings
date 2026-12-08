import type { Dir } from './types';

export type Action = 'accion' | 'cancelar' | 'menu' | 'mapa' | 'diario' | 'inventario';

const KEY_DIR: Record<string, Dir> = {
  ArrowUp: 'n', KeyW: 'n', ArrowDown: 's', KeyS: 's', ArrowLeft: 'o', KeyA: 'o', ArrowRight: 'e', KeyD: 'e',
};
const KEY_ACTION: Record<string, Action> = {
  KeyE: 'accion', Enter: 'accion', Space: 'accion', KeyZ: 'accion',
  KeyQ: 'cancelar', Backspace: 'cancelar', KeyX: 'cancelar',
  Escape: 'menu', KeyP: 'menu',
  KeyM: 'mapa', KeyJ: 'diario', KeyI: 'inventario',
};

type Listener = (a: Action | { dir: Dir }) => void;

/**
 * Entrada unificada: teclado y controles táctiles.
 * - Prioridad a una sola dirección: la última pulsada que siga mantenida.
 * - Repetición al mantener pulsado para menús (retardo inicial + cadencia).
 */
class Input {
  private held: Dir[] = [];
  private queue: Action[] = [];
  private dirQueue: Dir[] = [];
  private repeatTimer = 0;
  private repeatDir: Dir | null = null;
  private listeners = new Set<Listener>();
  enabled = true;

  constructor() {
    window.addEventListener('keydown', (e) => {
      if ((e.target as HTMLElement)?.closest?.('input, textarea, select')) return;
      const d = KEY_DIR[e.code];
      if (d) {
        e.preventDefault();
        if (!e.repeat) this.pressDir(d);
        return;
      }
      const a = KEY_ACTION[e.code];
      if (a && !e.repeat) {
        if ((e.target as HTMLElement)?.tagName === 'BUTTON' && (a === 'accion')) return;
        e.preventDefault();
        this.push(a);
      }
    });
    window.addEventListener('keyup', (e) => {
      const d = KEY_DIR[e.code];
      if (d) this.releaseDir(d);
    });
    window.addEventListener('blur', () => this.clear());
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.clear(); });
  }

  on(l: Listener) { this.listeners.add(l); return () => this.listeners.delete(l); }

  pressDir(d: Dir) {
    this.held = this.held.filter((x) => x !== d);
    this.held.push(d);
    this.dirQueue.push(d);
    this.repeatDir = d;
    this.repeatTimer = 0.32;
    this.listeners.forEach((l) => l({ dir: d }));
  }

  releaseDir(d: Dir) {
    this.held = this.held.filter((x) => x !== d);
    if (this.repeatDir === d) this.repeatDir = this.held[this.held.length - 1] ?? null;
  }

  push(a: Action) {
    this.queue.push(a);
    this.listeners.forEach((l) => l(a));
  }

  clear() { this.held = []; this.repeatDir = null; this.dirQueue = []; }

  /** Dirección activa (la última pulsada aún mantenida). */
  dir(): Dir | null { return this.held.length ? this.held[this.held.length - 1] : null; }

  /** Avance del temporizador de repetición para menús. */
  update(dt: number) {
    if (this.repeatDir && this.held.includes(this.repeatDir)) {
      this.repeatTimer -= dt;
      if (this.repeatTimer <= 0) {
        this.dirQueue.push(this.repeatDir);
        this.repeatTimer = 0.11;
      }
    }
  }

  takeAction(): Action | null { return this.queue.shift() ?? null; }
  takeDir(): Dir | null { return this.dirQueue.shift() ?? null; }
  flush() { this.queue = []; this.dirQueue = []; }
}

export const input = new Input();

/** Cruceta y botones táctiles (DOM). Admite deslizar el dedo entre direcciones. */
export function mountTouchControls(root: HTMLElement) {
  const pad = root.querySelector<HTMLElement>('.dpad');
  if (pad) {
    let active: Dir | null = null;
    let pid: number | null = null;
    const pick = (ev: PointerEvent): Dir | null => {
      const r = pad.getBoundingClientRect();
      const x = ev.clientX - (r.left + r.width / 2);
      const y = ev.clientY - (r.top + r.height / 2);
      if (Math.hypot(x, y) < r.width * 0.12) return active;
      return Math.abs(x) > Math.abs(y) ? (x > 0 ? 'e' : 'o') : (y > 0 ? 's' : 'n');
    };
    const set = (d: Dir | null) => {
      if (d === active) return;
      if (active) input.releaseDir(active);
      active = d;
      pad.dataset.dir = d ?? '';
      if (d) {
        input.pressDir(d);
        navigator.vibrate?.(4);
      }
    };
    pad.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      pid = e.pointerId;
      pad.setPointerCapture(e.pointerId);
      set(pick(e));
    });
    pad.addEventListener('pointermove', (e) => { if (e.pointerId === pid) set(pick(e)); });
    const end = (e: PointerEvent) => { if (e.pointerId === pid) { pid = null; set(null); } };
    pad.addEventListener('pointerup', end);
    pad.addEventListener('pointercancel', end);
    pad.addEventListener('lostpointercapture', end);
  }
  root.querySelectorAll<HTMLElement>('[data-accion]').forEach((b) => {
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      b.classList.add('pulsado');
      input.push(b.dataset.accion as Action);
      navigator.vibrate?.(6);
    });
    const up = () => b.classList.remove('pulsado');
    b.addEventListener('pointerup', up);
    b.addEventListener('pointercancel', up);
    b.addEventListener('pointerleave', up);
  });
}
