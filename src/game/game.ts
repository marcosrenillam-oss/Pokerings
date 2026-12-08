import { Actor, TILE } from '../engine/actor';
import { audio } from '../engine/audio';
import { input } from '../engine/input';
import { DIRS, OPPOSITE, type Dir, type SceneData, type SceneEvent } from '../engine/types';
import { VIEW_H, VIEW_W, World } from '../engine/world';
import { banner, closeAll, confirmar, dialog, modalCount, toast, topModal, type Line } from '../ui/ui';
import { AMBIENT, COMPANIONS, CREATURES, ITEMS, QUESTS, ZONE_CREATURES } from './content';
import { db, hasScene, loadScene, rng, spriteName } from './data';
import { gainExp, runEncounter } from './encounter';
import { questTalk, questsForNpc, onQuestEvent } from './quests';
import { writeSlot, type SaveData, type Settings } from './state';

const PLAYER_SPEED = 0.2;

/** Jefes fijos: escena -> criatura. */
const BOSSES: Record<string, string> = {
  'cirith-ungol': 'larana',
  'minas-morgul': 'nazgul',
  'erebor-esgaroth-interior-1': 'dragon',
  'moria-caradhras-interior-1': 'balrog',
};

export interface GameHooks {
  onMenu(): void;
  onMap(): void;
  onJournal(): void;
  onInventory(): void;
  onHud(): void;
}

export class Game {
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  save!: SaveData;
  slot = 1;
  settings: Settings;
  world: World | null = null;
  running = false;
  busy = false;
  private fade = 0;
  private fadeTarget = 0;
  private flash = 0;
  private last = 0;
  private holdTurn = 0;
  private bumpCd = 0;
  private pushTime = 0;
  private reachable = new Set<number>();
  private saveTimer = 0;
  follower: Actor | null = null;
  hooks: GameHooks;

