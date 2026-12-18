"""Construye «The Lord of the Rings» sobre Pokémon Esmeralda (BPEE) a partir de tu ROM.

    python3 rom/tools/gba/esmeralda.py [--base rom/base/esmeralda-bpee.gba] [--salida rom/build]

Nunca escribe en la ROM base: trabaja sobre una copia en memoria y deja en rom/build la ROM resultante y un
parche xdelta (comprobado aplicándolo a la base). Lo nuevo va en el espacio libre del final de la ROM.

Primera zona: Hobbiton (en lugar de Villa Raíz) y Bolsón Cerrado (en lugar de la casa de Aura), hechos con los
gráficos de Esmeralda y piezas nuevas dibujadas a su estilo: ver hobbiton_esm.py e interiores_esm.py."""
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
        # tabla de guiones de mapa vacía, siempre en el mismo sitio: así las partidas y los estados guardados
        # siguen siendo válidos aunque cambie lo demás (el juego guarda la dirección en la RAM)
        self.sin_guiones = self.poner(b'\x00' * 4)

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


def _casillas(col, letra):
    return [(x, y) for y, f in enumerate(col) for x, c in enumerate(f) if c == letra]


def interior(rom, es, g, m, sala, col, especiales):
    """Escribe una habitación de interiores.py en el mapa (g, m): primario de interiores de Esmeralda (Building)
    en su sitio original y un secundario propio (suelo y vacío de la casa de Aura + piezas hobbit)."""
    import interiores_esm as it
    S, celdas, _, vacio = it.montar(rom, sala, col, especiales)
    tiles = S.tiles + [np.zeros((8, 8), np.uint8)] * (512 - len(S.tiles))
    t_sec = es.poner(_tiles4bpp(tiles))
    pal = es.poner(_pal555(S.pal))
    metas = S.metas + [(0,) * 8] * (512 - len(S.metas))
    m_sec = es.poner(b''.join(struct.pack('<8H', *e) for e in metas))
    a_sec = es.poner(struct.pack('<512H', *(S.attrs + [0] * (512 - len(S.attrs)))))
    ts_sec = es.poner(struct.pack('<BBH5I', 0, 1, 0, BASE + t_sec, BASE + pal, BASE + m_sec, BASE + a_sec, 0))
    borde = es.poner(struct.pack('<4H', *([vacio | 1 << 10] * 4)))
    bloques = es.poner(struct.pack('<%dH' % len(celdas), *celdas))
    lay = rom.mapa(g, m)['layout']
    struct.pack_into('<ii4I', rom.d, lay, len(col[0]), len(col), BASE + borde, BASE + bloques,
                     BASE + it.EDIFICIO, BASE + ts_sec)
    return dict(layout=hex(lay), baldosas=len(S.tiles), metatiles=len(S.metas))


def bolson(rom, es):
    """Bolsón Cerrado, la sala (en la planta baja de la casa de Aura), con gráficos de Esmeralda: ver interiores.py.
    S: felpudo de salida a la calle · P: arco al dormitorio de Frodo."""
    import interiores_esm as it
    col = it.BOLSON_COL
    felpudos = _casillas(col, 'S')
    puerta, = _casillas(col, 'P')
    esp = {f: MB_SALIDA_SUR for f in felpudos}
    esp[puerta] = MB_PUERTA_INTERIOR
    r = interior(rom, es, *CASA_AURA_1F, it.sala_bolson(), col, esp)
    felpudo = felpudos[0]
    # eventos: llegas al felpudo y por él sales a la calle; el arco lleva al cuarto (planta de arriba de la casa
    # de Aura); sin personajes ni escenas de la casa original
    ev = rom.eventos(rom.mapa(*CASA_AURA_1F)['eventos'])
    for i in range(2):                                    # las dos casillas del felpudo -> a Hobbiton
        struct.pack_into('<hhBBBB', rom.d, ev['warp'] + 8 * i, *felpudos[i % len(felpudos)], 0, 1, VILLA_RAIZ[1],
                         VILLA_RAIZ[0])
    struct.pack_into('<hh', rom.d, ev['warp'] + 16, *puerta)   # la escalera -> el arco del fondo
    rom.d[ev['dir'] + 1] = 3
    rom.d[ev['dir'] + 0] = 0                              # sin personajes
    rom.d[ev['dir'] + 2] = 0                              # sin escenas al pisar casillas
    rom.d[ev['dir'] + 3] = 0                              # sin carteles ni objetos de la casa original
    # sin los guiones de la casa original (la madre de Aura saludando, etc.)
    struct.pack_into('<I', rom.d, rom.mapa(*CASA_AURA_1F)['dir'] + 8, BASE + es.sin_guiones)
    r['felpudo'], r['puerta'] = felpudo, puerta
    return r


