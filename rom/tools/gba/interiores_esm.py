"""Interiores de Hobbiton con los gráficos de Pokémon Esmeralda (no con la imagen del arte).

Como las casas de Esmeralda: tileset primario de interiores (Building) y un secundario propio hecho con las piezas
del secundario de las casas normales del juego (GenericBuilding): la cabaña de madera con vigas, el suelo de tablas,
la alfombra, la mesa y las sillas de madera, las tinajas, la cajonera, la estantería, los sillones, la cama, las
plantas y el felpudo. Sus paletas se recolorean a tonos hobbit (madera de miel, alfombra verde, cojines granate) y
solo se dibuja aparte, al mismo estilo y con el contorno azul oscuro de Esmeralda, lo que el juego no tiene:
chimenea, ventana redonda, puerta redonda, despensa y el mapa de Bilbo (paleta 12, libre en ese secundario).

Una habitación es una rejilla de celdas: cada una con el metatile de Esmeralda de base (pared o suelo), el mueble
de Esmeralda encima (su capa de arriba) o una pieza dibujada, y la colisión (#) y las casillas especiales.
"""
import numpy as np

from tilesets import Tileset, Par

EDIFICIO, GENERICO = 0x3df884, 0x3dfb6c          # tilesets de Esmeralda: Building y GenericBuilding
PAL_HOBBIT = 12
CUBIERTA = 1
MB_SALIDA_SUR, MB_PUERTA_INTERIOR = 0x65, 0x60

# recoloreado de las paletas del secundario de Esmeralda: (paleta, índice) -> color nuevo
_R = {
    6: {5: 0xc08a48, 6: 0xd8a868, 7: 0x6a4020, 8: 0xa86c38,              # tablas del suelo y de la pared
        9: 0xeadcb4, 10: 0x3e6e36, 11: 0x5e9446, 12: 0x94c470,           # yeso; alfombra verde
        13: 0xd88a6a, 14: 0xf4e0a8},
    7: {11: 0x7a4a24, 14: 0xd49c5c, 15: 0xa8703c,                         # vigas y tablas de la pared
        8: 0x3e6e36, 9: 0x5e9446, 10: 0x8cbc68},                          # edredón verde
    8: {9: 0x5a1e1c, 10: 0x8a2e26, 11: 0xb84a36, 12: 0xe08a64},           # cojines y felpudo granate
    9: {10: 0xf4d698, 12: 0xb88448, 13: 0xd8a460, 14: 0x7a4c28, 15: 0x9a6436},   # mesa, sillas, cajones
    10: {5: 0xd0a058, 7: 0x7a4c28, 8: 0x9a6436},
}

# paleta 12 (piezas dibujadas), con los mismos tonos que las piezas recoloreadas
PALETA = [0x000000, 0x424a6b, 0x6a4020, 0x9a6232, 0xc08a48, 0xf8f0d8, 0xeadcb4, 0xc8b48c,
          0x3e6e36, 0x5e9446, 0x94c470, 0xb5b5a5, 0x7b7b84, 0xfff784, 0xf08030, 0xc03c30]
O, WD, WM, WL, PL, PM, PS, GD, GM, GL, SL, SD, FY, FO, RD = range(1, 16)


def _rgb(v):
    return [v >> 16, (v >> 8) & 255, v & 255]


