import { audio } from '../engine/audio';
import type { Action } from '../engine/input';
import type { Dir } from '../engine/types';

export type UIEvent = Action | { dir: Dir };

/** Capa modal sobre el lienzo. Recibe la entrada mientras está en la cima de la pila. */
export interface Modal {
  el: HTMLElement;
  onInput(e: UIEvent): void;
  onClose?(): void;
  /** el juego sigue animándose debajo (diálogos) */
  transparent?: boolean;
}

const stack: Modal[] = [];
let layer: HTMLElement;

export function initUI(root: HTMLElement) { layer = root; }

export function openModal(m: Modal) {
  stack.push(m);
  layer.appendChild(m.el);
  requestAnimationFrame(() => focusFirst(m.el));
}

export function closeModal(m?: Modal) {
  const t = m ?? stack[stack.length - 1];
  if (!t) return;
  const i = stack.indexOf(t);
  if (i >= 0) stack.splice(i, 1);
  t.el.remove();
  t.onClose?.();
  const top = stack[stack.length - 1];
  if (top) focusFirst(top.el);
}

export function topModal(): Modal | undefined { return stack[stack.length - 1]; }
export function modalCount() { return stack.length; }
export function closeAll() { while (stack.length) closeModal(); }

export function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, any> = {}, ...kids: (Node | string | null | undefined | false)[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'html') el.innerHTML = v;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of kids) if (c != null && c !== false) el.append(c as any);
  return el;
}

function navItems(root: HTMLElement): HTMLElement[] {
  return [...root.querySelectorAll<HTMLElement>('[data-nav]:not([disabled])')].filter((e) => e.offsetParent !== null);
}

export function focusFirst(root: HTMLElement) {
  const cur = document.activeElement as HTMLElement | null;
  if (cur && root.contains(cur) && cur.matches('[data-nav]')) return;
  const items = navItems(root);
  (items.find((e) => e.classList.contains('activo')) ?? items[0])?.focus({ preventScroll: false });
}

/**
 * Navegación de listas con cruceta/teclado: arriba/abajo (y izquierda/derecha en rejillas) mueven el foco,
 * acción pulsa el elemento enfocado. Devuelve true si consumió el evento.
 */
export function navigate(root: HTMLElement, e: UIEvent, opts: { cols?: number; onLeftRight?: (d: Dir) => void } = {}): boolean {
  const items = navItems(root);
  if (!items.length) return false;
  let i = items.indexOf(document.activeElement as HTMLElement);
  if (typeof e === 'object') {
    const cols = opts.cols ?? 1;
    if ((e.dir === 'e' || e.dir === 'o') && cols === 1) {
      if (opts.onLeftRight) { opts.onLeftRight(e.dir); return true; }
      const cur = items[i];
      if (cur?.matches('input[type=range]')) {
        const r = cur as HTMLInputElement;
        r.value = String(Number(r.value) + (e.dir === 'e' ? 1 : -1) * Number(r.step || 1));
        r.dispatchEvent(new Event('input', { bubbles: true }));
        return true;
      }
      return false;
    }
    const step = e.dir === 'n' ? -cols : e.dir === 's' ? cols : e.dir === 'o' ? -1 : 1;
    i = i < 0 ? 0 : Math.max(0, Math.min(items.length - 1, i + step));
    items[i].focus();
    items[i].scrollIntoView({ block: 'nearest' });
    audio.sfx('cursor');
    return true;
  }
  if (e === 'accion') {
    const cur = items[i] ?? items[0];
    if (cur?.matches('input[type=checkbox]')) { (cur as HTMLInputElement).click(); return true; }
    cur?.click();
    return true;
  }
  return false;
}

let toastTimer = 0;
export function toast(text: string, ms = 2600) {
  let t = document.getElementById('aviso');
  if (!t) return;
  t.textContent = text;
  t.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => t!.classList.remove('visible'), ms);
}

