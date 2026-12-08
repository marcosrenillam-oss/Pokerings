"""Sprites propios que no existen en el reparto: oveja de la Comarca (4 direcciones, 5 columnas)."""
import json, os
from PIL import Image, ImageDraw
from common import OUT, save_png

CELL, AX, AY = 56, 28, 49
WOOL, WOOL_D, WOOL_L = (236, 232, 218), (196, 190, 172), (252, 250, 242)
FACE, FACE_D, LEG = (58, 50, 46), (34, 28, 26), (44, 38, 36)
OUTL = (70, 64, 58)


def body(d, cx, cy, w, h):
    d.ellipse([cx - w, cy - h, cx + w, cy + h], fill=WOOL, outline=OUTL)
    # rizos
    for k in range(-w + 3, w - 2, 4):
        d.point((cx + k, cy - h + 2), fill=WOOL_L)
        d.point((cx + k + 2, cy - h + 4), fill=WOOL_D)
    d.line([cx - w + 2, cy + h - 1, cx + w - 2, cy + h - 1], fill=WOOL_D)


def frame(direction, phase):
    im = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fy = AY  # suelo
    lift = [0, 0]
    if phase == 0: lift = [1, 0]
    if phase == 2: lift = [0, 1]
    if direction in ('e', 'o'):
        sgn = 1 if direction == 'e' else -1
        # patas
        for i, lx in enumerate((-6, -3, 4, 7)):
            up = lift[i % 2]
            d.line([AX + lx * sgn, fy - 5, AX + lx * sgn, fy - up], fill=LEG, width=2)
        body(d, AX, fy - 10, 11, 6)
        hx = AX + 11 * sgn
        d.ellipse([hx - 4, fy - 17, hx + 4, fy - 9], fill=FACE, outline=FACE_D)
        d.point((hx + 2 * sgn, fy - 14), fill=(240, 240, 230))
        d.line([hx - 3 * sgn, fy - 17, hx - 6 * sgn, fy - 15], fill=FACE_D, width=2)  # oreja
        d.ellipse([hx - 4 - 2 * sgn, fy - 20, hx + 2 - 2 * sgn, fy - 15], fill=WOOL_L, outline=OUTL)
    else:
        for i, lx in enumerate((-6, -2, 2, 6)):
            up = lift[i % 2]
            d.line([AX + lx, fy - 5, AX + lx, fy - up], fill=LEG, width=2)
        body(d, AX, fy - 10, 9, 7)
        if direction == 's':
            d.ellipse([AX - 4, fy - 14, AX + 4, fy - 5], fill=FACE, outline=FACE_D)
            d.point((AX - 2, fy - 10), fill=(240, 240, 230))
            d.point((AX + 2, fy - 10), fill=(240, 240, 230))
            d.line([AX - 8, fy - 13, AX - 5, fy - 12], fill=FACE_D, width=2)
            d.line([AX + 5, fy - 12, AX + 8, fy - 13], fill=FACE_D, width=2)
            d.ellipse([AX - 4, fy - 17, AX + 4, fy - 12], fill=WOOL_L, outline=OUTL)
        else:
            d.ellipse([AX - 3, fy - 19, AX + 3, fy - 14], fill=WOOL_L, outline=OUTL)
            d.line([AX, fy - 4, AX, fy - 2], fill=WOOL_D)
    return im


def sheet(fn):
    sh = Image.new('RGBA', (CELL * 5, CELL * 4), (0, 0, 0, 0))
    for r, dr in enumerate(('s', 'o', 'e', 'n')):
        for c, ph in enumerate((0, 1, 2, 1, 1)):
            f = fn(dr, ph)
            if c == 4:  # respiración: lana un píxel más alta
                f2 = Image.new('RGBA', f.size, (0, 0, 0, 0))
                f2.paste(f, (0, -1))
                f = f2
            sh.paste(f, (c * CELL, r * CELL))
    return sh


if __name__ == '__main__':
    save_png(sheet(frame), os.path.join(OUT, 'sprites', 'oveja.png'))
    p = os.path.join(OUT, 'data', 'sprites.json')
    meta = json.load(open(p))
    meta['reparto']['oveja'] = {'id': 'oveja', 'nombre': 'Oveja de la Comarca', 'alto': 20}
    json.dump(meta, open(p, 'w'), ensure_ascii=False, indent=1)
    print('oveja ok')
