"""Exteriores con el arte ORIGINAL como fondo: Hobbiton y Mordor.

El fondo de cada escena es la lámina aprobada llevada a escala de juego (0,649 del original, la misma que
usan los encuadres de zoom): primero se recupera el detalle con superres.py (o se usa el PNG completo si
está disponible) y después se reduce a rejilla de 2 px para mantener el pixelado. No se repinta nada.

La colisión se traza sobre ese fondo:
  - auto: casillas cuyo color dominante es el de la calzada/camino de la lámina (máscara por escena)
  - sendas/areas/bloques: correcciones a mano con tramos cardinales
  - puertas: casilla de la puerta en el arte -> interior; se abre paso en vertical hasta el camino
  - salidas: casilla de borde -> escena vecina (portal recíproco «a-<esta escena>»)
Uso: python3 tools/originales.py [escena ...]
"""
import csv
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

import superres
from classify import hsv
from common import OUT, REF, WORK, bfs, write_scene
from regiones import cells_of_path, water_cells

K = 576 / 887          # escala de juego respecto a las láminas originales
M = os.path.join(REF, '01-mapas')
RUTAS = 'mordor/rutas-exteriores/mapas/'
LAMINAS = {
    'hobbiton': ('hobbiton/mapa.webp', 887, 1774),
    'ithilien': (RUTAS + 'ithilien-y-encrucijada.webp', 887, 1774),
    'dagorlad': (RUTAS + 'dagorlad-y-cienagas.webp', 887, 1774),
    'morannon-barad': (RUTAS + 'morannon-y-barad-dur.webp', 887, 1774),
    'gorgoroth': (RUTAS + 'gorgoroth-occidental.webp', 1040, 1512),
    'morgul-ungol': (RUTAS + 'minas-morgul-cirith-ungol.webp', 809, 1942),
}
INWARD = {'n': 's', 's': 'n', 'e': 'o', 'o': 'e'}
STEP = {'s': (0, 1), 'n': (0, -1), 'e': (1, 0), 'o': (-1, 0)}