# Cuarto de Frodo (planta de arriba de la casa de Aura, grupo 1 mapa 3). S: felpudo, vuelve a la sala.
CASA_AURA_2F = (1, 3)


def cuarto(rom, es):
    import interiores_esm as it
    col = it.CUARTO_COL
    felpudos = _casillas(col, 'S')
    felpudo = felpudos[0]
    r = interior(rom, es, *CASA_AURA_2F, it.cuarto_frodo(), col, {f: MB_SALIDA_SUR for f in felpudos})
    m = rom.mapa(*CASA_AURA_2F)
    ev = rom.eventos(m['eventos'])
    # su salida (al arco del fondo de la sala): una por cada casilla del felpudo
    w0 = bytes(rom.d[ev['warp']:ev['warp'] + 8])
    warps = b''.join(struct.pack('<hh', *f) + w0[4:] for f in felpudos)
    rom.d[ev['dir'] + 1] = len(felpudos)
    struct.pack_into('<I', rom.d, ev['dir'] + 8, BASE + es.poner(warps))
    rom.d[ev['dir'] + 0] = 0                              # sin personajes
    rom.d[ev['dir'] + 2] = 0
    rom.d[ev['dir'] + 3] = 0                              # sin carteles ni objetos de la habitación de Aura
    struct.pack_into('<I', rom.d, m['dir'] + 8, BASE + es.sin_guiones)
    r['felpudo'] = felpudo
    return r


# Hobbiton (exterior), en lugar de Villa Raíz (grupo 0, mapa 9). Es un mapa pintado: ver pintado.py.
VILLA_RAIZ = (0, 9)
HOBBITON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(AQUI))), 'public', 'assets', 'escenas',
                        'hobbiton')
PUERTA_BOLSON = (17, 4)                 # el círculo de la puerta de Bolsón Cerrado en el arte
# copas de árbol del arte (esquina (y, x) en píxeles, 32 x 32) con las que se hace el bosque que rodea el mapa
ARBOLES_HOBBITON = [(269, 0), (1101, 0), (77, 464), (749, 144), (717, 528), (509, 528)]


def _texto(t):
    """Texto en mayúsculas con la tabla de caracteres del juego."""
    return bytes(0 if c == ' ' else 0xBB + ord(c) - ord('A') for c in t)


# tabla de caracteres de Esmeralda (la internacional, con tildes, eñe y signos de apertura)
_TABLA = {' ': 0x00, 'À': 0x01, 'Á': 0x02, 'Â': 0x03, 'Ç': 0x04, 'È': 0x05, 'É': 0x06, 'Ê': 0x07, 'Ë': 0x08,
          'Ì': 0x09, 'Î': 0x0B, 'Ï': 0x0C, 'Ò': 0x0D, 'Ó': 0x0E, 'Ô': 0x0F, 'Ù': 0x11, 'Ú': 0x12, 'Û': 0x13,
          'Ñ': 0x14, 'à': 0x16, 'á': 0x17, 'ç': 0x19, 'è': 0x1A, 'é': 0x1B, 'ê': 0x1C, 'ë': 0x1D, 'ì': 0x1E,
          'î': 0x20, 'ï': 0x21, 'ò': 0x22, 'ó': 0x23, 'ô': 0x24, 'ù': 0x26, 'ú': 0x27, 'û': 0x28, 'ñ': 0x29,
          'º': 0x2A, 'ª': 0x2B, '&': 0x2D, '+': 0x2E, '¿': 0x51, '¡': 0x52, 'Í': 0x5A, '%': 0x5B, '(': 0x5C,
          ')': 0x5D, 'í': 0x6F, '!': 0xAB, '?': 0xAC, '.': 0xAD, '-': 0xAE, '…': 0xB0, '"': 0xB1, "'": 0xB4,
          ',': 0xB8, '/': 0xBA, ':': 0xF0, '\n': 0xFE}


def texto_juego(t):
    """Texto con mayúsculas, minúsculas, tildes y signos, terminado en 0xFF."""
    out = bytearray()
    saltos = 0
    for c in t:
        if c == '\n':                    # la 1.ª línea nueva baja al 2.º renglón; las siguientes desplazan el texto
            out.append(0xFE if saltos == 0 else 0xFA)
            saltos += 1
        elif 'A' <= c <= 'Z':
            out.append(0xBB + ord(c) - ord('A'))
        elif 'a' <= c <= 'z':
            out.append(0xD5 + ord(c) - ord('a'))
        elif '0' <= c <= '9':
            out.append(0xA1 + ord(c) - ord('0'))
        else:
            out.append(_TABLA[c])
    return bytes(out) + b'\xff'