class Lienzo:
    """Piezas dibujadas de una habitación, en índices de la paleta 12 (0 = transparente)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h * 16, w * 16), np.uint8)

    def pinta(self, x, y, img):
        z = self.a[y * 16:y * 16 + img.shape[0], x * 16:x * 16 + img.shape[1]]
        z[img > 0] = img[img > 0]


# ------------------------------------------------------------------------------------------------ piezas dibujadas
def _elipse(h, w, cx, cy, rx, ry):
    y, x = np.mgrid[0:h, 0:w]
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def _borde(m):
    e = np.zeros_like(m)
    e[1:, :] |= ~m[:-1, :]; e[:-1, :] |= ~m[1:, :]; e[:, 1:] |= ~m[:, :-1]; e[:, :-1] |= ~m[:, 1:]
    e[0, :] = e[-1, :] = True; e[:, 0] = e[:, -1] = True
    return m & e


def chimenea(encendida=True):
    """Chimenea de piedra (2 x 2 casillas) con repisa; encendida o apagada."""
    a = np.zeros((32, 32), np.uint8)
    y, x = np.mgrid[0:32, 0:32]
    pie = (x >= 1) & (x < 31) & (y >= 4)
    a[pie] = SL
    for yy in range(4, 32, 5):                          # sillares
        a[pie & (y == yy)] = SD
        a[pie & (y > yy) & (y < yy + 5) & (((x + (yy // 5) * 4) % 9) == 0)] = SD
    a[(y >= 3) & (y < 6) & (x >= 0) & (x < 32)] = WD    # repisa
    a[3, :] = WL
    a[6, :] = O
    hogar = (_elipse(32, 32, 16, 17, 9, 8) | (y >= 17)) & (np.abs(x + 0.5 - 16) < 9) & (y >= 9) & (y < 31)
    a[hogar] = O
    a[_borde(hogar) & (y < 30)] = SD
    if encendida:
        f = _elipse(32, 32, 16, 25, 6, 7) & hogar
        a[f] = FO
        a[f & _elipse(32, 32, 16, 26, 4, 5)] = FY
        a[f & _elipse(32, 32, 13, 22, 2, 3)] = RD
        a[f & _elipse(32, 32, 19, 23, 2, 2.5)] = RD
    a[(y >= 28) & (y < 31) & (np.abs(x + 0.5 - 16) < 7)] = WD    # leños
    a[(y == 29) & (np.abs(x + 0.5 - 16) < 6)] = WM
    if not encendida:
        a[(y >= 26) & (y < 28) & (np.abs(x + 0.5 - 16) < 5)] = SD
    for cx, c in ((6, FY), (26, PL)):                    # cosas en la repisa: vela y tarro
        a[0:3, cx:cx + 2] = c
        a[0, cx:cx + 2] = O if c == PL else FO
    a[_borde(pie | (y < 7) & (y >= 3))] = O
    return a


def ventana_redonda():
    """Ventana redonda de 2 x 2 casillas con el jardín y las colinas al otro lado."""
    a = np.zeros((32, 32), np.uint8)
    y, x = np.mgrid[0:32, 0:32]
    cx, cy = 16, 14
    marco = _elipse(32, 32, cx, cy, 13, 13)
    cristal = _elipse(32, 32, cx, cy, 10, 10)
    a[marco] = WM
    a[marco & (x + y < cx + cy - 6)] = WL
    a[cristal] = PL
    a[cristal & (y > cy - 1)] = GL
    a[cristal & (y > cy + 1) & ((x // 3 + y // 2) % 3 == 0)] = GM
    a[cristal & _elipse(32, 32, cx + 6, cy + 9, 9, 6)] = GM
    a[cristal & ((np.abs(x + 0.5 - cx) < 1) | (np.abs(y + 0.5 - cy) < 1))] = WD
    a[_borde(marco)] = O
    a[(y >= 27) & (y < 31) & (x >= 4) & (x < 28)] = WD   # alféizar con macetas
    a[27, 4:28] = WL
    a[30, 4:28] = O
    for fx in (8, 22):
        a[24:27, fx:fx + 3] = RD
        a[24, fx + 1] = FY
    return a


def despensa():
    """Aparador de la despensa (1 x 2): baldas con tarros, queso y platos, y puertas abajo."""
    a = np.zeros((32, 16), np.uint8)
    a[1:31, 1:15] = WM
    a[2:16, 2:14] = WD
    a[8, 2:14] = WL
    a[15, 2:14] = WL
    a[4:8, 3:6] = FY; a[4, 3:6] = O               # tarro de miel
    a[5:8, 7:13] = FY; a[5, 7:13] = WL; a[7, 7:13] = FO    # queso
    a[10:15, 3:6] = PL; a[10:15, 3] = PS          # platos
    a[11:15, 8:11] = RD; a[11, 8:11] = O          # tarro de mermelada
    a[17:30, 2:8] = WL; a[17:30, 8:14] = WL
    a[17:30, 7:9] = WD
    a[22:24, 5] = O; a[22:24, 10] = O
    m = a > 0
    a[_borde(m)] = O
    return a


def cuadro_mapa():
    """El mapa de Bilbo enmarcado (1 x 1, en la pared)."""
    a = np.zeros((16, 16), np.uint8)
    a[2:14, 1:15] = WD
    a[3:13, 2:14] = PM
    a[5:8, 4:8] = GM
    a[9:11, 9:12] = SD
    a[10, 4:10] = WM
    a[4, 10:12] = RD
    a[_borde(a > 0)] = O
    return a


def puerta_redonda():
    """Puerta redonda de madera verde con marco de piedra (1 x 2 casillas), a otra sala del agujero hobbit."""
    a = np.zeros((32, 16), np.uint8)
    y, x = np.mgrid[0:32, 0:16]
    marco = (_elipse(32, 16, 8, 12, 8, 10) | (y >= 12)) & (y < 31)
    hoja = (_elipse(32, 16, 8, 13, 6, 8) | (y >= 13)) & (x >= 2) & (x < 14) & (y < 31)
    a[marco] = SL
    a[marco & ((x + y // 4) % 5 == 0)] = SD
    a[hoja] = GM
    a[hoja & (x < 5)] = GL
    a[hoja & ((x == 5) | (x == 8) | (x == 11)) & (y > 6)] = GD
    a[_elipse(32, 16, 8, 19, 1.3, 1.3)] = FY                  # pomo en el centro
    a[_borde(hoja)] = GD
    a[_borde(marco) & (y < 31)] = O
    return a


def hogar():
    """Losas de piedra delante de la chimenea (2 x 1)."""
    a = np.zeros((16, 32), np.uint8)
    a[0:11, 1:31] = SL
    a[0:11:5, 1:31] = SD
    a[0:5, 16] = SD; a[5:11, 8] = SD; a[5:11, 24] = SD
    a[_borde(a > 0)] = O
    return a


def servicio_te():
    """Tetera, tazas y una tarta para poner encima de la mesa (2 x 1)."""
    a = np.zeros((16, 32), np.uint8)
    y, x = np.mgrid[0:16, 0:32]
    t = _elipse(16, 32, 9, 8, 4, 3.5)
    a[t] = PL; a[t & (y > 8)] = PS; a[5, 7:11] = SD; a[7:9, 13:15] = PS
    a[_borde(t)] = O
    for cx in (18, 22):
        c = _elipse(16, 32, cx, 11, 1.8, 1.5); a[c] = PL; a[_borde(c)] = O
    k = _elipse(16, 32, 25, 5, 4, 3)
    a[k] = FY; a[k & (y > 5)] = FO; a[_borde(k)] = O; a[2:4, 25] = RD
    return a


def vela():
    a = np.zeros((16, 16), np.uint8)
    a[6:11, 7:9] = PL; a[3:6, 7:9] = FY; a[3, 7:9] = FO; a[11, 5:11] = SL
    a[_borde(a > 0)] = O
    return a


def libro_rojo():
    """El Libro Rojo abierto, con una pluma, para poner encima de una mesa (1 x 1)."""
    a = np.zeros((16, 16), np.uint8)
    a[4:11, 2:14] = RD
    a[5:10, 3:7] = PL; a[5:10, 9:13] = PL
    a[6, 4:6] = PS; a[8, 4:7] = PS; a[6, 10:12] = PS; a[8, 9:12] = PS
    a[1:7, 13] = PL; a[1, 12:14] = O
    a[_borde(a > 0)] = O
    return a



# ------------------------------------------------------------------------------------------------ secundario
class Secundario:
    """Secundario propio: piezas de GenericBuilding (con sus paletas 6-11 recoloreadas) + la paleta 12."""

    def __init__(self, rom):
        self.pri = Tileset(rom, EDIFICIO, 512)
        self.gen = Tileset(rom, GENERICO, 512)
        self.pal = [list(p) for p in self.gen.pal]
        for p, cs in _R.items():
            for i, v in cs.items():
                self.pal[p][i] = _rgb(v)
        self.pal[PAL_HOBBIT] = [_rgb(v) for v in PALETA]
        self.tiles, self.metas, self.attrs = [], [], []
        self._m, self._t = {}, {}

    def tile(self, a):
        a = np.asarray(a, np.uint8)
        for fl, b in ((0, a), (0x400, a[:, ::-1]), (0x800, a[::-1]), (0xC00, a[::-1, ::-1])):
            if b.tobytes() in self._t:
                return self._t[b.tobytes()] | fl
        assert len(self.tiles) < 512, 'baldosas del secundario llenas'
        self.tiles.append(a)
        self._t[a.tobytes()] = 512 + len(self.tiles) - 1
        return 512 + len(self.tiles) - 1

    def meta(self, ent, attr):
        k = (tuple(ent), attr)
        if k not in self._m:
            assert len(self.metas) < 512
            self.metas.append(tuple(ent)); self.attrs.append(attr)
            self._m[k] = 512 + len(self.metas) - 1
        return self._m[k]

    def entradas(self, m):
        """Las 8 entradas del metatile m de GenericBuilding, con sus baldosas copiadas a este secundario."""
        out = []
        for e in self.gen.metas[m - 512]:
            t = e & 1023
            if t >= 512:
                a = self.gen.tile(t - 512)
                if e & 0x400: a = a[:, ::-1]
                if e & 0x800: a = a[::-1]
                e = self.tile(a) | (e & 0xF000)
            out.append(e)
        return out

    def fundir(self, e, t):
        """Baldosa de mueble (entrada e) con una pieza de la paleta 12 encima: se pasa todo a la paleta 12
        (al color más parecido) para que quepa en una sola baldosa."""
        P = self.par()
        b = P.tile(e & 1023)
        if e & 0x400: b = b[:, ::-1]
        if e & 0x800: b = b[::-1]
        pal = np.array(self.pal[e >> 12], int)
        p12 = np.array(self.pal[PAL_HOBBIT], int)
        out = np.where(t > 0, t, 0).astype(np.uint8)
        for yy in range(8):
            for xx in range(8):
                if not t[yy, xx] and b[yy, xx]:
                    c = pal[b[yy, xx]]
                    out[yy, xx] = 1 + int(np.argmin(((p12[1:] - c) ** 2).sum(1)))
        return self.tile(out) | PAL_HOBBIT << 12

    def par(self):
        sec = type('S', (), {})()
        sec.pal, sec.metas, sec.attrs = self.pal, self.metas, self.attrs
        sec.tile = lambda i: self.tiles[i] if i < len(self.tiles) else np.zeros((8, 8), np.uint8)
        return Par(self.pri, sec)


# ------------------------------------------------------------------------------------------------ habitaciones
class Sala:
    """Habitación de cabaña de madera de Esmeralda: rejilla de bases + muebles + piezas dibujadas."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.base = [[0x3a3] * w for _ in range(h)]           # suelo de tablas
        for x in range(w):
            self.base[0][x], self.base[1][x], self.base[2][x] = 0x391, 0x399, 0x3a1     # viga, pared, zócalo
        for y, (i, d) in enumerate(((0x390, 0x392), (0x398, 0x39a), (0x3a0, 0x3a2))):
            self.base[y][0], self.base[y][w - 1] = i, d                           # esquinas en arco
        for y in range(3, h):
            self.base[y][0] = 0x3a1                                               # columna en sombra
        self.base[h - 1][0], self.base[h - 1][w - 1] = 0x3e6, 0x3e7               # esquinas de abajo
        self.mueble = {}                     # (x, y) -> (metatile de Esmeralda, entero) o solo su capa de arriba
        self.lienzo = Lienzo(w, h)

    def pon(self, x, y, filas, entero=False):
        """Muebles de Esmeralda: filas de metatiles con su esquina en (x, y). entero: el metatile tal cual
        (los que ya están hechos sobre la alfombra o el suelo de la cabaña); si no, su capa de arriba sobre la base."""
        for j, f in enumerate(filas):
            for i, m in enumerate(f):
                if m is not None:
                    self.mueble[(x + i, y + j)] = (m, entero)

    def alfombra(self, x, y, an, al):
        for j in range(al):
            fila = (0x394, 0x395, 0x396) if j == 0 else ((0x3a4, 0x3a5, 0x3a6) if j == al - 1 else (0x39c, 0x39d, 0x39e))
            for i in range(an):
                self.base[y + j][x + i] = fila[0] if i == 0 else (fila[2] if i == an - 1 else fila[1])

    def dibuja(self, x, y, img):
        self.lienzo.pinta(x, y, img)


