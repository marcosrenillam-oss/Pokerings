"""Construye «The Lord of the Rings» sobre Pokémon Esmeralda (BPEE) a partir de tu ROM.

    python3 rom/tools/gba/esmeralda.py [--base rom/base/esmeralda-bpee.gba] [--salida rom/build]

Nunca escribe en la ROM base: trabaja sobre una copia en memoria y deja en rom/build la ROM resultante y un
parche xdelta (comprobado aplicándolo a la base). Lo nuevo va en el espacio libre del final de la ROM.

Primera zona: Bolsón Cerrado, hecho con tu imagen como baldosas de verdad del juego (sustituye a la casa de
Aura en Villa Raíz: entras por la puerta de esa casa)."""
import argparse
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.dirname(AQUI))
from rom_gba import ROM, BASE  # noqa: E402
import baldosas as B  # noqa: E402

SHA1_BASE = 'f3ae088181bf583e55daf962a92bb46f4f1d07b7'      # Pokémon Esmeralda (USA, Europa)
LIBRE = 0xE3CF64                                           # comienzo del espacio libre (todo 0xFF)

# comportamientos de casilla (iguales a los de la ROM)
MB_NORMAL = 0x00
BALDOSA_FONDO = 0x14           # baldosa que el motor pone debajo de todo (capa BG3)
MB_SALIDA_SUR = 0x65         # felpudo: pulsando abajo sobre él se sale
MB_PUERTA_INTERIOR = 0x60    # puerta sin animación: al pisarla se pasa a la otra sala

# casa de Aura, planta baja (grupo 1, mapa 2): será Bolsón Cerrado
CASA_AURA_1F = (1, 2)


class Escritor:
    """Reparte el espacio libre del final de la ROM."""

    def __init__(self, rom):
        self.rom = rom
        self.p = LIBRE

    def poner(self, datos, alin=4):
        self.p = (self.p + alin - 1) // alin * alin
        o = self.p
        assert all(b == 0xFF for b in self.rom.d[o:o + len(datos)]), hex(o)
        self.rom.d[o:o + len(datos)] = datos
        self.p += len(datos)
        return o

    def usado(self):
        return self.p - LIBRE


def _tiles_bytes(tiles, desde, n):
    out = bytearray(32 * n)
    for i, t in enumerate(tiles[desde:desde + n]):
        f = t.reshape(-1)
        out[32 * i:32 * i + 32] = bytes(int(f[k]) | (int(f[k + 1]) << 4) for k in range(0, 64, 2))
    return bytes(out)


