import { audio } from '../engine/audio';
import { getImage } from '../engine/assets';
import { CELL } from '../engine/actor';
import { closeModal, h, navigate, openModal, type Modal } from '../ui/ui';
import { COMPANIONS, CREATURES, ITEMS, type CreatureDef } from './content';
import type { SaveData } from './state';

export type EncounterResult = 'vencido' | 'vinculo' | 'retirada' | 'huida' | 'desfallece';

const rnd = (n: number) => Math.floor(Math.random() * (n + 1));

export function playerStats(s: SaveData) {
  let valor = s.valor, temple = s.temple;
  for (const [k, n] of Object.entries(s.inventario)) {
    const it = ITEMS[k];
    if (!it || n <= 0 || it.tipo !== 'equipo') continue;
    valor += it.valor ?? 0;
    temple += it.temple ?? 0;
  }
  return { valor, temple };
}

/** Experiencia y subida de nivel. Devuelve texto si se sube de nivel. */
export function gainExp(s: SaveData, n: number): string | null {
  s.exp += n;
  let msg: string | null = null;
  while (s.exp >= s.nivel * 25) {
    s.exp -= s.nivel * 25;
    s.nivel++;
    s.animoMax += 4;
    s.valor += 1;
    s.temple += 1;
    s.animo = s.animoMax;
    msg = `¡${s.nombre} llega a nivel ${s.nivel}! Ánimo ${s.animoMax}, Valor ${s.valor}, Temple ${s.temple}.`;
  }
  return msg;
}

function spriteCanvas(sprite: string, row: number, cls: string) {
  const c = h('canvas', { width: CELL, height: CELL, class: cls, 'aria-hidden': 'true' }) as HTMLCanvasElement;
  const ctx = c.getContext('2d')!;
  let f = 0;
  const draw = () => {
    const img = getImage('sprites/' + sprite + '.png');
    ctx.clearRect(0, 0, CELL, CELL);
    if (img) ctx.drawImage(img, (f % 2 ? 4 : 1) * CELL, row * CELL, CELL, CELL, 0, 0, CELL, CELL);
  };
  draw();
  const t = window.setInterval(() => { f++; draw(); }, 700);
  (c as any)._stop = () => clearInterval(t);
  return c;
}

/**
 * Encuentro por turnos con reglas propias:
 * Plantar cara (daño), Serenar y Ofrecer (confianza, sólo animales), Mochila (curar),
 * Ayuda del compañero (una vez) y Escabullirse.
 */