def montar(rom, sala, col, especiales):
    """-> (secundario, celdas con colisión y elevación, bloques)."""
    S = Secundario(rom)
    H, W = sala.h, sala.w
    assert len(col) == H and all(len(f) == W for f in col)
    celdas, bloques = [], np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            base = S.entradas(sala.base[y][x])
            ent = list(base)
            if (x, y) in sala.mueble:
                m, entero = sala.mueble[(x, y)]
                e = S.entradas(m)
                ent = e if entero else base[:4] + [f if f & 1023 else b for f, b in zip(e[4:], base[4:])]
            z = sala.lienzo.a[y * 16:y * 16 + 16, x * 16:x * 16 + 16]
            if z.any():
                arriba = []
                for k in range(4):
                    t = z[(k >> 1) * 8:(k >> 1) * 8 + 8, (k & 1) * 8:(k & 1) * 8 + 8]
                    if not t.any():
                        arriba.append(ent[4 + k])
                    elif ent[4 + k] & 1023:
                        arriba.append(S.fundir(ent[4 + k], t))          # pieza dibujada encima del mueble
                    else:
                        arriba.append(S.tile(t) | PAL_HOBBIT << 12)
                ent = ent[:4] + arriba
            comp = especiales.get((x, y), 0)
            m = S.meta(ent, CUBIERTA << 12 | comp)
            bloques[y, x] = m
            if (x, y) in especiales:
                celdas.append(m)
            elif col[y][x] == '#':
                celdas.append(m | 1 << 10)
            else:
                celdas.append(m | 3 << 12)
    vacio = S.meta([0x5010] * 4 + [0] * 4, 0)           # negro de Esmeralda (baldosa 0x10, paleta 5)
    return S, celdas, bloques, vacio


