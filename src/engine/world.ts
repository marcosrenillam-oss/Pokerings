import { Actor, TILE } from './actor';
import { loadImage } from './assets';
import { Effects } from './fx';
import { DIRS, type Dir, type SceneData, type SceneEvent } from './types';

export const VIEW_W = 352;
export const VIEW_H = 264;

type Drawable = { y: number; draw: () => void };

/** Escena en ejecución: colisión por casilla, eventos, actores y capas ordenadas por apoyo. */
export class World {
  data: SceneData;
  bg!: HTMLImageElement;
  alto: HTMLImageElement | null = null;
  col: Uint8Array;
  events = new Map<number, SceneEvent>();
  actors: Actor[] = [];
  player!: Actor;
  fx: Effects;
  camX = 0;
  camY = 0;
  /** puertas/cofres animándose: id -> progreso 0..1 */
  anim = new Map<string, number>();
  opened = new Set<string>();
  pxW: number;
  pxH: number;

  constructor(data: SceneData) {
    this.data = data;
    this.pxW = data.w * TILE;
    this.pxH = data.h * TILE;
    this.col = new Uint8Array(data.w * data.h);
    for (let i = 0; i < this.col.length; i++) {
      const c = data.col[i];
      this.col[i] = c === '.' ? 0 : c === '~' ? 2 : c === '!' ? 3 : 1;
    }
    for (const e of data.eventos) this.events.set(e.y * data.w + e.x, e);
    this.fx = new Effects(data);
  }

  async load() {
    this.bg = await loadImage(this.data.bg);
    if (this.data.alto) this.alto = await loadImage(this.data.alto);
  }

  inside(x: number, y: number) { return x >= 0 && y >= 0 && x < this.data.w && y < this.data.h; }

  solidAt(x: number, y: number): boolean {
    if (!this.inside(x, y)) return true;
    return this.col[y * this.data.w + x] !== 0;
  }

  eventAt(x: number, y: number): SceneEvent | undefined {
    return this.events.get(y * this.data.w + x);
  }

  actorAt(x: number, y: number, except?: Actor): Actor | undefined {
    return this.actors.find((a) => a !== except && a.solid && a.visible &&
      ((a.x === x && a.y === y) || (a.moving && a.fromX === x && a.fromY === y)));
  }

  canEnter(a: Actor, x: number, y: number): boolean {
    if (this.solidAt(x, y)) return false;
    const ev = this.eventAt(x, y);
    if (ev && (ev.t === 'cofre' || ev.t === 'cartel')) return false;
    return !this.actorAt(x, y, a);
  }

  tryMove(a: Actor, d: Dir): boolean {
    const [dx, dy] = DIRS[d];
    a.face(d);
    if (!this.canEnter(a, a.x + dx, a.y + dy)) return false;
    a.startMove(d);
    return true;
  }

  add(a: Actor) { this.actors.push(a); }

