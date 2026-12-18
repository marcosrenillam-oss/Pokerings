"""Vecinos de Hobbiton: personajes nuevos dibujados sobre personajes de Esmeralda.

Cada vecino parte de un personaje del juego de 16 x 32 (su silueta, contorno, sombreado y sus 9 fotogramas de
andar: 0 sur, 1 norte, 2 oeste, 3-4 sur andando, 5-6 norte andando, 7-8 oeste andando) y se vuelve a pintar con
una de cuatro paletas propias (pelo, ropa, pies descalzos de hobbit...). A algunos se les dibuja algo encima (el
sombrero y el bastón de Gandalf, el paraguas de Lobelia...). No se borra ni se cambia ningún gráfico del juego:
los gráficos nuevos se añaden al final de la tabla de personajes (después de la oveja) y las paletas nuevas al
final de la tabla de paletas de personajes, que se copian al espacio libre."""
import struct

import numpy as np

BASE = 0x08000000
TABLA_PAL = 0x50bbc8           # sObjectEventSpritePalettes (35 entradas y la de cierre)
N_PAL = 35
REFS_TABLA_PAL = (0x8e8bc, 0x8e950, 0x8e9a8)
LITERAL_TABLA_GFX = 0x8E6D8
CMP_LIMITE = 0x8E6C4

def _a555(c):
    return (c[0] >> 3) | (c[1] >> 3) << 5 | (c[2] >> 3) << 10