def lamina(key):
    """Fondo a escala de juego (cacheado en tools/.work/orig)."""
    p, w0, h0 = LAMINAS[key]
    W = round(w0 * K / 16) * 16; H = round(h0 * K / 16) * 16
    cache = os.path.join(WORK, 'orig', key + '.png')
    src = os.path.join(M, p)
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(src):
        return np.array(Image.open(cache).convert('RGB'))
    sr = superres.fuente(src)
    a = sr.resize((W // 2, H // 2), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 50, 2))
    a = a.resize((W, H), Image.NEAREST)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    a.save(cache)
    return np.array(a)


# ---------- máscaras de suelo transitable por lámina ----------
def m_arena(a):        # caminos de tierra clara (Comarca, Ithilien)
    h, s, v = hsv(a)
    return (h >= 18) & (h < 48) & (s > 0.3) & (s < 0.78) & (v > 0.7)


def m_losas(a):        # calzadas de losas rosadas/grises de Mordor
    h, s, v = hsv(a)
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (v > 0.5) & (s < 0.32) & (r >= b - 6) & ~((h > 15) & (h < 45) & (s > 0.25))


def m_morgul(a):       # losas pálidas verdosas de Minas Morgul y la escalera
    h, s, v = hsv(a)
    return (v > 0.6) & (s < 0.22)


def m_ceniza(a):       # suelo abierto de ceniza (Gorgoroth) y llanura de Dagorlad
    h, s, v = hsv(a)
    L = a.astype(float).mean(-1)
    gy, gx = np.gradient(L)
    return (v > 0.18) & (v < 0.62) & (s < 0.45) & ((np.abs(gx) + np.abs(gy)) < 22)


def m_llanura(a):
    h, s, v = hsv(a)
    return (h >= 10) & (h < 45) & (s > 0.12) & (s < 0.5) & (v > 0.4) & (v < 0.85)


MASCARAS = {'arena': m_arena, 'losas': m_losas, 'morgul': m_morgul, 'ceniza': m_ceniza, 'llanura': m_llanura}


def auto_grid(a, mascaras, umbral):
    H, W = a.shape[0] // 16, a.shape[1] // 16
    m = np.zeros(a.shape[:2], bool)
    for k in mascaras:
        m |= MASCARAS[k](a)
    f = m[:H * 16, :W * 16].reshape(H, 16, W, 16).mean((1, 3))
    g = f > umbral
    # los tramos en diagonal del arte se convierten en escalones cardinales
    for _ in range(2):
        for y in range(H - 1):
            for x in range(W):
                for dx in (-1, 1):
                    if 0 <= x + dx < W and g[y, x] and g[y + 1, x + dx] and not g[y, x + dx] and not g[y + 1, x]:
                        if f[y, x + dx] >= f[y + 1, x]:
                            g[y, x + dx] = True
                        else:
                            g[y + 1, x] = True
    # quita casillas sueltas
    n = np.zeros_like(g, int)
    n[1:] += g[:-1]; n[:-1] += g[1:]; n[:, 1:] += g[:, :-1]; n[:, :-1] += g[:, 1:]
    g &= n > 0
    return [['.' if g[y, x] else '#' for x in range(W)] for y in range(H)]


def lava_grid(a):
    h, s, v = hsv(a)
    r, g = a[..., 0].astype(int), a[..., 1].astype(int)
    m = (h < 45) & (s > 0.6) & (v > 0.75) & (r - g > 60)
    H, W = a.shape[0] // 16, a.shape[1] // 16
    return m[:H * 16, :W * 16].reshape(H, 16, W, 16).mean((1, 3)) > 0.4


def build(sid, spec):
    full = lamina(spec['lamina'])
    y0, y1 = spec.get('filas', (0, full.shape[0] // 16))
    bg = np.ascontiguousarray(full[y0 * 16:y1 * 16])
    h, w = bg.shape[0] // 16, bg.shape[1] // 16
    col = auto_grid(bg, spec.get('auto', []), spec.get('umbral', 0.45)) if spec.get('auto') else [['#'] * w for _ in range(h)]

    def setc(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            col[y][x] = c

    for x0, yy0, x1, yy1 in spec.get('areas', []):
        for y in range(yy0, yy1 + 1):
            for x in range(x0, x1 + 1):
                setc(x, y, '.')
    for width, pts in spec.get('sendas', []):
        for x, y in cells_of_path(pts, width):
            setc(x, y, '.')
    for x0, yy0, x1, yy1 in spec.get('bloques', []):
        for y in range(yy0, yy1 + 1):
            for x in range(x0, x1 + 1):
                setc(x, y, '#')
    eventos = []
    for d in spec.get('puertas', []):
        x, y, llega, target, nombre = d[:5]
        pid = d[5] if len(d) > 5 else None
        n = target.rsplit('-', 1)[-1]
        setc(x, y, '.')
        dx, dy = STEP[llega]
        cx, cy = x + dx, y + dy
        for _ in range(4):           # abre paso desde la puerta hasta el camino
            if not (0 <= cx < w and 0 <= cy < h):
                break
            was = col[cy][cx]
            setc(cx, cy, '.')
            if was == '.':
                break
            cx, cy = cx + dx, cy + dy
        eventos.append({'t': 'puerta', 'id': pid or f'puerta-{n}', 'x': x, 'y': y, 'a': target,
                        'p': 'salida', 'llega': llega, 'nombre': nombre})
    for d in spec.get('salidas', []):
        x, y, lado, target, nombre = d[:5]
        portal = d[5] if len(d) > 5 else f'a-{sid}'
        eid = d[6] if len(d) > 6 else f'a-{target}'
        setc(x, y, '.')
        # tramo hasta el borde
        ix, iy = STEP[INWARD[lado]]
        cx, cy = x + ix, y + iy
        for _ in range(3):
            if not (0 <= cx < w and 0 <= cy < h) or col[cy][cx] == '.':
                break
            setc(cx, cy, '.'); cx, cy = cx + ix, cy + iy
        eventos.append({'t': 'salida', 'id': eid, 'x': x, 'y': y, 'a': target, 'p': portal,
                        'llega': INWARD[lado], 'nombre': nombre})
    for x, y, texto in spec.get('carteles', []):
        col[y][x] = '#'
        eventos.append({'t': 'cartel', 'id': f'cartel-{x}-{y}', 'x': x, 'y': y, 'texto': texto})
    for x, y, cont in spec.get('cofres', []):
        col[y][x] = '#'
        eventos.append({'t': 'cofre', 'id': f'cofre-{sid}-{x}-{y}', 'x': x, 'y': y, 'item': cont})
    # lava: casillas no transitables de lava viva (efecto y daño visual)
    fx = {}
    if spec.get('lava'):
        lv = lava_grid(bg)
        for y in range(h):
            for x in range(w):
                if lv[y, x] and col[y][x] == '#':
                    col[y][x] = '!'
        fx['lava'] = [[x, y] for y in range(h) for x in range(w) if col[y][x] == '!']
    flat = ''.join(''.join(r) for r in col)
    inicio = spec.get('inicio')
    if not inicio:
        e = next(e for e in eventos if e['t'] == 'salida')
        dx, dy = STEP[e['llega']]
        inicio = [e['x'] + dx, e['y'] + dy]
    seen = bfs(flat, w, h, inicio)
    bad = [e['id'] for e in eventos if e['t'] in ('puerta', 'salida') and (e['x'], e['y']) not in seen]
    for e in eventos:
        if e['t'] in ('puerta', 'salida'):
            dx, dy = STEP[e['llega']]
            if (e['x'] + dx, e['y'] + dy) not in seen:
                bad.append(e['id'] + '(llegada)')
    if bad:
        print(f'  !! {sid}: inalcanzables {bad}')
    # sólo se conserva como transitable lo alcanzable (sin islas sueltas)
    if not os.environ.get('NOPRUNE'):
        col = [[c if c != '.' or (x, y) in seen else '#' for x, c in enumerate(row)] for y, row in enumerate(col)]
    piezas = []
    for x0, yy0, x1, yy1, *base in spec.get('frente', []):
        b = base[0] if base else yy1
        piezas.append([x0 * 16, yy0 * 16, (x1 - x0 + 1) * 16, (yy1 - yy0 + 1) * 16, (b + 1) * 16])
    fx['agua'] = water_cells(bg, w, h, col)
    if spec.get('antorchas'):
        fx['antorchas'] = [[x * 16 + 8, y * 16 + 4] for x, y in spec['antorchas']]
    if spec.get('humo'):
        fx['humo'] = [[x * 16 + 8, y * 16] for x, y in spec['humo']]
    scene = {
        'id': sid, 'zona': spec['zona'], 'tipo': 'exterior', 'nombre': spec['nombre'], 'w': w, 'h': h,
        'inicio': inicio, 'eventos': eventos, 'fx': fx, 'bioma': spec['bioma'], 'musica': spec['musica'],
        'verificada': bool(spec.get('verificada', True)),
        'fuente': spec['fuente'], 'zoom': spec.get('zoom', ''), 'libres': len(seen),
    }
    for k in ('criaturas',):
        if k in spec:
            scene[k] = spec[k]
    write_scene(scene, bg, pieces=piezas, col=col, fmt='webp')
    im = Image.fromarray(bg)
    im.resize((320, max(1, int(im.height * 320 / im.width))), Image.BOX).save(
        os.path.join(OUT, 'escenas', spec['zona'], sid + '.miniatura.webp'), quality=80)
    return scene, bad


def hobbiton_puertas():
    out = []
    for r in csv.DictReader(open(os.path.join(M, 'hobbiton/puertas.csv'), encoding='utf-8-sig')):
        x = int(int(r['referencia_x_px']) * K / 16)
        y = min(71, int(int(r['referencia_y_px']) * K / 16))
        out.append([x, y, 's', f'hobbiton-interior-{int(r["id"])}', r['edificio'], f'puerta-{r["id"]}'])
    return out


if __name__ == '__main__':
    from originales_spec import SPEC
    only = sys.argv[1:]
    fallos = 0
    for sid, spec in SPEC.items():
        if only and sid not in only:
            continue
        sc, bad = build(sid, spec)
        fallos += bool(bad)
        print(f'{sid}: {sc["w"]}x{sc["h"]} libres={sc["libres"]} eventos={len(sc["eventos"])}' + (' FALLOS' if bad else ''))
    sys.exit(1 if fallos else 0)