  /** Primera casilla libre alrededor de (x,y) en espiral. */
  freeNear(x: number, y: number, avoidEvents = true): [number, number] {
    for (let r = 0; r < 12; r++) {
      for (let dy = -r; dy <= r; dy++) {
        for (let dx = -r; dx <= r; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dy)) !== r) continue;
          const nx = x + dx, ny = y + dy;
          if (!this.solidAt(nx, ny) && !this.actorAt(nx, ny) && (!avoidEvents || !this.eventAt(nx, ny))) return [nx, ny];
        }
      }
    }
    return [x, y];
  }

  update(dt: number, reduced: boolean) {
    for (const a of this.actors) a.update(dt, reduced);
    for (const [k, v] of this.anim) {
      const nv = Math.min(1, v + dt * 4);
      this.anim.set(k, nv);
    }
    this.updateCamera();
    this.fx.update(dt, reduced, { x: this.camX, y: this.camY, w: VIEW_W, h: VIEW_H });
  }

  updateCamera() {
    const p = this.player;
    if (!p) return;
    const tx = p.px - VIEW_W / 2;
    const ty = p.py - 8 - VIEW_H / 2;
    this.camX = this.pxW <= VIEW_W ? -(VIEW_W - this.pxW) / 2 : Math.max(0, Math.min(this.pxW - VIEW_W, tx));
    this.camY = this.pxH <= VIEW_H ? -(VIEW_H - this.pxH) / 2 : Math.max(0, Math.min(this.pxH - VIEW_H, ty));
    this.camX = Math.round(this.camX);
    this.camY = Math.round(this.camY);
  }

  draw(ctx: CanvasRenderingContext2D, reduced: boolean) {
    const cx = this.camX, cy = this.camY;
    ctx.fillStyle = '#0b0a0d';
    ctx.fillRect(0, 0, VIEW_W, VIEW_H);
    // capa de suelo (fondo aprobado o reconstruido)
    const sx = Math.max(0, cx), sy = Math.max(0, cy);
    const sw = Math.min(VIEW_W, this.pxW - sx), sh = Math.min(VIEW_H, this.pxH - sy);
    ctx.drawImage(this.bg, sx, sy, sw, sh, sx - cx, sy - cy, sw, sh);
    this.fx.drawGround(ctx, cx, cy, VIEW_W, VIEW_H, reduced);
    // eventos visibles (cofres, objetos, puertas abriéndose)
    for (const e of this.data.eventos) this.drawEvent(ctx, e);
    // actores y piezas frontales ordenados por punto de apoyo
    const items: Drawable[] = [];
    for (const a of this.actors) {
      if (!a.visible) continue;
      if (a.px < cx - 40 || a.px > cx + VIEW_W + 40 || a.py < cy - 20 || a.py > cy + VIEW_H + 60) continue;
      items.push({ y: a.py + 0.5, draw: () => a.draw(ctx, cx, cy) });
    }
    const src = this.alto ?? this.bg;
    for (const p of this.data.piezas) {
      const [x, y, w, h, base] = p;
      if (x + w < cx || x > cx + VIEW_W || y + h < cy || y > cy + VIEW_H) continue;
      items.push({ y: base - 1, draw: () => ctx.drawImage(src, x, y, w, h, x - cx, y - cy, w, h) });
    }
    items.sort((a, b) => a.y - b.y);
    for (const it of items) it.draw();
    this.fx.drawTop(ctx, cx, cy, VIEW_W, VIEW_H, reduced);
  }

  private drawEvent(ctx: CanvasRenderingContext2D, e: SceneEvent) {
    const px = e.x * TILE - this.camX, py = e.y * TILE - this.camY;
    if (px < -16 || py < -16 || px > VIEW_W || py > VIEW_H) return;
    const k = this.anim.get(e.id);
    if (e.t === 'puerta' && k !== undefined) {
      // hoja de la puerta abriéndose: el hueco oscuro crece desde el centro
      ctx.fillStyle = '#120d0a';
      const r = 1 + k * 5;
      ctx.beginPath();
      ctx.ellipse(px + 8, py + 9, r, Math.min(6, r + 1), 0, 0, Math.PI * 2);
      ctx.fill();
    }
    if (e.t === 'cofre') {
      const open = this.opened.has(e.id);
      const a = k ?? (open ? 1 : 0);
      ctx.fillStyle = '#3a220f';
      ctx.fillRect(px + 1, py + 4, 14, 11);
      ctx.fillStyle = '#9a6328';
      ctx.fillRect(px + 2, py + 8, 12, 6);
      ctx.fillStyle = '#e0b040';
      ctx.fillRect(px + 7, py + 8, 2, 3);
      const lid = Math.round(a * 4);
      ctx.fillStyle = '#b47a34';
      ctx.fillRect(px + 2, py + 4 - lid, 12, 4);
      ctx.fillStyle = '#3a220f';
      ctx.fillRect(px + 1, py + 3 - lid, 14, 1);
      if (open && a >= 1) {
        ctx.fillStyle = '#1a0f06';
        ctx.fillRect(px + 3, py + 7, 10, 1);
      }
    }
    if (e.t === 'objeto' && !this.opened.has(e.id)) {
      const t = this.fx.time;
      ctx.fillStyle = '#6b4a2a';
      ctx.fillRect(px + 5, py + 8, 6, 6);
      ctx.fillStyle = '#c9a36a';
      ctx.fillRect(px + 6, py + 7, 4, 2);
      if (Math.sin(t * 4 + e.x) > 0.3) {
        ctx.fillStyle = '#fff6c0';
        ctx.fillRect(px + 11, py + 5, 1, 3);
        ctx.fillRect(px + 10, py + 6, 3, 1);
      }
    }
    if (e.t === 'descanso') {
      ctx.fillStyle = 'rgba(255,220,120,0.25)';
      ctx.fillRect(px + 2, py + 2, 12, 12);
    }
  }
}
