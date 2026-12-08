import { audio } from '../engine/audio';
import { url } from '../engine/assets';
import { COMPANIONS, CREATURES, ITEMS, QUESTS } from '../game/content';
import { db } from '../game/data';
import { playerStats } from '../game/encounter';
import type { Game } from '../game/game';
import { questDone, questObjectiveText } from '../game/quests';
import { deleteSlot, exportSave, importSave, readSlot, saveSettings, SLOTS, writeSlot, type Settings } from '../game/state';
import { closeModal, confirmar, dialog, h, navigate, openModal, setFastText, toast, type Modal } from './ui';

export type Tab = 'mochila' | 'diario' | 'compania' | 'cuaderno' | 'mapa' | 'ajustes' | 'partida';
const TABS: [Tab, string][] = [
  ['mochila', 'Mochila'], ['diario', 'Diario'], ['compania', 'Compañía'], ['cuaderno', 'Cuaderno'],
  ['mapa', 'Mapa del viaje'], ['ajustes', 'Ajustes'], ['partida', 'Partida'],
];

export interface MenuCtx {
  game: Game;
  applySettings(s: Settings): void;
  toTitle(): void;
  onImported(slot: number): void;
}

export function fmtTime(sec: number) {
  const m = Math.floor(sec / 60);
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} min`;
}

export function openMenu(ctx: MenuCtx, tab: Tab = 'mochila') {
  const g = ctx.game;
  const s = g.save;
  let current = tab;
  const tabsEl = h('nav', { class: 'menu-pestanas', role: 'tablist', 'aria-label': 'Menú' });
  const body = h('div', { class: 'menu-cuerpo', role: 'tabpanel' });
  const head = h('header', { class: 'menu-cabecera' },
    h('div', {}, h('strong', {}, s.nombre), h('small', {}, `Nivel ${s.nivel} · Ánimo ${s.animo}/${s.animoMax} · ${fmtTime(s.segundos)}`)),
    h('button', { class: 'boton cerrar', 'aria-label': 'Cerrar menú', onclick: () => closeModal(modal) }, '✕'));
  const root = h('section', { class: 'menu', role: 'dialog', 'aria-label': 'Menú de pausa' }, head, tabsEl, body);

  const render = () => {
    tabsEl.innerHTML = '';
    for (const [k, label] of TABS) {
      tabsEl.append(h('button', { class: 'pestana' + (k === current ? ' activo' : ''), role: 'tab', 'aria-selected': k === current ? 'true' : 'false', 'data-nav': true, onclick: () => { current = k; audio.sfx('cursor'); render(); } }, label));
    }
    body.innerHTML = '';
    body.append(...PANELS[current](ctx, render));
    (tabsEl.querySelector('.activo') as HTMLElement)?.focus();
  };
  const modal: Modal = {
    el: root,
    onInput(e) {
      if (e === 'cancelar' || e === 'menu') { closeModal(modal); return; }
      navigate(root, e, {
        onLeftRight: (d) => {
          const i = TABS.findIndex(([k]) => k === current);
          current = TABS[(i + (d === 'e' ? 1 : TABS.length - 1)) % TABS.length][0];
          audio.sfx('cursor');
          render();
        },
      });
    },
  };
  openModal(modal);
  render();
}

const PANELS: Record<Tab, (ctx: MenuCtx, rerender: () => void) => Node[]> = {
  mochila(ctx, rerender) {
    const s = ctx.game.save;
    const st = playerStats(s);
    const keys = Object.keys(s.inventario).filter((k) => s.inventario[k] > 0 && ITEMS[k]);
    const list = h('ul', { class: 'lista' });
    if (!keys.length) list.append(h('li', { class: 'vacio' }, 'La mochila está vacía.'));
    for (const k of keys) {
      const it = ITEMS[k];
      list.append(h('li', {}, h('button', {
        class: 'fila', 'data-nav': true,
        onclick: async () => {
          if (it.tipo === 'cura') {
            if (s.animo >= s.animoMax) { toast('Tu Ánimo ya está completo.'); return; }
            s.inventario[k]--;
            if (s.inventario[k] <= 0) delete s.inventario[k];
            s.animo = Math.min(s.animoMax, s.animo + (it.cura ?? 0));
            audio.sfx('cura');
            toast(`Ánimo ${s.animo}/${s.animoMax}`);
            rerender();
          } else toast(it.desc, 3500);
        },
      }, h('span', { class: 'icono', 'aria-hidden': 'true' }, it.icono), h('span', { class: 'nombre' }, it.nombre), h('span', { class: 'n' }, '×' + s.inventario[k]), h('small', {}, it.desc))));
    }
    return [h('p', { class: 'estadisticas' }, `Ánimo ${s.animo}/${s.animoMax} · Valor ${st.valor} · Temple ${st.temple} · Experiencia ${s.exp}/${s.nivel * 25}`), list,
      h('p', { class: 'ayuda' }, 'Pulsa un alimento para recuperar Ánimo. El equipo actúa solo mientras lo llevas.')];
  },

  diario(ctx) {
    const g = ctx.game, s = g.save;
    const active = QUESTS.filter((q) => s.misiones[q.id]?.estado === 'activa');
    const done = QUESTS.filter((q) => s.misiones[q.id]?.estado === 'hecha');
    const sellos = Object.keys(db.mundo.zonas).filter((z) => s.banderas['sello-' + z]).length;
    const out: Node[] = [h('p', { class: 'estadisticas' }, `Sellos de la crónica: ${sellos}/${Object.keys(db.mundo.zonas).length}`)];
    out.push(h('h3', {}, 'Encargos en curso'));
    const ul = h('ul', { class: 'lista' });
    if (!active.length) ul.append(h('li', { class: 'vacio' }, 'Ningún encargo pendiente. Habla con la gente de cada lugar.'));
    for (const q of active) {
      const ok = questDone(g, q) || (s.misiones[q.id].paso >= 1);
      ul.append(h('li', {}, h('button', { class: 'fila', 'data-nav': true },
        h('span', { class: 'icono', 'aria-hidden': 'true' }, ok ? '✔' : '•'),
        h('span', { class: 'nombre' }, q.titulo + (q.principal ? ' ★' : '')),
        h('small', {}, `${db.mundo.zonas[q.zona]?.nombre} · ${q.daNombre}. ${ok ? 'Vuelve con ' + q.daNombre + '.' : questObjectiveText(q)}`))));
    }
    out.push(ul, h('h3', {}, 'Cumplidos'));
    const ul2 = h('ul', { class: 'lista' });
    if (!done.length) ul2.append(h('li', { class: 'vacio' }, 'Todavía ninguno.'));
    for (const q of done) ul2.append(h('li', {}, h('button', { class: 'fila hecha', 'data-nav': true }, h('span', { class: 'icono' }, '✦'), h('span', { class: 'nombre' }, q.titulo), h('small', {}, db.mundo.zonas[q.zona]?.nombre ?? ''))));
    out.push(ul2);
    return out;
  },

  compania(ctx, rerender) {
    const s = ctx.game.save;
    const ul = h('ul', { class: 'lista' });
    if (!s.companeros.length) ul.append(h('li', { class: 'vacio' }, 'Viajas sin compañía. Algunos encargos harán que alguien se una a ti.'));
    for (const k of s.companeros) {
      const c = COMPANIONS[k];
      ul.append(h('li', {}, h('button', {
        class: 'fila' + (s.activo === k ? ' activo' : ''), 'data-nav': true, 'aria-pressed': s.activo === k ? 'true' : 'false',
        onclick: () => { s.activo = k; audio.sfx('ok'); toast(`${c.nombre} te acompaña.`); ctx.game.persist(); rerender(); },
      }, h('span', { class: 'retrato', style: `background-image:url(${url('sprites/' + c.sprite + '.png')})`, 'aria-hidden': 'true' }),
      h('span', { class: 'nombre' }, c.nombre + (s.activo === k ? ' (te acompaña)' : '')), h('small', {}, `${c.habilidad}: ${c.desc}`))));
    }
    return [ul, h('p', { class: 'ayuda' }, 'Quien te acompaña te sigue por el mundo y presta su ayuda una vez en cada encuentro. El cambio se nota al cruzar la siguiente puerta o salida.')];
  },

  cuaderno(ctx) {
    const s = ctx.game.save;
    const keys = Object.keys(CREATURES);
    const seen = keys.filter((k) => s.cuaderno[k]).length;
    const bonds = keys.filter((k) => s.cuaderno[k] === 'vinculo').length;
    const grid = h('ul', { class: 'cuaderno' });
    for (const k of keys) {
      const c = CREATURES[k];
      const st = s.cuaderno[k];
      grid.append(h('li', {}, h('button', { class: 'ficha ' + (st ?? 'desconocida'), 'data-nav': true, 'aria-label': st ? `${c.nombre}: ${st === 'vinculo' ? 'vínculo' : st}` : 'Criatura desconocida', onclick: () => st && toast(`${c.nombre}. ${c.desc}${c.gusta ? ' Le gusta: ' + ITEMS[c.gusta].nombre.toLowerCase() + '.' : ''}`, 4000) },
        h('span', { class: 'retrato', style: st ? `background-image:url(${url('sprites/' + c.sprite + '.png')})` : '', 'aria-hidden': 'true' }),
        h('small', {}, st ? c.nombre : '???'),
        st === 'vinculo' ? h('i', { class: 'sello', 'aria-hidden': 'true' }, '♥') : st === 'vencido' ? h('i', { class: 'sello', 'aria-hidden': 'true' }, '⚔') : '')));
    }
    return [h('p', { class: 'estadisticas' }, `Vistas ${seen}/${keys.length} · Vínculos ${bonds}`), grid];
  },

  mapa(ctx) {
    return [journeyMap(ctx)];
  },

  ajustes(ctx) {
    return settingsPanel(ctx.game.settings, ctx.applySettings);
  },

  partida(ctx) {
    const g = ctx.game;
    const out: Node[] = [h('h3', {}, 'Guardar en una ranura')];
    const ul = h('ul', { class: 'lista' });
    for (let i = 1; i <= SLOTS; i++) {
      const d = readSlot(i);
      ul.append(h('li', {}, h('button', {
        class: 'fila' + (i === g.slot ? ' activo' : ''), 'data-nav': true,
        onclick: async () => {
          if (d && i !== g.slot && !(await confirmar(`¿Sobrescribir la ranura ${i} (${d.nombre})?`))) return;
          g.slot = i;
          g.settings.ultimaRanura = i;
          saveSettings(g.settings);
          const ok = g.persist();
          audio.sfx(ok ? 'ok' : 'no');
          toast(ok ? `Partida guardada en la ranura ${i}.` : 'No se pudo guardar: el almacenamiento está lleno.');
          ctx.game.hooks.onHud();
        },
      }, h('span', { class: 'icono' }, String(i)), h('span', { class: 'nombre' }, d ? `${d.nombre} · ${db.escenas[d.escena]?.nombre ?? d.escena}` : 'Vacía'), h('small', {}, d ? `Nivel ${d.nivel} · ${fmtTime(d.segundos)} · ${new Date(d.guardada).toLocaleString()}` : ''))));
    }
    const file = h('input', { type: 'file', accept: 'application/json,.json', hidden: true }) as HTMLInputElement;
    file.addEventListener('change', async () => {
      const f = file.files?.[0];
      if (!f) return;
      try {
        const d = await importSave(f);
        writeSlot(g.slot, d);
        toast('Partida importada.');
        ctx.onImported(g.slot);
      } catch (e: any) {
        toast('No se pudo importar: ' + (e?.message ?? 'archivo no válido'), 4000);
      }
    });
    out.push(ul, h('h3', {}, 'Copias'),
      h('div', { class: 'botonera' },
        h('button', { class: 'boton', 'data-nav': true, onclick: () => { g.persist(); exportSave(g.save); toast('Archivo de partida descargado.'); } }, 'Exportar partida'),
        h('button', { class: 'boton', 'data-nav': true, onclick: () => file.click() }, 'Importar partida'), file),
      h('h3', {}, 'Salir'),
      h('div', { class: 'botonera' },
        h('button', { class: 'boton', 'data-nav': true, onclick: () => { g.persist(); ctx.toTitle(); } }, 'Guardar y volver a la portada'),
        h('button', {
          class: 'boton peligro', 'data-nav': true,
          onclick: async () => {
            if (!(await confirmar(`¿Borrar la partida de la ranura ${g.slot}? No se puede deshacer.`, 'Borrar', 'Cancelar'))) return;
            if (!(await confirmar('¿Seguro? Se perderá todo el progreso de esta ranura.', 'Sí, borrar', 'No'))) return;
            deleteSlot(g.slot);
            await dialog([{ texto: 'Partida borrada.' }]);
            ctx.toTitle();
          },
        }, 'Reiniciar partida')));
    return out;
  },
};

export function settingsPanel(st: Settings, apply: (s: Settings) => void): Node[] {
  const range = (key: 'general' | 'musica' | 'efectos', label: string) => {
    const inp = h('input', { type: 'range', min: 0, max: 10, step: 1, value: Math.round(st[key] * 10), 'data-nav': true, 'aria-label': label }) as HTMLInputElement;
    const out = h('output', {}, String(Math.round(st[key] * 10)));
    inp.addEventListener('input', () => { st[key] = Number(inp.value) / 10; out.textContent = inp.value; apply(st); });
    return h('label', { class: 'ajuste' }, h('span', {}, label), inp, out);
  };
  const check = (key: 'reducirMovimiento' | 'textoRapido' | 'escalaEntera', label: string, hint: string) => {
    const inp = h('input', { type: 'checkbox', 'data-nav': true }) as HTMLInputElement;
    inp.checked = st[key];
    inp.addEventListener('change', () => { st[key] = inp.checked; setFastText(st.textoRapido); apply(st); });
    return h('label', { class: 'ajuste casilla' }, inp, h('span', {}, label, h('small', {}, hint)));
  };
  return [
    h('h3', {}, 'Sonido'), range('general', 'Volumen general'), range('musica', 'Música'), range('efectos', 'Efectos'),
    h('h3', {}, 'Accesibilidad'),
    check('reducirMovimiento', 'Reducir movimiento', 'Sin partículas, destellos ni transiciones animadas.'),
    check('textoRapido', 'Texto instantáneo', 'Los diálogos aparecen completos.'),
    check('escalaEntera', 'Escalado entero', 'Píxeles nítidos; desactívalo para ocupar toda la pantalla.'),
    h('p', { class: 'ayuda' }, 'Controles: flechas o WASD para moverte · E, Intro o Espacio para actuar · Q o Retroceso para cancelar · Esc para el menú · M mapa · J diario · I mochila.'),
  ];
}

/** Mapa del viaje: fichas de zona, conexiones y estado de exploración. */
export function journeyMap(ctx: MenuCtx): HTMLElement {
  const s = ctx.game.save;
  const here = ctx.game.world?.data.zona;
  const W = 100, H = 100;
  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('class', 'mapa-lineas');
  svg.setAttribute('aria-hidden', 'true');
  const Z = db.mundo.zonas;
  for (const [a, b] of db.mundo.conexiones) {
    const A = Z[a], B = Z[b];
    if (!A || !B) continue;
    const l = document.createElementNS(svgNS, 'line');
    l.setAttribute('x1', String(A.pos[0])); l.setAttribute('y1', String(A.pos[1]));
    l.setAttribute('x2', String(B.pos[0])); l.setAttribute('y2', String(B.pos[1]));
    const known = s.visitadas[a] || s.visitadas[b];
    l.setAttribute('class', known ? 'conocida' : 'oculta');
    svg.append(l);
  }
  const ficha = h('div', { class: 'mapa-ficha', 'aria-live': 'polite' });
  const show = (id: string) => {
    const z = Z[id];
    const visited = !!s.visitadas[id];
    const ints = z.interiores.filter(([iid]) => s.visitadas[iid]).length;
    const qs = QUESTS.filter((q) => q.zona === id);
    ficha.innerHTML = '';
    ficha.append(
      h('strong', {}, visited || id === here ? z.nombre : 'Región sin explorar'),
      h('small', {}, `${z.grupo} · ${visited ? 'explorada' : 'sin explorar'}${s.banderas['sello-' + id] ? ' · sello conseguido ✦' : ''}`),
      visited ? h('div', { class: 'vista-zona', style: `background-image:url(${url('escenas/' + id + '/' + id + '.miniatura.webp')})` }) : '',
      visited ? h('p', {}, `Interiores visitados: ${ints}/${z.interiores.length}. Encargos: ${qs.map((q) => `${q.titulo} (${s.misiones[q.id]?.estado === 'hecha' ? 'cumplido' : s.misiones[q.id] ? 'en curso' : 'sin empezar'})`).join(', ') || '—'}.`) : h('p', {}, 'Llega hasta aquí a pie: las regiones se recorren cruzando sus pasos y caminos.'),
      h('p', {}, 'Conecta con: ' + z.salidas.map((x) => (s.visitadas[x] ? Z[x]?.nombre : '???')).join(', ')),
    );
  };
  const nodes = h('div', { class: 'mapa-nodos' });
  for (const [id, z] of Object.entries(Z)) {
    const visited = !!s.visitadas[id];
    const near = z.salidas.some((x) => s.visitadas[x]);
    const b = h('button', {
      class: 'nodo' + (visited ? ' visitada' : near ? ' cercana' : ' oculta') + (id === here ? ' actual' : '') + (s.banderas['sello-' + id] ? ' sello' : ''),
      style: `left:${z.pos[0]}%;top:${z.pos[1]}%`, 'data-nav': true,
      'aria-label': `${visited || near ? z.nombre : 'Región desconocida'}${id === here ? ' (estás aquí)' : ''}`,
      onclick: () => show(id), onfocus: () => show(id),
    }, h('span', {}, visited || near ? z.nombre : '?'));
    nodes.append(b);
  }
  const wrap = h('div', { class: 'mapa-viaje' }, h('div', { class: 'mapa-lienzo' }, svg, nodes), ficha);
  if (here) requestAnimationFrame(() => show(here));
  return wrap;
}

export function openJourneyMap(ctx: MenuCtx) { openMenu(ctx, 'mapa'); }
