"""Mordor reconstruido por casillas (16 px) a partir de las láminas de referencia de 01-mapas/mordor.

Exteriores: ithilien, dagorlad, morannon, barad-dur, minas-morgul, cirith-ungol.
  - Caminos sólo con tramos cardinales; escaleras con descansillos.
  - Puerta Negra, rutas de Gorgoroth y el itinerario Minas Morgul -> escaleras -> Cirith Ungol.
Interiores: las láminas agrupadas (plantas de Barad-dûr, salas de Minas Morgul y de Cirith Ungol)
se separan en una escena por planta o sala, enlazadas por escaleras.
Uso: python3 tools/mordor.py
"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from common import OUT, REF, WORK, write_scene, bfs, ensure
from painter import Painter, hexc, T
import interiores

MUNDO_P = os.path.join(OUT, 'data', 'mundo.json')
MUNDO = json.load(open(MUNDO_P))
RM = os.path.join(REF, '01-mapas', 'mordor', 'cuadricula', 'mapas')
ZM = '01-mapas/mordor/cuadricula/zoom/'


class MP(Painter):
    """Pintor con piezas propias de Mordor."""

    def draw_volcano(self, img, alto, pieces, x0, y0, x1, y1, door, y=0, **_):
        X0, Y0, X1, Y1 = x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T
        cx, w = (X0 + X1) / 2, (X1 - X0) / 2
        rock = [hexc('#3a2a26'), hexc('#4a3530'), hexc('#2c201d')]
        for tgt in (img, alto):
            for yy in range(Y0, Y1):
                t = (yy - Y0) / (Y1 - Y0)
                half = 10 + (w - 10) * t
                a, b = int(cx - half), int(cx + half)
                for xx in range(max(0, a), min(tgt.shape[1], b)):
                    c = rock[(xx // 3 + yy // 4) % 3]
                    if (xx - a) < 3 or (b - xx) < 3:
                        c = hexc('#1a1210')
                    tgt[yy, xx, :3] = c
                    if tgt.shape[2] == 4:
                        tgt[yy, xx, 3] = 255
            # coladas de lava
            for k, off in enumerate((-0.45, -0.1, 0.25, 0.5)):
                xx = cx + off * 12
                for yy in range(Y0 + 4, Y1 - T):
                    t = (yy - Y0) / (Y1 - Y0)
                    xx += off * 1.2 + np.sin(yy * 0.2 + k) * 0.6
                    self._rectpx(tgt, xx - 1, yy, xx + 2, yy + 1, hexc('#ff6a1a') if yy % 7 else hexc('#ffd24a'))
            self._disk(tgt, cx, Y0 + 3, 9, hexc('#ff8a2a'), ry=3)
            self._disk(tgt, cx, Y0 + 3, 5, hexc('#ffe08a'), ry=2)
        dx, dy = door
        self._disk(img, dx * T + 8, dy * T + 8, 8, hexc('#120806'), ry=9)
        self._disk(img, dx * T + 8, dy * T + 12, 5, hexc('#ff5a1a'), ry=3)
        self.block(x0, y0, x1, y1)
        self.col[dy][dx] = '.'
        pieces.append([X0, Y0, X1 - X0, (Y1 - T) - Y0, Y1])
        self.fx['humo'] += [[int(cx), Y0], [int(cx) + 6, Y0 + 2]]

    def draw_eye(self, img, alto, pieces, x, y, **_):
        X, Y = x * T + 8, y * T + 8
        self._disk(alto, X, Y, 12, hexc('#ff7a1a'), ry=6)
        self._disk(alto, X, Y, 9, hexc('#ffd24a'), ry=4)
        self._disk(alto, X, Y, 2, hexc('#1a0602'), ry=4)
        self.fx['antorchas'] += [[X - 6, Y], [X + 6, Y]]

    def draw_cave(self, img, alto, pieces, x, y, **_):
        X, Y = x * T, y * T
        self._disk(img, X + 8, Y + 7, 10, hexc('#24201f'), ry=11)
        self._disk(img, X + 8, Y + 9, 7, hexc('#060505'), ry=9)
        for k in range(4):
            img[Y + 2 + k * 3, X + 1:X + 15] = np.maximum(img[Y + 2 + k * 3, X + 1:X + 15], hexc('#cfcfd8') * 0.25)

    def draw_tent(self, img, alto, pieces, x, y, color='#6a1e16', **_):
        X, Y = x * T, y * T
        c = hexc(color)
        for tgt in (img, alto):
            for k in range(18):
                half = 2 + k * 0.85
                self._rectpx(tgt, X + 8 - half, Y - 6 + k, X + 8 + half, Y - 5 + k, c * (0.75 if k % 4 == 0 else 1))
            self._rectpx(tgt, X + 6, Y + 4, X + 10, Y + 12, hexc('#120a08'))
        pieces.append([X - 8, Y - 7, 32, 12, Y + T])
        self.col[y][x] = '#'

    def draw_fire(self, img, alto, pieces, x, y, **_):
        X, Y = x * T, y * T
        self._disk(img, X + 8, Y + 10, 6, hexc('#2a1a12'), ry=3)
        self._disk(img, X + 8, Y + 8, 4, hexc('#ff7a1a'), ry=5)
        self._disk(img, X + 8, Y + 8, 2, hexc('#ffe08a'), ry=3)
        self.fx['antorchas'].append([X + 8, Y + 6])
        self.fx['humo'].append([X + 8, Y])
        self.col[y][x] = '#'


def stairs(img, cells, dark):
    """Peldaños: franjas horizontales en tramos verticales de camino."""
    for x, y in cells:
        for k in range(2, T, 5):
            img[y * T + k, x * T + 1:x * T + T - 1] = dark


def cliffs(img, p, rocky, seed=3):
    """Riscos: textura de roca en las casillas bloqueadas que no son objetos."""
    rng = np.random.default_rng(seed)
    P = p.P
    for y in range(p.h):
        for x in range(p.w):
            if not rocky(x, y):
                continue
            X, Y = x * T, y * T
            base = P['stone_dark'] * (0.75 + 0.15 * rng.random())
            img[Y:Y + T, X:X + T] = base
            for _ in range(5):
                a, b = rng.integers(0, T - 4, 2)
                img[Y + b:Y + b + 2, X + a:X + a + 4] = P['stone'] * (0.7 + 0.3 * rng.random())
            if y + 1 < p.h and not rocky(x, y + 1):
                img[Y + T - 3:Y + T, X:X + T] = P['canopy_out']


def mordor_ground(bg, p, seed=5, cracks=60):
    """Grietas de lava en la ceniza y losas rojizas en calzadas (sólo estética)."""
    rng = np.random.default_rng(seed)
    for _ in range(cracks):
        x, y = int(rng.integers(0, p.w)), int(rng.integers(0, p.h))
        if p.ground[y][x] != 'g' or p.col[y][x] != '.':
            continue
        px, py = x * T + 8.0, y * T + 8.0
        for k in range(int(rng.integers(10, 26))):
            px += rng.normal(0, 1.2); py += rng.normal(0, 1.2)
            ix, iy = int(px), int(py)
            if 0 <= ix < bg.shape[1] - 1 and 0 <= iy < bg.shape[0] - 1:
                bg[iy, ix] = (255, 110, 30) if k % 3 else (255, 200, 80)
    for y in range(p.h):
        for x in range(p.w):
            if p.ground[y][x] in 'pb' and p.col[y][x] == '.':
                X, Y = x * T, y * T
                bg[Y:Y + T, X:X + T] = (126, 100, 96)
                bg[Y:Y + T, X] = (78, 60, 58); bg[Y, X:X + T] = (78, 60, 58)
                bg[Y + 8, X:X + T] = (98, 78, 74)
                bg[Y:Y + 8, X + 8] = (98, 78, 74)


def spires(p, n, seed, keep=2):
    """Riscos negros dispersos, lejos de caminos y edificios."""
    rng = np.random.default_rng(seed)
    near = set()
    for y in range(p.h):
        for x in range(p.w):
            if p.ground[y][x] != 'g' or p.col[y][x] != '.':
                for dx in range(-keep, keep + 1):
                    for dy in range(-keep, keep + 1):
                        near.add((x + dx, y + dy))
    placed = 0
    for _ in range(n * 6):
        if placed >= n:
            break
        x, y = int(rng.integers(1, p.w - 1)), int(rng.integers(2, p.h - 1))
        if (x, y) in near:
            continue
        p.add('spire', x=x, y=y)
        p.col[y][x] = '#'
        near.add((x, y)); placed += 1


def finish(p, zona, events, inicio, extra=None, post=None, lava=False):
    bg, alto, pieces = p.render()
    if post:
        post(bg)
    col = p.col
    if lava:
        for y in range(p.h):
            for x in range(p.w):
                if col[y][x] == '~':
                    col[y][x] = '!'
        p.fx['lava'], p.fx['agua'] = p.fx['agua'], []
    for e in events:
        col[e['y']][e['x']] = '.'
    flat = ''.join(''.join(r) for r in col)
    reach = bfs(flat, p.w, p.h, inicio)
    bad = [e['id'] for e in events if e['t'] != 'cartel' and (e['x'], e['y']) not in reach]
    z = MUNDO['zonas'][zona]
    scene = {
        'id': zona, 'zona': zona, 'tipo': 'exterior', 'nombre': z['nombre'], 'w': p.w, 'h': p.h,
        'inicio': list(inicio), 'eventos': events, 'fx': {k: v for k, v in p.fx.items() if v},
        'bioma': z['bioma'], 'musica': z['musica'], 'verificada': False,
        'fuente': '01-mapas/mordor (reconstrucción por casillas)', 'libres': len(reach),
    }
    scene.update(extra or {})
    write_scene(scene, bg, alto, pieces, col, fmt='webp')
    im = Image.fromarray(bg)
    k = 320 / im.width
    im.resize((320, int(im.height * k)), Image.BOX).save(os.path.join(OUT, 'escenas', zona, zona + '.miniatura.webp'), quality=80)
    print(f'{zona}: {p.w}x{p.h} libres={len(reach)} eventos={len(events)}' + (f' INALCANZABLES {bad}' if bad else ''))
    return scene


def exit_ev(zona, target, x, y, llega, suf=''):
    return {'t': 'salida', 'id': f'a-{target}{suf}', 'x': x, 'y': y, 'a': target, 'p': f'a-{zona}', 'llega': llega,
            'nombre': MUNDO['zonas'][target]['nombre']}


def door_ev(zona, n, x, y, nombre, llega='s', target=None):
    return {'t': 'puerta', 'id': f'puerta-{n}', 'x': x, 'y': y, 'a': target or f'{zona}-interior-{n}', 'p': 'salida',
            'llega': llega, 'nombre': nombre}


def sign(x, y, texto):
    return {'t': 'cartel', 'id': f'cartel-{x}-{y}', 'x': x, 'y': y, 'texto': texto}


# ---------------------------------------------------------------- exteriores
def ithilien():
    W, H = 30, 60
    p = MP(W, H, 'ithilien', seed=11)
    p.line([(15, 0), (15, 59)], 'p', 1)
    p.line([(0, 40), (29, 40)], 'p', 1)
    p.line([(15, 22), (22, 22), (22, 15)], 'p', 1)
    p.rect(12, 37, 18, 43, 'o')
    p.add('statue', x=14, y=39)
    # cascada de Henneth Annûn y su poza
    p.line([(24, 0), (24, 11)], 'w', 2)
    p.rect(21, 11, 27, 13, 'w')
    p.rect(19, 14, 25, 15, 'o')
    p.add('cave', x=26, y=14)
    p.block(26, 14, 27, 15)
    # ruinas y faroles de los montaraces
    for rx, ry in [(10, 8), (11, 12), (9, 18), (8, 27), (10, 31), (20, 47), (9, 50), (21, 53)]:
        p.add('ruin', x=rx, y=ry)
    for tx, ty in [(14, 36), (19, 36), (14, 44), (19, 44), (14, 21)]:
        p.add('torch', x=tx, y=ty)
    for y in range(H):
        for x in range(W):
            if p.ground[y][x] != 'g':
                p.reserved.add((x, y))
                for dx in (-1, 0, 1):
                    p.reserved.add((x + dx, y))
    p.reserve(11, 36, 19, 44)
    p.reserve(18, 13, 27, 16)
    rng = np.random.default_rng(4)
    mask = [[(x < 23 or y > 30) and rng.random() < 0.8 for x in range(W)] for y in range(H)]
    p.auto_trees(mask, density=0.55)
    for x in range(23, W):          # laderas rocosas del este
        for y in range(0, 31):
            if p.ground[y][x] == 'g' and (x, y) not in p.reserved:
                p.block(x, y, x, y)
    events = [
        exit_ev('ithilien', 'dagorlad', 15, 0, 's'),
        exit_ev('ithilien', 'minas-tirith', 0, 40, 'e'),
        exit_ev('ithilien', 'minas-morgul', 29, 40, 'o'),
        sign(13, 22, 'Henneth Annûn: tras la cortina de agua vigilan los montaraces del Sur.'),
        sign(17, 36, 'La Encrucijada. El Rey Caído aún lleva una corona de flores.'),
    ]

    def post(bg):
        cliffs(bg, p, lambda x, y: x >= 23 and y <= 30 and p.ground[y][x] == 'g' and p.col[y][x] == '#')
    return finish(p, 'ithilien', events, (15, 1), post=post, extra={'zoom': ZM + '08-rutas-de-mordor.webp'})


def dagorlad():
    W, H = 30, 58
    p = MP(W, H, 'pantano', seed=5)
    rng = np.random.default_rng(9)
    for _ in range(26):   # charcas de la ciénaga
        x, y = int(rng.integers(1, 27)), int(rng.integers(1, 21))
        p.rect(x, y, x + int(rng.integers(1, 4)), y + int(rng.integers(0, 2)), 'w')
    path = [(15, 0), (15, 3), (12, 3), (12, 6), (17, 6), (17, 9), (11, 9), (11, 12), (16, 12), (16, 15), (13, 15),
            (13, 18), (15, 18), (15, 57)]
    p.line(path, 'p', 1)
    p.line([(15, 44), (29, 44)], 'p', 1)
    for y in range(H):
        for x in range(W):
            if p.ground[y][x] == 'b':
                p.bridge_dir.setdefault((x, y), 'h')
    for rx, ry in [(5, 28), (22, 30), (8, 38), (24, 50), (6, 52), (20, 36), (3, 45), (11, 49)]:
        p.add('rock', x=rx, y=ry)
    for rx, ry in [(9, 33), (21, 41), (7, 47)]:
        p.add('ruin', x=rx, y=ry)
    for k in range(40):   # restos de la antigua batalla: piedras, yelmos, arbustos secos
        x, y = int(rng.integers(1, 29)), int(rng.integers(23, 56))
        if p.ground[y][x] == 'g' and abs(x - 15) > 1 and abs(y - 44) > 1:
            p.add('rock' if k % 3 else 'bush', x=x, y=y)
    for y in range(H):
        for x in range(W):
            if p.ground[y][x] != 'g':
                p.reserved.add((x, y))
    mask = [[y < 22 and rng.random() < 0.5 for x in range(W)] for y in range(H)]
    p.auto_trees(mask, density=0.35)
    events = [
        exit_ev('dagorlad', 'anduin', 15, 0, 's'),
        exit_ev('dagorlad', 'ithilien', 15, 57, 'n'),
        exit_ev('dagorlad', 'morannon', 29, 44, 'o'),
        sign(14, 23, 'Llanura de Dagorlad. Las luces de la ciénaga engañan al caminante: no dejes la pasarela.'),
        sign(26, 43, 'Hacia la Puerta Negra.'),
    ]
    return finish(p, 'dagorlad', events, (15, 1), extra={'zoom': ZM + '08-rutas-de-mordor.webp'})


def morannon():
    W, H = 30, 46
    p = MP(W, H, 'mordor', seed=13)
    p.line([(14, 0), (14, 45)], 'p', 2)
    p.line([(3, 20), (27, 20)], 'p', 1)
    p.line([(3, 20), (3, 12), (7, 12)], 'p', 1)
    p.line([(27, 20), (27, 26), (23, 26)], 'p', 1)
    # ríos de lava
    p.line([(0, 6), (6, 8), (10, 7), (12, 9)], 'w', 2)
    p.line([(17, 9), (22, 7), (29, 9)], 'w', 2)
    p.line([(0, 28), (7, 26), (11, 29)], 'w', 2)
    p.line([(18, 30), (24, 32), (29, 30)], 'w', 2)
    # Puerta Negra: muralla de dos tramos y torres de los Dientes
    p.add('tower', x0=0, y0=35, x1=12, y1=38, glow='#ff4a1a', y=38)
    p.add('tower', x0=17, y0=35, x1=29, y1=38, glow='#ff4a1a', y=38)
    p.add('tower', x0=7, y0=29, x1=11, y1=34, glow='#ffb02a', y=34)
    p.add('tower', x0=18, y0=29, x1=22, y1=34, glow='#ffb02a', y=34)
    p.add('tower', x0=6, y0=9, x1=9, y1=11, door=None, y=11)
    for tx, ty in [(13, 39), (16, 39), (13, 33), (16, 33), (12, 19), (17, 19), (12, 21), (17, 21), (4, 13), (26, 25)]:
        p.add('torch', x=tx, y=ty)
    for sx, sy in [(2, 2), (5, 16), (9, 24), (24, 4), (26, 14), (21, 23), (6, 42), (24, 43), (20, 14), (8, 3)]:
        p.add('spire', x=sx, y=sy)
    spires(p, 45, 31)
    events = [
        exit_ev('morannon', 'dagorlad', 14, 45, 'n'),
        exit_ev('morannon', 'barad-dur', 14, 0, 's'),
        sign(17, 41, 'El Morannon, la Puerta Negra. Sus hojas sólo se abren para las huestes del Señor Oscuro.'),
    ]

    def post(bg):
        mordor_ground(bg, p, 31)
        # arco de la puerta entre los dos tramos de muralla
        bg[35 * T:36 * T, 13 * T:17 * T] = hexc('#1a1414')
        bg[36 * T:39 * T, 13 * T:13 * T + 3] = hexc('#2a2220')
        bg[36 * T:39 * T, 17 * T - 3:17 * T] = hexc('#2a2220')
    return finish(p, 'morannon', events, (14, 44), post=post, lava=True,
                  extra={'zoom': ZM + '01-morannon-y-barad-dur.webp'})


def barad_dur():
    W, H = 36, 46
    p = MP(W, H, 'mordor', seed=17)
    p.line([(17, 45), (17, 28)], 'p', 2)
    p.line([(0, 28), (35, 28)], 'p', 1)
    p.line([(8, 28), (8, 16)], 'p', 1)
    p.line([(27, 28), (27, 17)], 'p', 1)
    p.rect(2, 31, 9, 38, 'o')     # campamento orco (Gorgoroth occidental)
    p.line([(5, 28), (5, 31)], 'p', 1)
    p.line([(0, 12), (4, 14), (5, 20), (2, 24)], 'w', 2)
    p.line([(13, 4), (15, 12), (14, 20), (20, 24), (22, 33), (30, 36), (35, 40)], 'w', 2)
    p.line([(31, 2), (33, 10), (35, 12)], 'w', 1)
    p.add('volcano', x0=3, y0=2, x1=13, y1=15, door=(8, 15), y=15)
    p.add('tower', x0=22, y0=5, x1=32, y1=16, door=(27, 16), glow='#ff6a1a', y=16)
    p.add('eye', x=27, y=2)
    for tx, ty in [(7, 32), (6, 36), (4, 33)]:
        p.add('tent', x=tx, y=ty)
    p.add('fire', x=4, y=36)
    for tx, ty in [(16, 27), (19, 27), (26, 18), (28, 18), (9, 18), (7, 18), (16, 36), (19, 36), (2, 27), (32, 27)]:
        p.add('torch', x=tx, y=ty)
    for sx, sy in [(1, 41), (11, 42), (25, 41), (33, 22), (12, 22), (21, 37), (30, 31), (2, 18)]:
        p.add('spire', x=sx, y=sy)
    spires(p, 50, 37)
    events = [
        exit_ev('barad-dur', 'morannon', 17, 45, 'n'),
        exit_ev('barad-dur', 'cirith-ungol', 0, 28, 'e'),
        door_ev('barad-dur', 1, 27, 16, 'Barad-dûr'),
        {'t': 'puerta', 'id': 'puerta-monte', 'x': 8, 'y': 15, 'a': 'barad-dur-interior-monte', 'p': 'salida', 'llega': 's',
         'nombre': 'Sammath Naur'},
        sign(10, 30, 'Campamento de Gorgoroth. Huele a hierro quemado.'),
    ]
    return finish(p, 'barad-dur', events, (17, 44), lava=True, post=lambda bg: mordor_ground(bg, p, 37, 90), extra={'zoom': ZM + '03-torre-de-barad-dur.webp'})


def minas_morgul():
    W, H = 28, 42
    p = MP(W, H, 'morgul', seed=19)
    p.line([(0, 3), (22, 3), (22, 0)], 'p', 1)
    p.line([(13, 3), (13, 10)], 'p', 2)
    p.line([(0, 6), (27, 6)], 'w', 2)            # Morgulduin
    p.rect(4, 11, 23, 37, 'o')
    p.add('tower', x0=0, y0=9, x1=12, y1=10, glow='#8affd0', y=10)
    p.add('tower', x0=15, y0=9, x1=27, y1=10, glow='#8affd0', y=10)
    p.add('tower', x0=2, y0=11, x1=3, y1=39, glow='#8affd0', y=39)
    p.add('tower', x0=24, y0=11, x1=25, y1=39, glow='#8affd0', y=39)
    p.add('tower', x0=4, y0=38, x1=23, y1=40, glow='#8affd0', y=40)
    p.add('tower', x0=9, y0=17, x1=18, y1=29, door=(13, 29), glow='#7dffcf', y=29)
    for sx, sy in [(10, 16), (17, 16)]:
        p.add('spire', x=sx, y=sy)
    for tx, ty in [(12, 11), (15, 11), (6, 14), (21, 14), (6, 34), (21, 34), (11, 31), (16, 31)]:
        p.add('torch', x=tx, y=ty)
    for rx, ry in [(6, 22), (21, 22), (6, 27), (21, 27)]:
        p.add('statue', x=rx, y=ry)
    for y in range(0, 6):
        for x in range(W):
            if p.ground[y][x] == 'g':
                p.block(x, y, x, y)
    events = [
        exit_ev('minas-morgul', 'ithilien', 0, 3, 'e'),
        exit_ev('minas-morgul', 'cirith-ungol', 22, 0, 's'),
        door_ev('minas-morgul', 1, 13, 29, 'Torre de Minas Morgul'),
        sign(20, 3, 'Las escaleras de Cirith Ungol suben por la garganta de la montaña.'),
    ]

    def post(bg):
        cliffs(bg, p, lambda x, y: y < 6 and p.ground[y][x] == 'g')
        bg[9 * T:11 * T, 13 * T:15 * T] = hexc('#0e1418')
    return finish(p, 'minas-morgul', events, (1, 3), post=post, extra={'zoom': ZM + '04-minas-morgul-exterior.webp'})


def cirith_ungol():
    W, H = 30, 44
    p = MP(W, H, 'mordor', seed=23)
    route = [(22, 43), (22, 36), (16, 36), (16, 30), (24, 30), (24, 22), (18, 22), (18, 12)]
    p.line(route, 'p', 1)
    p.line([(18, 12), (27, 12), (27, 7), (29, 7)], 'p', 1)
    p.rect(14, 12, 22, 13, 'o')
    p.add('tower', x0=13, y0=2, x1=23, y1=11, door=(18, 11), glow='#ff3a1a', y=11)
    p.add('spire', x=18, y=1)
    p.add('cave', x=25, y=22)
    for tx, ty in [(17, 11), (19, 11), (21, 35), (15, 29), (25, 21), (26, 13)]:
        p.add('torch', x=tx, y=ty)
    on = {(x, y) for y in range(H) for x in range(W) if p.ground[y][x] in 'po'}
    for y in range(H):
        for x in range(W):
            if (x, y) not in on:
                p.block(x, y, x, y)
    events = [
        exit_ev('cirith-ungol', 'minas-morgul', 22, 43, 'n'),
        exit_ev('cirith-ungol', 'barad-dur', 29, 7, 'o'),
        door_ev('cirith-ungol', 1, 25, 22, 'Guarida de la araña', llega='o'),
        door_ev('cirith-ungol', 2, 18, 11, 'Torre de Cirith Ungol'),
    ]
    vertical = [(x, y) for (x, y) in on if p.ground[y][x] == 'p' and
                (x, y - 1) in on and (x, y + 1) in on and (x - 1, y) not in on and (x + 1, y) not in on]

    def post(bg):
        cliffs(bg, p, lambda x, y: (x, y) not in on and not (12 <= x <= 24 and y <= 11) and p.ground[y][x] == 'g' and p.col[y][x] == '#')
        mordor_ground(bg, p, 41, 0)
        stairs(bg, vertical, (70, 54, 52))
    return finish(p, 'cirith-ungol', events, (22, 42), post=post, extra={'zoom': ZM + '06-cirith-ungol-exterior.webp'})


# ---------------------------------------------------------------- interiores
ROOMS = {
    'barad-dur': ('barad-dur-plantas.webp', 2, 2, ['Armería de Barad-dûr', 'Cuarteles de la torre', 'Salón del abismo', 'Cumbre del Ojo']),
    'minas-morgul': ('minas-morgul-interiores.webp', 2, 2, ['Salón de la puerta pálida', 'Sala de la media luna', 'Nave de los espectros', 'Cripta del lago verde']),
    'cirith-ungol': ('cirith-ungol-interiores.webp', 2, 2, ['Guarida de la araña', 'Almacén de la torre', 'Celdas de la torre', 'Sala alta de Cirith Ungol']),
}
ZOOM_INT = {'barad-dur': '03-torre-de-barad-dur.webp', 'minas-morgul': '05-minas-morgul-interiores.webp',
            'cirith-ungol': '07-cirith-ungol-interiores.webp'}
K = 3   # ampliación entera (vecino más próximo) de las láminas reducidas


def upstairs(sc):
    """Casilla de escalera: suelo alcanzable más alto, con suelo debajo y muro encima."""
    w, h, col = sc['w'], sc['h'], sc['col']
    ex = next(e for e in sc['eventos'] if e['id'] == 'salida')
    reach = bfs(col, w, h, (ex['x'], ex['y']))
    cand = [(x, y) for (x, y) in reach if y > 0 and col[(y - 1) * w + x] == '#' and (x, y + 1) in reach
            and abs(y - ex['y']) > 3]
    if not cand:   # sin muro encima: la casilla más lejana de la entrada
        cand = [(x, y) for (x, y) in reach if (x, y + 1) in reach and (x, y) != (ex['x'], ex['y'])]
        cand.sort(key=lambda c: -(abs(c[0] - ex['x']) + abs(c[1] - ex['y'])))
        return cand[0]
    cand.sort(key=lambda c: (c[1], -abs(c[0] - ex['x'])))
    return cand[0]


def room_scene(src_img, sid, zona, nombre, back, nxt):
    d = ensure(os.path.join(WORK, 'mordor'))
    path = os.path.join(d, sid + '.png')
    src_img.resize((src_img.width * K, src_img.height * K), Image.NEAREST).save(path)
    sc, _ = interiores.process(path, sid, zona, nombre, 1.0, back, zoom_ref=ZM + ZOOM_INT.get(zona, '09-interiores-originales.webp'))
    jp = os.path.join(OUT, 'escenas', zona, sid + '.json')
    sc = json.load(open(jp))
    sc['fuente'] = f'01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x{K})'
    sc['bioma'] = MUNDO['zonas'][zona]['bioma']
    sc['musica'] = 'mordor'
    if sc['libres'] < 60:   # el suelo no se distinguió: sala diáfana bajo la franja del muro
        a = np.array(Image.open(path).convert('RGB')).astype(float)
        w, h = sc['w'], sc['h']
        ex = next(e for e in sc['eventos'] if e['id'] == 'salida')
        lum = np.zeros((h * T, w * T)); lum[:a.shape[0], :a.shape[1]] = a.mean(-1)
        content = (lum > 30).reshape(h, T, w, T).mean((1, 3)) > 0.6
        rows = np.where(content.any(1))[0]; cols_ = np.where(content.any(0))[0]
        top = rows.min() + max(3, (ex['y'] - rows.min()) // 3)
        g = np.full((h, w), '#')
        g[top:ex['y'], cols_.min() + 1:cols_.max()] = '.'
        g[ex['y'], ex['x']] = '.'
        g[ex['y'] - 1, ex['x']] = '.'
        sc['col'] = ''.join(''.join(r) for r in g)
        sc['libres'] = len(bfs(sc['col'], w, h, (ex['x'], ex['y'])))
        sc['piezas'] = interiores.front_pieces(g, w, h)
    if nxt:
        x, y = upstairs(sc)
        sc['eventos'].append({'t': 'puerta', 'id': 'sube', 'x': x, 'y': y, 'a': nxt, 'p': 'salida', 'llega': 's', 'nombre': 'Escalera'})
    json.dump(sc, open(jp, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'  {sid}: {sc["w"]}x{sc["h"]} libres={sc["libres"]}' + (' + escalera' if nxt else ''))
    return sc


def interiors():
    for zona, (fn, C, R, names) in ROOMS.items():
        im = Image.open(os.path.join(RM, fn)).convert('RGB')
        cw, rh = im.width // C, im.height // R
        crops = [im.crop((c * cw, r * rh, (c + 1) * cw, (r + 1) * rh)) for r in range(R) for c in range(C)]
        ids = [f'{zona}-interior-{i + 1}' for i in range(len(crops))]
        for i, (cimg, sid) in enumerate(zip(crops, ids)):
            if zona == 'cirith-ungol' and i == 0:      # la guarida es una sala aparte, con su propia boca
                back, nxt = ('cirith-ungol', 'puerta-1'), None
            elif zona == 'cirith-ungol':
                back = ('cirith-ungol', 'puerta-2') if i == 1 else (ids[i - 1], 'sube')
                nxt = ids[i + 1] if i + 1 < len(ids) else None
            else:
                back = (zona, 'puerta-1') if i == 0 else (ids[i - 1], 'sube')
                nxt = ids[i + 1] if i + 1 < len(ids) else None
            room_scene(cimg, sid, zona, names[i], back, nxt)
        MUNDO['zonas'][zona]['interiores'] = [[sid, n] for sid, n in zip(ids, names)]
    # Monte del Destino: sala única
    im = Image.open(os.path.join(RM, 'monte-del-destino-interior.webp')).convert('RGB')
    room_scene(im, 'barad-dur-interior-monte', 'barad-dur', 'Sammath Naur', ('barad-dur', 'puerta-monte'), None)
    MUNDO['zonas']['barad-dur']['interiores'].append(['barad-dur-interior-monte', 'Sammath Naur'])
    for z in ('barad-dur', 'minas-morgul', 'cirith-ungol'):
        d = os.path.join(OUT, 'escenas', z)
        for f in os.listdir(d):
            if '-interior-' in f and f.endswith('.json'):
                sid = f[:-5]
                if sid not in [s for s, _ in MUNDO['zonas'][z]['interiores']]:
                    os.remove(os.path.join(d, f))
    json.dump(MUNDO, open(MUNDO_P, 'w'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    for f in (ithilien, dagorlad, morannon, barad_dur, minas_morgul, cirith_ungol):
        f()
    interiors()
