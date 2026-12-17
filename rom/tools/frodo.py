"""Prueba 2: Frodo sustituye al protagonista de HeartGold (sprite de mundo, NARC a/0/8/1).

Fuente: referencias/03-kit-jugable/arte/marcha.png, fila «14-1-frodo» (celdas de 80 px, ancla 40,70;
direcciones sur, oeste, este, norte; 4 poses por dirección: reposo, paso A, reposo, paso B).
Destino: BTX0 del protagonista (archivo 69 «hero» y 70 «heroine»): 32 texturas de 32x32 en 16 colores.
  0-3 norte · 4-7 sur · 8-11 oeste · 12-15 este (andar)   16-31 mismo orden (correr)
Dos modos (variable FRODO_MODO):
  hgss (por defecto, el aprobado): redibujado a la altura del Eco original (23 px, pies en la fila 29),
    con paso al estilo de HGSS.
  original: los píxeles del kit tal cual, a escala 1:1 (27x38 px). Como no caben en 32x32,
    el protagonista pasa a texturas de 64x64 (pies en la fila 61, como los Pokémon acompañantes) y a cartel
    de 64x64 en la tabla de gráficos del overlay 1. Solo se reducen los colores a los 15 que admite la DS.
La cámara y el zoom no se tocan en ninguno de los dos.
"""
import json
import os
import sys

import ndspy.narc
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from btx import BTX, redimensionar  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARTE = os.path.join(ROOT, 'referencias', '03-kit-jugable', 'arte')
ALTO, PIE_Y, CENTRO_X = 23, 29, 16
DIR_SRC = {'sur': 0, 'oeste': 1, 'este': 2, 'norte': 3}
DIR_HGSS = ['norte', 'sur', 'oeste', 'este']
PERSONAJE = '14-1-frodo'
ARCHIVOS = (69, 70)
ARCHIVOS_GUARDAR = (87, 88)   # savehero, saveheroine: pose mientras se guarda la partida
SUR_REPOSO = 4      # hero, heroine (sea cual sea el género elegido, el protagonista es Frodo)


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


def cuello(c):
    """Fila más estrecha entre el 20 % y el 45 % de la altura: separa la cabeza del cuerpo."""
    w = (np.array(c)[:, :, 3] > 100).sum(1)
    lo, hi = int(len(w) * 0.2), int(len(w) * 0.45)
    return lo + int(np.argmin(w[lo:hi]))


def _ancho_contenido(img):
    a = np.array(img)[:, :, 3] > 100
    xs = np.where(a.any(0))[0]
    return (xs.max() - xs.min() + 1) if len(xs) else img.width


def proporcion_hgss(c, P, dark, alto, cabeza, ancho_cabeza, ancho_cuerpo, corte=None):
    """Cabeza grande y cuerpo corto, como los personajes de HGSS (Eco: 23 px = 13 de cabeza + 10 de cuerpo,
    17 px de ancho). La cabeza se reduce poco (conserva el detalle) y el cuerpo se acorta y se estrecha."""
    from pixelart import reduce_mode
    y = round(corte * c.height) if corte else cuello(c)
    cab, cue = c.crop((0, 0, c.width, y)), c.crop((0, y, c.width, c.height))
    hw = max(1, round(c.width * ancho_cabeza / _ancho_contenido(cab)))
    bw = max(1, round(c.width * ancho_cuerpo / _ancho_contenido(cue)))
    ih = reduce_mode(cab, (hw, cabeza), P, dark=dark, w_dark=0.4)
    ib = reduce_mode(cue, (bw, alto - cabeza), P, dark=dark, w_dark=0.4)
    full = np.full((32, 32), -1)
    oy = PIE_Y + 1 - alto
    for ix, y0, w in ((ih, oy, hw), (ib, oy + cabeza, bw)):
        ox = CENTRO_X - w // 2
        x0, x1 = max(0, ox), min(32, ox + w)
        reg = ix[:, x0 - ox:x1 - ox]
        dst = full[y0:y0 + ix.shape[0], x0:x1]
        dst[reg >= 0] = reg[reg >= 0]
    return full


def cuantizar(poses, n=15, luz=1.0, alto=ALTO, chibi=None):
    """chibi: None (escala uniforme) o dict(cabeza=, ancho_cabeza=, ancho_cuerpo=) -> proporciones de HGSS."""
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
        if chibi:
            frames.append(proporcion_hgss(c, P, dark, alto, **chibi))
            continue
        w = round(c.width * alto / c.height)
        ix = reduce_mode(c, (w, alto), P, dark=dark, w_dark=0.4)
        full = np.full((32, 32), -1)
        ox, oy = CENTRO_X - w // 2, PIE_Y + 1 - alto
        full[oy:oy + alto, ox:ox + w] = ix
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


