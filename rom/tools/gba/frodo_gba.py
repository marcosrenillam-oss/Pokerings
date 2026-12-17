"""Frodo como protagonista de Esmeralda.

Parte del mismo Frodo aprobado en HeartGold (rom/tools/frodo.py: arte del kit, paleta de 15 colores, cabeza
grande y cuerpo corto, pasos con las piernas alternas) y lo ajusta a la medida del protagonista de Esmeralda:
fotogramas de 16 x 32, 21 px de alto, 14 de ancho, pies en la fila 30.

Esmeralda guarda al chico (Bruno/Brendan) andando y corriendo en 18 fotogramas seguidos de 16 x 32 (4bpp):
  0 sur · 1 norte · 2 oeste · 3-4 sur andando · 5-6 norte andando · 7-8 oeste andando  (el este es el oeste
  reflejado) · 9-17 lo mismo corriendo. Su paleta (etiqueta 0x1100) es la del protagonista."""
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

FOTOGRAMAS_CHICO = 0x4975F8      # 18 x 256 bytes
PALETA_CHICO = 0x4987F8          # 16 colores BGR555
ALTO, CHIBI = 21, dict(cabeza=11, ancho_cabeza=14, ancho_cuerpo=12)
# La flecha de los felpudos (y otros efectos) se pinta con la paleta del protagonista, colores 10, 14 y 15
# (verde, blanco y negro de Bruno): se conservan y Frodo usa los otros 12.
RESERVADOS = {10: (112, 200, 112), 14: (248, 248, 248), 15: (0, 0, 0)}
HUECOS = [i for i in range(1, 16) if i not in RESERVADOS]


def fotogramas():
    """Devuelve (paleta de 16 colores RGB, 18 fotogramas 32 x 16 de índices) en el orden de Esmeralda."""
    import frodo
    pal, idx = frodo.cuantizar(frodo.fotogramas(), n=len(HUECOS), alto=ALTO, chibi=CHIBI)
    assert len(pal) - 1 <= len(HUECOS)
    nueva = [pal[0]] + [(0, 0, 0)] * 15
    for k in range(1, len(pal)):
        nueva[HUECOS[k - 1]] = pal[k]
    for k, c in RESERVADOS.items():
        nueva[k] = c
    lut = np.array([0] + HUECOS[:len(pal) - 1])
    idx = [lut[np.array(f)].tolist() for f in idx]
    pal = nueva
    hg = [np.array(f).reshape(32, 32) for f in idx[:16]]       # norte, sur, oeste, este x (reposo, paso, reposo, paso)
    N, S, O = hg[0:4], hg[4:8], hg[8:12]
    orden = [S[0], N[0], O[0], S[1], S[3], N[1], N[3], O[1], O[3]]
    out = []
    for f in orden:
        assert not f[:, :8].any() and not f[:, 24:].any(), 'Frodo no cabe en 16 px de ancho'
        g = np.zeros((32, 16), int)
        g[1:] = f[:31, 8:24]                                      # pies de la fila 29 (HGSS) a la 30
        out.append(g)
    return pal, out + out                                         # correr: los mismos pasos


def a_4bpp(f):
    out = bytearray()
    for k in range(8):
        ty, tx = divmod(k, 2)
        t = f[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1)
        out += bytes(int(t[i]) | (int(t[i + 1]) << 4) for i in range(0, 64, 2))
    return bytes(out)


def paleta_bgr555(pal):
    import struct
    return b''.join(struct.pack('<H', (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)) for r, g, b in pal[:16])


def aplicar(rom):
    pal, fr = fotogramas()
    datos = b''.join(a_4bpp(f) for f in fr)
    assert len(datos) == 18 * 256
    rom.d[FOTOGRAMAS_CHICO:FOTOGRAMAS_CHICO + len(datos)] = datos
    rom.d[PALETA_CHICO:PALETA_CHICO + 32] = paleta_bgr555(pal)
    return dict(fotogramas=18, colores=len(HUECOS))


def muestra(ruta):
    from PIL import Image
    pal, fr = fotogramas()
    P = np.array(pal, np.uint8)
    im = np.zeros((32, 16 * 9, 3), np.uint8)
    for i, f in enumerate(fr[:9]):
        rgb = P[f]
        rgb[f == 0] = (112, 192, 160)
        im[:, 16 * i:16 * i + 16] = rgb
    Image.fromarray(im).resize((16 * 9 * 6, 32 * 6), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    muestra(sys.argv[1] if len(sys.argv) > 1 else 'frodo_gba.png')
