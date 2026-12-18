"""Interiores de Hobbiton con los gráficos de Pokémon Esmeralda (no con la imagen del arte).

Como en las casas de Villa Raíz: tileset primario de interiores de Esmeralda (Building) y un secundario propio que
copia del de la casa de Aura (BrendansMaysHouse) el suelo de madera y el vacío negro, y añade las piezas que una casa
hobbit necesita, dibujadas al estilo de Esmeralda (contorno oscuro, 3 o 4 tonos) con una paleta propia (la 12, que la
casa de Aura no usa): paredes de madera y yeso con techo en arco, ventanas redondas, chimenea, estanterías, despensa,
mesa redonda, butaca, alfombras, cama...

Cada habitación es: una rejilla de metatiles de base (suelo o vacío) + un lienzo de 16 px por casilla con los
muebles y las paredes (capa de arriba) + la colisión (#) y las casillas especiales (S felpudo, P paso a otra sala).
"""
import struct

import numpy as np

from rom_gba import BASE
from tilesets import Tileset, Par

EDIFICIO, CASA_AURA = 0x3df884, 0x3dfaf4          # tilesets de Esmeralda: Building y BrendansMaysHouse
PAL_HOBBIT = 12
SUELO, SUELO_IZQ, SUELO_PARED = 0x201, 0x204, 0x205
VACIO = 0x21f
CUBIERTA = 1
MB_SALIDA_SUR, MB_PUERTA_INTERIOR = 0x65, 0x60

# paleta 12: maderas, yesos, verdes, piedra y fuego
PALETA = [(0, 0, 0), (48, 32, 24), (104, 64, 40), (152, 96, 56), (200, 144, 88), (248, 232, 200), (224, 200, 160),
          (184, 152, 112), (56, 96, 48), (96, 152, 72), (160, 200, 104), (176, 168, 160), (112, 104, 104),
          (248, 216, 88), (232, 120, 40), (176, 48, 40)]
O, WD, WM, WL, PL, PM, PS, GD, GM, GL, SL, SD, FY, FO, RD = range(1, 16)


def _elipse(h, w, cx, cy, rx, ry):
    y, x = np.mgrid[0:h, 0:w]
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def _borde(m):
    e = np.zeros_like(m)
    e[1:, :] |= ~m[:-1, :]; e[:-1, :] |= ~m[1:, :]; e[:, 1:] |= ~m[:, :-1]; e[:, :-1] |= ~m[:, 1:]
    e[0, :] = e[-1, :] = True; e[:, 0] = e[:, -1] = True
    return m & e