def original_1a1(personaje=PERSONAJE):
    """Las 16 poses del kit sin reescalar: cada celda de 80 px (ancla 40,70) se recorta a 64x64 de modo que
    el apoyo cae en (32, 61). Solo se cambian los colores al más parecido de una paleta de 15 (Lab)."""
    from pixelart import _lab, paleta
    meta = json.load(open(os.path.join(ARTE, 'marcha.json')))
    atlas = Image.open(os.path.join(ARTE, 'marcha.png')).convert('RGBA')
    fila, cel = meta['filas'][personaje], meta['celda']
    ax, ay = meta['ancla']
    x0, y0 = ax - 32, ay - 1 - 61               # la fila de los pies (ancla-1) va a la 61
    celdas = {}
    for d, di in DIR_SRC.items():
        celdas[d] = [np.array(atlas.crop(((di * 4 + k) * cel + x0, fila * cel + y0,
                                          (di * 4 + k) * cel + x0 + 64, fila * cel + y0 + 64))) for k in range(4)]
    orden = [c for d in DIR_HGSS for c in celdas[d]]
    px = np.concatenate([c[:, :, :3][c[:, :, 3] > 128] for c in orden])
    P = paleta(px, 15)
    LP = _lab(P)
    frames = []
    for c in orden:
        rgb = c[:, :, :3].reshape(-1, 3)
        ix = ((_lab(rgb)[:, None] - LP[None]) ** 2).sum(-1).argmin(1) + 1
        ix[c[:, :, 3].reshape(-1) <= 128] = 0
        frames.append(ix.tolist())
    pal = [(255, 0, 255)] + [tuple(int(v) for v in c) for c in P]
    pal += [(0, 0, 0)] * (16 - len(pal))
    return pal, frames + frames


def aplicar_btx(data, frames_idx, pal, lado=32):
    b = BTX(data)
    order = sorted(range(len(b.textures)), key=lambda k: int(b.textures[k]['name'].rsplit('.', 1)[1]))
    assert len(order) == 32 and all(b.textures[k]['w'] == lado and b.textures[k]['fmt'] == 3 for k in order)
    for j, k in enumerate(order):
        b.set_indices(k, frames_idx[j])
    b.set_palette(0, pal)
    return bytes(b.d)


MODO = os.environ.get('FRODO_MODO', 'hgss')
# Proporciones de HGSS (cabeza de 12 de 23 px y 19 de ancho, cuerpo de 15 de ancho), pedidas tras la Prueba 4.
CHIBI = dict(cabeza=12, ancho_cabeza=19, ancho_cuerpo=15)


def datos(modo=None):
    modo = modo or MODO
    if modo == 'original':
        return 64, *original_1a1()
    return 32, *cuantizar(fotogramas(), chibi=CHIBI)


def apply(rom, modo=None):
    lado, pal, idx = datos(modo)
    import owtable
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    if lado == 64:
        # La clase 7 (rutina y animaciones del protagonista) pasa a cartel de 64x64. Todos los archivos de
        # esa clase (andar, bici, surf, etc.) se pasan a 64x64; los que aún no son Frodo conservan su
        # dibujo de 32x32 centrado y con los pies en la misma fila (29 -> 61).
        for f in owtable.archivos_de_clase(rom, CLASE_PROTA):
            if f in ARCHIVOS:
                continue
            narc.files[f] = incrustar_64(narc.files[f])
        owtable.poner_cartel(rom, CLASE_PROTA, 0x0A)
    for f in ARCHIVOS:
        base = narc.files[f] if lado == 32 else redimensionar(narc.files[f], lado, lado)
        narc.files[f] = aplicar_btx(base, idx, pal, lado)
    if lado == 32:
        # Pose de guardar (savehero/saveheroine, 2 fotogramas mirando al sur): Frodo quieto mirando al sur.
        for f in ARCHIVOS_GUARDAR:
            b = BTX(narc.files[f])
            assert len(b.textures) == 2 and all(t['w'] == 32 and t['fmt'] == 3 for t in b.textures)
            for k in range(2):
                b.set_indices(k, idx[SUR_REPOSO])
            b.set_palette(0, pal)
            narc.files[f] = bytes(b.d)
    rom.setFileByName('a/0/8/1', narc.save())


CLASE_PROTA = 7


def incrustar_64(data):
    """Pasa un BTX de 32x32 a 64x64 con el mismo dibujo en (16, 32): pies de la fila 29 a la 61."""
    b = BTX(data)
    nuevo = BTX(redimensionar(data, 64, 64))
    for i, t in enumerate(b.textures):
        src = np.array(b.indices(i)).reshape(t['h'], t['w'])
        dst = np.zeros((64, 64), int)
        dst[32:32 + t['h'], 16:16 + t['w']] = src
        nuevo.set_indices(i, dst.flatten().tolist())
    return bytes(nuevo.d)


def preview(path, modo=None):
    lado, pal, idx = datos(modo)
    sheet = Image.new('RGBA', (lado * 16, lado * 2), (72, 120, 72, 255))
    for j in range(32):
        im = Image.new('RGBA', (lado, lado))
        im.putdata([pal[v] + ((0,) if v == 0 else (255,)) for v in idx[j]])
        sheet.alpha_composite(im, ((j % 16) * lado, (j // 16) * lado))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(path)


if __name__ == '__main__':
    preview(sys.argv[1] if len(sys.argv) > 1 else 'frodo_preview.png')