export function runEncounter(s: SaveData, key: string, opts: { reduced: boolean; bioma?: string; playerSprite: string }): Promise<EncounterResult> {
  const c: CreatureDef = CREATURES[key];
  return new Promise((resolve) => {
    let hp = c.animo, trust = 0, helpUsed = false, lightUsed = false, busy = false, extraTemple = 0;
    const isAnimal = c.clase === 'animal';
    const { valor } = playerStats(s);
    const temple = () => playerStats(s).temple + extraTemple;
    if (!s.cuaderno[key]) s.cuaderno[key] = 'visto';

    const bar = (cls: string, label: string) => {
      const fill = h('i');
      const txt = h('span');
      const el = h('div', { class: 'barra ' + cls, role: 'meter', 'aria-label': label, 'aria-valuemin': 0 }, h('b', {}, label), h('div', { class: 'pista' }, fill), txt);
      return { el, set(v: number, max: number) { fill.style.width = Math.max(0, Math.min(100, (v / max) * 100)) + '%'; txt.textContent = `${Math.max(0, Math.round(v))}/${max}`; el.setAttribute('aria-valuenow', String(Math.max(0, Math.round(v)))); el.setAttribute('aria-valuemax', String(max)); } };
    };
    const hpBar = bar('vida', 'Ánimo');
    const trustBar = bar('confianza', 'Confianza');
    const meBar = bar('vida', 'Ánimo');
    const log = h('p', { class: 'enc-log', 'aria-live': 'polite' });
    const acts = h('div', { class: 'enc-acciones' });
    const sub = h('div', { class: 'enc-sub', hidden: true });
    const foe = spriteCanvas(c.sprite, 0, 'enc-criatura' + (c.clase === 'jefe' ? ' jefe' : ''));
    const me = spriteCanvas(opts.playerSprite, 3, 'enc-heroe');
    const clsTxt = c.clase === 'animal' ? (c.temperamento === 'manso' ? 'Animal manso' : c.temperamento === 'esquivo' ? 'Animal esquivo' : 'Animal fiero') : c.clase === 'jefe' ? 'Gran Sombra' : 'Sombra';
    const root = h('section', { class: 'encuentro bioma-' + (opts.bioma ?? 'comarca'), role: 'dialog', 'aria-label': 'Encuentro con ' + c.nombre },
      h('div', { class: 'enc-escena' },
        h('div', { class: 'enc-ficha enemigo' }, h('strong', {}, c.nombre), h('small', {}, clsTxt), hpBar.el, isAnimal ? trustBar.el : ''),
        h('div', { class: 'enc-suelo enemigo' }, foe),
        h('div', { class: 'enc-suelo heroe' }, me),
        h('div', { class: 'enc-ficha heroe' }, h('strong', {}, s.nombre), h('small', {}, `Nivel ${s.nivel} · Valor ${valor} · Temple ${temple()}`), meBar.el),
      ),
      h('div', { class: 'enc-panel' }, log, acts, sub),
    );
    const refresh = () => {
      hpBar.set(hp, c.animo);
      trustBar.set(trust, 100);
      meBar.set(s.animo, s.animoMax);
    };
    const say = (t: string) => { log.textContent = t; };
    const shake = (el: HTMLElement) => { if (opts.reduced) return; el.classList.remove('golpeado'); void el.offsetWidth; el.classList.add('golpeado'); };
    const end = (r: EncounterResult, msg: string) => {
      busy = true;
      say(msg);
      acts.innerHTML = '';
      sub.hidden = true;
      acts.append(h('button', { class: 'boton', 'data-nav': true, onclick: () => { (foe as any)._stop(); (me as any)._stop(); closeModal(modal); resolve(r); } }, 'Continuar'));
      acts.querySelector<HTMLElement>('button')?.focus();
    };
    const lose = () => end('desfallece', `${s.nombre} desfallece... Todo se vuelve gris.`);

    const creatureTurn = (skip = false) => {
      if (skip) { say(`${c.nombre} pierde el turno.`); return afterTurn(); }
      if (isAnimal && trust >= 60) { say(`${c.nombre} te observa con curiosidad. No ataca.`); return afterTurn(); }
      if (isAnimal && c.temperamento === 'manso' && Math.random() < 0.6) { say(`${c.nombre} se aparta y resopla.`); return afterTurn(); }
      const dmg = Math.max(1, c.fiereza + rnd(3) - Math.floor(temple() / 2));
      s.animo -= dmg;
      audio.sfx('golpe');
      shake(me);
      say(`${c.nombre} embiste: −${dmg} de Ánimo.`);
      refresh();
      if (s.animo <= 0) { s.animo = 0; refresh(); setTimeout(lose, 700); return; }
      afterTurn();
    };
    const afterTurn = () => { busy = false; buildActions(); };
    const later = (fn: () => void) => { busy = true; setTimeout(fn, opts.reduced ? 250 : 750); };

    const checkEnd = (): boolean => {
      if (isAnimal && trust >= 100) {
        s.cuaderno[key] = 'vinculo';
        s.afinidad[key] = (s.afinidad[key] ?? 0) + 1;
        audio.sfx('vinculo');
        end('vinculo', `¡Vínculo! ${c.nombre} confía en ti y queda anotado en tu cuaderno.`);
        return true;
      }
      if (hp <= 0) {
        if (isAnimal) { end('retirada', `${c.nombre} se retira, cansado.`); return true; }
        if (s.cuaderno[key] !== 'vinculo') s.cuaderno[key] = 'vencido';
        end('vencido', c.clase === 'jefe' ? `¡${c.nombre} retrocede hacia la oscuridad y desaparece!` : `${c.nombre} huye y se desvanece.`);
        return true;
      }
      return false;
    };

    const hit = (dmg: number, txt: string) => {
      hp -= dmg;
      audio.sfx('golpe');
      shake(foe);
      say(txt);
      refresh();
    };

    const doFace = () => {
      const dmg = Math.max(1, valor + rnd(4) - Math.floor(c.temple / 2));
      hit(dmg, `Plantas cara: −${dmg} de Ánimo a ${c.nombre}.`);
      if (isAnimal) trust = Math.max(0, trust - 15);
      refresh();
      if (!checkEnd()) later(() => creatureTurn());
    };
    const doCalm = () => {
      if (!isAnimal) { say(`${c.nombre} no escucha palabras amables. Es una Sombra.`); return later(() => creatureTurn()); }
      const g = (c.temperamento === 'manso' ? 30 : c.temperamento === 'esquivo' ? 20 : 10) + rnd(10);
      trust += g;
      audio.sfx('cura');
      say(`Hablas en voz baja y sin prisa: +${g} de confianza.`);
      refresh();
      if (!checkEnd()) later(() => creatureTurn());
    };
    const doOffer = (item: string) => {
      const it = ITEMS[item];
      s.inventario[item]--;
      if (s.inventario[item] <= 0) delete s.inventario[item];
      const g = (it.ofrenda ?? 0) * (c.gusta === item ? 2 : 1);
      trust += g;
      audio.sfx('vinculo');
      say(c.gusta === item ? `¡A ${c.nombre} le encanta! +${g} de confianza.` : `Ofreces ${it.nombre.toLowerCase()}: +${g} de confianza.`);
      refresh();
      if (!checkEnd()) later(() => creatureTurn());
    };
    const doLight = () => {
      lightUsed = true;
      if (isAnimal) { trust += 25; say('La luz serena a la criatura: +25 de confianza.'); refresh(); if (!checkEnd()) later(() => creatureTurn()); return; }
      hit(18, `Alzas el frasco: la luz quema a ${c.nombre} (−18).`);
      if (!checkEnd()) later(() => creatureTurn(c.clase !== 'jefe'));
    };
    const doHeal = (item: string) => {
      const it = ITEMS[item];
      s.inventario[item]--;
      if (s.inventario[item] <= 0) delete s.inventario[item];
      const before = s.animo;
      s.animo = Math.min(s.animoMax, s.animo + (it.cura ?? 0));
      audio.sfx('cura');
      say(`Tomas ${it.nombre.toLowerCase()}: +${s.animo - before} de Ánimo.`);
      refresh();
      later(() => creatureTurn());
    };
    const doHelp = () => {
      const comp = s.activo ? COMPANIONS[s.activo] : null;
      if (!comp) return;
      helpUsed = true;
      let skip = false;
      switch (comp.efecto) {
        case 'cura': s.animo = Math.min(s.animoMax, s.animo + 10); audio.sfx('cura'); say(`${comp.nombre}: «${comp.habilidad}». +10 de Ánimo.`); break;
        case 'distrae': skip = true; say(`${comp.nombre}: «${comp.habilidad}». ${c.nombre} se queda desconcertado.`); break;
        case 'calma': if (isAnimal) { trust += 20; say(`${comp.nombre}: «${comp.habilidad}». +20 de confianza.`); } else { skip = true; say(`${comp.nombre} distrae a la Sombra con su charla.`); } break;
        case 'luz': if (isAnimal) { trust += 25; say(`${comp.nombre} calma a la criatura con una luz suave. +25 de confianza.`); } else hit(20, `${comp.nombre}: «${comp.habilidad}». −20 a ${c.nombre}.`); break;
        case 'golpe': {
          let d = 10;
          if (s.activo === 'aragorn' && !isAnimal) d = 14;
          if (s.activo === 'bardo' && c.clase === 'jefe') d = 22;
          if (s.activo === 'eowyn') extraTemple = 2;
          if (isAnimal) { d = Math.round(d / 2); trust = Math.max(0, trust - 10); }
          hit(d, `${comp.nombre}: «${comp.habilidad}». −${d} a ${c.nombre}.`);
        }
      }
      refresh();
      if (!checkEnd()) later(() => creatureTurn(skip));
    };
    const doFlee = () => {
      const hasCape = (s.inventario.capa ?? 0) > 0;
      const p = c.clase === 'jefe' ? (hasCape ? 0.6 : 0.3) : hasCape ? 1 : isAnimal ? 0.8 : 0.55;
      if (Math.random() < p) { audio.sfx('paso'); end('huida', 'Te escabulles sin hacer ruido.'); return; }
      say('¡No logras escabullirte!');
      later(() => creatureTurn());
    };

    const showSub = (title: string, entries: [string, string, () => void][]) => {
      sub.innerHTML = '';
      sub.hidden = false;
      acts.hidden = true;
      sub.append(h('p', { class: 'enc-sub-titulo' }, title));
      if (!entries.length) sub.append(h('p', {}, 'No llevas nada que sirva.'));
      for (const [label, extra, fn] of entries) sub.append(h('button', { class: 'boton', 'data-nav': true, onclick: () => { if (busy) return; sub.hidden = true; acts.hidden = false; fn(); } }, label, h('small', {}, extra)));
      sub.append(h('button', { class: 'boton secundario', 'data-nav': true, onclick: () => { sub.hidden = true; acts.hidden = false; buildActions(); } }, 'Volver'));
      sub.querySelector<HTMLElement>('button')?.focus();
    };

    const buildActions = () => {
      acts.innerHTML = '';
      const comp = s.activo ? COMPANIONS[s.activo] : null;
      const offers = Object.keys(s.inventario).filter((k) => (ITEMS[k]?.ofrenda ?? 0) > 0 && s.inventario[k] > 0);
      const heals = Object.keys(s.inventario).filter((k) => ITEMS[k]?.tipo === 'cura' && s.inventario[k] > 0);
      const btn = (label: string, hint: string, fn: () => void, dis = false) =>
        h('button', { class: 'boton', 'data-nav': true, disabled: dis, onclick: () => { if (!busy) { audio.sfx('ok'); fn(); } } }, label, h('small', {}, hint));
      acts.append(
        btn('Plantar cara', 'Daño según tu Valor', doFace),
        btn('Serenar', isAnimal ? 'Gana confianza' : 'Las Sombras no escuchan', doCalm),
        btn('Ofrecer', isAnimal ? 'Comida o regalo' : 'Luz o regalo', () => showSub('¿Qué ofreces?', [
          ...((s.inventario.frasco ?? 0) > 0 && !lightUsed ? [['Frasco de luz', isAnimal ? 'Calma' : 'Quema a las Sombras', doLight] as [string, string, () => void]] : []),
          ...(isAnimal ? offers.map((k) => [`${ITEMS[k].icono} ${ITEMS[k].nombre} ×${s.inventario[k]}`, c.gusta === k ? '¡Su favorito!' : `+${ITEMS[k].ofrenda}`, () => doOffer(k)] as [string, string, () => void]) : []),
        ])),
        btn('Mochila', 'Recuperar Ánimo', () => showSub('¿Qué tomas?', heals.map((k) => [`${ITEMS[k].icono} ${ITEMS[k].nombre} ×${s.inventario[k]}`, `+${Math.min(ITEMS[k].cura ?? 0, 99)}`, () => doHeal(k)]))),
        btn(comp ? `Ayuda: ${comp.nombre}` : 'Ayuda', comp ? (helpUsed ? 'Ya ayudó' : comp.habilidad) : 'Sin compañía', doHelp, !comp || helpUsed),
        btn('Escabullirse', (s.inventario.capa ?? 0) > 0 ? 'Con capa élfica' : 'Puede fallar', doFlee),
      );
      requestAnimationFrame(() => acts.querySelector<HTMLElement>('button:not([disabled])')?.focus());
    };

    const modal: Modal = {
      el: root,
      onInput(e) {
        if (e === 'cancelar' && !sub.hidden) { sub.hidden = true; acts.hidden = false; buildActions(); return; }
        navigate(root, e, { cols: 2 });
      },
    };
    openModal(modal);
    refresh();
    say(c.clase === 'jefe' ? `¡${c.nombre} te cierra el paso! ${c.desc}` : isAnimal ? `Un ${c.nombre.toLowerCase()} te sale al paso. ${c.desc}` : `¡Una Sombra! ${c.nombre}. ${c.desc}`);
    buildActions();
  });
}
