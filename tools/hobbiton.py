"""Reconstrucción fiel por casillas del exterior de Hobbiton (36 x 72) a partir de
referencias/01-mapas/hobbiton/mapa.webp y puertas.csv. Escala de juego 0,643 del original 887 x 1774."""
import csv, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from common import REF, write_scene, bfs
from painter import Painter
from classify import hsv

W, H = 36, 72


def tree_mask():
    im = Image.open(os.path.join(REF, '01-mapas/hobbiton/mapa.webp')).convert('RGB')
    a = np.array(im.resize((W * 8, H * 8), Image.LANCZOS))
    h, s, v = hsv(a)
    dark = ((v < 0.45) & (h > 60) & (h < 160)).reshape(H, 8, W, 8).mean((1, 3))
    return dark > 0.22


DOOR_COLORS = {
    '01': '#3f8f3a', '02': '#3f8f3a', '03': '#1f9a96', '04': '#e0b030', '05': '#c98a3a', '06': '#2f6fd0',
    '07': '#c8342c', '08': '#c8342c', '09': '#2f6fd0', '10': '#1f9a96', '11': '#efe2b8', '12': '#2f6fd0',
    '13': '#2f6fd0', '14': '#e0b030', '15': '#e39a2a', '16': '#8a5a2e', '17': '#8a5a2e', '18': '#6b4423',
}