# Bolsón Cerrado, la sala (12 x 9). S: felpudo de salida a la calle · P: puerta redonda al dormitorio
BOLSON_COL = [
    "############",
    "############",
    "###P########",      # estantería, puerta del dormitorio, chimenea, ventana redonda, despensa, cajonera
    "#...###...#.",      # tinajas · hogar y sillón · planta
    "#..####.....",      # sillas y mesa sobre la alfombra
    "...####.....",
    "............",
    "............",
    "#....SS....#",      # felpudo
]


def sala_bolson():
    s = Sala(12, 9)
    s.pon(1, 0, [[0x26e, 0x26f], [0x276, 0x277], [0x27e, 0x27f]])          # estantería de Esmeralda
    s.dibuja(3, 1, puerta_redonda())
    s.dibuja(4, 1, chimenea(True))
    s.dibuja(6, 1, ventana_redonda())
    s.dibuja(8, 1, despensa())
    s.pon(9, 0, [[0x3b4, 0x3b5], [0x3bc, 0x3bd]], entero=True)             # cajonera de la cabaña
    s.pon(0, 3, [[0x3b7], [0x3b7]], entero=True)                           # tinajas
    s.dibuja(4, 3, hogar())
    s.pon(6, 3, [[0x2e1]])                                                 # sillón
    s.pon(10, 3, [[0x290], [0x298]])                                       # planta
    s.alfombra(2, 4, 7, 3)
    s.pon(4, 4, [[0x3aa, 0x3ab], [0x3b2, 0x3b3]], entero=True)             # mesa
    s.dibuja(4, 4, servicio_te())
    s.pon(3, 4, [[0x3ae], [0x3ae]], entero=True)                           # sillas
    s.pon(6, 4, [[0x3af], [0x3af]], entero=True)
    s.pon(5, 8, [[0x3ac, 0x3ad]], entero=True)                             # felpudo
    return s


