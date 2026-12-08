import './style.css';
import { audio } from './engine/audio';
import { url } from './engine/assets';
import { input, mountTouchControls } from './engine/input';
import { VIEW_H, VIEW_W } from './engine/world';
import { db, loadDatabase } from './game/data';
import { Game } from './game/game';
import { latestSlot, loadSettings, newGame, readSlot, requestPersistence, saveSettings, SLOTS, writeSlot, type Settings } from './game/state';
import { fmtTime, openMenu, settingsPanel, type MenuCtx, type Tab } from './ui/menu';
import { closeAll, closeModal, dialog, h, initUI, navigate, openModal, setFastText, toast, type Modal } from './ui/ui';
import { applyUpdate, downloadAll, mb, offlineState, registerSW, SpaceError } from './offline';

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;
const canvas = $<HTMLCanvasElement>('#juego');
canvas.width = VIEW_W;
canvas.height = VIEW_H;
initUI($('#capa-ui'));
$('.portada-nubes').style.backgroundImage = `url(${url('ui/nubes.png')})`;
mountTouchControls($('#controles'));

const settings: Settings = loadSettings();
setFastText(settings.textoRapido);

function applySettings(s: Settings) {
  Object.assign(settings, s);
  saveSettings(settings);
  audio.setVolumes({ general: settings.general, musica: settings.musica, efectos: settings.efectos });
  setFastText(settings.textoRapido);
  document.documentElement.classList.toggle('reducir', settings.reducirMovimiento);
  resize();
}

const game = new Game(canvas, settings, {
  onMenu: () => openMenu(menuCtx),
  onMap: () => openMenu(menuCtx, 'mapa'),
  onJournal: () => openMenu(menuCtx, 'diario'),
  onInventory: () => openMenu(menuCtx, 'mochila'),
  onHud: () => updateHud(),
});
(window as any).__juego = game;

const menuCtx: MenuCtx = {
  game,
  applySettings,
  toTitle: () => { closeAll(); game.stop(); showTitle(); },
  onImported: async (slot) => { closeAll(); game.stop(); const d = readSlot(slot); if (d) await startGame(d, slot); },
};

// ---------------------------------------------------------------- escalado nítido

function resize() {
  const vw = window.innerWidth, vh = window.innerHeight;
  const touch = matchMedia('(pointer: coarse)').matches;
  const portrait = vh > vw;
  document.body.classList.toggle('tactil', touch);
  document.body.classList.toggle('vertical', portrait);
  const ctrl = touch && portrait ? Math.min(250, vh * 0.36) : 0;
  const aw = vw, ah = vh - ctrl;
  const dpr = window.devicePixelRatio || 1;
  let scale = Math.min(aw / VIEW_W, ah / VIEW_H);
  if (settings.escalaEntera) {
    // entero en píxeles físicos para que cada píxel del juego mida lo mismo
    const k = Math.max(1, Math.floor(scale * dpr));
    scale = k / dpr;
  }
  const st = $('#pantalla').style;
  st.width = Math.round(VIEW_W * scale) + 'px';
  st.height = Math.round(VIEW_H * scale) + 'px';
  document.documentElement.style.setProperty('--escala', String(scale));
  document.documentElement.style.setProperty('--alto-controles', ctrl + 'px');
}
window.addEventListener('resize', resize);
window.addEventListener('orientationchange', () => setTimeout(resize, 200));

// ---------------------------------------------------------------- HUD

function updateHud() {
  const hud = $('#hud');
  if (!game.running || !game.save) { hud.hidden = true; return; }
  hud.hidden = false;
  const s = game.save;
  const pct = Math.max(0, Math.min(100, (s.animo / s.animoMax) * 100));
  $('#hud-animo').style.width = pct + '%';
  $('#hud-animo-txt').textContent = `${s.animo}/${s.animoMax}`;
  $('#hud-barra').setAttribute('aria-valuenow', String(s.animo));
  $('#hud-barra').setAttribute('aria-valuemax', String(s.animoMax));
  $('#hud-zona').textContent = game.world ? (db.mundo.zonas[game.world.data.zona]?.nombre ?? '') + (game.world.data.tipo === 'interior' ? ' · ' + game.world.data.nombre : '') : '';
}

// ---------------------------------------------------------------- portada

async function startGame(save: ReturnType<typeof newGame>, slot: number) {
  closeAll();
  document.body.classList.remove('en-portada');
  $('#portada').hidden = true;
  settings.ultimaRanura = slot;
  saveSettings(settings);
  requestPersistence();
  await game.start(save, slot);
  updateHud();
}

