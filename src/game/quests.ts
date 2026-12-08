import type { Actor } from '../engine/actor';
import { audio } from '../engine/audio';
import { dialog, toast, type Line } from '../ui/ui';
import { COMPANIONS, CREATURES, ITEMS, QUESTS, type Quest } from './content';
import { db } from './data';
import { gainExp } from './encounter';
import type { Game } from './game';

/** Encargos que atiende este PNJ: los que da y las entregas que recibe. */
export function questsForNpc(g: Game, sprite: string): Quest[] {
  return QUESTS.filter((q) => (q.da === sprite && (q.escena ?? q.zona) === g.world?.data.id) ||
    (q.objetivo.tipo === 'entregar' && q.objetivo.a === sprite));
}

export function questDone(g: Game, q: Quest): boolean {
  const s = g.save;
  const st = s.misiones[q.id];
  if (!st || st.estado !== 'activa') return false;
  const o = q.objetivo;
  switch (o.tipo) {
    case 'objeto': return (s.inventario[o.item] ?? 0) >= o.n;
    case 'entregar': return (s.inventario[o.item] ?? 0) > 0;
    default: return st.paso >= 1;
  }
}

/** Objetivo cumplido por un suceso del mundo (vencer, vínculo, visitar). */
export function onQuestEvent(g: Game, e: { tipo: 'vencer' | 'vinculo'; criatura: string } | { tipo: 'visitar'; escena: string }) {
  const s = g.save;
  for (const q of QUESTS) {
    const st = s.misiones[q.id];
    if (!st || st.estado !== 'activa' || st.paso >= 1) continue;
    const o = q.objetivo;
    if (o.tipo !== e.tipo) continue;
    if ((o.tipo === 'vencer' || o.tipo === 'vinculo') && 'criatura' in e && o.criatura === e.criatura) st.paso = 1;
    if (o.tipo === 'visitar' && 'escena' in e && o.escena === e.escena) st.paso = 1;
    if (st.paso >= 1) {
      audio.sfx('mision');
      toast(`Objetivo cumplido: vuelve con ${q.daNombre}.`, 3500);
    }
  }
}

function reward(g: Game, q: Quest): Line[] {
  const s = g.save;
  const out: Line[] = [];
  s.misiones[q.id] = { estado: 'hecha', paso: 2 };
  s.banderas['sello-' + q.zona] = true;
  audio.sfx('mision');
  const p = q.premio;
  if (p.item) {
    g.give(p.item, p.n ?? 1);
    out.push({ texto: `Recibes ${ITEMS[p.item].icono} ${ITEMS[p.item].nombre}${(p.n ?? 1) > 1 ? ' ×' + p.n : ''}.` });
  }
  if (p.companero && !s.companeros.includes(p.companero)) {
    s.companeros.push(p.companero);
    const c = COMPANIONS[p.companero];
    if (!s.activo) s.activo = p.companero;
    out.push({ texto: `${c.nombre} se une a tu compañía. Habilidad: ${c.habilidad} (${c.desc}).` + (s.activo === p.companero ? ' Te acompaña a partir de ahora.' : ' Puedes elegirle en el menú Compañía.') });
    if (p.companero === 'merry' && !s.companeros.includes('pippin')) {
      s.companeros.push('pippin');
      out.push({ texto: 'Pippin también se apunta. «¿Dónde se come por aquí?»' });
    }
  }
  const lvl = gainExp(s, p.exp);
  out.push({ texto: `Sello de ${db.mundo.zonas[q.zona]?.nombre ?? q.zona} añadido a tu crónica. +${p.exp} de experiencia.` });
  if (lvl) out.push({ texto: lvl });
  return out;
}

export async function questTalk(g: Game, npc: Actor, quests: Quest[]) {
  const s = g.save;
  const name = npc.data.nombre as string;
  const say = (t: string): Line => ({ nombre: name, texto: t, sprite: npc.sprite });
  // entregas que recibe este PNJ
  for (const q of quests) {
    if (q.objetivo.tipo === 'entregar' && q.objetivo.a === npc.sprite) {
      const st = s.misiones[q.id];
      if (st?.estado === 'activa' && (s.inventario[q.objetivo.item] ?? 0) > 0) {
        s.inventario[q.objetivo.item]--;
        if (s.inventario[q.objetivo.item] <= 0) delete s.inventario[q.objetivo.item];
        await dialog([say(q.gracias), ...reward(g, q)]);
        g.persist();
        return;
      }
    }
  }
  for (const q of quests) {
    if (q.da !== npc.sprite) continue;
    const st = s.misiones[q.id];
    if (!st) {
      const pick = await dialog([say(q.pedir)], ['Acepto el encargo', 'Ahora no']);
      if (pick !== 0) { await dialog([say('Como quieras. Aquí estaré.')]); return; }
      s.misiones[q.id] = { estado: 'activa', paso: 0 };
      if (q.objetivo.tipo === 'entregar') g.give(q.objetivo.item, 1);
      audio.sfx('ok');
      const extra: Line[] = [{ texto: `Nuevo encargo en el diario: «${q.titulo}».` }];
      if (q.objetivo.tipo === 'entregar') extra.unshift({ texto: `Recibes ${ITEMS[q.objetivo.item].icono} ${ITEMS[q.objetivo.item].nombre}.` });
      await dialog(extra);
      g.persist();
      return;
    }
    if (st.estado === 'activa') {
      if (q.objetivo.tipo !== 'entregar' && questDone(g, q)) {
        if (q.objetivo.tipo === 'objeto') {
          s.inventario[q.objetivo.item] -= q.objetivo.n;
          if (s.inventario[q.objetivo.item] <= 0) delete s.inventario[q.objetivo.item];
        }
        await dialog([say(q.gracias), ...reward(g, q)]);
        g.persist();
        return;
      }
      await dialog([say(q.recordar)]);
      return;
    }
  }
  // todo hecho: charla de agradecimiento
  const done = quests.find((q) => q.da === npc.sprite && s.misiones[q.id]?.estado === 'hecha');
  await dialog([say(done ? `Gracias otra vez por lo de «${done.titulo.toLowerCase()}». Buen camino.` : 'Buen día.')]);
}

export function questObjectiveText(q: Quest): string {
  const o = q.objetivo;
  switch (o.tipo) {
    case 'objeto': return `Reúne ${o.n} × ${ITEMS[o.item].nombre}.`;
    case 'entregar': return `Entrega ${ITEMS[o.item].nombre} en ${db.mundo.zonas[o.zona]?.nombre ?? o.zona}.`;
    case 'vinculo': return `Gánate la confianza de: ${CREATURES[o.criatura].nombre}.`;
    case 'vencer': return `Planta cara a: ${CREATURES[o.criatura].nombre}.`;
    case 'visitar': return `Visita ${db.escenas[o.escena]?.nombre ?? o.escena}.`;
  }
}