def _paletas_bytes(pals):
    out = bytearray(32 * 16)
    for g, P in enumerate(pals):
        cols = [(0, 0, 0)] + [tuple(c) for c in P]
        for k, (r, gg, b) in enumerate(cols):
            v = (r * 31 // 255) | ((gg * 31 // 255) << 5) | ((b * 31 // 255) << 10)
            struct.pack_into('<H', out, 32 * g + 2 * k, v)
    return bytes(out)


def mapa_gba(arte, col, especiales, alto=None):
    """Arte (alto x ancho x 3, múltiplos de 16) -> baldosas + bloques con colisión.
    col: lista de filas; '#' bloquea, cualquier otra letra es suelo.
    especiales: {(x, y): comportamiento}: casillas con su metatile propio (felpudo, puertas), sin colisión."""
    Hh, W = len(col), len(col[0])
    assert arte.shape[:2] == (Hh * 16, W * 16), (arte.shape, W, Hh)
    r = B.convertir(arte, alto)
    # Esmeralda pinta la baldosa 0x14 (paleta 3) en la capa de más abajo de todo el mapa: tiene que ser vacía
    # para que no asome por los huecos transparentes
    tiles = list(r['tiles'])
    tiles.insert(BALDOSA_FONDO, np.zeros_like(tiles[0]))
    r['tiles'] = tiles
    r['metatiles'] = [tuple(e + 1 if (e & 0x3FF) >= BALDOSA_FONDO else e for e in mt) for mt in r['metatiles']]
    metas = list(r['metatiles'])
    attrs = [MB_NORMAL] * len(metas)
    bloque = r['bloque'].copy()
    for (x, y), comp in especiales.items():
        metas.append(metas[bloque[y, x]])
        attrs.append(comp)
        bloque[y, x] = len(metas) - 1
    assert len(r['tiles']) <= B.MAX_TILES and len(metas) <= B.MAX_METATILES, (len(r['tiles']), len(metas))
    celdas = []
    for y in range(Hh):
        for x in range(W):
            m = int(bloque[y, x])
            if (x, y) in especiales:
                celdas.append(m)                                   # felpudo o puerta: elevación 0
            elif col[y][x] == '#':
                celdas.append(m | (1 << 10))                       # pared o mueble: colisión, elevación 0
            else:
                celdas.append(m | (3 << 12))                       # suelo: elevación 3, como la casa original
    # borde del mapa: un metatile propio, de una sola baldosa lisa del color más oscuro de las paletas
    pal, idx = min(((g, k) for g in range(len(r['pals'])) for k in range(len(r['pals'][g]))),
                   key=lambda gk: sum(r['pals'][gk[0]][gk[1]]))
    r['tiles'].append(np.full_like(r['tiles'][0], idx + 1))
    t = (len(r['tiles']) - 1) | (pal << 12)
    metas.append((t, t, t, t, 0, 0, 0, 0))
    attrs.append(MB_NORMAL)
    oscura = len(metas) - 1
    assert len(r['tiles']) <= B.MAX_TILES and len(metas) <= B.MAX_METATILES
    return dict(w=W, h=Hh, oscura=oscura, tiles=r['tiles'], pals=r['pals'], metas=metas, attrs=attrs, celdas=celdas,
                info=r['info'])


def escribir_mapa(rom, es, g, m, conv):
    """Escribe tilesets, bloques y borde de la escena en el espacio libre y apunta el layout del mapa (g, m)."""
    tiles = conv['tiles']
    pal = es.poner(_paletas_bytes(conv['pals']))
    t_pri = es.poner(_tiles_bytes(tiles, 0, 512))
    t_sec = es.poner(_tiles_bytes(tiles, 512, 512))
    metas = conv['metas'] + [conv['metas'][0]] * (1024 - len(conv['metas']))
    mb = b''.join(struct.pack('<8H', *mt) for mt in metas)
    at = struct.pack('<1024H', *(conv['attrs'] + [0] * (1024 - len(conv['attrs']))))
    m_pri, m_sec = es.poner(mb[:512 * 16]), es.poner(mb[512 * 16:])
    a_pri, a_sec = es.poner(at[:1024]), es.poner(at[1024:])
    ts_pri = es.poner(struct.pack('<BBH5I', 0, 0, 0, BASE + t_pri, BASE + pal, BASE + m_pri, BASE + a_pri, 0))
    ts_sec = es.poner(struct.pack('<BBH5I', 0, 1, 0, BASE + t_sec, BASE + pal, BASE + m_sec, BASE + a_sec, 0))
    # borde: la casilla más oscura del arte (negro), con colisión
    negro = conv['oscura']
    borde = es.poner(struct.pack('<4H', *([negro | (1 << 10)] * 4)))
    bloques = es.poner(struct.pack('<%dH' % len(conv['celdas']), *conv['celdas']))
    lay = rom.mapa(g, m)['layout']
    struct.pack_into('<ii4I', rom.d, lay, conv['w'], conv['h'], BASE + borde, BASE + bloques, BASE + ts_pri,
                     BASE + ts_sec)
    return dict(layout=hex(lay), baldosas=len(tiles), metatiles=len(conv['metas']))


# Bolsón Cerrado, planta baja, a escala de Esmeralda (11 x 10, del tamaño de las casas del juego).
# S: felpudo de salida a la calle · P: puerta del fondo, al cuarto de Frodo · #: pared o mueble
BOLSON_COL = [
    "###########",
    "###########",
    "###P#######",      # pared del fondo con la puerta del cuarto
    "###..#.####",      # cama, armario bajo, chimenea, aparador y estantería
    "##...#..###",      # mesa redonda (con sus sillas a los lados), butaca
    "####.#..###",      # mesita, mesa redonda
    "##.......##",      # armario, alfombra pequeña
    "##..#.#.###",      # macetas a los lados de la entrada, cesta
    "#####S#####",      # la entrada con su felpudo
    "###########",
]


def _casillas(col, letra):
    return [(x, y) for y, f in enumerate(col) for x, c in enumerate(f) if c == letra]


def bolson(rom, es):
    import escala
    b = escala.bolson()
    felpudo, = _casillas(BOLSON_COL, 'S')
    puerta, = _casillas(BOLSON_COL, 'P')
    conv = mapa_gba(b['arte'], BOLSON_COL, {felpudo: MB_SALIDA_SUR, puerta: MB_PUERTA_INTERIOR})
    r = escribir_mapa(rom, es, *CASA_AURA_1F, conv)
    # eventos: llegas al felpudo y por él sales a la calle; la puerta del fondo lleva al cuarto (planta de
    # arriba de la casa de Aura); sin personajes ni escenas de la casa original
    ev = rom.eventos(rom.mapa(*CASA_AURA_1F)['eventos'])
    for i in range(2):                                    # las dos casillas de salida -> el felpudo
        struct.pack_into('<hh', rom.d, ev['warp'] + 8 * i, *felpudo)
    struct.pack_into('<hh', rom.d, ev['warp'] + 16, *puerta)   # la escalera -> la puerta del fondo
    rom.d[ev['dir'] + 1] = 3
    rom.d[ev['dir'] + 0] = 0                              # sin personajes
    rom.d[ev['dir'] + 2] = 0                              # sin escenas al pisar casillas
    # sin los guiones de la casa original (la madre de Aura saludando, etc.)
    struct.pack_into('<I', rom.d, rom.mapa(*CASA_AURA_1F)['dir'] + 8, BASE + es.poner(b'\x00'))
    r['felpudo'], r['puerta'] = felpudo, puerta
    r['info'] = conv['info']
    return r


# Cuarto de Frodo (planta de arriba de la casa de Aura, grupo 1 mapa 3), 11 x 10. S: felpudo, vuelve a la sala.
CASA_AURA_2F = (1, 3)
CUARTO_COL = [
    "###########",
    "###########",
    "###########",
    "###########",      # planta, lámpara, estanterías, mesilla y cama
    "###.....###",      # mesa de la lámpara, alfombra, cama
    "####....###",      # silla de arriba del ajedrez, maceta del escritorio
    "#####...###",      # mesa de ajedrez y sillas, escritorio
    "####...####",      # silla del escritorio
    "#####.#####",      # la entrada
    "#####S#####",      # su felpudo
]


def cuarto(rom, es):
    import escala
    c = escala.cuarto()
    felpudo, = _casillas(CUARTO_COL, 'S')
    conv = mapa_gba(c['arte'], CUARTO_COL, {felpudo: MB_SALIDA_SUR})
    r = escribir_mapa(rom, es, *CASA_AURA_2F, conv)
    m = rom.mapa(*CASA_AURA_2F)
    ev = rom.eventos(m['eventos'])
    struct.pack_into('<hh', rom.d, ev['warp'], *felpudo)    # su única salida (a la puerta del fondo de la sala)
    rom.d[ev['dir'] + 0] = 0                              # sin personajes
    rom.d[ev['dir'] + 3] = 0                              # sin carteles ni objetos de la habitación de Aura
    struct.pack_into('<I', rom.d, m['dir'] + 8, BASE + es.poner(b'\x00'))
    r['felpudo'] = felpudo
    r['info'] = conv['info']
    return r


def main():
    ap = argparse.ArgumentParser()
    raiz = os.path.dirname(os.path.dirname(AQUI))
    ap.add_argument('--base', default=os.path.join(raiz, 'base', 'esmeralda-bpee.gba'))
    ap.add_argument('--salida', default=os.path.join(raiz, 'build'))
    a = ap.parse_args()
    base = open(a.base, 'rb').read()
    assert hashlib.sha1(base).hexdigest() == SHA1_BASE, 'la ROM base no es Pokémon Esmeralda (USA, Europa)'
    rom = ROM(base)
    es = Escritor(rom)
    print('bolson', bolson(rom, es))
    print('cuarto', cuarto(rom, es))
    import frodo_gba
    print('frodo', frodo_gba.aplicar(rom))
    print('espacio usado', es.usado(), 'bytes')
    os.makedirs(a.salida, exist_ok=True)
    out = os.path.join(a.salida, 'The Lord of the Rings (GBA).gba')
    open(out, 'wb').write(rom.d)
    parche = os.path.join(a.salida, 'The Lord of the Rings (GBA).xdelta')
    subprocess.run(['xdelta3', '-e', '-f', '-s', a.base, out, parche], check=True)
    with tempfile.TemporaryDirectory() as t:
        prueba = os.path.join(t, 'p.gba')
        subprocess.run(['xdelta3', '-d', '-f', '-s', a.base, parche, prueba], check=True)
        assert open(prueba, 'rb').read() == bytes(rom.d)
    print(out, len(rom.d), hashlib.sha1(rom.d).hexdigest())
    print(parche, os.path.getsize(parche), 'bytes · verificado')


if __name__ == '__main__':
    main()