def guion_cartel(es, texto):
    """Guion de cartel: msgbox texto, MSGBOX_SIGN; end."""
    tx = es.poner(texto_juego(texto))
    return es.poner(struct.pack('<BBI', 0x0F, 0, BASE + tx) + bytes([0x09, 0x03, 0x02]))


def _alcanzables(col, desde):
    W, H = len(col[0]), len(col)
    vistos, pila = {desde}, [desde]
    while pila:
        x, y = pila.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in vistos and col[ny][nx] != '#':
                vistos.add((nx, ny))
                pila.append((nx, ny))
    return vistos


def ajustar_alto(col, alto, inicio):
    """Casillas de paso tapadas por una copa o una colina (capa 'alto'): Frodo quedaría escondido del todo.
    Si se pueden quitar del paso sin cortar ningún camino, se bloquean; si no, en ellas no se tapa a Frodo."""
    H, W = len(col), len(col[0])
    frac = alto.reshape(H, 16, W, 16).mean((1, 3))
    for y in range(H):
        for x in range(W):
            if col[y][x] == '#' or (x, y) == inicio or frac[y, x] < 0.3:
                continue
            antes = len(_alcanzables(col, inicio))
            col[y][x] = '#'
            if frac[y, x] < 0.9 or len(_alcanzables(col, inicio)) != antes - 1:
                col[y][x] = '.'
                alto[y * 16:(y + 1) * 16, x * 16:(x + 1) * 16] = False


def _tiles4bpp(tiles):
    out = bytearray()
    for t in tiles:
        t = np.asarray(t, np.uint8)
        out += bytes((t[:, 0::2] | (t[:, 1::2] << 4)).reshape(-1))
    return bytes(out)


def _pal555(pals):
    return b''.join(struct.pack('<H', (c[0] >> 3) | (c[1] >> 3) << 5 | (c[2] >> 3) << 10) for p in pals for c in p)


