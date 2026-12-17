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
MB_SALIDA_SUR = 0x65         # felpudo: pulsando abajo sobre él se sale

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


# Colisión de los muebles: las escenas web dejaban pisar mesas, camas y sillas; en Pokémon los muebles bloquean.
MUEBLES = {
    'hobbiton-interior-1': [
        (1, 3), (2, 3), (1, 4), (2, 4), (1, 5), (2, 5), (1, 6), (2, 6),       # cama
        (3, 3), (3, 4),                                                         # mesilla
        (3, 5), (4, 5), (3, 6), (4, 6),                                         # mesa pequeña
        (6, 5), (7, 5), (8, 5), (6, 6), (7, 6), (8, 6),                         # mesa redonda y sillas
        (5, 3), (6, 3), (7, 3), (8, 3), (9, 3),                                 # maceta, chimenea, cofre
        (10, 3), (11, 3), (10, 4), (11, 4), (12, 3), (12, 4),                   # aparador y estantería
        (12, 5), (12, 6),                                                       # butaca
        (1, 8), (2, 8), (1, 9), (2, 9),                                         # armario
        (5, 9), (9, 9), (8, 10), (9, 10), (12, 9),                              # macetas de la puerta, cesta
    ],
}


def felpudo(esc, sal):
    """La salida de las escenas web está en el negro bajo la puerta; en Pokémon es el felpudo.
    Sube desde la salida mientras la casilla sea negra. Devuelve (x, y) del felpudo y las casillas negras de debajo."""
    d = esc.datos()
    arte = esc.arte()[:d['h'] * 16, :d['w'] * 16].astype(float)
    x, y = sal['x'], sal['y']
    negras = []
    while y > 0 and arte[y * 16:y * 16 + 16, x * 16:x * 16 + 16, :3].mean() < 50:
        negras.append((x, y))
        y -= 1
    return (x, y), negras


def escena_gba(esc, especiales, bloquear=()):
    """Arte de una escena -> conversión a baldosas + bloques con colisión.
    especiales: {(x, y): comportamiento} (cada una con su metatile propio).
    bloquear: casillas que pasan a tener colisión."""
    d = esc.datos()
    W, Hh = d['w'], d['h']
    arte = esc.arte()[:Hh * 16, :W * 16]
    alto = esc.alta(arte.shape[:2]) if esc.nat == 1 else None
    r = B.convertir(arte, alto)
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
                celdas.append(m)                                   # felpudo: sin colisión, elevación 0
            elif d['col'][y * W + x] == '#' or (x, y) in bloquear:
                celdas.append(m | (1 << 10))                       # pared o mueble: colisión, elevación 0
            else:
                celdas.append(m | (3 << 12))                       # suelo: elevación 3, como la casa original
    lum = [arte[y * 16:y * 16 + 16, x * 16:x * 16 + 16, :3].mean() for y in range(Hh) for x in range(W)]
    oscura = celdas[min(range(len(lum)), key=lum.__getitem__)] & 0x3FF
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


def bolson(rom, es):
    import hobbiton as H
    esc = H.BOLSON
    d = esc.datos()
    sal = [e for e in d['eventos'] if e.get('t') == 'salida'][0]
    (fx, fy), negras = felpudo(esc, sal)
    conv = escena_gba(esc, {(fx, fy): MB_SALIDA_SUR}, negras + MUEBLES.get(d['id'], []))
    r = escribir_mapa(rom, es, *CASA_AURA_1F, conv)
    # eventos: llegas al felpudo y por él sales a la calle; sin personajes ni escenas de la casa original
    ev = rom.eventos(rom.mapa(*CASA_AURA_1F)['eventos'])
    for i in range(2):                                    # las dos casillas de salida -> el felpudo
        struct.pack_into('<hh', rom.d, ev['warp'] + 8 * i, fx, fy)
    rom.d[ev['dir'] + 1] = 2                              # sin la escalera de la casa de Aura
    rom.d[ev['dir'] + 0] = 0                              # sin personajes
    rom.d[ev['dir'] + 2] = 0                              # sin escenas al pisar casillas
    # sin los guiones de la casa original (la madre de Aura saludando, etc.)
    struct.pack_into('<I', rom.d, rom.mapa(*CASA_AURA_1F)['dir'] + 8, BASE + es.poner(b'\x00'))
    r['felpudo'] = (fx, fy)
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
