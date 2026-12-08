import { getImage } from './assets';
import { DIRS, DIR_ROW, type Dir } from './types';

export const TILE = 16;
export const CELL = 56;
export const ANCHOR_X = 28;
export const ANCHOR_Y = 49;

export type Motion = 'normal' | 'flota' | 'salta' | 'pesado' | 'vuela' | 'repta';

export interface ActorOpts {
  id: string;
  sprite: string;
  x: number;
  y: number;
  dir?: Dir;
  motion?: Motion;
  speed?: number;
  solid?: boolean;
}

/** Personaje sobre la rejilla: avance interpolado entre casillas, pies anclados. */
export class Actor {
  id: string;
  sprite: string;
  x: number;
  y: number;
  fromX = 0;
  fromY = 0;
  dir: Dir;
  moving = false;
  t = 0;
  stepParity = 0;
  idleTime = 0;
  clock = Math.random() * 10;
  motion: Motion;
  /** segundos por casilla */
  speed: number;
  solid: boolean;
  visible = true;
  alpha = 1;
  /** datos de juego (PNJ, criatura...) */
  data: Record<string, any> = {};
  onArrive?: (a: Actor) => void;

  constructor(o: ActorOpts) {
    this.id = o.id;
    this.sprite = o.sprite;
    this.x = o.x;
    this.y = o.y;
    this.dir = o.dir ?? 's';
    this.motion = o.motion ?? 'normal';
    this.speed = o.speed ?? (this.motion === 'pesado' ? 0.34 : 0.22);
    this.solid = o.solid ?? true;
  }

  /** Posición de los pies en píxeles (interpolada). */
  get px(): number {
    const k = this.moving ? this.ease(this.t) : 1;
    const x = this.moving ? this.fromX + (this.x - this.fromX) * k : this.x;
    return x * TILE + TILE / 2;
  }

  get py(): number {
    const k = this.moving ? this.ease(this.t) : 1;
    const y = this.moving ? this.fromY + (this.y - this.fromY) * k : this.y;
    return y * TILE + TILE - 2;
  }

  private ease(t: number) { return t; }

  face(d: Dir) { this.dir = d; }

  startMove(d: Dir) {
    const [dx, dy] = DIRS[d];
    this.dir = d;
    this.fromX = this.x;
    this.fromY = this.y;
    this.x += dx;
    this.y += dy;
    this.t = 0;
    this.moving = true;
    this.idleTime = 0;
    this.stepParity ^= 1;
  }

  update(dt: number, reduced: boolean) {
    this.clock += dt;
    if (this.moving) {
      this.t += dt / this.speed;
      if (this.t >= 1) {
        this.t = 1;
        this.moving = false;
        this.onArrive?.(this);
      }
    } else {
      this.idleTime += dt;
    }
    if (reduced) this.clock = 0;
  }

  frame(): number {
    if (this.moving) {
      // paso sincronizado: pie adelantado en la primera mitad, apoyo en la segunda
      return this.t < 0.5 ? (this.stepParity ? 0 : 2) : 1;
    }
    if (this.idleTime > 1.2 && this.motion !== 'vuela') {
      const c = (this.idleTime - 1.2) % 2.2;
      if (c < 0.5) return 4;
    }
    return 1;
  }

  /** Desplazamiento vertical propio de la silueta (flotar, saltar, volar). */
  bob(): number {
    switch (this.motion) {
      case 'flota': return -3 + Math.sin(this.clock * 2.4) * 2;
      case 'vuela': return -12 + Math.sin(this.clock * 5) * 2;
      case 'salta': return this.moving ? -Math.sin(this.t * Math.PI) * 5 : 0;
      case 'pesado': return this.moving && this.t < 0.5 ? 1 : 0;
      default: return 0;
    }
  }

  draw(ctx: CanvasRenderingContext2D, camX: number, camY: number) {
    if (!this.visible) return;
    const img = getImage('sprites/' + this.sprite + '.png');
    const sx = Math.round(this.px - camX);
    const sy = Math.round(this.py - camY);
    // sombra en el suelo
    ctx.globalAlpha = this.motion === 'flota' ? 0.18 : 0.28;
    ctx.fillStyle = '#000';
    ctx.beginPath();
    const sw = this.motion === 'vuela' ? 6 : 8;
    ctx.ellipse(sx, sy, sw, 2.5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = this.alpha * (this.motion === 'flota' ? 0.85 : 1);
    if (img) {
      const fr = this.frame();
      const row = DIR_ROW[this.dir];
      ctx.drawImage(img, fr * CELL, row * CELL, CELL, CELL,
        sx - ANCHOR_X, sy - ANCHOR_Y + Math.round(this.bob()), CELL, CELL);
    } else {
      ctx.fillStyle = '#c9a';
      ctx.fillRect(sx - 5, sy - 22, 10, 22);
    }
    ctx.globalAlpha = 1;
  }
}