def hobbiton(rom, es):
    """Hobbiton con los gráficos de Esmeralda: el arte es el plano y el mapa se monta con metatiles del juego
    (General + un secundario propio con las casas hobbit). Ver hobbiton_esm.py."""
    import hobbiton_esm as he
    M = he.construir(rom)
    sec = M.sec
    W, H = he.W, he.H
    m = rom.mapa(*VILLA_RAIZ)
    # tileset secundario propio (512 baldosas, 16 paletas, 512 metatiles)
    tiles = sec.tiles + [np.zeros((8, 8), np.uint8)] * (512 - len(sec.tiles))
    t_sec = es.poner(_tiles4bpp(tiles))
    pal = es.poner(_pal555(sec.pal))
    metas = sec.metas + [(0,) * 8] * (512 - len(sec.metas))
    m_sec = es.poner(b''.join(struct.pack('<8H', *e) for e in metas))
    a_sec = es.poner(struct.pack('<512H', *(sec.attrs + [0] * (512 - len(sec.attrs)))))
    ts_sec = es.poner(struct.pack('<BBH5I', 0, 1, 0, BASE + t_sec, BASE + pal, BASE + m_sec, BASE + a_sec, 0))
    celdas = []
    for y in range(H):
        for x in range(W):
            b = int(M.bloques[y, x])
            s = M.sem[y, x]
            if s == 'P':
                celdas.append(b | 15 << 12)                         # puente: cualquier altura, como en la Ruta 120
            elif M.colision[y, x]:
                celdas.append(b | 1 << 10 | (1 if s == '~' else 3) << 12)
            else:
                celdas.append(b | 3 << 12)
    bloques = es.poner(struct.pack('<%dH' % len(celdas), *celdas))
    borde = es.poner(struct.pack('<4H', *(v | 1 << 10 for v in (0x1d4, 0x1d5, 0x1dc, 0x1dd))))
    struct.pack_into('<ii4I', rom.d, m['layout'], W, H, BASE + borde, BASE + bloques, BASE + he.GENERAL,
                     BASE + ts_sec)
    # eventos: la puerta de Bolsón (al felpudo de la sala) y, delante de ella, el sitio donde aparece Frodo al
    # salir. Las demás puertas quedan cerradas (bloqueadas) hasta que tengan su interior.
    px, py = PUERTA_BOLSON
    for c in M.edif:
        if c['x'] is not None and (c['x'], c['y']) != PUERTA_BOLSON:
            i_ = c['y'] * W + c['x']
            b = struct.unpack_from('<H', rom.d, bloques + 2 * i_)[0]
            struct.pack_into('<H', rom.d, bloques + 2 * i_, b | 1 << 10)
    warps = es.poner(struct.pack('<hhBBBB', px, py, 0, 0, CASA_AURA_1F[1], CASA_AURA_1F[0]) +
                     struct.pack('<hhBBBB', px, py + 1, 0, 0, CASA_AURA_1F[1], CASA_AURA_1F[0]))
    # carteles: el de madera de Esmeralda, con su texto
    bgs = b''.join(struct.pack('<HHBBHI', c['x'], c['y'], 0, 0, 0, BASE + guion_cartel(es, c['texto']))
                   for c in M.carteles)
    # ovejas: personajes que deambulan (MOVEMENT_TYPE_WANDER_AROUND) dentro del corral y balan si les hablas
    import ovejas as ov
    beee = es.poner(texto_juego('¡Beee!'))
    g_oveja = es.poner(struct.pack('<BBI', 0x0F, 0, BASE + beee) + bytes([0x09, 0x02, 0x02]))
    objs = b''.join(struct.pack('<BBBBhhBBHHHIHH', i + 1, ov.GFX_OVEJA, 0, 0, x, y, 3, 0x02, 2 | 2 << 4, 0, 0,
                                BASE + g_oveja, 0, 0) for i, (x, y) in enumerate(M.ovejas))
    # vecinos (hobbits.py): de momento, al hablarles dicen su nombre (los diálogos vendrán al final)
    import hobbits as hb
    movs = dict(mira=0x01, pasea=0x02, sube_baja=0x03, va_viene=0x05, quieto=0x08)
    nombres = {v.clave: v.nombre for v in hb.VECINOS}
    for i, v in enumerate(M.vecinos):
        tx = es.poner(texto_juego(nombres[v['clave']][0].upper() + nombres[v['clave']][1:] + '.'))
        g = es.poner(struct.pack('<BBI', 0x0F, 0, BASE + tx) + bytes([0x09, 0x02, 0x02]))
        rx, ry = v.get('rango', (0, 0))
        objs += struct.pack('<BBBBhhBBHHHIHH', len(M.ovejas) + i + 1, hb.gfx(v['clave']), 0, 0, v['x'], v['y'], 3,
                            movs[v['mov']], rx | ry << 4, 0, 0, BASE + g, 0, 0)
    n_obj = len(M.ovejas) + len(M.vecinos)
    ev = m['eventos']
    rom.d[ev:ev + 4] = bytes([n_obj, 2, 0, len(M.carteles)])
    struct.pack_into('<I', rom.d, ev + 4, BASE + es.poner(objs))
    struct.pack_into('<I', rom.d, ev + 8, BASE + warps)
    struct.pack_into('<I', rom.d, ev + 16, BASE + es.poner(bgs))
    # guion del mapa: al entrar (ON_TRANSITION) y al volver al mapa (ON_RESUME: continuar partida, salir de un menú)
    # pone las variables de gráficos de los vecinos
    gv = hb.guion_variables(es)
    guiones = es.poner(struct.pack('<BI', 3, BASE + gv) + struct.pack('<BI', 5, BASE + gv) + b'\x00')
    struct.pack_into('<I', rom.d, m['dir'] + 8, BASE + guiones)
    struct.pack_into('<I', rom.d, m['dir'] + 12, 0)                              # sin conexiones (Ruta 101)
    # el nombre que sale al entrar (y en el mapa de la región)
    viejo = _texto('LITTLEROOT TOWN')
    i = rom.d.find(viejo + b'\xff')
    assert i > 0
    nuevo = _texto('HOBBITON') + b'\xff'
    rom.d[i:i + len(nuevo)] = nuevo
    # vista previa de lo que debe verse (rom/work no va al repositorio)
    he.vista(M, os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'work', 'gba', 'hobbiton_esm.png'))
    assert (M.sem[py + 1, px] in '=.') and not M.colision[py + 1, px]
    return dict(layout=m['layout'], w=W, h=H, metatiles=len(sec.metas), baldosas=len(sec.tiles))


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
    import ovejas
    print('ovejas', ovejas.instalar(rom, es))
    import hobbits
    print('vecinos', hobbits.instalar(rom, es))
    print('hobbiton', hobbiton(rom, es))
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
