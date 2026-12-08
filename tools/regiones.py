"""Exteriores de las 20 regiones con fondo aprobado (encuadres de zoom cosidos).

Colisión trazada a mano sobre la rejilla de 16 px (tools/regiones_spec.py):
  - sendas: polilíneas sólo con tramos cardinales (giros de 90°), anchura 1-3 casillas
  - areas: rectángulos transitables (plazas, prados, embarcaderos)
  - bloques: rectángulos que se restan (casas, farolas, vallas)
  - puertas: casilla de la puerta i -> <zona>-interior-i (portal «salida» del interior)
  - salidas: casilla de borde hacia la región vecina (portal a-<vecina> en ambos lados)
  - frente: rectángulos del fondo que se dibujan por delante de los actores (copas, arcos)
Uso: python3 tools/regiones.py [zona ...]
"""
import json, os, sys
import numpy as np
from PIL import Image
from common import OUT, WORK, REF, write_scene, bfs, ensure
from regiones_spec import SPEC

MUNDO = json.load(open(os.path.join(OUT, 'data', 'mundo.json')))
INWARD = {'n': 's', 's': 'n', 'e': 'o', 'o': 'e'}


def cells_of_path(pts, width):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 != x1 and y0 != y1:
            raise ValueError(f'tramo diagonal {(x0, y0)} -> {(x1, y1)}')
        if x0 == x1:
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for k in range(width):
                    out.append((x0 + k, y))
        else:
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for k in range(width):
                    out.append((x, y0 + k))
    if len(pts) == 1:
        out.append(pts[0])
    return out


def edge_dir(x, y, w, h):
    if x == 0: return 'o'
    if x == w - 1: return 'e'
    if y == 0: return 'n'
    if y == h - 1: return 's'
    return None


def water_cells(bg, w, h, col):
    """Casillas de agua (para el brillo animado): tono cian/azul dominante y no transitables."""
    a = bg[:h * 16, :w * 16].astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (b > r + 25) & (b > 90) & (g > r)
    frac = m.reshape(h, 16, w, 16).mean((1, 3))
    return [[x, y] for y in range(h) for x in range(w) if frac[y, x] > 0.45 and col[y][x] != '.']


