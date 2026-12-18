"""Ovejas de Hobbiton: un personaje nuevo de 16 x 16 al estilo de Esmeralda que pasea por el corral.

No se borra ni se sustituye ningún gráfico del juego: la tabla de gráficos de personajes
(gObjectEventGraphicsInfoPointers, 239 entradas) se copia al espacio libre con una entrada más (la 239, la oveja) y
GetObjectEventGraphicsInfo acepta ese número (su comprobación «> 238» pasa a «> 239»).
La oveja usa la paleta de personajes 0x1106 (blancos, grises y negro), la misma que otros vecinos del juego, y la
animación y el resto de datos de un personaje normal de 16 x 16 (el número 11)."""
import struct

import numpy as np

BASE = 0x08000000
TABLA_GFX = 0x505620            # gObjectEventGraphicsInfoPointers
N_GFX = 239
LITERAL_TABLA = 0x8E6D8         # literal de GetObjectEventGraphicsInfo con la dirección de la tabla
CMP_LIMITE = 0x8E6C4            # cmp r1, #238 (si es mayor, se usa el 5)
MODELO = 11                     # personaje de 16 x 16 con la paleta 0x1106 y la animación normal
GFX_OVEJA = 239

# colores de la paleta 0x1106: 14 blanco, 11 gris claro, 12 gris, 13 gris oscuro, 7 casi negro, 1 piel
COL = {'.': 0, 'w': 14, 'l': 11, 'g': 12, 'o': 13, 'k': 7, 'p': 1}

OESTE = ["................",
         "................",
         "................",
         "................",
         "......oooooo....",
         "....oowwwwwwoo..",
         "...owwwlwwwwwwo.",
         ".kkowwwwwwlwwwo.",
         "kkkkowwwwwwwwwlo",
         "kwkkowwlwwwwwwlo",
         "kkpkowwwwwwwwlgo",
         ".kkoggwwwwwlggo.",
         "...oooggggggoo..",
         "....kk.....kk...",
         "....kk.....kk...",
         "................"]
SUR = ["................",
       "................",
       "................",
       "................",
       "....oooooooo....",
       "...owwwwwwwwo...",
       "..owwlwwwwlwwo..",
       "..owwwwwwwwwwo..",
       ".kowwkkkkkkwwok.",
       "..owwkkkkkkwwo..",
       "..owlkwkkwklwo..",
       "..owlkkkkkklwo..",
       "...oggkppkggo...",
       "....oookkooo....",
       "....kk....kk....",
       "................"]
NORTE = ["................",
         "................",
         "................",
         "................",
         "....oooooooo....",
         "...owwwwwwwwo...",
         "..owwwwlwwwwwo..",
         "..owwlwwwwwlwo..",
         ".kowwwwwwwwwwok.",
         "..owwwwwwwwwwo..",
         "..owwlwwwwlwwo..",
         "..owwwwwwwwwwo..",
         "...oggglggggo...",
         "....oooooooo....",
         "....kk....kk....",
         "................"]


def _img(filas):
    return np.array([[COL[c] for c in f] for f in filas], np.uint8)


def _patas(base, filas_patas, cols):
    """Fotograma de andar: cambia las dos últimas filas (las patas)."""
    a = base.copy()
    a[13:15] = 0
    for (x, y) in cols:
        a[y, x:x + 2] = 7
    return a


def fotogramas():
    s, n, o = _img(SUR), _img(NORTE), _img(OESTE)
    # andando: una pareja de patas adelantada (fila 13) y la otra atrasada (fila 14)
    s1 = _patas(s, None, [(4, 13), (4, 14), (10, 13)])
    s2 = _patas(s, None, [(4, 13), (10, 13), (10, 14)])
    n1 = _patas(n, None, [(4, 13), (4, 14), (10, 13)])
    n2 = _patas(n, None, [(4, 13), (10, 13), (10, 14)])
    o1 = _patas(o, None, [(3, 13), (3, 14), (10, 13), (10, 14)])
    o2 = _patas(o, None, [(5, 13), (5, 14), (12, 13), (12, 14)])
    return [s, n, o, s1, s2, n1, n2, o1, o2]


def _4bpp_16x16(a):
    """16 x 16 en 4 baldosas de 8 x 8 (orden de un sprite de 2 x 2 baldosas)."""
    out = bytearray()
    for ty in (0, 8):
        for tx in (0, 8):
            t = a[ty:ty + 8, tx:tx + 8]
            out += bytes((t[:, 0::2] | (t[:, 1::2] << 4)).reshape(-1))
    return bytes(out)


def instalar(rom, es):
    d = rom.d
    assert d[CMP_LIMITE:CMP_LIMITE + 2] == bytes([0xEE, 0x29]), 'GetObjectEventGraphicsInfo no es el esperado'
    assert struct.unpack_from('<I', d, LITERAL_TABLA)[0] == BASE + TABLA_GFX
    fr = fotogramas()
    datos = [es.poner(_4bpp_16x16(a)) for a in fr]
    imgs = es.poner(b''.join(struct.pack('<IHH', BASE + p, 128, 0) for p in datos))
    modelo = struct.unpack_from('<I', d, TABLA_GFX + 4 * MODELO)[0] - BASE
    info = bytearray(d[modelo:modelo + 36])
    struct.pack_into('<I', info, 28, BASE + imgs)               # images
    info_o = es.poner(bytes(info))
    tabla = bytearray(d[TABLA_GFX:TABLA_GFX + 4 * N_GFX]) + struct.pack('<I', BASE + info_o)
    tabla_o = es.poner(bytes(tabla))
    struct.pack_into('<I', d, LITERAL_TABLA, BASE + tabla_o)
    d[CMP_LIMITE] = 0xEF                                         # cmp r1, #239
    return dict(gfx=GFX_OVEJA, tabla=hex(tabla_o))


def vista(ruta):
    from PIL import Image
    pal = {0: (112, 192, 160), 14: (248, 248, 248), 11: (208, 208, 208), 12: (136, 136, 144), 13: (64, 64, 80),
           7: (8, 16, 32), 1: (248, 208, 176)}
    fr = fotogramas()
    img = np.zeros((16, 16 * len(fr), 3), np.uint8)
    for i, a in enumerate(fr):
        for k, c in pal.items():
            img[:, 16 * i:16 * i + 16][a == k] = c
    Image.fromarray(img).resize((16 * len(fr) * 6, 96), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    import sys
    vista(sys.argv[1])
