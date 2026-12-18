"""Frodo como protagonista de Esmeralda, dibujado como un personaje más del juego.

Se parte del chico protagonista de Esmeralda (Bruno/Brendan) de tu ROM: su silueta, contorno, sombreado y
animación de 16 x 32. Encima se dibuja a Frodo:
  · pelo castaño muy oscuro y rizado, con flequillo y patillas, dibujado a mano para cada dirección
    (sustituye al gorro); la cara y las orejas se conservan;
  · capa verde sobre los hombros y los brazos (la camiseta y las mangas), chaleco rojo en el centro del
    pecho (la franja roja) y el cuello blanco de la camisa;
  · pantalón marrón (el pantalón corto) y pies descalzos (las zapatillas pasan a color piel).

Esmeralda guarda al chico andando y corriendo en 18 fotogramas seguidos de 16 x 32 (4bpp):
  0 sur · 1 norte · 2 oeste · 3-4 sur andando · 5-6 norte andando · 7-8 oeste andando (el este es el oeste
  reflejado) · 9-17 lo mismo corriendo. Para correr se usan los fotogramas de andar (los de correr de Bruno
  inclinan la cabeza y el pelo nuevo no encaja en ellos). Paleta: etiqueta 0x1100, la del protagonista; sus
  colores 10, 14 y 15 los usa también la flecha de los felpudos y se dejan como estaban."""
import struct
import sys

import numpy as np

FOTOGRAMAS_CHICO = 0x4975F8      # 18 x 256 bytes
PALETA_CHICO = 0x4987F8          # 16 colores BGR555

PALETA = [
    (112, 192, 160),   # 0 transparente
    (248, 208, 176),   # 1 piel clara
    (248, 192, 144),   # 2 piel
    (216, 144, 112),   # 3 piel en sombra
    (120, 64, 64),     # 4 contorno de la piel
    (24, 14, 10),      # 5 contorno del pelo
    (50, 30, 18),      # 6 pelo oscuro
    (76, 46, 26),      # 7 pelo / pantalón
    (40, 56, 104),     # 8 ojos
    (112, 72, 42),     # 9 brillo del pelo
    (112, 200, 112),   # 10 verde claro (lo usa la flecha)
    (64, 120, 72),     # 11 capa
    (184, 56, 48),     # 12 chaleco
    (36, 76, 44),      # 13 sombra de la capa
    (248, 248, 248),   # 14 blanco (lo usa la flecha)
    (0, 0, 0),         # 15 contorno (lo usa la flecha)
]
SIMBOLOS = {'n': 5, 'b': 6, 'B': 7, 'h': 9}
PELO = {
    'S': ["................",
          "......nnnn......",
          "....nnhhBhnn....",
          "...nhBbhhBbhn...",
          "..nBbhhBbhhBbn..",
          "..nhhBbhhBbhhn..",
          ".nbBbhhBbhhBbbn.",
          ".nbbBbbBbbBbbbn.",
          "...bb.b..b.bb..."],
    'N': ["................",
          "......nnnn......",
          "....nnhhBhnn....",
          "...nhBbhhBbhn...",
          "..nBbhhBbhhBbn..",
          "..nhhBbhhBbhhn..",
          ".nbBbhhBbhhBbbn.",
          ".nbhhBbhhBbhhbn.",
          "...bBbhhBbhBb..."],
    'O': ["................",
          "......nnnn......",
          "....nnhhBhnn....",
          "...nhBbhhBbhn...",
          "..nBbhhBbhhBbn..",
          ".nbhhBbhhBbhhbn.",
          ".nbBbhhBbhhBbbn.",
          "..nbbBbbhhBbbbn.",
          "...b.b.........."],
}
DIRECCION = ['S', 'N', 'O', 'S', 'S', 'N', 'N', 'O', 'O']
QUIETO = {'S': 0, 'N': 1, 'O': 2}


