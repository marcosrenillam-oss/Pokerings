import type { SceneData } from './types';

interface Particle { x: number; y: number; vx: number; vy: number; life: number; max: number; kind: 'humo' | 'hoja' | 'ceniza' | 'nieve' | 'chispa'; c: string }

/** Efectos ambientales: agua, lava, antorchas, humo, hojas, ceniza, nieve, rueda del molino. */
export class Effects {
  parts: Particle[] = [];
  time = 0;
  private spawnAcc = 0;
  constructor(private scene: SceneData) {}

  update(dt: number, reduced: boolean, cam: { x: number; y: number; w: number; h: number }) {
    this.time += dt;
    if (reduced) { this.parts.length = 0; return; }
    const fx = this.scene.fx;
    this.spawnAcc += dt;
    while (this.spawnAcc > 0.08) {
      this.spawnAcc -= 0.08;
      for (const [x, y] of fx.humo ?? []) {
        if (Math.random() < 0.35) this.parts.push({ x: x + (Math.random() - 0.5) * 3, y, vx: 4 + Math.random() * 3, vy: -10 - Math.random() * 6, life: 0, max: 2.4, kind: 'humo', c: '#d8d4cc' });
      }
      for (const [x, y] of fx.antorchas ?? []) {
        if (Math.random() < 0.15) this.parts.push({ x, y: y - 2, vx: (Math.random() - 0.5) * 6, vy: -14 - Math.random() * 8, life: 0, max: 0.7, kind: 'chispa', c: '#ffcc55' });
      }
      const b = this.scene.bioma ?? '';
      const amb = fx.hojas || ['comarca', 'otono', 'bosque', 'ithilien'].includes(b) ? 'hoja'
        : fx.ceniza || ['mordor', 'lava'].includes(b) ? 'ceniza' : fx.nieve || b === 'hielo' ? 'nieve' : null;
      if (amb && this.scene.tipo === 'exterior' && Math.random() < (amb === 'hoja' ? 0.12 : 0.5)) {
        const colors = amb === 'hoja' ? ['#e0a030', '#c8642a', '#7fbf4a', '#e8c84a'] : amb === 'ceniza' ? ['#5a5250', '#8a7f78', '#ff7a2a'] : ['#ffffff', '#e6f0ff'];
        this.parts.push({
          x: cam.x + Math.random() * (cam.w + 40) - 20, y: cam.y - 6,
          vx: amb === 'hoja' ? 8 + Math.random() * 8 : -4 + Math.random() * 8,
          vy: amb === 'hoja' ? 14 + Math.random() * 6 : amb === 'nieve' ? 16 + Math.random() * 10 : 10 + Math.random() * 8,
          life: 0, max: 14, kind: amb, c: colors[(Math.random() * colors.length) | 0],
        });
      }
    }
    for (const p of this.parts) {
      p.life += dt;
      p.x += p.vx * dt + (p.kind === 'hoja' ? Math.sin(p.life * 3 + p.y * 0.1) * 0.4 : 0);
      p.y += p.vy * dt;
      if (p.kind === 'humo') p.vx *= 0.99;
    }
    this.parts = this.parts.filter((p) => p.life < p.max && p.y < cam.y + cam.h + 20);
    if (this.parts.length > 260) this.parts.splice(0, this.parts.length - 260);
  }

  /** Bajo los actores: brillos del agua y la lava. */
  drawGround(ctx: CanvasRenderingContext2D, cx: number, cy: number, w: number, h: number, reduced: boolean) {
    const fx = this.scene.fx;
    const t = reduced ? 0 : this.time;
    if (fx.agua?.length) {
      ctx.fillStyle = 'rgba(255,255,255,0.55)';
      for (const [x, y] of fx.agua) {
        const px = x * 16 - cx, py = y * 16 - cy;
        if (px < -16 || py < -16 || px > w || py > h) continue;
        const ph = (x * 7 + y * 13) % 10;
        const k = (t * 1.6 + ph) % 4;
        if (k < 1.2) {
          const ox = ((x * 5 + y * 3 + Math.floor(t * 1.6 + ph)) % 10) + 2;
          const oy = ((x * 3 + y * 7) % 11) + 2;
          ctx.fillRect(Math.round(px + ox), Math.round(py + oy), 3, 1);
        }
      }
    }
    if (fx.lava?.length) {
      for (const [x, y] of fx.lava) {
        const px = x * 16 - cx, py = y * 16 - cy;
        if (px < -16 || py < -16 || px > w || py > h) continue;
        const a = 0.12 + 0.1 * Math.sin(t * 2 + x * 0.7 + y * 0.5);
        ctx.fillStyle = `rgba(255,210,90,${a.toFixed(3)})`;
        ctx.fillRect(px, py, 16, 16);
      }
    }
    for (const [x, y] of fx.rueda ?? []) {
      const px = x - cx, py = y - cy;
      if (px < -20 || py < -20 || px > w + 20 || py > h + 20) continue;
      ctx.strokeStyle = '#4a2d15';
      ctx.lineWidth = 2;
      const a0 = reduced ? 0 : t * 1.4;
      for (let k = 0; k < 4; k++) {
        const a = a0 + (k * Math.PI) / 4;
        ctx.beginPath();
        ctx.moveTo(px + 8 + Math.cos(a) * 10, py + 8 + Math.sin(a) * 10);
        ctx.lineTo(px + 8 - Math.cos(a) * 10, py + 8 - Math.sin(a) * 10);
        ctx.stroke();
      }
    }
  }

  /** Sobre los actores: llamas, resplandor, humo y partículas. */
  drawTop(ctx: CanvasRenderingContext2D, cx: number, cy: number, w: number, h: number, reduced: boolean) {
    const t = this.time;
    for (const [x, y] of this.scene.fx.antorchas ?? []) {
      const px = x - cx, py = y - cy;
      if (px < -30 || py < -30 || px > w + 30 || py > h + 30) continue;
      const f = reduced ? 1 : 0.85 + 0.15 * Math.sin(t * 13 + x) + 0.08 * Math.sin(t * 29 + y);
      const g = ctx.createRadialGradient(px, py, 1, px, py, 18 * f);
      g.addColorStop(0, 'rgba(255,200,90,0.45)');
      g.addColorStop(1, 'rgba(255,140,40,0)');
      ctx.fillStyle = g;
      ctx.fillRect(px - 20, py - 20, 40, 40);
      ctx.fillStyle = '#ffdd66';
      ctx.fillRect(Math.round(px - 1), Math.round(py - 2 - (reduced ? 0 : Math.round(Math.sin(t * 17 + x)))), 2, 3);
      ctx.fillStyle = '#ff8a2a';
      ctx.fillRect(Math.round(px - 1), Math.round(py), 3, 2);
    }
    for (const p of this.parts) {
      const px = p.x - cx, py = p.y - cy;
      if (px < -4 || py < -4 || px > w + 4 || py > h + 4) continue;
      const k = p.life / p.max;
      if (p.kind === 'humo') {
        ctx.globalAlpha = 0.45 * (1 - k);
        ctx.fillStyle = p.c;
        const s = 2 + k * 5;
        ctx.fillRect(Math.round(px - s / 2), Math.round(py - s / 2), Math.round(s), Math.round(s));
      } else {
        ctx.globalAlpha = p.kind === 'chispa' ? 1 - k : 0.9;
        ctx.fillStyle = p.c;
        ctx.fillRect(Math.round(px), Math.round(py), p.kind === 'hoja' ? 2 : 1, p.kind === 'hoja' ? 1 : 1);
      }
    }
    ctx.globalAlpha = 1;
  }
}