/** Cartel de zona al entrar en una región. */
export function banner(text: string, sub = '') {
  const b = document.getElementById('cartel-zona');
  if (!b) return;
  b.innerHTML = '';
  b.append(h('strong', {}, text), sub ? h('span', {}, sub) : '');
  b.classList.remove('visible');
  void b.offsetWidth;
  b.classList.add('visible');
}

export interface Line { nombre?: string; texto: string; sprite?: string }

let fastText = false;
export function setFastText(v: boolean) { fastText = v; }

/**
 * Caja de diálogo con texto progresivo. Acción completa el texto o avanza;
 * si hay opciones al final, devuelve el índice elegido (o -1 al cancelar).
 */
export function dialog(lines: Line[], choices?: string[]): Promise<number> {
  return new Promise((resolve) => {
    let li = 0, shown = 0, typing = true, timer = 0;
    const name = h('div', { class: 'dlg-nombre' });
    const text = h('p', { class: 'dlg-texto', 'aria-live': 'polite' });
    const more = h('span', { class: 'dlg-mas', 'aria-hidden': 'true' }, '▼');
    const opts = h('div', { class: 'dlg-opciones', role: 'group' });
    const portrait = h('div', { class: 'dlg-retrato', 'aria-hidden': 'true' });
    const box = h('div', { class: 'dialogo', role: 'dialog', 'aria-label': 'Diálogo' }, portrait, h('div', { class: 'dlg-cuerpo' }, name, text, opts), more);
    const finish = (v: number) => { clearInterval(timer); closeModal(modal); resolve(v); };
    const showChoices = () => {
      if (!choices || li < lines.length - 1) return;
      opts.innerHTML = '';
      choices.forEach((c, k) => opts.append(h('button', { class: 'boton', 'data-nav': true, onclick: () => { audio.sfx('ok'); finish(k); } }, c)));
      focusFirst(box);
    };
    const render = () => {
      const l = lines[li];
      name.textContent = l.nombre ?? '';
      name.hidden = !l.nombre;
      portrait.hidden = !l.sprite;
      if (l.sprite) portrait.style.backgroundImage = `url(assets/sprites/${l.sprite}.png)`;
      shown = fastText ? l.texto.length : 0;
      typing = !fastText;
      text.textContent = l.texto.slice(0, shown);
      more.hidden = true;
      opts.innerHTML = '';
      clearInterval(timer);
      if (fastText) { more.hidden = !!(choices && li === lines.length - 1); showChoices(); return; }
      timer = window.setInterval(() => {
        shown += 2;
        if (shown % 6 === 0) audio.sfx('texto');
        text.textContent = l.texto.slice(0, shown);
        if (shown >= l.texto.length) {
          clearInterval(timer);
          typing = false;
          more.hidden = !!(choices && li === lines.length - 1);
          showChoices();
        }
      }, 22);
    };
    const advance = () => {
      if (typing) {
        clearInterval(timer);
        typing = false;
        text.textContent = lines[li].texto;
        more.hidden = !!(choices && li === lines.length - 1);
        showChoices();
        return;
      }
      if (choices && li === lines.length - 1) return;
      if (li < lines.length - 1) { li++; render(); return; }
      finish(0);
    };
    box.addEventListener('click', (e) => { if (!(e.target as HTMLElement).closest('button')) advance(); });
    const modal: Modal = {
      el: box,
      transparent: true,
      onInput(e) {
        if (choices && li === lines.length - 1 && !typing) {
          if (e === 'cancelar') { finish(-1); return; }
          navigate(box, e);
          return;
        }
        if (e === 'accion' || e === 'cancelar') advance();
      },
    };
    openModal(modal);
    render();
  });
}

/** Confirmación sí/no. */
export async function confirmar(texto: string, si = 'Sí', no = 'No'): Promise<boolean> {
  return (await dialog([{ texto }], [si, no])) === 0;
}