def build():
    p = Painter(W, H, 'comarca', seed=11)
    # ---- agua (bordes naturales) ----
    p.line([(5, 0), (3, 2), (0, 5)], 'w', 2)
    p.line([(35, 16), (31, 22), (31, 31), (28, 34), (26, 36), (26, 41), (30, 42), (30, 65), (23, 66)], 'w', 2)
    p.line([(0, 49), (3, 54), (3, 58), (11, 58), (12, 64), (20, 65), (22, 65)], 'w', 2)
    p.line([(22, 65), (22, 71)], 'w', 2)
    # ---- caminos (solo tramos cardinales) ----
    paths = [
        [(17, 5), (17, 28)],                                  # Bolsón Cerrado -> Árbol de la Fiesta
        [(5, 9), (5, 10), (7, 10), (7, 15)],                  # casa verde
        [(0, 15), (32, 15)],                                  # calle norte
        [(12, 12), (12, 15)], [(21, 12), (21, 15)], [(27, 12), (27, 15)], [(32, 12), (32, 15)],
        [(7, 15), (7, 24), (10, 24), (10, 28), (12, 28)],     # bajada oeste
        [(30, 15), (30, 31)],                                 # bajada este
        [(22, 31), (35, 31)],                                 # puente del noreste y salida este
        [(27, 30), (27, 31)],
        [(12, 28), (22, 28)], [(12, 38), (22, 38)], [(12, 28), (12, 38)], [(22, 28), (22, 38)],  # anillo
        [(6, 30), (6, 31), (12, 31)],
        [(4, 36), (4, 37), (12, 37)],
        [(5, 42), (5, 44), (17, 44)],
        [(17, 38), (17, 70)],                                 # camino del sur
        [(22, 38), (22, 40), (28, 40)],                       # al molino
        [(9, 54), (9, 56)], [(0, 56), (17, 56)],              # calle del canal y salida oeste
        [(17, 57), (27, 57)],
        [(8, 63), (17, 63)],
        [(7, 68), (7, 70), (21, 70)],
    ]
    for pts in paths:
        p.line(pts, 'p', 1)
    # huertos
    for r in [(1, 42, 3, 43), (14, 12, 15, 13), (9, 12, 10, 13), (23, 17, 26, 18), (2, 18, 4, 19), (24, 45, 27, 46), (11, 47, 14, 47)]:
        p.rect(*r, 's')
    # ---- smials (cúpula + fachada con puerta del CSV) ----
    rows = list(csv.DictReader(open(os.path.join(REF, '01-mapas/hobbiton/puertas.csv'), encoding='utf-8-sig')))
    mounds = {
        '01': (13, 1, 22, 4, (17, 4)), '02': (2, 5, 8, 8, (5, 8)), '03': (0, 11, 6, 14, (3, 14)),
        '04': (9, 8, 15, 11, (12, 11)), '05': (18, 8, 24, 11, (21, 11)), '06': (25, 8, 29, 11, (27, 11)),
        '07': (30, 8, 35, 11, (32, 11)), '08': (3, 26, 9, 29, (6, 29)), '09': (1, 32, 7, 35, (4, 35)),
        '10': (2, 38, 8, 41, (5, 41)), '11': (24, 26, 29, 29, (27, 29)), '12': (6, 50, 12, 53, (9, 53)),
        '13': (5, 60, 11, 62, (8, 62)), '14': (24, 53, 29, 56, (27, 56)), '15': (12, 67, 18, 69, (15, 69)),
    }
    events = []
    for r in rows:
        i = r['id']
        nombre = r['edificio']
        target = f'hobbiton-interior-{int(i)}'
        if i in mounds:
            x0, y0, x1, y1, door = mounds[i]
            p.add('mound', x0=x0, y0=y0, x1=x1, y1=y1, door=door, color=DOOR_COLORS[i], y=y1)
            p.reserve(x0, y0 - 1, x1, y1 + 1)
        elif i == '16':
            door = (21, 56)
            p.add('building', x0=19, y0=54, x1=23, y1=56, door=door, style='almacen', y=56)
            p.reserve(19, 53, 23, 57)
        elif i == '17':
            door = (28, 39)
            p.add('building', x0=28, y0=35, x1=34, y1=39, door=door, style='molino', y=39)
            p.add('wheel', x=27, y=38, h=0)
            p.reserve(27, 34, 34, 40)
        elif i == '18':
            door = (7, 67)
            p.add('building', x0=2, y0=64, x1=10, y1=67, door=door, style='taberna', y=67)
            p.reserve(1, 63, 11, 68)
        events.append({'t': 'puerta', 'id': f'puerta-{i}', 'x': door[0], 'y': door[1], 'a': target, 'p': 'salida',
                       'llega': 's', 'nombre': nombre, 'color': DOOR_COLORS[i]})
    # Árbol de la Fiesta con bancos
    p.add('bigtree', x=17, y=35, r=46)
    p.block(14, 31, 20, 35)
    p.reserve(13, 29, 21, 37)
    for bx, by in [(14, 37), (20, 37), (13, 33), (21, 33)]:
        p.add('bench', x=bx, y=by)
    # prado de ovejas
    p.add('fence', x0=19, y0=59, x1=29, y1=64, y=64)
    p.reserve(19, 58, 29, 64)
    # letreros, faroles y vallas de huerto
    for sx, sy in [(1, 14), (1, 55), (34, 30), (16, 27), (18, 43)]:
        p.add('sign', x=sx, y=sy)
        p.reserve(sx, sy, sx, sy)
    for lx, ly in [(16, 6), (18, 6), (11, 29), (23, 29), (16, 57), (6, 69)]:
        p.add('lamp', x=lx, y=ly)
        p.reserve(lx, ly, lx, ly)
    for cx, cy in [(24, 54), (18, 58)]:
        pass
    # reservar caminos y entorno inmediato de puertas
    for y in range(H):
        for x in range(W):
            if p.ground[y][x] != 'g':
                p.reserved.add((x, y))
    p.reserve(15, 5, 20, 6)
    # árboles a partir de la planta
    p.auto_trees(tree_mask(), density=0.9)
    # ---- salidas ----
    events += [
        {'t': 'salida', 'id': 'a-oeste-comarca', 'x': 0, 'y': 15, 'a': 'oeste-comarca', 'p': 'a-hobbiton', 'llega': 'e', 'nombre': 'Oeste de la Comarca'},
        {'t': 'salida', 'id': 'a-oeste-comarca-2', 'x': 0, 'y': 56, 'a': 'oeste-comarca', 'p': 'a-hobbiton', 'llega': 'e', 'nombre': 'Oeste de la Comarca'},
        {'t': 'salida', 'id': 'a-bree-amon-sul', 'x': 35, 'y': 31, 'a': 'bree-amon-sul', 'p': 'a-hobbiton', 'llega': 'o', 'nombre': 'Bree y Amon Sûl'},
    ]
    bg, alto, pieces = p.render()
    col = p.col
    # comprobación de conectividad
    flat = ''.join(''.join(r) for r in col)
    reach = bfs(flat, W, H, (17, 27))
    missing = [e['id'] for e in events if (e['x'], e['y']) not in reach]
    if missing:
        print('NO ALCANZABLE:', missing)
    scene = {
        'id': 'hobbiton', 'zona': 'hobbiton', 'tipo': 'exterior', 'nombre': 'Hobbiton', 'w': W, 'h': H,
        'inicio': [17, 27], 'eventos': events, 'fx': p.fx, 'bioma': 'comarca', 'musica': 'comarca',
        'verificada': True, 'fuente': '01-mapas/hobbiton/mapa.webp + puertas.csv (reconstrucción por casillas)',
        'zoom': '01-mapas/hobbiton/hobbiton-zoom-jugabilidad.webp',
        'criaturas': [{'tipo': 'oveja', 'zona': [20, 60, 28, 63], 'n': 5}],
    }
    write_scene(scene, bg, alto, pieces, col)
    print('hobbiton ok, eventos', len(events))


if __name__ == '__main__':
    build()