async function newGameFlow() {
  const free = [...Array(SLOTS)].map((_, i) => i + 1).find((i) => !readSlot(i));
  let slot = free ?? settings.ultimaRanura;
  if (!free) {
    const pick = await chooseSlot('Todas las ranuras están ocupadas. ¿Cuál sobrescribes?');
    if (pick == null) return;
    slot = pick;
  }
  const nombre = await askName();
  if (nombre == null) return;
  const d = newGame(nombre);
  writeSlot(slot, d);
  await startGame(d, slot);
  await dialog([
    { texto: `La mañana despierta sobre Hobbiton. ${nombre} se ajusta la capa verde: hoy empieza un viaje.` },
    { texto: 'Muévete con las flechas, WASD o la cruceta. Habla, abre y entra con E (o el botón A). Esc abre el menú.' },
    { texto: 'Frodo te espera en Bolsón Cerrado, la casa de la puerta verde en lo alto de la colina.' },
  ]);
}

function askName(): Promise<string | null> {
  return new Promise((resolve) => {
    const inp = h('input', { type: 'text', maxlength: 16, value: 'Fosco Hojaverde', 'aria-label': 'Nombre del hobbit', 'data-nav': true, autocomplete: 'off' }) as HTMLInputElement;
    const done = (v: string | null) => { closeModal(modal); resolve(v); };
    const form = h('form', { class: 'panel nombre', onsubmit: (e: Event) => { e.preventDefault(); done(inp.value.trim() || 'Fosco Hojaverde'); } },
      h('h2', {}, '¿Cómo se llama tu hobbit?'), inp,
      h('div', { class: 'botonera' }, h('button', { class: 'boton', type: 'submit', 'data-nav': true }, 'Empezar'), h('button', { class: 'boton secundario', type: 'button', 'data-nav': true, onclick: () => done(null) }, 'Volver')));
    const modal: Modal = { el: form, onInput(e) { if (e === 'cancelar' && document.activeElement !== inp) done(null); else if (e !== 'accion' || document.activeElement !== inp) navigate(form, e); } };
    openModal(modal);
    setTimeout(() => { inp.focus(); inp.select(); }, 50);
  });
}

function chooseSlot(title: string, onlyFull = false): Promise<number | null> {
  return new Promise((resolve) => {
    const done = (v: number | null) => { closeModal(modal); resolve(v); };
    const list = h('div', { class: 'lista' });
    for (let i = 1; i <= SLOTS; i++) {
      const d = readSlot(i);
      list.append(h('button', { class: 'fila', 'data-nav': true, disabled: onlyFull && !d, onclick: () => done(i) },
        h('span', { class: 'icono' }, String(i)), h('span', { class: 'nombre' }, d ? `${d.nombre} · ${db.escenas[d.escena]?.nombre ?? d.escena}` : 'Vacía'),
        h('small', {}, d ? `Nivel ${d.nivel} · ${fmtTime(d.segundos)} · ${new Date(d.guardada).toLocaleString()}` : '')));
    }
    const el = h('div', { class: 'panel ranuras', role: 'dialog', 'aria-label': title }, h('h2', {}, title), list, h('button', { class: 'boton secundario', 'data-nav': true, onclick: () => done(null) }, 'Volver'));
    const modal: Modal = { el, onInput(e) { if (e === 'cancelar') done(null); else navigate(el, e); } };
    openModal(modal);
  });
}

function openSettings() {
  const el = h('div', { class: 'panel ajustes', role: 'dialog', 'aria-label': 'Ajustes' }, h('h2', {}, 'Ajustes'), ...settingsPanel(settings, applySettings),
    h('button', { class: 'boton', 'data-nav': true, onclick: () => closeModal(modal) }, 'Hecho'));
  const modal: Modal = { el, onInput(e) { if (e === 'cancelar' || e === 'menu') closeModal(modal); else navigate(el, e); } };
  openModal(modal);
}

function showTitle() {
  document.body.classList.add('en-portada');
  $('#portada').hidden = false;
  $('#hud').hidden = true;
  const last = latestSlot();
  const cont = $<HTMLButtonElement>('#btn-continuar');
  cont.disabled = last == null;
  const d = last != null ? readSlot(last) : null;
  $('#continuar-info').textContent = d ? `${d.nombre} · ${db.escenas[d.escena]?.nombre ?? ''} · ${fmtTime(d.segundos)}` : '';
  audio.play('titulo');
  refreshOffline();
  setTimeout(() => $('#btn-nueva').focus(), 30);
}

