"""Lee los tilesets de Pokémon Esmeralda de la ROM (baldosas, paletas, metatiles, atributos) y dibuja sus
metatiles, para construir mapas con los gráficos del propio juego."""
import struct
import numpy as np
from PIL import Image
from rom_gba import ROM, BASE


def lz77(d, o):
    """Descomprime LZ77 de la BIOS de GBA (tipo 0x10) desde el desplazamiento o."""
    assert d[o] == 0x10, hex(d[o])
    n = d[o + 1] | d[o + 2] << 8 | d[o + 3] << 16
    out = bytearray(); i = o + 4
    while len(out) < n:
        f = d[i]; i += 1
        for b in range(8):
            if len(out) >= n: break
            if f & (0x80 >> b):
                x = d[i] << 8 | d[i + 1]; i += 2
                ln = (x >> 12) + 3; ds = (x & 0xFFF) + 1
                for _ in range(ln): out.append(out[-ds])
            else:
                out.append(d[i]); i += 1
    return bytes(out)


def color(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return [(v << 3) | (v >> 2) for v in (r, g, b)]


class Tileset:
    def __init__(self, rom, dir_ts, n_metas):
        t = rom.tileset(dir_ts)
        self.info = t
        d = rom.d
        self.raw = lz77(d, t['tiles']) if t['comprimido'] else bytes(d[t['tiles']:t['tiles'] + 512 * 32])
        self.pal = [[color(struct.unpack_from('<H', d, t['paletas'] + 32 * p + 2 * i)[0]) for i in range(16)]
                    for p in range(16)]
        self.metas = [struct.unpack_from('<8H', d, t['metatiles'] + 16 * i) for i in range(n_metas)]
        self.attrs = [struct.unpack_from('<H', d, t['atributos'] + 2 * i)[0] for i in range(n_metas)]

    def tile(self, i):
        b = self.raw[32 * i:32 * i + 32]
        if len(b) < 32: b = bytes(32)
        a = np.zeros((8, 8), np.uint8)
        for y in range(8):
            for x in range(4):
                v = b[y * 4 + x]; a[y, 2 * x] = v & 15; a[y, 2 * x + 1] = v >> 4
        return a


class Par:
    """Tileset primario + secundario, como los ve un mapa."""
    def __init__(self, pri, sec):
        self.pri, self.sec = pri, sec
        self.pal = pri.pal[:6] + sec.pal[6:13] + pri.pal[13:]

    def tile(self, i):
        return self.pri.tile(i) if i < 512 else self.sec.tile(i - 512)

    def meta(self, m):
        return self.pri.metas[m] if m < 512 else self.sec.metas[m - 512]

    def attr(self, m):
        return self.pri.attrs[m] if m < 512 else self.sec.attrs[m - 512]

    def dibuja_entrada(self, img, e, ox, oy, transp=True):
        t = self.tile(e & 1023)
        if e & 0x400: t = t[:, ::-1]
        if e & 0x800: t = t[::-1]
        p = self.pal[e >> 12]
        for y in range(8):
            for x in range(8):
                if t[y, x] or not transp:
                    img[oy + y, ox + x] = p[t[y, x]]

    def dibuja_meta(self, m, img=None, ox=0, oy=0):
        if img is None: img = np.zeros((16, 16, 3), np.uint8)
        es = self.meta(m)
        img[oy:oy + 16, ox:ox + 16] = self.pal[0][0]
        for capa in range(2):
            for k in range(4):
                self.dibuja_entrada(img, es[capa * 4 + k], ox + (k & 1) * 8, oy + (k >> 1) * 8)
        return img

    def hoja(self, ids, cols=8, escala=2, ruta=None):
        filas = (len(ids) + cols - 1) // cols
        img = np.zeros((filas * 16, cols * 16, 3), np.uint8)
        for n, m in enumerate(ids):
            self.dibuja_meta(m, img, (n % cols) * 16, (n // cols) * 16)
        im = Image.fromarray(img).resize((cols * 16 * escala, filas * 16 * escala), Image.NEAREST)
        if ruta: im.save(ruta)
        return im