class Lienzo:
    """Lienzo de la habitación en índices de la paleta 12 (0 = transparente: se ve el suelo de Esmeralda)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h * 16, w * 16), np.uint8)

    def zona(self, x, y, an, al):
        return self.a[y * 16:(y + al) * 16, x * 16:(x + an) * 16]

    def pinta(self, x, y, img):
        """Pega una pieza (img con 0 transparente) con su esquina en la casilla (x, y)."""
        z = self.zona(x, y, img.shape[1] // 16, img.shape[0] // 16)
        z[img > 0] = img[img > 0]


# ------------------------------------------------------------------------------------------------ piezas
def pared(ancho):
    """Pared de 3 casillas de alto: techo de vigas en arco, yeso y zócalo de madera, con las esquinas redondeadas."""
    w, h = ancho * 16, 48
    a = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    a[:] = PL
    a[(y >= 8) & (y < 12)] = PM
    a[(y >= 12) & (y < 14) & ((x + y) % 2 == 0)] = PM
    a[(y >= 16) & (y < 32) & ((x % 16 == 5) & (y % 8 == 3) | (x % 16 == 12) & (y % 8 == 7))] = PM
    # vigas del techo
    a[0:7] = WD
    a[2] = WM
    a[0] = O
    a[7] = O
    for xx in range(0, w, 16):
        a[0:9, xx + 7:xx + 9] = WM
        a[0:9, xx + 9] = WD
        a[8, xx + 6:xx + 10] = O
    # zócalo de madera
    a[32:34] = WL
    a[34] = O
    a[35:46] = WM
    for xx in range(0, w, 8):
        a[35:46, xx] = WD
        a[36:45, xx + 1] = WL
    a[46] = WD
    a[47] = O
    # esquinas redondeadas (el túnel del agujero hobbit)
    for lado in (0, 1):
        r = 14
        cx = r if lado == 0 else w - r
        fuera = ~_elipse(h, w, cx, r, r, r) & (y < r) & ((x < r) if lado == 0 else (x >= w - r))
        a[fuera] = 0
    m = a > 0
    a[_borde(m) & (y < 14)] = O
    return a


def arco_paso():
    """Arco abierto en la pared (1 x 2 casillas) que lleva a otra sala del agujero hobbit."""
    a = np.zeros((32, 16), np.uint8)
    y, x = np.mgrid[0:32, 0:16]
    hueco = (_elipse(32, 16, 8, 10, 7, 8) | (y >= 10)) & (x >= 1) & (x < 15)
    marco = (_elipse(32, 16, 8, 10, 8, 9) | (y >= 10)) & (x >= 0) & (x < 16)
    a[marco] = WM
    a[marco & (x < 2)] = WL
    a[hueco] = O
    a[hueco & (y > 18)] = WD
    a[hueco & (y > 26)] = WM
    a[_borde(marco) & (y < 30)] = O
    return a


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


def estanteria():
    """Estantería de libros (1 x 2 casillas)."""
    a = np.zeros((32, 16), np.uint8)
    a[1:31, 1:15] = WD
    for yy in (2, 11, 20):
        cols = [RD, GM, FY, WL, SL, GD, FO, RD, GM]
        for k, xx in enumerate(range(3, 13, 2)):
            alto = 7 if (k + yy) % 3 else 6
            a[yy + 8 - alto:yy + 8, xx:xx + 2] = cols[(k + yy) % len(cols)]
            a[yy + 8 - alto, xx:xx + 2] = O if (k % 2) else PL
        a[yy + 8, 1:15] = WM
    a[29:31, 1:15] = WM
    m = a > 0
    a[_borde(m)] = O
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


def mesa_redonda():
    """Mesa redonda de 2 x 2 casillas con tetera, tazas y una tarta."""
    a = np.zeros((32, 32), np.uint8)
    y, x = np.mgrid[0:32, 0:32]
    tab = _elipse(32, 32, 16, 13, 14, 10)
    a[(y >= 18) & (y < 30) & ((np.abs(x + 0.5 - 8) < 1.5) | (np.abs(x + 0.5 - 24) < 1.5))] = WD
    a[tab] = WL
    a[tab & ~_elipse(32, 32, 16, 12, 14, 10)] = WM
    a[_elipse(32, 32, 16, 17, 14, 6) & ~tab & (y < 25)] = WD
    canto = _elipse(32, 32, 16, 15, 14, 10) & ~tab
    a[canto] = WM
    a[_borde(tab | canto)] = O
    a[_elipse(32, 32, 11, 11, 3.5, 3)] = SL          # tetera
    a[_elipse(32, 32, 11, 10, 2, 1.5)] = PL
    a[10:12, 14] = SL
    for cx in (19, 23):                               # tazas
        a[_elipse(32, 32, cx, 15, 1.6, 1.3)] = PL
    t = _elipse(32, 32, 18, 9, 3.5, 2.5)              # tarta
    a[t] = FY; a[t & (y > 9)] = FO
    a[_borde(_elipse(32, 32, 18, 9, 3.5, 2.5))] = O
    return a


def silla(mira_derecha=True):
    a = np.zeros((16, 16), np.uint8)
    a[3:12, 2:5] = WD                               # respaldo
    a[3, 2:5] = WM
    a[8:12, 3:13] = WM                              # asiento
    a[8:11, 5:12] = GM                              # cojín
    a[8, 5:12] = GL
    a[12:15, 3] = WD; a[12:15, 12] = WD
    a[_borde(a > 0)] = O
    return a if mira_derecha else a[:, ::-1].copy()


def butaca():
    a = np.zeros((16, 16), np.uint8)
    y, x = np.mgrid[0:16, 0:16]
    a[1:13, 1:15] = GD
    a[1:4, 2:14] = GM
    a[5:12, 4:12] = GM
    a[5, 4:12] = GL
    a[4:13, 1:4] = GD; a[4:13, 12:15] = GD
    a[4, 1:4] = GM; a[4, 12:15] = GM
    a[13:15, 2] = WD; a[13:15, 13] = WD
    a[_borde(a > 0)] = O
    return a


def barril():
    a = np.zeros((16, 16), np.uint8)
    b = _elipse(16, 16, 8, 8.5, 6.5, 7)
    a[b] = WM
    a[b & (np.mgrid[0:16, 0:16][1] > 10)] = WD
    a[b & np.isin(np.mgrid[0:16, 0:16][0], (4, 12))] = SD
    t = _elipse(16, 16, 8, 3.5, 5.5, 2.5)
    a[t] = WL
    a[_borde(b)] = O
    return a


def saco():
    a = np.zeros((16, 16), np.uint8)
    s = _elipse(16, 16, 8, 9.5, 6, 6)
    a[s] = PM
    a[s & (np.mgrid[0:16, 0:16][1] > 10)] = PS
    a[2:5, 6:10] = PM
    a[4, 6:10] = WD
    a[_borde(s | (a > 0))] = O
    return a


def planta():
    a = np.zeros((16, 16), np.uint8)
    y, x = np.mgrid[0:16, 0:16]
    m = (y >= 10) & (y < 15) & (np.abs(x + 0.5 - 8) < 4 + (14 - y) * 0.3)
    a[m] = WM; a[m & (x > 9)] = WD; a[10, 4:13] = WL
    for cx, cy, r in ((8, 5, 4.5), (4.5, 7, 3), (11.5, 7, 3)):
        h = _elipse(16, 16, cx, cy, r, r * 0.9)
        a[h] = GM
        a[h & _elipse(16, 16, cx - 1, cy - 1.5, r * 0.5, r * 0.4)] = GL
    a[_borde(a > 0)] = O
    return a


def cesta():
    a = np.zeros((16, 16), np.uint8)
    c = _elipse(16, 16, 8, 10, 7, 5)
    a[c] = WL
    a[c & ((np.mgrid[0:16, 0:16][1] + np.mgrid[0:16, 0:16][0]) % 3 == 0)] = WM
    for cx in (5, 8, 11):
        a[_elipse(16, 16, cx, 6.5, 2, 2)] = RD
    a[_borde(a > 0)] = O
    return a


def alfombra(an, al):
    """Alfombra ovalada trenzada, verde y ocre."""
    w, h = an * 16, al * 16
    a = np.zeros((h, w), np.uint8)
    for k, c in enumerate((GD, GM, WL, GM, GD, GM)):
        a[_elipse(h, w, w / 2, h / 2, w / 2 - 1 - k * 3, h / 2 - 1 - k * 3)] = c
    a[_borde(a > 0)] = WD
    return a


def felpudo():
    a = np.zeros((16, 16), np.uint8)
    f = _elipse(16, 16, 8, 8.5, 7.5, 5.5)
    a[f] = GM
    a[_elipse(16, 16, 8, 8.5, 5, 3)] = GL
    a[_elipse(16, 16, 8, 8.5, 3, 1.5)] = GM
    a[_borde(f)] = WD
    return a


def cama():
    """Cama hobbit de 2 x 3 casillas: cabecero de madera, almohada y edredón verde."""
    a = np.zeros((48, 32), np.uint8)
    y, x = np.mgrid[0:48, 0:32]
    cab = (y >= 0) & (y < 10) & (x >= 1) & (x < 31) & _elipse(48, 32, 16, 10, 16, 10) | (y >= 5) & (y < 10) & \
        (x >= 1) & (x < 31)
    a[cab] = WM; a[cab & (y < 4)] = WL
    marco = (y >= 9) & (y < 46) & (x >= 2) & (x < 30)
    a[marco] = WD
    a[(y >= 10) & (y < 44) & (x >= 3) & (x < 29)] = PL                  # sábana
    alm = _elipse(48, 32, 16, 15, 10, 4)
    a[alm] = PL; a[alm & (y > 16)] = PM
    a[_borde(alm)] = PS
    ed = (y >= 21) & (y < 44) & (x >= 3) & (x < 29)
    a[ed] = GM
    a[ed & ((x + y) % 6 == 0)] = GL
    a[ed & (y >= 41)] = GD
    a[21:23, 3:29] = PL
    a[_borde(cab | marco)] = O
    return a


def mesilla():
    a = np.zeros((16, 16), np.uint8)
    a[5:15, 2:14] = WM
    a[5:7, 2:14] = WL
    a[9, 2:14] = WD
    a[11:13, 7:9] = O
    a[1:5, 7:9] = PL; a[0:2, 7:9] = FY; a[0, 7:9] = FO           # vela
    a[_borde(a > 0)] = O
    return a


def escritorio():
    """Escritorio de 2 x 1 con el Libro Rojo, papeles y pluma."""
    a = np.zeros((16, 32), np.uint8)
    a[2:12, 1:31] = WL
    a[10:12, 1:31] = WM
    a[12:15, 2:4] = WD; a[12:15, 28:30] = WD
    a[3:9, 4:12] = RD; a[3, 4:12] = O; a[3:9, 8] = O                 # el Libro Rojo abierto
    a[4:9, 15:22] = PL; a[5, 16:21] = PS; a[7, 16:20] = PS             # papeles
    a[2:8, 25] = PL; a[2, 24:26] = O                                  # pluma
    a[_borde(a > 0)] = O
    return a


def baul():
    a = np.zeros((16, 16), np.uint8)
    a[4:15, 1:15] = WM
    a[4:8, 1:15] = WL
    a[8, 1:15] = WD
    a[4:15, 4] = SD; a[4:15, 11] = SD
    a[9:11, 7:9] = FY
    a[_borde(a > 0)] = O
    return a


def armario():
    a = np.zeros((32, 16), np.uint8)
    a[1:31, 1:15] = WM
    a[1:4, 1:15] = WL
    a[5:29, 2:8] = WL; a[5:29, 8:14] = WL
    a[5:29, 7:9] = WD
    a[15:17, 6] = O; a[15:17, 9] = O
    a[_borde(a > 0)] = O
    return a


def perchero():
    a = np.zeros((32, 16), np.uint8)
    a[4:30, 7:9] = WD
    a[29:31, 4:12] = WD
    a[4:6, 3:13] = WD
    a[6:20, 3:7] = GD; a[6:8, 3:7] = GM                             # la capa verde colgada
    a[6:11, 10:13] = RD                                             # bufanda
    a[_borde(a > 0)] = O
    return a


# ------------------------------------------------------------------------------------------------ secundario
class Secundario:
    """Secundario propio: paletas de la casa de Aura (6-11) + la hobbit (12); baldosas y metatiles nuevos."""

    def __init__(self, rom):
        self.pri = Tileset(rom, EDIFICIO, 512)
        self.aura = Tileset(rom, CASA_AURA, 0x2c4 - 0x200)
        self.pal = [list(p) for p in self.aura.pal]
        self.pal[PAL_HOBBIT] = [list(c) for c in PALETA]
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

    def importar(self, m):
        """Metatile m de la casa de Aura, con sus baldosas propias copiadas (mismas paletas)."""
        ent = []
        for e in self.aura.metas[m - 512]:
            t = e & 1023
            if t >= 512:
                a = self.aura.tile(t - 512)
                if e & 0x400: a = a[:, ::-1]
                if e & 0x800: a = a[::-1]
                e = self.tile(a) | (e & 0xF000)
            ent.append(e)
        return self.meta(ent, self.aura.attrs[m - 512])

    def par(self):
        sec = type('S', (), {})()
        sec.pal, sec.metas, sec.attrs = self.pal, self.metas, self.attrs
        sec.tile = lambda i: self.tiles[i] if i < len(self.tiles) else np.zeros((8, 8), np.uint8)
        return Par(self.pri, sec)


def montar(rom, col, lienzo, especiales):
    """Rejilla de base (suelo / vacío) + lienzo encima -> bloques. col: filas con '#', '.', 'S', 'P' y ' ' (vacío
    sin suelo). Devuelve el secundario y las celdas (metatile | colisión | elevación)."""
    S = Secundario(rom)
    H, W = len(col), len(col[0])
    suelo = {k: S.importar(m) for k, m in (('s', SUELO), ('i', SUELO_IZQ), ('p', SUELO_PARED), ('v', VACIO))}
    celdas, bloques = [], np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            c = col[y][x]
            if lienzo.base[y][x] == 'v':
                b = suelo['v']
            else:
                b = suelo[lienzo.base[y][x]]
            abajo = list(S.par().meta(b)[:4])
            z = lienzo.a[y * 16:y * 16 + 16, x * 16:x * 16 + 16]
            arriba = []
            for k in range(4):
                t = z[(k >> 1) * 8:(k >> 1) * 8 + 8, (k & 1) * 8:(k & 1) * 8 + 8]
                arriba.append(S.tile(t) | PAL_HOBBIT << 12 if t.any() else 0)
            comp = especiales.get((x, y), 0)
            m = S.meta(abajo + arriba, CUBIERTA << 12 | comp) if (any(arriba) or comp) else b
            bloques[y, x] = m
            if (x, y) in especiales:
                celdas.append(m)
            elif c == '#':
                celdas.append(m | 1 << 10)
            else:
                celdas.append(m | 3 << 12)
    return S, celdas, bloques, suelo['v']


# ------------------------------------------------------------------------------------------------ habitaciones
# Bolsón Cerrado, la sala (11 x 10). S: felpudo de salida a la calle · P: arco al dormitorio de Frodo
BOLSON_COL = [
    "###########",
    "###########",
    "###P#######",      # pared: estantería, ventana, arco al dormitorio, chimenea, mapa, ventana, despensa
    "##..###..##",      # barril · hogar de la chimenea y butaca · planta
    "##........#",      # saco
    "#...####..#",      # sillas y mesa redonda
    "#...####..#",
    "#........##",      # cesta
    "#....S....#",      # felpudo
    "###########",
]


def _base(W, H, x0, x1, y_suelo, y_fin):
    """Rejilla de base: vacío alrededor, suelo de madera de Esmeralda dentro (con sus sombras)."""
    base = [['v'] * W for _ in range(H)]
    for y in range(y_suelo, y_fin + 1):
        for x in range(x0, x1 + 1):
            base[y][x] = 'p' if y == y_suelo else ('i' if x == x0 else 's')
    return base


def sala_bolson():
    W, H = 11, 10
    L = Lienzo(W, H)
    L.base = _base(W, H, 1, 9, 3, 8)
    L.pinta(1, 0, pared(9))
    L.pinta(1, 1, estanteria())
    L.pinta(2, 1, estanteria())
    L.pinta(3, 1, arco_paso())
    L.pinta(4, 1, chimenea(True))
    L.pinta(6, 1, cuadro_mapa())
    L.pinta(7, 1, ventana_redonda())
    L.pinta(9, 1, despensa())
    # suelo
    hogar = np.zeros((16, 32), np.uint8)
    hogar[0:10, 1:31] = SL; hogar[0:10:4, 1:31] = SD; hogar[9, 1:31] = O; hogar[0:10, 1] = O; hogar[0:10, 30] = O
    L.pinta(4, 3, hogar)
    L.pinta(3, 4, alfombra(6, 4))
    L.pinta(1, 3, barril())
    L.pinta(1, 4, saco())
    L.pinta(6, 3, butaca())
    L.pinta(9, 3, planta())
    L.pinta(4, 5, silla(True)); L.pinta(4, 6, silla(True))
    L.pinta(7, 5, silla(False)); L.pinta(7, 6, silla(False))
    L.pinta(5, 5, mesa_redonda())
    L.pinta(9, 7, cesta())
    L.pinta(5, 8, felpudo())
    return L


# Dormitorio de Frodo (11 x 10). S: felpudo, vuelve a la sala
CUARTO_COL = [
    "###########",
    "###########",
    "###########",      # armario, ventana redonda, estanterías, mapa de la Tierra Media, perchero
    "####...####",      # escritorio con el Libro Rojo y su silla · cama · mesilla con vela
    "#......##.#",
    "#......##.#",
    "#.........#",
    "##........#",      # baúl
    "#....S...##",      # felpudo · planta
    "###########",
]


def cuarto_frodo():
    W, H = 11, 10
    L = Lienzo(W, H)
    L.base = _base(W, H, 1, 9, 3, 8)
    L.pinta(1, 0, pared(9))
    L.pinta(1, 1, armario())
    L.pinta(2, 1, ventana_redonda())
    L.pinta(4, 1, estanteria())
    L.pinta(5, 1, cuadro_mapa())
    L.pinta(6, 1, estanteria())
    L.pinta(9, 1, perchero())
    L.pinta(3, 5, alfombra(4, 3))
    L.pinta(1, 3, escritorio())
    L.pinta(3, 3, silla(False))
    L.pinta(9, 8, planta())
    L.pinta(7, 3, cama())
    L.pinta(9, 3, mesilla())
    L.pinta(1, 7, baul())
    L.pinta(5, 8, felpudo())
    return L


def vista(S, bloques, ruta):
    from PIL import Image
    P = S.par()
    H, W = bloques.shape
    img = np.zeros((H * 16, W * 16, 3), np.uint8)
    for y in range(H):
        for x in range(W):
            P.dibuja_meta(int(bloques[y, x]), img, x * 16, y * 16)
    Image.fromarray(img).resize((W * 48, H * 48), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    import sys
    from rom_gba import ROM
    rom = ROM(open(sys.argv[1], 'rb').read())
    for nombre, f, col in (('sala', sala_bolson, BOLSON_COL), ('cuarto', cuarto_frodo, CUARTO_COL)):
        L = f()
        S, celdas, bloques, _ = montar(rom, col, L, {})
        vista(S, bloques, sys.argv[2] + '_' + nombre + '.png')
        print(nombre, 'baldosas', len(S.tiles), 'metatiles', len(S.metas))