const titleModal: Modal = {
  el: document.createElement('div'),
  onInput(e) { navigate($('#portada'), e); },
};

// ---------------------------------------------------------------- sin conexión

let downloading = false;
async function refreshOffline() {
  const box = $('#offline');
  const st = await offlineState();
  box.hidden = !st.soportado;
  if (!st.soportado) return;
  const msg = $('#offline-msg');
  const btn = $<HTMLButtonElement>('#btn-offline');
  const upd = $<HTMLButtonElement>('#btn-actualizar');
  upd.hidden = !st.actualizacion;
  if (downloading) return;
  if (st.listo) {
    box.classList.add('listo');
    msg.textContent = '✔ Listo para jugar sin conexión';
    btn.hidden = true;
  } else {
    box.classList.remove('listo');
    msg.textContent = navigator.onLine ? `Juego completo: ${st.total ? mb(st.total) : '≈ 30 MB'}` : 'Sin conexión: descarga incompleta.';
    btn.hidden = !navigator.onLine;
    btn.textContent = 'Descargar juego completo para jugar sin conexión';
  }
}

async function startDownload() {
  if (downloading) return;
  downloading = true;
  const msg = $('#offline-msg');
  const btn = $<HTMLButtonElement>('#btn-offline');
  const bar = $('#offline-barra');
  const fill = $('#offline-progreso');
  btn.hidden = true;
  bar.hidden = false;
  try {
    await downloadAll((done, total, f, n) => {
      const p = Math.floor((done / total) * 100);
      fill.style.width = p + '%';
      bar.setAttribute('aria-valuenow', String(p));
      msg.textContent = `Descargando… ${mb(done)} de ${mb(total)} (${f}/${n} archivos)`;
    });
    downloading = false;
    bar.hidden = true;
    await refreshOffline();
    toast('Listo para jugar sin conexión.');
  } catch (e: any) {
    downloading = false;
    bar.hidden = true;
    btn.hidden = false;
    btn.textContent = 'Reintentar descarga';
    msg.textContent = e instanceof SpaceError
      ? `No hay espacio suficiente: se necesitan ${mb(e.needed)} libres${e.free ? ` y hay ${mb(Math.max(0, e.free))}` : ''}. Libera espacio en el dispositivo (o en los datos del navegador) y reintenta. Tus partidas guardadas no se han tocado.`
      : (e?.message ?? 'La descarga falló.') + ' Tus partidas guardadas siguen intactas.';
  }
}

// ---------------------------------------------------------------- arranque

async function boot() {
  applySettings(settings);
  $('#cargando').hidden = false;
  try {
    await loadDatabase();
  } catch {
    $('#cargando').textContent = 'No se pudieron cargar los datos del juego. Comprueba la conexión y recarga.';
    return;
  }
  $('#cargando').hidden = true;
  const unlock = () => audio.unlock();
  window.addEventListener('pointerdown', unlock, { capture: true });
  window.addEventListener('keydown', unlock, { capture: true });
  $('#btn-nueva').addEventListener('click', () => newGameFlow());
  $('#btn-continuar').addEventListener('click', async () => {
    const last = latestSlot();
    if (last == null) return;
    const full = [...Array(SLOTS)].map((_, i) => readSlot(i + 1)).filter(Boolean).length;
    const slot = full > 1 ? await chooseSlot('¿Qué partida continúas?', true) : last;
    if (slot == null) return;
    const d = readSlot(slot);
    if (d) await startGame(d, slot);
  });
  $('#btn-ajustes').addEventListener('click', openSettings);
  $('#btn-offline').addEventListener('click', startDownload);
  $('#btn-actualizar').addEventListener('click', applyUpdate);
  $('#btn-menu').addEventListener('click', () => { if (game.running) openMenu(menuCtx); });
  window.addEventListener('online', refreshOffline);
  window.addEventListener('offline', refreshOffline);
  // la portada responde a la cruceta y al teclado
  input.on((e) => {
    if (!document.body.classList.contains('en-portada') || document.querySelector('#capa-ui > *')) return;
    if (typeof e === 'object' || e === 'accion') titleModal.onInput(e);
  });
  window.addEventListener('beforeunload', () => { if (game.running) game.persist(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && game.running) game.persist(); });
  await registerSW(() => refreshOffline());
  showTitle();
  const params = new URLSearchParams(location.search);
  if (params.has('continuar')) $('#btn-continuar').click();
}

boot();

export type { Tab };
