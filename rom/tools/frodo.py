"""Prueba 2: Frodo sustituye al protagonista de HeartGold (sprite de mundo, NARC a/0/8/1).

Fuente: referencias/03-kit-jugable/arte/marcha.png, fila «14-1-frodo» (celdas de 80 px, ancla 40,70;
direcciones sur, oeste, este, norte; 4 poses por dirección: reposo, paso A, reposo, paso B).
Destino: BTX0 del protagonista (archivo 69 «hero» y 70 «heroine»): 32 texturas de 32x32 en 16 colores.
  0-3 norte · 4-7 sur · 8-11 oeste · 12-15 este (andar)   16-31 mismo orden (correr)
Se conserva la escala del motor: la figura mide lo mismo que el protagonista original (23 px de alto,
pies en la fila 29) y la cámara no se toca.
"""
import json
import os
import sys

import ndspy.narc
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from btx import BTX  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARTE = os.path.join(ROOT, 'referencias', '03-kit-jugable', 'arte')
ALTO, PIE_Y, CENTRO_X = 23, 29, 16
DIR_SRC = {'sur': 0, 'oeste': 1, 'este': 2, 'norte': 3}
DIR_HGSS = ['norte', 'sur', 'oeste', 'este']
PERSONAJE = '14-1-frodo'
ARCHIVOS = (69, 70)      # hero, heroine (sea cual sea el género elegido, el protagonista es Frodo)


def fotogramas(personaje=PERSONAJE):
    """Recorta las 16 poses (4 direcciones x reposo/paso/reposo/paso) a la misma escala."""
    meta = json.load(open(os.path.join(ARTE, 'marcha.json')))
    atlas = Image.open(os.path.join(ARTE, 'marcha.png')).convert('RGBA')
    fila = meta['filas'][personaje]
    cel = meta['celda']
    a = np.array(atlas.crop((0, fila * cel, 16 * cel, fila * cel + cel)))[:, :, 3] > 100
    ys = np.where(a.any(1))[0]
    xs = np.concatenate([np.where(a[:, k * cel:(k + 1) * cel].any(0))[0] for k in range(16)])
    y0, y1 = ys.min(), ys.max() + 1
    x0, x1 = xs.min(), xs.max() + 1
    poses = {}
    for d, di in DIR_SRC.items():
        poses[d] = [atlas.crop(((di * 4 + k) * cel + x0, fila * cel + y0, (di * 4 + k) * cel + x1, fila * cel + y1))
                    for k in range(4)]
    return [p for d in DIR_HGSS for p in poses[d]]


def cuantizar(poses, n=15, luz=1.0):
    """Paleta común de 15 colores (k-means) + transparente; reducción por color dominante y contorno.

    Devuelve (paleta, 32 fotogramas de 32x32 en índices) en el orden de HGSS."""
    import colorsys
    from pixelart import outline, paleta, reduce_mode
    px = np.concatenate([np.array(c)[:, :, :3][np.array(c)[:, :, 3] > 128] for c in poses])
    P = paleta(px, n)
    n = len(P)
    dark = int(np.argmin(P.sum(1)))
    for j in range(n):           # algo más de luz y saturación, como la paleta del Eco (el contorno no se toca)
        if j == dark:
            continue
        h, l, s_ = colorsys.rgb_to_hls(*(P[j] / 255))
        r, g, b = colorsys.hls_to_rgb(h, min(1, l * 1.12 * luz + 0.02), min(1, s_ * 1.12))
        P[j] = (r * 255, g * 255, b * 255)
    frames = []
    for c in poses:
        w = round(c.width * ALTO / c.height)
        ix = reduce_mode(c, (w, ALTO), P, dark=dark, w_dark=0.4)
        full = np.full((32, 32), -1)
        ox, oy = CENTRO_X - w // 2, PIE_Y + 1 - ALTO
        full[oy:oy + ALTO, ox:ox + w] = ix
        frames.append(full)
    # Pasos al estilo del Eco: el tronco sube 1 px y las piernas se alternan (una apoyada y estirada
    # hasta la fila 30, la otra levantada). Las poses de paso del arte fuente apenas separan las
    # piernas y a 23 px la diferencia desaparecía: Frodo «patinaba».
    for d in range(4):
        reposo = frames[4 * d]
        for s, adelante in ((1, 0), (3, 1)):
            frames[4 * d + s] = paso(reposo, adelante)
    # Como en el Eco original (hero.13-16 = espejo de hero.9-12): el este es el oeste reflejado, con los
    # pasos cruzados para que avance la otra pierna. El 3/4 del arte fuente se lee mal a 23 px.
    oeste = frames[8:12]
    frames[12:16] = [f[:, ::-1] for f in (oeste[0], oeste[3], oeste[2], oeste[1])]
    out = [(outline(f, dark) + 1).flatten().tolist() for f in frames]
    pal = [(255, 0, 255)] + [tuple(int(v) for v in c) for c in P]
    return pal, out + out          # correr reutiliza los fotogramas de andar