def leer_personaje(d, g, tabla_gfx=0x505620, tabla_pal=TABLA_PAL):
    """Los 9 fotogramas (32 x 16, índices) y la paleta (16 RGB) del personaje g de Esmeralda."""
    gi = struct.unpack_from('<I', d, tabla_gfx + 4 * g)[0] - BASE
    tt, pt, rp, size, w, h = struct.unpack_from('<HHHHhh', d, gi)
    assert (w, h) == (16, 32)
    pals = {}
    for i in range(N_PAL):
        p, t, _ = struct.unpack_from('<IHH', d, tabla_pal + 8 * i)
        pals[t] = p - BASE
    pal = [((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8) for v in struct.unpack_from('<16H', d, pals[pt])]
    imgs = struct.unpack_from('<I', d, gi + 28)[0] - BASE
    fr = []
    for f in range(9):
        dp = struct.unpack_from('<I', d, imgs + 8 * f)[0] - BASE
        raw = d[dp:dp + 256]
        a = np.zeros((32, 16), np.uint8)
        k = 0
        for ty in range(4):
            for tx in range(2):
                for yy in range(8):
                    for xx in range(0, 8, 2):
                        b = raw[k]
                        k += 1
                        a[ty * 8 + yy, tx * 8 + xx] = b & 15
                        a[ty * 8 + yy, tx * 8 + xx + 1] = b >> 4
        fr.append(a)
    return fr, pal, gi


def a_4bpp(a):
    """32 x 16 en 8 baldosas de 8 x 8 (orden de un sprite de 2 x 4 baldosas)."""
    out = bytearray()
    for ty in range(4):
        for tx in range(2):
            t = a[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            out += bytes((t[:, 0::2] | (t[:, 1::2] << 4)).reshape(-1))
    return bytes(out)


# Las paletas de personajes de Esmeralda tienen siempre la misma forma: 1-4 piel (de clara a oscura), tres rampas
# de 3 colores (5-7, 8-10, 11-13, de claro a oscuro; el oscuro hace de contorno), 14 blanco y 15 negro. Las
# paletas nuevas guardan esa forma (misma piel, blanco y negro de Esmeralda) y cambian solo las tres rampas.
PIEL = [(248, 208, 176), (248, 192, 144), (216, 144, 112), (120, 64, 64)]
BLANCO, NEGRO = (248, 248, 248), (0, 0, 0)


def _paleta(*rampas):
    return PIEL + [c for r in rampas for c in r] + [BLANCO, NEGRO]


GRIS = [(200, 200, 208), (144, 144, 160), (80, 80, 104)]
PARDO = [(216, 168, 96), (160, 104, 48), (96, 56, 24)]
OLIVA = [(184, 176, 104), (120, 120, 64), (64, 64, 32)]
DORADO = [(248, 216, 112), (200, 144, 48), (128, 80, 24)]
ROJO = [(232, 104, 88), (176, 48, 48), (104, 24, 32)]
CASTANO = [(176, 120, 72), (112, 64, 32), (56, 32, 16)]
CREMA = [(240, 224, 184), (200, 176, 128), (136, 104, 72)]
MORADO = [(200, 144, 216), (136, 88, 168), (80, 48, 104)]
VERDE = [(144, 200, 80), (72, 136, 48), (32, 80, 24)]
AZUL = [(144, 192, 240), (80, 128, 184), (32, 64, 112)]
TOSTADO = [(224, 184, 120), (168, 120, 72), (104, 64, 40)]

PALETAS = {
    0x1124: _paleta(GRIS, PARDO, OLIVA),         # Bolsón: Gandalf, Sam, el Tío
    0x1125: _paleta(DORADO, ROJO, CASTANO),      # la fiesta: Bilbo, Merry, Pippin, los niños
    0x1126: _paleta(CREMA, MORADO, GRIS),        # taberna y molino: el tabernero, Ted Arenas, Lobelia
    0x1127: _paleta(VERDE, AZUL, TOSTADO),       # los Coto y los vecinos del sur
}
TRANSPARENTE = (115, 197, 164)
# índices de cada rampa en las paletas nuevas
R1, R2, R3 = (5, 6, 7), (8, 9, 10), (11, 12, 13)
A, B, C = (5, 6, 7), (8, 9, 10), (11, 12, 13)      # las rampas del personaje de Esmeralda


def rampa(de, a):
    """Lleva una rampa de 3 colores del personaje a otra de la paleta nueva."""
    return dict(zip(de, a))


class Vecino:
    """Un vecino: personaje base de Esmeralda, paleta nueva, cambio de índices (con zonas por filas) y retoques."""

    def __init__(self, clave, nombre, base, tag, mapa, zonas=(), pies=None, retoque=None):
        self.clave, self.nombre, self.base, self.tag = clave, nombre, base, tag
        self.mapa, self.zonas, self.pies, self.retoque = mapa, zonas, pies, retoque

    def fotogramas(self, d):
        fr, pal, gi = leer_personaje(d, self.base)
        salida = []
        for f, a in enumerate(fr):
            b = a.copy()
            for y in range(32):
                m = dict(self.mapa)
                for y0, y1, extra in self.zonas:
                    if y0 <= y <= y1:
                        m.update(extra)
                if self.pies and y >= self.pies[0]:
                    m.update(self.pies[1])
                for x in range(16):
                    b[y, x] = m.get(int(a[y, x]), int(a[y, x]))
            if self.retoque:
                self.retoque(b, f)
            salida.append(b)
        return salida


# pies descalzos de hobbit: el calzado pasa a ser piel (las suelas oscuras, a piel oscura)
def descalzo(fila, claro=(), medio=(), oscuro=()):
    m = {i: 2 for i in claro}
    m.update({i: 3 for i in medio})
    m.update({i: 4 for i in oscuro})
    return (fila, m)


def _orientacion(f):
    return 'sur' if f in (0, 3, 4) else ('norte' if f in (1, 5, 6) else 'oeste')


def _cima(a):
    filas = np.where((a != 0).any(1))[0]
    return int(filas.min())


SOMBRERO_SUR = ["......k.......",
                ".....kGk......",
                ".....kGk......",
                "....kgGk......",
                "....kggGk.....",
                "...kgggGk.....",
                "...kgggGGk....",
                "..kgggggGk....",
                "..kgggggGGk...",
                "kkkkkkkkkkkkkk",
                "kllllllllllllk",
                ".kkGGGGGGGGkk.",
                "...kkkkkkkk..."]
SOMBRERO_OESTE = ["........k.....",
                  ".......kGk....",
                  ".......kGk....",
                  "......kgGk....",
                  "......kggGk...",
                  ".....kgggGk...",
                  ".....kgggGGk..",
                  "....kgggggGk..",
                  "....kgggggGGk.",
                  "kkkkkkkkkkkkk.",
                  "klllllllllllk.",
                  ".kkGGGGGGGkk..",
                  "...kkkkkkk...."]


def _pegar(b, dibujo, x0, y0, cod):
    for j, fila in enumerate(dibujo):
        for i, c in enumerate(fila):
            y, x = y0 + j, x0 + i
            if c != '.' and 0 <= y < 32 and 0 <= x < 16:
                b[y, x] = cod[c]


def gandalf(b, f):
    """El sombrero picudo gris y el bastón."""
    o = _orientacion(f)
    t = _cima(b)
    cod = {'k': 7, 'g': 6, 'G': 5, 'l': 5}
    base_y = t + 3 - 9                     # el ala del sombrero cae 3 filas por debajo de la coronilla
    if o == 'oeste':
        _pegar(b, SOMBRERO_OESTE, 0, base_y, cod)
    else:
        _pegar(b, SOMBRERO_SUR, 1, base_y, cod)
    # bastón: de madera (pardo), con un nudo arriba
    if o == 'sur':
        xb = 1
    elif o == 'norte':
        xb = 13
    else:
        xb = 2
    top = t + 1
    for y in range(top, 31):
        if o == 'norte' and b[y, xb] not in (0,) and y > top + 2:
            continue                      # de espaldas, el cuerpo tapa el bastón
        b[y, xb] = 9
        b[y, xb + 1] = 10 if b[y, xb + 1] == 0 or o != 'norte' else b[y, xb + 1]
    for y, x in ((top - 1, xb), (top - 1, xb + 1), (top, xb - 1) if xb > 0 else (top, xb), (top + 1, xb + 2)):
        if 0 <= x < 16:
            b[y, x] = 10
    b[top, xb] = 8
    b[top, xb + 1] = 9


VECINOS = [
    # Bolsón Cerrado
    Vecino('gandalf', 'Gandalf el Gris', 190, 0x1124,
           {**rampa(A, (14, 5, 7)), **rampa(B, R1), **rampa(C, (14, 5, 7))}, retoque=gandalf),
    Vecino('sam', 'Sam Gamyi', 15, 0x1124,
           {**rampa(A, (14, 5, 6)), **rampa(B, R3), **rampa(C, R2)},
           pies=descalzo(28, claro=(6, 12), medio=(7,), oscuro=(13,))),
    Vecino('tio', 'el Tío Gamyi', 29, 0x1124,
           {11: 14, 12: 5, 13: 6, 8: 8, 9: 9, 10: 10, 5: 6, 7: 13},
           pies=descalzo(28, claro=(), medio=(), oscuro=(7, 13))),
    # la fiesta
    Vecino('bilbo', 'Bilbo Bolsón', 134, 0x1125,
           {9: 9, 10: 10, 12: 12, 13: 13, 11: 11},
           zonas=[(10, 17, {11: 11, 12: 12, 13: 13}), (18, 29, {12: 9, 13: 10, 11: 5})],
           pies=descalzo(28, medio=(12, 9), oscuro=(13, 10))),
    Vecino('merry', 'Merry Brandigamo', 7, 0x1125,
           {**rampa(C, R1), **rampa(A, R2), 9: 12, 10: 13},
           pies=descalzo(28, medio=(9, 12), oscuro=(10, 13))),
    Vecino('pippin', 'Pippin Tuk', 23, 0x1125,
           {**rampa(C, R3), **rampa(B, R1), 6: 9, 7: 10},
           pies=descalzo(28, medio=(12,), oscuro=(13, 10))),
    Vecino('nina', 'una niña hobbit', 6, 0x1125,
           {**rampa(A, R1), **rampa(B, R2), **rampa(C, R3)}),
    Vecino('nino', 'un niño hobbit', 135, 0x1125,
           {**rampa(C, R3), **rampa(B, R2), 7: 10},
           zonas=[(21, 31, {11: 6, 12: 7, 13: 12})],
           pies=descalzo(28, medio=(9, 12), oscuro=(10, 13))),
    # taberna y molino
    Vecino('tabernero', 'el tabernero del Dragón Verde', 17, 0x1126,
           {**rampa(C, R3), **rampa(B, R1), 6: 7, 7: 13},
           pies=descalzo(28, medio=(12, 7), oscuro=(13,))),
    Vecino('ted', 'Ted Arenas, el molinero', 55, 0x1126,
           {**rampa(A, R1), **rampa(B, R3), 12: 6, 13: 7},
           pies=descalzo(28, medio=(6, 12), oscuro=(7, 13))),
    Vecino('lobelia', 'Lobelia Sacovilla-Bolsón', 30, 0x1126,
           {**rampa(A, R3), **rampa(B, R2), **rampa(C, R2)}),
    # los Coto y los vecinos del sur
    Vecino('rosita', 'Rosita Coto', 20, 0x1127,
           {**rampa(C, R3), **rampa(B, R1), 5: 11}),
    Vecino('coto', 'el granjero Coto', 31, 0x1127,
           {**rampa(B, R1), **rampa(A, R2), 12: 12, 13: 13},
           pies=descalzo(28, medio=(12, 3), oscuro=(13,))),
    Vecino('noakes', 'el viejo Noakes', 73, 0x1127,
           {9: 9, 10: 10, 7: 13, 11: 11, 12: 12, 13: 13},
           pies=descalzo(28, medio=(12, 11), oscuro=(13, 7))),
    Vecino('senora', 'la señora Coto', 84, 0x1127,
           {**rampa(C, R3), **rampa(B, R2), 5: 11, 6: 12},
           pies=descalzo(28, medio=(9,), oscuro=(10,))),
]


def vista(personajes, ruta, escala=4):
    from PIL import Image, ImageDraw
    filas = len(personajes)
    img = Image.new('RGB', (9 * 18 * escala + 120, filas * 34 * escala), (40, 40, 48))
    dr = ImageDraw.Draw(img)
    for n, (nombre, fr, tag) in enumerate(personajes):
        P = np.array([TRANSPARENTE] + PALETAS[tag], np.uint8)
        for f, a in enumerate(fr):
            rgb = P[a]
            im = Image.fromarray(rgb).resize((16 * escala, 32 * escala), Image.NEAREST)
            img.paste(im, (120 + f * 18 * escala, n * 34 * escala))
        dr.text((4, n * 34 * escala + 4), nombre, fill=(255, 255, 255))
    img.save(ruta)


# Esmeralda pone a cada personaje en un hueco fijo de paleta (el campo paletteSlot de su GraphicsInfo): 0 el
# protagonista, 2-5 las cuatro paletas de vecinos (0x1103-0x1106, cargadas al entrar en el mapa), 6-9 sus reflejos
# en el agua y 10 el hueco «especial», el único que carga la paleta por su etiqueta (LoadSpecialObjectReflection-
# Palette, 0x808ea38). Ningún personaje del juego usa los huecos 6-9 (solo 0, 2-5 y 10), así que en los cuatro
# sitios donde se mira «hueco == 10» pasa a mirarse «hueco > 5»: los huecos 6-9 cargan su paleta por etiqueta
# igual que el 10, y cada paleta nueva va a uno de ellos. (En Hobbiton ningún vecino de las paletas 2-5 se
# refleja: los reflejos de 6-9 no se usan allí.)
HUECO = {0x1124: 6, 0x1125: 7, 0x1126: 8, 0x1127: 9}
PARCHES_HUECO = [  # (dirección, original, nuevo)
    (0x8D9F4, 0x2D0A, 0x2D05), (0x8D9F6, 0xD104, 0xD904), (0x8D9FA, 0x210A, 0x1C29),   # cmp r5,#5; bls; r1 = hueco
    (0x8DEFC, 0x280A, 0x2805), (0x8DEFE, 0xD10B, 0xD90B),
    (0x8E25A, 0x2A0A, 0x2A05), (0x8E25C, 0xD104, 0xD904),
    (0x8E434, 0x2D0A, 0x2D05), (0x8E436, 0xD104, 0xD904),
]

GFX_PRIMERO = 240           # los números 240-254 pasan por las variables VAR_OBJ_GFX_ID_0..E del juego
VAR_GFX = 0x4010            # VAR_OBJ_GFX_ID_0


def gfx(clave):
    return GFX_PRIMERO + [v.clave for v in VECINOS].index(clave)


def instalar(rom, es):
    """Añade los vecinos como personajes 240-254 y sus cuatro paletas. Va después de ovejas.instalar (que ya copió
    la tabla de gráficos con la oveja en el 239).

    GetObjectEventGraphicsInfo cambia un número de 240 en adelante por el valor de la variable VAR_OBJ_GFX_ID_n
    (así lo hace Esmeralda con el rival y otros) y luego mira la tabla; la tabla pasa a tener 255 entradas y su
    comprobación «> 239» pasa a «> 254». El mapa pone esas variables al entrar (ver esmeralda.hobbiton), y en el
    mapa los vecinos llevan los números 240-254."""
    d = rom.d
    assert d[CMP_LIMITE:CMP_LIMITE + 2] == bytes([0xEF, 0x29]), 'falta ovejas.instalar'
    tabla_vieja = struct.unpack_from('<I', d, LITERAL_TABLA_GFX)[0] - BASE
    tabla = bytearray(d[tabla_vieja:tabla_vieja + 4 * 240])
    assert len(VECINOS) <= 15
    for v in VECINOS:
        fr = v.fotogramas(d)
        datos = [es.poner(a_4bpp(a)) for a in fr]
        imgs = es.poner(b''.join(struct.pack('<IHH', BASE + p, 256, 0) for p in datos))
        base = struct.unpack_from('<I', d, 0x505620 + 4 * v.base)[0] - BASE
        info = bytearray(d[base:base + 36])
        struct.pack_into('<H', info, 2, v.tag)                   # paleta
        info[12] = (info[12] & 0xF0) | HUECO[v.tag]               # su hueco de paleta
        struct.pack_into('<I', info, 28, BASE + imgs)            # fotogramas
        tabla += struct.pack('<I', BASE + es.poner(bytes(info)))
    tabla_o = es.poner(bytes(tabla))
    struct.pack_into('<I', d, LITERAL_TABLA_GFX, BASE + tabla_o)
    d[CMP_LIMITE] = GFX_PRIMERO + len(VECINOS) - 1                # cmp r1, #254
    for dir_, viejo, nuevo in PARCHES_HUECO:
        assert struct.unpack_from('<H', d, dir_)[0] == viejo, hex(dir_)
        struct.pack_into('<H', d, dir_, nuevo)
    # paletas: la tabla sObjectEventSpritePalettes se copia con las cuatro nuevas antes de la entrada de cierre
    for r in REFS_TABLA_PAL:
        assert struct.unpack_from('<I', d, r)[0] == BASE + TABLA_PAL
    vieja = bytes(d[TABLA_PAL:TABLA_PAL + 8 * N_PAL])
    nuevas = b''.join(struct.pack('<IHH', BASE + es.poner(struct.pack('<16H', *(_a555(c) for c in
                                  [TRANSPARENTE] + p))), t, 0) for t, p in sorted(PALETAS.items()))
    cierre = bytes(d[TABLA_PAL + 8 * N_PAL:TABLA_PAL + 8 * N_PAL + 8])
    pal_o = es.poner(vieja + nuevas + cierre)
    for r in REFS_TABLA_PAL:
        struct.pack_into('<I', d, r, BASE + pal_o)
    return dict(vecinos=len(VECINOS), gfx=(GFX_PRIMERO, GFX_PRIMERO + len(VECINOS) - 1), tabla=hex(tabla_o),
                paletas=hex(pal_o))


def guion_variables(es):
    """Guion ON_TRANSITION del mapa: setvar VAR_OBJ_GFX_ID_n, 240 + n para cada vecino; end."""
    g = b''.join(struct.pack('<BHH', 0x16, VAR_GFX + i, GFX_PRIMERO + i) for i in range(len(VECINOS))) + b'\x02'
    return es.poner(g)


if __name__ == '__main__':
    import sys
    d = open(sys.argv[1], 'rb').read()
    vista([(v.nombre, v.fotogramas(d), v.tag) for v in VECINOS], sys.argv[2])