  constructor(canvas: HTMLCanvasElement, settings: Settings, hooks: GameHooks) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: false })!;
    this.ctx.imageSmoothingEnabled = false;
    this.settings = settings;
    this.hooks = hooks;
    requestAnimationFrame((t) => this.frame(t));
  }

  get reduced() { return this.settings.reducirMovimiento; }

  async start(save: SaveData, slot: number) {
    this.save = save;
    this.slot = slot;
    this.running = true;
    await this.enterScene(save.escena, null, save.dir, [save.x, save.y]);
  }

  stop() {
    this.running = false;
    this.world = null;
    closeAll();
  }

  persist(): boolean {
    if (!this.world) return false;
    const p = this.world.player;
    this.save.escena = this.world.data.id;
    this.save.x = p.x;
    this.save.y = p.y;
    this.save.dir = p.dir;
    return writeSlot(this.slot, this.save);
  }

  // ------------------------------------------------------------------ escenas

  async enterScene(id: string, portal: string | null, llega?: Dir, at?: [number, number]) {
    this.busy = true;
    let data: SceneData;
    try {
      data = structuredClone(await loadScene(id));
    } catch {
      this.busy = false;
      await dialog([{ texto: 'Ese camino todavía no está trazado. Habrá que volver más adelante.' }]);
      return false;
    }
    const w = new World(data);
    await w.load();
    let x = data.inicio[0], y = data.inicio[1];
    let dir: Dir = llega ?? 's';
    if (at) { [x, y] = at; }
    else if (portal) {
      const ev = data.eventos.find((e) => e.id === portal);
      if (ev) {
        dir = llega ?? ev.llega ?? 's';
        const [dx, dy] = DIRS[dir];
        x = ev.x; y = ev.y;
        if (!w.solidAt(ev.x + dx, ev.y + dy) && !w.eventAt(ev.x + dx, ev.y + dy)) { x += dx; y += dy; }
      }
    }
    if (w.solidAt(x, y)) [x, y] = w.freeNear(x, y, false);
    const player = new Actor({ id: 'jugador', sprite: 'protagonista', x, y, dir, speed: PLAYER_SPEED });
    player.onArrive = () => this.onPlayerArrive();
    w.player = player;
    w.add(player);
    this.world = w;
    this.computeReachable();
    this.populate();
    w.updateCamera();
    const s = this.save;
    const prevZone = s.visitadas[data.zona] ? null : data.zona;
    s.visitadas[data.id] = (s.visitadas[data.id] ?? 0) + 1;
    s.visitadas[data.zona] = (s.visitadas[data.zona] ?? 0) + 1;
    s.escena = data.id;
    if (data.tipo === 'interior' && !this.isHostile()) {
      s.descanso = { escena: data.id, x, y };
      if (s.animo < s.animoMax) { s.animo = s.animoMax; }
    }
    const zone = db.mundo.zonas[data.zona];
    audio.play(data.musica ?? zone?.musica ?? 'comarca');
    if (data.tipo === 'exterior' || prevZone) banner(zone?.nombre ?? data.nombre, data.tipo === 'exterior' ? zone?.grupo ?? '' : data.nombre);
    else banner(data.nombre);
    onQuestEvent(this, { tipo: 'visitar', escena: data.id });
    this.persist();
    this.hooks.onHud();
    this.fadeTarget = 0;
    this.busy = false;
    return true;
  }

  private isHostile() {
    const z = this.world?.data.zona ?? '';
    return ['morannon', 'barad-dur', 'minas-morgul', 'cirith-ungol', 'dagorlad'].includes(z);
  }

  private computeReachable() {
    const w = this.world!;
    const W = w.data.w, H = w.data.h;
    const seen = new Set<number>();
    const q = [w.player.y * W + w.player.x];
    seen.add(q[0]);
    while (q.length) {
      const i = q.shift()!;
      const x = i % W, y = (i / W) | 0;
      for (const [dx, dy] of Object.values(DIRS)) {
        const nx = x + dx, ny = y + dy;
        if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
        const j = ny * W + nx;
        if (seen.has(j) || w.col[j] !== 0) continue;
        seen.add(j);
        q.push(j);
      }
    }
    this.reachable = seen;
  }

  /** Casilla libre alcanzable, sin eventos cerca, elegida de forma determinista. */
  private spot(r: () => number, near?: [number, number], radius = 99, minDist = 0): [number, number] | null {
    const w = this.world!;
    const W = w.data.w;
    const p = w.player;
    const cands: number[] = [];
    for (const i of this.reachable) {
      const x = i % W, y = (i / W) | 0;
      if (near && Math.abs(x - near[0]) + Math.abs(y - near[1]) > radius) continue;
      if (Math.abs(x - p.x) + Math.abs(y - p.y) < minDist) continue;
      if (w.actorAt(x, y)) continue;
      let ok = true;
      for (let dy = -1; dy <= 1 && ok; dy++) for (let dx = -1; dx <= 1 && ok; dx++) if (w.eventAt(x + dx, y + dy)) ok = false;
      if (ok) cands.push(i);
    }
    if (!cands.length) return null;
    cands.sort((a, b) => a - b);
    const i = cands[Math.floor(r() * cands.length)];
    return [i % W, (i / W) | 0];
  }

  /** PNJ del reparto, encargos, criaturas errantes, jefes, objetos de misión y compañero. */
  private populate() {
    const w = this.world!;
    const d = w.data;
    const s = this.save;
    const r = rng(d.id);
    const zone = db.mundo.zonas[d.zona];
    const used = new Set<string>();
    const home = w.player;
    // quien encarga misiones aquí
    for (const q of QUESTS) {
      const where = q.escena ?? q.zona;
      if (where !== d.id) continue;
      if (used.has(q.da)) continue;
      if (s.activo && COMPANIONS[s.activo]?.sprite === q.da && s.misiones[q.id]?.estado === 'hecha') continue;
      const pos = this.spot(r, [home.x, home.y - (d.tipo === 'interior' ? 3 : 2)], d.tipo === 'interior' ? 5 : 7, 2) ?? this.spot(r);
      if (!pos) continue;
      used.add(q.da);
      this.addNpc(q.da, q.daNombre, pos, d.tipo === 'interior' ? 1 : 2);
    }
    // destinatarios de entregas
    for (const q of QUESTS) {
      if (q.objetivo.tipo !== 'entregar' || q.objetivo.zona !== d.zona || used.has(q.objetivo.a)) continue;
      const target = hasScene(`${d.zona}-interior-1`) ? `${d.zona}-interior-1` : d.zona;
      if (target !== d.id) continue;
      const pos = this.spot(r, [home.x, home.y - 3], 6, 2) ?? this.spot(r);
      if (!pos) continue;
      used.add(q.objetivo.a);
      this.addNpc(q.objetivo.a, spriteName(q.objetivo.a), pos, 1);
    }
    // vida cotidiana: resto del reparto de la zona
    const creatureSprites = new Set(Object.values(CREATURES).map((c) => c.sprite));
    const compSprites = new Set(s.companeros.map((k) => COMPANIONS[k]?.sprite));
    const pool = (zone?.reparto ?? []).filter((k) => !used.has(k) && !creatureSprites.has(k) && !compSprites.has(k) && !QUESTS.some((q) => q.da === k));
    const nAmb = d.tipo === 'exterior' ? Math.min(4, pool.length) : Math.min(1, pool.length);
    const pick = [...pool].sort(() => r() - 0.5).slice(0, nAmb);
    for (const k of pick) {
      const pos = this.spot(r);
      if (pos) this.addNpc(k, spriteName(k), pos, 3);
    }
    // criaturas
    if (d.tipo === 'exterior') {
      const spawns = d.criaturas?.length ? d.criaturas : (ZONE_CREATURES[d.zona] ?? []).map((tipo) => ({ tipo, zona: null as any, n: 2 }));
      for (const sp of spawns) {
        for (let k = 0; k < sp.n; k++) {
          const z = sp.zona as [number, number, number, number] | null;
          const pos = z ? this.spot(Math.random, [(z[0] + z[2]) >> 1, (z[1] + z[3]) >> 1], Math.max(z[2] - z[0], z[3] - z[1]) >> 1)
            : this.spot(Math.random, undefined, 99, 9);
          if (pos) this.addCreature(sp.tipo, pos, z ?? undefined);
        }
      }
    }
    const boss = BOSSES[d.id];
    if (boss && !s.banderas['jefe-' + boss]) {
      const pos = this.spot(r, undefined, 99, 7) ?? this.spot(r);
      if (pos) {
        const a = this.addCreature(boss, pos);
        a.data.jefe = true;
      }
    }
    // objetos que piden los encargos
    for (const q of QUESTS) {
      if (q.objetivo.tipo !== 'objeto' || !q.objetivo.donde.includes(d.id)) continue;
      const st = s.misiones[q.id];
      if (!st || st.estado === 'hecha') continue;
      const id = `q-${q.id}-${d.id}`;
      if (s.banderas[id]) continue;
      const pos = this.spot(rng(id));
      if (pos) this.addEvent({ t: 'objeto', id, x: pos[0], y: pos[1], item: q.objetivo.item, n: 1 });
    }
    // un cofre por escena exterior y uno en algunos interiores
    if (d.tipo === 'exterior' || r() < 0.35) {
      const id = `cofre-${d.id}`;
      const pos = this.spot(rng(id), undefined, 99, 4);
      const loot = ['manzana', 'pan', 'seta', 'athelas', 'miel', 'pez', 'piedra', 'hierba'];
      if (pos) {
        this.addEvent({ t: 'cofre', id, x: pos[0], y: pos[1], item: loot[Math.floor(rng(id + 'l')() * loot.length)], n: 2 });
        if (s.banderas[id]) w.opened.add(id);
      }
    }
    for (const e of d.eventos) if (s.banderas[e.id] && (e.t === 'cofre' || e.t === 'objeto')) w.opened.add(e.id);
    // compañero que sigue al hobbit
    this.follower = null;
    if (s.activo && COMPANIONS[s.activo]) {
      const back = OPPOSITE[home.dir];
      const [dx, dy] = DIRS[back];
      let fx = home.x + dx, fy = home.y + dy;
      if (w.solidAt(fx, fy)) [fx, fy] = w.freeNear(home.x, home.y, false);
      const f = new Actor({ id: 'companero', sprite: COMPANIONS[s.activo].sprite, x: fx, y: fy, dir: home.dir, speed: PLAYER_SPEED, solid: false });
      f.data.kind = 'companero';
      w.add(f);
      this.follower = f;
    }
  }

  private addEvent(e: SceneEvent) {
    const w = this.world!;
    w.data.eventos.push(e);
    w.events.set(e.y * w.data.w + e.x, e);
  }

  private addNpc(sprite: string, nombre: string, pos: [number, number], radius: number) {
    const a = new Actor({ id: 'pnj-' + sprite, sprite, x: pos[0], y: pos[1], dir: 's', speed: 0.36 });
    a.data = { kind: 'pnj', nombre, home: pos, radius, wait: 1 + Math.random() * 3 };
    this.world!.add(a);
    return a;
  }

  private addCreature(key: string, pos: [number, number], area?: [number, number, number, number]) {
    const c = CREATURES[key];
    const a = new Actor({ id: 'cri-' + key + '-' + pos.join('-'), sprite: c.sprite, x: pos[0], y: pos[1], dir: 's', motion: c.motion, speed: c.motion === 'pesado' ? 0.42 : 0.3 });
    a.data = { kind: 'criatura', key, home: pos, area, radius: 4, wait: Math.random() * 3 };
    this.world!.add(a);
    return a;
  }

  // ------------------------------------------------------------------ bucle

  private frame(t: number) {
    const dt = Math.min(0.05, (t - this.last) / 1000 || 0);
    this.last = t;
    input.update(dt);
    this.update(dt);
    this.render();
    requestAnimationFrame((tt) => this.frame(tt));
  }

  private update(dt: number) {
    // la entrada se reparte: modal en la cima o control del hobbit
    let a;
    while ((a = input.takeAction())) {
      const m = topModal();
      if (m) m.onInput(a);
      else if (this.running && !this.busy) this.onAction(a);
    }
    let d;
    while ((d = input.takeDir())) {
      const m = topModal();
      if (m) m.onInput({ dir: d });
    }
    const fadeSpeed = this.reduced ? 12 : 5;
    this.fade += Math.sign(this.fadeTarget - this.fade) * Math.min(Math.abs(this.fadeTarget - this.fade), dt * fadeSpeed);
    this.flash = Math.max(0, this.flash - dt * 2);
    if (!this.running || !this.world) return;
    const w = this.world;
    this.save.segundos += dt;
    this.saveTimer += dt;
    const blocking = modalCount() > 0 && !topModal()?.transparent;
    if (!blocking) {
      if (!this.busy && modalCount() === 0) this.controlPlayer(dt);
      this.updateActors(dt);
      w.update(dt, this.reduced);
    }
    this.bumpCd -= dt;
  }

  private controlPlayer(dt: number) {
    const w = this.world!;
    const p = w.player;
    if (p.moving) return;
    const d = input.dir();
    if (!d) { this.holdTurn = 0; return; }
    if (p.dir !== d && p.idleTime > 0.05 && this.holdTurn === 0) {
      // girar sin avanzar con un toque corto
      p.face(d);
      this.holdTurn = 0.07;
      return;
    }
    if (this.holdTurn > 0) { this.holdTurn -= dt; if (this.holdTurn > 0) return; }
    this.holdTurn = -1;
    const [dx, dy] = DIRS[d];
    const nx = p.x + dx, ny = p.y + dy;
    // salir por el borde estando sobre una salida
    const here = w.eventAt(p.x, p.y);
    if (!w.inside(nx, ny) && here?.t === 'salida') { this.usePortal(here); return; }
    const ev = w.eventAt(nx, ny);
    const other = w.actorAt(nx, ny, p);
    if (other) {
      p.face(d);
      if (other.data.kind === 'criatura') { this.engage(other, true); return; }
      // un PNJ en un paso estrecho se aparta (o se cruza con el hobbit) si se le empuja un momento
      this.pushTime += dt;
      if (other.data.kind === 'pnj' && this.pushTime > 0.45 && !other.moving) {
        this.pushTime = 0;
        const side: Dir[] = d === 'n' || d === 's' ? ['e', 'o'] : ['n', 's'];
        const moved = side.some((sd) => !w.eventAt(other.x + DIRS[sd][0], other.y + DIRS[sd][1]) && w.tryMove(other, sd));
        if (!moved) {
          const ox = other.x, oy = other.y;
          other.x = p.x; other.y = p.y; other.face(OPPOSITE[d]);
          p.x = ox; p.y = oy;
          this.moveFollower(ox - dx, oy - dy);
          this.onPlayerArrive();
        }
        other.data.wait = 2.5;
      } else this.bump();
      return;
    }
    this.pushTime = 0;
    const fromX = p.x, fromY = p.y;
    if (w.tryMove(p, d)) {
      audio.sfx('paso');
      this.moveFollower(fromX, fromY);
    } else if (ev?.t === 'puerta') {
      this.usePortal(ev);
    } else this.bump();
  }

  private bump() {
    if (this.bumpCd > 0) return;
    this.bumpCd = 0.35;
    audio.sfx('choque');
  }

  private moveFollower(tx: number, ty: number) {
    const f = this.follower;
    if (!f || f.moving) return;
    const dx = tx - f.x, dy = ty - f.y;
    if (Math.abs(dx) + Math.abs(dy) === 1) {
      const d: Dir = dx > 0 ? 'e' : dx < 0 ? 'o' : dy > 0 ? 's' : 'n';
      f.startMove(d);
    } else if (dx || dy) {
      f.x = tx; f.y = ty; f.moving = false;
    }
  }

  private onPlayerArrive() {
    const w = this.world!;
    const p = w.player;
    const ev = w.eventAt(p.x, p.y);
    if (ev && (ev.t === 'salida' || ev.t === 'puerta')) { this.usePortal(ev); return; }
    if (ev?.t === 'objeto' && !w.opened.has(ev.id)) this.pickUp(ev);
    if (this.saveTimer > 20) { this.saveTimer = 0; this.persist(); }
  }

  private onAction(a: string) {
    if (a === 'menu' || a === 'cancelar') { if (a === 'menu') this.hooks.onMenu(); return; }
    if (a === 'mapa') return this.hooks.onMap();
    if (a === 'diario') return this.hooks.onJournal();
    if (a === 'inventario') return this.hooks.onInventory();
    if (a !== 'accion' || !this.world) return;
    const w = this.world;
    const p = w.player;
    if (p.moving) return;
    const [dx, dy] = DIRS[p.dir];
    const tx = p.x + dx, ty = p.y + dy;
    const actor = w.actorAt(tx, ty, p) ?? w.actors.find((o) => o !== p && o.visible && o.data.kind && o.x === tx && o.y === ty);
    if (actor) {
      if (actor.data.kind === 'pnj') return void this.talk(actor);
      if (actor.data.kind === 'criatura') return void this.engage(actor, true);
      if (actor.data.kind === 'companero') return void this.talkCompanion();
    }
    const ev = w.eventAt(tx, ty) ?? w.eventAt(p.x, p.y);
    if (!ev) return;
    if (ev.t === 'puerta' || ev.t === 'salida') return void this.usePortal(ev);
    if (ev.t === 'cofre') return void this.openChest(ev);
    if (ev.t === 'objeto') return void this.pickUp(ev);
    if (ev.t === 'cartel') return void dialog([{ texto: ev.texto ?? ev.nombre ?? '' }]);
  }

  // ------------------------------------------------------------------ interacción

  async usePortal(ev: SceneEvent) {
    if (this.busy || !ev.a) return;
    const s = this.save;
    if (ev.req && !s.banderas[ev.req] && !(s.inventario[ev.req] > 0)) {
      this.world!.player.face(this.world!.player.dir);
      await dialog([{ texto: ev.reqTexto ?? 'Está cerrado.' }]);
      return;
    }
    if (!hasScene(ev.a)) {
      this.busy = true;
      await dialog([{ texto: `El camino hacia ${db.mundo.zonas[ev.a]?.nombre ?? ev.a} todavía no está trazado.` }]);
      const p = this.world!.player;
      const back = OPPOSITE[p.dir];
      if (this.world!.canEnter(p, p.x + DIRS[back][0], p.y + DIRS[back][1])) p.startMove(back);
      this.busy = false;
      return;
    }
    this.busy = true;
    if (ev.t === 'puerta') {
      audio.sfx('puerta');
      this.world!.anim.set(ev.id, 0);
      await this.wait(this.reduced ? 80 : 260);
    }
    this.fadeTarget = 1;
    await this.wait(this.reduced ? 90 : 230);
    const ok = await this.enterScene(ev.a, ev.p ?? null);
    if (!ok) this.fadeTarget = 0;
    this.busy = false;
  }

  private wait(ms: number) { return new Promise((r) => setTimeout(r, ms)); }

  private async openChest(ev: SceneEvent) {
    const w = this.world!;
    if (w.opened.has(ev.id)) { await dialog([{ texto: 'El cofre está vacío.' }]); return; }
    this.busy = true;
    w.opened.add(ev.id);
    w.anim.set(ev.id, 0);
    audio.sfx('cofre');
    this.save.banderas[ev.id] = true;
    await this.wait(300);
    this.give(ev.item!, ev.n ?? 1);
    this.busy = false;
    await dialog([{ texto: `Dentro hay ${ITEMS[ev.item!]?.icono ?? ''} ${ITEMS[ev.item!]?.nombre ?? ev.item} ×${ev.n ?? 1}.` }]);
    this.persist();
  }

  private pickUp(ev: SceneEvent) {
    const w = this.world!;
    if (w.opened.has(ev.id)) return;
    w.opened.add(ev.id);
    this.save.banderas[ev.id] = true;
    this.give(ev.item!, ev.n ?? 1);
    audio.sfx('objeto');
    toast(`Recoges: ${ITEMS[ev.item!]?.icono ?? ''} ${ITEMS[ev.item!]?.nombre ?? ev.item}`);
    w.events.delete(ev.y * w.data.w + ev.x);
    this.persist();
  }

  give(item: string, n = 1) {
    this.save.inventario[item] = (this.save.inventario[item] ?? 0) + n;
    this.hooks.onHud();
  }

  private async talk(npc: Actor) {
    const p = this.world!.player;
    npc.face(OPPOSITE[p.dir]);
    npc.data.wait = 3;
    this.busy = true;
    const quests = questsForNpc(this, npc.sprite);
    if (quests.length) {
      await questTalk(this, npc, quests);
    } else {
      const lines = AMBIENT[this.world!.data.zona] ?? ['Buen día.'];
      const k = Math.floor(Math.random() * lines.length);
      await dialog([{ nombre: npc.data.nombre, texto: lines[k], sprite: npc.sprite }]);
    }
    this.busy = false;
    this.hooks.onHud();
  }

  private async talkCompanion() {
    const c = this.save.activo ? COMPANIONS[this.save.activo] : null;
    if (!c) return;
    this.busy = true;
    await dialog([{ nombre: c.nombre, texto: `Aquí estoy. Si hay problemas, cuenta con «${c.habilidad}».`, sprite: c.sprite }]);
    this.busy = false;
  }

  private async engage(cr: Actor, byPlayer: boolean) {
    if (this.busy || cr.data.engaged) return;
    const key = cr.data.key as string;
    const def = CREATURES[key];
    if (def.clase === 'animal' && byPlayer) {
      this.busy = true;
      const yes = await confirmar(`${def.nombre}. ${def.desc} ¿Te acercas?`, 'Acercarse', 'Dejarlo');
      this.busy = false;
      if (!yes) return;
    }
    cr.data.engaged = true;
    this.busy = true;
    audio.sfx('encuentro');
    audio.play('encuentro');
    this.flash = this.reduced ? 0 : 1;
    await this.wait(this.reduced ? 50 : 550);
    const res = await runEncounter(this.save, key, { reduced: this.reduced, bioma: this.world?.data.bioma ?? db.mundo.zonas[this.world!.data.zona]?.bioma, playerSprite: 'protagonista' });
    const zone = db.mundo.zonas[this.world!.data.zona];
    audio.play(this.world!.data.musica ?? zone?.musica ?? 'comarca');
    const msgs: Line[] = [];
    if (res === 'desfallece') {
      await this.faint();
      return;
    }
    if (res === 'vencido' || res === 'vinculo' || res === 'retirada') {
      cr.visible = false;
      cr.solid = false;
      const lvl = gainExp(this.save, res === 'retirada' ? Math.ceil(def.exp / 2) : def.exp);
      if (lvl) msgs.push({ texto: lvl });
      if (cr.data.jefe) this.save.banderas['jefe-' + key] = true;
      if (res === 'vencido') this.save.banderas['vencido-' + key] = true;
      onQuestEvent(this, res === 'vinculo' ? { tipo: 'vinculo', criatura: key } : { tipo: 'vencer', criatura: key });
    } else {
      // huida: la criatura se aparta y tarda en volver a acercarse
      cr.data.engaged = false;
      cr.data.cooldown = 6;
    }
    this.busy = false;
    if (msgs.length) await dialog(msgs);
    this.persist();
    this.hooks.onHud();
  }

  private async faint() {
    const s = this.save;
    this.fadeTarget = 1;
    await this.wait(400);
    s.animo = s.animoMax;
    const d = s.descanso;
    await this.enterScene(d.escena, null, 's', [d.x, d.y]);
    this.busy = true;
    await dialog([{ texto: `${s.nombre} despierta en ${this.world?.data.nombre ?? 'un lugar seguro'}, descansado/a y con el Ánimo recuperado.` }]);
    this.busy = false;
  }

  // ------------------------------------------------------------------ PNJ y criaturas

  private updateActors(dt: number) {
    const w = this.world!;
    const p = w.player;
    for (const a of w.actors) {
      if (a === p || !a.visible || a.moving) continue;
      const k = a.data.kind;
      if (k === 'companero') {
        if (!p.moving && Math.abs(a.x - p.x) + Math.abs(a.y - p.y) > 2) { a.x = p.x; a.y = p.y; }
        if (!p.moving && a.x === p.x && a.y === p.y) {
          const [fx, fy] = w.freeNear(p.x, p.y, false);
          a.x = fx; a.y = fy;
        }
        if (!p.moving) a.face(p.dir);
        continue;
      }
      if (k !== 'pnj' && k !== 'criatura') continue;
      a.data.wait -= dt;
      a.data.cooldown = Math.max(0, (a.data.cooldown ?? 0) - dt);
      if (k === 'criatura') {
        const def = CREATURES[a.data.key];
        const dist = Math.abs(a.x - p.x) + Math.abs(a.y - p.y);
        const hostile = def.clase !== 'animal';
        if (hostile && !a.data.jefe && dist <= 5 && !this.busy && a.data.cooldown <= 0 && modalCount() === 0) {
          if (dist === 1 && !p.moving) { a.face(this.dirTo(a, p)); this.engage(a, false); continue; }
          if (a.data.wait <= 0) {
            a.data.wait = 0.25;
            const d = this.dirTo(a, p);
            if (!w.tryMove(a, d)) {
              const alt: Dir = d === 'n' || d === 's' ? (p.x > a.x ? 'e' : 'o') : p.y > a.y ? 's' : 'n';
              w.tryMove(a, alt);
            }
          }
          continue;
        }
        if (a.data.jefe) { if (a.data.wait <= 0) { a.data.wait = 2; a.face(this.dirTo(a, p)); } continue; }
      }
      if (a.data.wait > 0) continue;
      a.data.wait = 1.2 + Math.random() * 2.8;
      const dirs: Dir[] = ['n', 's', 'e', 'o'];
      const d = dirs[Math.floor(Math.random() * 4)];
      const [dx, dy] = DIRS[d];
      const nx = a.x + dx, ny = a.y + dy;
      const [hx, hy] = a.data.home;
      const area = a.data.area as [number, number, number, number] | undefined;
      const inArea = area ? nx >= area[0] && nx <= area[2] && ny >= area[1] && ny <= area[3] : Math.abs(nx - hx) + Math.abs(ny - hy) <= a.data.radius;
      if (!inArea || w.eventAt(nx, ny)) { a.face(d); continue; }
      if (nx === p.x && ny === p.y) continue;
      w.tryMove(a, d);
    }
  }

  private dirTo(a: Actor, b: Actor): Dir {
    const dx = b.x - a.x, dy = b.y - a.y;
    if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? 'e' : 'o';
    return dy > 0 ? 's' : 'n';
  }

  // ------------------------------------------------------------------ dibujo

  private render() {
    const ctx = this.ctx;
    if (!this.world || !this.running) {
      ctx.fillStyle = '#0b0a0d';
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);
      return;
    }
    this.world.draw(ctx, this.reduced);
    if (this.world.data.tipo === 'interior') {
      // viñeta suave en interiores
      const g = ctx.createRadialGradient(VIEW_W / 2, VIEW_H / 2, VIEW_H * 0.4, VIEW_W / 2, VIEW_H / 2, VIEW_W * 0.75);
      g.addColorStop(0, 'rgba(0,0,0,0)');
      g.addColorStop(1, 'rgba(0,0,0,0.35)');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);
    }
    if (this.flash > 0) {
      // transición de encuentro: franjas que se cierran
      const k = 1 - this.flash;
      ctx.fillStyle = '#000';
      const bands = 8;
      for (let i = 0; i < bands; i++) {
        const bw = VIEW_W * Math.min(1, k * 1.6);
        const y = (i * VIEW_H) / bands;
        if (i % 2) ctx.fillRect(VIEW_W - bw, y, bw, VIEW_H / bands + 1);
        else ctx.fillRect(0, y, bw, VIEW_H / bands + 1);
      }
      if (this.flash > 0.85) { ctx.fillStyle = 'rgba(255,255,255,0.6)'; ctx.fillRect(0, 0, VIEW_W, VIEW_H); }
    }
    if (this.fade > 0.001) {
      ctx.fillStyle = `rgba(8,6,10,${this.fade.toFixed(3)})`;
      ctx.fillRect(0, 0, VIEW_W, VIEW_H);
    }
  }

  /** Coordenada de casilla del jugador (para pruebas automáticas). */
  debugState() {
    const w = this.world;
    if (!w) return null;
    return { escena: w.data.id, x: w.player.x, y: w.player.y, dir: w.player.dir, moving: w.player.moving, busy: this.busy, modales: modalCount(), tile: TILE };
  }
}
