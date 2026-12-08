"""Deriva los sprites de juego: protagonista (hoja original de Hobbiton) y 96 personajes (atlas de marcha).

Salida: public/assets/sprites/<id>.png  (4 filas: sur, oeste, este, norte; 5 columnas:
paso A, reposo, paso B, reposo, respiración) y public/assets/data/sprites.json.
"""
import json, os, csv
from PIL import Image
import numpy as np
from common import REF, OUT, down_rgba, outline, save_png, ensure

S = 0.70            # escala del atlas de marcha (celda 80 -> 56)
CELL = 56
ANCHOR = (28, 49)   # punto de apoyo (pies) dentro de la celda


def breath(fr):
    """Fotograma de respiración: el torso baja 1 px, los pies quedan anclados."""
    a = np.array(fr)
    ys = np.where(a[:, :, 3].any(1))[0]
    if len(ys) == 0:
        return fr
    top, bot = ys.min(), ys.max()
    cut = top + int((bot - top) * 0.62)
    b = a.copy()
    b[top + 1:cut + 1] = a[top:cut]
    b[top] = 0
    return Image.fromarray(b, 'RGBA')


def protagonist():
    im = Image.open(os.path.join(REF, '03-kit-jugable/arte/hobbit-sprites-original.png')).convert('RGBA')
    a = np.array(im)
    m = a[:, :, 3] > 100
    rows = m.any(1)
    bands, y = [], 0
    while y < len(rows):
        if rows[y]:
            y0 = y
            while y < len(rows) and rows[y]:
                y += 1
            bands.append((y0, y))
        y += 1
    # filas de la hoja original: frente, espalda, izquierda, derecha
    order_src = {'sur': 0, 'norte': 1, 'oeste': 2, 'este': 3}
    target_h = 27
    sheet = Image.new('RGBA', (CELL * 5, CELL * 4))
    for di, d in enumerate(['sur', 'oeste', 'este', 'norte']):
        y0, y1 = bands[order_src[d]]
        cols = m[y0:y1].any(0)
        segs, x = [], 0
        while x < len(cols):
            if cols[x]:
                x0 = x
                while x < len(cols) and cols[x]:
                    x += 1
                segs.append((x0, x))
            x += 1
        frames = []
        for (x0, x1) in segs:
            crop = im.crop((x0, y0, x1, y1))
            sub = np.array(crop)[:, :, 3] > 100
            ys = np.where(sub.any(1))[0]
            crop = crop.crop((0, ys.min(), crop.width, ys.max() + 1))
            s = target_h / crop.height
            fr = outline(down_rgba(crop, (max(1, round(crop.width * s)), target_h)), 0.6)
            frames.append(fr)
        stepA, idle, stepB = frames
        seq = [stepA, idle, stepB, idle]
        for fi, fr in enumerate(seq + [breath(idle)]):
            sheet.alpha_composite(fr, (di * 0 + fi * CELL + ANCHOR[0] - fr.width // 2, di * CELL + ANCHOR[1] + 1 - fr.height))
    save_png(sheet, os.path.join(OUT, 'sprites', 'protagonista.png'))


def cast():
    meta = json.load(open(os.path.join(REF, '03-kit-jugable/arte/marcha.json')))
    atlas = Image.open(os.path.join(REF, '03-kit-jugable/arte/marcha.png')).convert('RGBA')
    names = {}
    with open(os.path.join(REF, '02-personajes/personajes.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            names[r['carpeta PNG'].split('/')[-1]] = (r['id'], r['personaje'])
    out = {}
    for key, row in meta['filas'].items():
        sheet = Image.new('RGBA', (CELL * 5, CELL * 4))
        heights = []
        for di in range(4):
            frames = []
            for fi in range(4):
                c = atlas.crop(((di * 4 + fi) * 80, row * 80, (di * 4 + fi + 1) * 80, row * 80 + 80))
                fr = outline(down_rgba(c, (CELL, CELL)), 0.7)
                frames.append(fr)
                al = np.array(fr)[:, :, 3]
                ys = np.where(al.any(1))[0]
                if len(ys):
                    heights.append(int(ys.max() - ys.min() + 1))
            # ciclo: el atlas trae 4 poses; la 1 es la de reposo
            seq = frames + [breath(frames[0])]
            for fi, fr in enumerate(seq):
                sheet.alpha_composite(fr, (fi * CELL, di * CELL))
        save_png(sheet, os.path.join(OUT, 'sprites', key + '.png'))
        cid, nombre = names.get(key, (key, key))
        out[key] = {'id': cid, 'nombre': nombre, 'alto': max(heights) if heights else 0}
    return out


if __name__ == '__main__':
    ensure(os.path.join(OUT, 'sprites'))
    protagonist()
    cast_meta = cast()
    data = {'celda': CELL, 'ancla': ANCHOR, 'columnas': ['pasoA', 'reposo', 'pasoB', 'reposo', 'respira'],
            'filas': ['sur', 'oeste', 'este', 'norte'], 'reparto': cast_meta}
    ensure(os.path.join(OUT, 'data'))
    json.dump(data, open(os.path.join(OUT, 'data', 'sprites.json'), 'w'), ensure_ascii=False, indent=1)
    print('sprites:', len(cast_meta) + 1)