CADERA = PIE_Y - 5     # filas CADERA..PIE_Y = piernas y pies


def paso(reposo, lado):
    """Fotograma de paso a partir del reposo: tronco 1 px arriba; pierna `lado` (0 izq., 1 der.)
    apoyada y alargada 1 px, la otra levantada 1 px."""
    f = np.full_like(reposo, -1)
    f[:CADERA - 1] = reposo[1:CADERA]           # tronco y cabeza suben
    f[CADERA - 1] = reposo[CADERA - 1]          # la cintura se estira para no abrir hueco
    cols = np.where((reposo[CADERA:PIE_Y + 1] >= 0).any(0))[0]
    mid = (cols.min() + cols.max() + 1) // 2 if len(cols) else CENTRO_X
    piernas = reposo[CADERA:PIE_Y + 1]
    izq, der = np.zeros(32, bool), np.zeros(32, bool)
    izq[:mid] = True
    der[mid:] = True
    apoyo, alzada = (izq, der) if lado == 0 else (der, izq)
    # pierna de apoyo: igual, más una fila extra de pie (fila 30)
    f[CADERA:PIE_Y + 1, apoyo] = piernas[:, apoyo]
    f[PIE_Y + 1, apoyo] = reposo[PIE_Y, apoyo]
    # pierna alzada: sube 1 px
    f[CADERA - 1:PIE_Y, alzada] = np.where(piernas[:, alzada] >= 0, piernas[:, alzada], f[CADERA - 1:PIE_Y, alzada])
    return f


def aplicar_btx(data, frames_idx, pal):
    b = BTX(data)
    order = sorted(range(len(b.textures)), key=lambda k: int(b.textures[k]['name'].rsplit('.', 1)[1]))
    assert len(order) == 32 and all(b.textures[k]['w'] == 32 and b.textures[k]['fmt'] == 3 for k in order)
    for j, k in enumerate(order):
        b.set_indices(k, frames_idx[j])
    b.set_palette(0, pal)
    return bytes(b.d)


def apply(rom):
    pal, idx = cuantizar(fotogramas())
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    for f in ARCHIVOS:
        narc.files[f] = aplicar_btx(narc.files[f], idx, pal)
    rom.setFileByName('a/0/8/1', narc.save())


def preview(path):
    pal, idx = cuantizar(fotogramas())
    sheet = Image.new('RGBA', (32 * 16, 64), (72, 120, 72, 255))
    for j in range(32):
        im = Image.new('RGBA', (32, 32))
        im.putdata([pal[v] + ((0,) if v == 0 else (255,)) for v in idx[j]])
        sheet.alpha_composite(im, ((j % 16) * 32, (j // 16) * 32))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(path)


if __name__ == '__main__':
    preview(sys.argv[1] if len(sys.argv) > 1 else 'frodo_preview.png')