# Dormitorio de Frodo (10 x 8). S: felpudo, vuelve a la sala
CUARTO_COL = [
    "##########",
    "##########",
    "##########",      # cajonera, armario verde, ventana redonda, mapa, estantería
    "####...##.",      # escritorio con el Libro Rojo y su silla · cama
    "###....##.",
    "#.........",
    "#.........",
    "#...SS...#",
]


def cuarto_frodo():
    s = Sala(10, 8)
    s.pon(1, 1, [[0x268, 0x269], [0x270, 0x271]])                          # cajonera y armario
    s.dibuja(3, 1, ventana_redonda())
    s.dibuja(5, 1, cuadro_mapa())
    s.pon(6, 0, [[0x26e, 0x26f], [0x276, 0x277], [0x27e, 0x27f]])          # estantería
    s.pon(1, 3, [[0x24c, 0x24d], [0x254, 0x255]])                          # escritorio
    s.dibuja(1, 3, libro_rojo())
    s.pon(3, 3, [[0x22c]])                                                 # silla
    s.pon(7, 3, [[0x25a, 0x25b], [0x262, 0x263]])                          # cama
    s.alfombra(3, 5, 4, 2)
    s.pon(4, 7, [[0x3ac, 0x3ad]], entero=True)
    return s


def vista(S, bloques, ruta, escala=3):
    from PIL import Image
    P = S.par()
    H, W = bloques.shape
    img = np.zeros((H * 16, W * 16, 3), np.uint8)
    for y in range(H):
        for x in range(W):
            P.dibuja_meta(int(bloques[y, x]), img, x * 16, y * 16)
    Image.fromarray(img).resize((W * 16 * escala, H * 16 * escala), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    import sys
    from rom_gba import ROM
    rom = ROM(open(sys.argv[1], 'rb').read())
    for nombre, f, col in (('sala', sala_bolson, BOLSON_COL), ('cuarto', cuarto_frodo, CUARTO_COL)):
        S, celdas, bloques, _ = montar(rom, f(), col, {})
        vista(S, bloques, sys.argv[2] + '_' + nombre + '.png')
        print(nombre, 'baldosas', len(S.tiles), 'metatiles', len(S.metas))