def leer(rom, i):
    """Fotograma i del chico (32 x 16 índices)."""
    o = FOTOGRAMAS_CHICO + 256 * i
    t = np.frombuffer(bytes(rom[o:o + 256]), np.uint8)
    f = np.zeros((32, 16), int)
    for k in range(8):
        ty, tx = divmod(k, 2)
        b = t[32 * k:32 * k + 32]
        f[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.stack([b & 15, b >> 4], 1).reshape(8, 8)
    return f


def a_4bpp(f):
    out = bytearray()
    for k in range(8):
        ty, tx = divmod(k, 2)
        t = f[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1)
        out += bytes(int(t[i]) | (int(t[i + 1]) << 4) for i in range(0, 64, 2))
    return bytes(out)


def _arriba(f):
    return int(np.where((f > 0).any(1))[0].min())


def frodo(f, quieto, dr):
    """Un fotograma de Bruno -> Frodo. quieto: fotograma de Bruno quieto en la misma dirección."""
    H, W = f.shape
    top = _arriba(quieto) + (_arriba(f) - _arriba(quieto))    # la cabeza sube y baja al andar
    cara, cuerpo = top + 8, top + 12
    g = np.zeros_like(f)

    def interior(y, x):
        return all(0 <= y + dy < H and 0 <= x + dx < W and f[y + dy, x + dx] != 0
                   for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    for y in range(cara, H):
        for x in range(W):
            v = f[y, x]
            if v == 0:
                continue
            if y < cuerpo:                                   # cara: piel, ojos y orejas; el pelo de los lados
                if v == 15:
                    g[y, x] = 6 if interior(y, x) else 15
                elif v == 8:
                    g[y, x] = 8 if dr == 'S' or (dr == 'O' and x <= 6) else 6
                elif v in (5, 9, 10, 11, 14):
                    g[y, x] = 6
                else:
                    g[y, x] = v
            else:                                            # cuerpo
                ry = y - cuerpo
                if v == 8:
                    g[y, x] = 13                             # sombra de la capa
                elif v == 15:
                    if not interior(y, x):
                        g[y, x] = 15                         # contorno
                    elif ry == 1 and 5 < x < 10 and dr != 'N':
                        g[y, x] = 14                         # cuello de la camisa
                    elif ry < 5:
                        g[y, x] = 11                         # capa
                    else:
                        g[y, x] = 7                          # pantalón
                elif v == 13:
                    g[y, x] = 3 if (x <= 3 or x >= 12 or ry >= 7) else 12   # manos y pies / chaleco
                elif v == 12:
                    g[y, x] = 2                              # manos
                elif v in (10, 14):
                    g[y, x] = 2 if ry >= 7 else 10           # pies / brillo de la capa
                elif v == 11:
                    g[y, x] = 11
                else:
                    g[y, x] = v                              # piel
    for ry, fila in enumerate(PELO[dr]):
        for x, c in enumerate(fila):
            if c != '.':
                g[top + ry, x] = SIMBOLOS[c]
    return g


def fotogramas(rom):
    bruno = [leer(rom, i) for i in range(9)]
    out = [frodo(bruno[i], bruno[QUIETO[DIRECCION[i]]], DIRECCION[i]) for i in range(9)]
    return out + out


def aplicar(rom):
    fr = fotogramas(rom.d)
    datos = b''.join(a_4bpp(f) for f in fr)
    assert len(datos) == 18 * 256
    rom.d[FOTOGRAMAS_CHICO:FOTOGRAMAS_CHICO + len(datos)] = datos
    rom.d[PALETA_CHICO:PALETA_CHICO + 32] = b''.join(
        struct.pack('<H', (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)) for r, g, b in PALETA)
    return dict(fotogramas=18)


def muestra(base, ruta, fondo=(196, 128, 72)):
    from PIL import Image
    fr = fotogramas(open(base, 'rb').read())[:9]
    P = np.array(PALETA, np.uint8)
    im = np.zeros((40, 9 * 20, 3), np.uint8)
    im[:] = fondo
    for i, f in enumerate(fr):
        m = f > 0
        im[4:36, i * 20 + 2:i * 20 + 18][m] = P[f][m]
    Image.fromarray(im).resize((im.shape[1] * 6, im.shape[0] * 6), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    muestra(sys.argv[1], sys.argv[2])