def build(zona, spec):
    src = os.path.join(WORK, 'bg', zona + '.png')
    img = Image.open(src).convert('RGB')
    w, h = (img.width + 15) // 16, (img.height + 15) // 16
    bg = np.zeros((h * 16, w * 16, 3), np.uint8)
    arr = np.array(img)
    bg[:arr.shape[0], :arr.shape[1]] = arr
    if arr.shape[0] < h * 16:   # rellena el borde con la última fila
        bg[arr.shape[0]:, :arr.shape[1]] = arr[-1:]
    if arr.shape[1] < w * 16:
        bg[:, arr.shape[1]:] = bg[:, arr.shape[1] - 1:arr.shape[1]]
    col = [['#'] * w for _ in range(h)]

    def setc(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            col[y][x] = c

    for x0, y0, x1, y1 in spec.get('areas', []):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                setc(x, y, '.')
    for width, pts in spec.get('sendas', []):
        for x, y in cells_of_path(pts, width):
            setc(x, y, '.')
    for x0, y0, x1, y1 in spec.get('bloques', []):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                setc(x, y, '#')
    z = MUNDO['zonas'][zona]
    eventos = []
    for i, d in enumerate(spec.get('puertas', [])):
        x, y = d[0], d[1]
        llega = d[2] if len(d) > 2 else 's'
        n = i + 1
        name = z['interiores'][i][1] if i < len(z['interiores']) else f'Casa {n}'
        setc(x, y, '.')
        dx, dy = {'s': (0, 1), 'n': (0, -1), 'e': (1, 0), 'o': (-1, 0)}[llega]
        if col[y + dy][x + dx] != '.':
            raise ValueError(f'{zona}: la puerta {n} {(x, y)} no tiene casilla libre delante')
        eventos.append({'t': 'puerta', 'id': f'puerta-{n}', 'x': x, 'y': y, 'a': f'{zona}-interior-{n}', 'p': 'salida', 'llega': llega, 'nombre': name})
    for tgt, (x, y) in spec.get('salidas', {}).items():
        target = tgt.split('#')[0]
        # la salida se prolonga hasta el borde más cercano
        dist = {'o': x, 'e': w - 1 - x, 'n': y, 's': h - 1 - y}
        side = min(dist, key=dist.get)
        while edge_dir(x, y, w, h) is None or (side in 'eo' and x not in (0, w - 1)) or (side in 'ns' and y not in (0, h - 1)):
            setc(x, y, '.')
            x, y = {'o': (x - 1, y), 'e': (x + 1, y), 'n': (x, y - 1), 's': (x, y + 1)}[side]
            x, y = max(0, min(w - 1, x)), max(0, min(h - 1, y))
            if dist[side] > 6:
                raise ValueError(f'{zona}: salida a {target} lejos del borde')
        d = side
        if d is None:
            raise ValueError(f'{zona}: salida a {target} {(x, y)} no está en el borde')
        setc(x, y, '.')
        eid = f'a-{target}' + ('' if '#' not in tgt else '-' + tgt.split('#')[1])
        eventos.append({'t': 'salida', 'id': eid, 'x': x, 'y': y, 'a': target, 'p': f'a-{zona}', 'llega': INWARD[d], 'nombre': MUNDO['zonas'][target]['nombre']})
    # barcas: dos embarcaderos enlazados dentro de la misma escena (cruce de ríos)
    for k, ((x1, y1, d1), (x2, y2, d2)) in enumerate(spec.get('barcas', [])):
        setc(x1, y1, '.'); setc(x2, y2, '.')
        eventos.append({'t': 'puerta', 'id': f'barca-{k}-a', 'x': x1, 'y': y1, 'a': zona, 'p': f'barca-{k}-b', 'llega': d1, 'nombre': 'Barca'})
        eventos.append({'t': 'puerta', 'id': f'barca-{k}-b', 'x': x2, 'y': y2, 'a': zona, 'p': f'barca-{k}-a', 'llega': d2, 'nombre': 'Barca'})
    for x, y, texto in spec.get('carteles', []):
        col[y][x] = '#'
        eventos.append({'t': 'cartel', 'id': f'cartel-{x}-{y}', 'x': x, 'y': y, 'texto': texto})
    flat = ''.join(''.join(r) for r in col)
    first = next(e for e in eventos if e['t'] == 'salida')
    dx, dy = {'s': (0, 1), 'n': (0, -1), 'e': (1, 0), 'o': (-1, 0)}[first['llega']]
    inicio = spec.get('inicio', [first['x'] + dx, first['y'] + dy])
    seen = bfs(flat, w, h, inicio)
    # las barcas enlazan orillas: se propaga la alcanzabilidad por cada pareja
    pairs = [(e, next(o for o in eventos if o['id'] == e['p'])) for e in eventos if e['id'].startswith('barca-')]
    changed = True
    while changed:
        changed = False
        for a, b in pairs:
            if (a['x'], a['y']) in seen and (b['x'], b['y']) not in seen:
                seen |= bfs(flat, w, h, [b['x'], b['y']])
                changed = True
    bad = []
    for e in eventos:
        if e['t'] == 'cartel':
            continue
        if (e['x'], e['y']) not in seen:
            bad.append(e['id'])
    if bad:
        print(f'  !! {zona}: inalcanzables {bad}')
    piezas = []
    for x0, y0, x1, y1, *base in spec.get('frente', []):
        b = base[0] if base else y1
        piezas.append([x0 * 16, y0 * 16, (x1 - x0 + 1) * 16, (y1 - y0 + 1) * 16, (b + 1) * 16])
    fx = {'agua': water_cells(bg, w, h, col)}
    if spec.get('antorchas'):
        fx['antorchas'] = [[x * 16 + 8, y * 16 + 4] for x, y in spec['antorchas']]
    if spec.get('humo'):
        fx['humo'] = [[x * 16 + 8, y * 16] for x, y in spec['humo']]
    grupo = [g for g in os.listdir(os.path.join(REF, '01-mapas', 'regiones-wasd')) if os.path.isdir(os.path.join(REF, '01-mapas', 'regiones-wasd', g, zona))][0]
    scene = {
        'id': zona, 'zona': zona, 'tipo': 'exterior', 'nombre': z['nombre'], 'w': w, 'h': h,
        'inicio': inicio, 'eventos': eventos, 'fx': fx, 'bioma': z['bioma'], 'musica': z['musica'],
        'verificada': bool(spec.get('verificada', True)),
        'fuente': f'01-mapas/regiones-wasd/{grupo}/{zona}/zoom-exterior (encuadres cosidos)',
        'zoom': f'01-mapas/regiones-wasd/{grupo}/{zona}/03-vistas-in-game.webp',
        'libres': len(seen),
    }
    write_scene(scene, bg, pieces=piezas, col=col, fmt='webp')
    miniature(zona, bg)
    return scene, len(seen), bad


def miniature(zona, bg):
    im = Image.fromarray(bg)
    k = 320 / im.width
    im.resize((320, max(1, int(im.height * k))), Image.BOX).save(
        os.path.join(OUT, 'escenas', zona, zona + '.miniatura.webp'), quality=80)


if __name__ == '__main__':
    only = sys.argv[1:]
    for zona, spec in SPEC.items():
        if only and zona not in only:
            continue
        sc, n, bad = build(zona, spec)
        print(f'{zona}: {sc["w"]}x{sc["h"]} libres={n} eventos={len(sc["eventos"])}' + (' FALLOS' if bad else ''))
