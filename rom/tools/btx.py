"""Lectura/escritura de texturas Nitro BTX0/TEX0 (sprites de personajes de HGSS y texturas de mapas).

Soporta los formatos de textura 2 (4 colores), 3 (16 colores), 4 (256 colores), 1 (A3I5), 6 (A5I3), 7 (directo).
La escritura reemplaza píxeles y paletas IN SITU (mismo tamaño y formato), lo que preserva la estructura que
espera el motor del juego.
"""
import struct
import sys

from PIL import Image

FMT_BPP = {1: 8, 2: 2, 3: 4, 4: 8, 6: 8, 7: 16}


def bgr555(c):
    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def to555(rgb):
    r, g, b = rgb[:3]
    return (r * 31 + 127) // 255 | ((g * 31 + 127) // 255) << 5 | ((b * 31 + 127) // 255) << 10


def _dict(d, off, elem):
    """Diccionario 3D de Nitro: devuelve [(nombre, bytes_del_elemento)]."""
    n = d[off + 1]
    _, unk_size = struct.unpack_from('<HH', d, off + 4)
    p = off + unk_size
    esz, dsz = struct.unpack_from('<HH', d, p)
    p += 4
    elems = [bytes(d[p + i * esz:p + (i + 1) * esz]) for i in range(n)]
    p += n * esz
    names = [d[p + i * 16:p + (i + 1) * 16].rstrip(b'\0').decode('latin-1') for i in range(n)]
    return list(zip(names, elems)), [p - n * esz + i * esz for i in range(n)]


class BTX:
    def __init__(self, data):
        self.d = bytearray(data)
        d = self.d
        magic = bytes(d[:4])
        if magic == b'BTX0':
            nsec = struct.unpack_from('<H', d, 0x0E)[0]
            secs = struct.unpack_from('<%dI' % nsec, d, 0x10)
            self.t = next(s for s in secs if d[s:s + 4] == b'TEX0')
        elif magic == b'BMD0':
            nsec = struct.unpack_from('<H', d, 0x0E)[0]
            secs = struct.unpack_from('<%dI' % nsec, d, 0x10)
            tex = [s for s in secs if d[s:s + 4] == b'TEX0']
            if not tex:
                raise ValueError('modelo sin texturas')
            self.t = tex[0]
        else:
            raise ValueError('no es BTX0/BMD0: %r' % magic)
        t = self.t
        self.tex_info = struct.unpack_from('<H', d, t + 0x0E)[0]
        self.tex_data = struct.unpack_from('<I', d, t + 0x14)[0]
        self.pal_info = struct.unpack_from('<I', d, t + 0x34)[0]
        self.pal_data = struct.unpack_from('<I', d, t + 0x38)[0]
        self.pal_size = struct.unpack_from('<I', d, t + 0x30)[0] << 3
        texs, _ = _dict(d, t + self.tex_info, 8)
        pals, _ = _dict(d, t + self.pal_info, 4)
        self.textures = []
        for name, e in texs:
            off, param = struct.unpack_from('<HH', e, 0)
            w = 8 << ((param >> 4) & 7)
            h = 8 << ((param >> 7) & 7)
            fmt = (param >> 10) & 7
            c0 = (param >> 13) & 1
            self.textures.append(dict(name=name, off=off << 3, w=w, h=h, fmt=fmt, c0=c0))
        self.palettes = []
        for name, e in pals:
            off = struct.unpack_from('<H', e, 0)[0] << 3
            self.palettes.append(dict(name=name, off=off))
        offs = sorted(p['off'] for p in self.palettes) + [self.pal_size]
        for p in self.palettes:
            nxt = min(o for o in offs if o > p['off']) if any(o > p['off'] for o in offs) else self.pal_size
            p['n'] = (nxt - p['off']) // 2

    def tex_bytes(self, i):
        x = self.textures[i]
        size = x['w'] * x['h'] * FMT_BPP[x['fmt']] // 8
        a = self.t + self.tex_data + x['off']
        return a, size

    def palette(self, j, n=None):
        p = self.palettes[j]
        a = self.t + self.pal_data + p['off']
        n = n or p['n']
        return [bgr555(struct.unpack_from('<H', self.d, a + 2 * k)[0]) for k in range(n)]

    def set_palette(self, j, colors):
        p = self.palettes[j]
        a = self.t + self.pal_data + p['off']
        for k, c in enumerate(colors[:p['n']]):
            struct.pack_into('<H', self.d, a + 2 * k, to555(c))

    def indices(self, i):
        x = self.textures[i]
        a, size = self.tex_bytes(i)
        raw = self.d[a:a + size]
        bpp = FMT_BPP[x['fmt']]
        out = []
        if bpp == 4:
            for b in raw:
                out += [b & 15, b >> 4]
        elif bpp == 2:
            for b in raw:
                out += [b & 3, (b >> 2) & 3, (b >> 4) & 3, b >> 6]
        elif bpp == 8:
            out = list(raw)
        return out

    def set_indices(self, i, idx):
        x = self.textures[i]
        a, size = self.tex_bytes(i)
        bpp = FMT_BPP[x['fmt']]
        if bpp == 4:
            raw = bytes((idx[k] & 15) | ((idx[k + 1] & 15) << 4) for k in range(0, len(idx), 2))
        elif bpp == 8:
            raw = bytes(idx)
        else:
            raise NotImplementedError(bpp)
        assert len(raw) == size
        self.d[a:a + size] = raw

    def image(self, i, j=0):
        x = self.textures[i]
        pal = self.palette(j, 256 if FMT_BPP[x['fmt']] == 8 else None)
        idx = self.indices(i)
        im = Image.new('RGBA', (x['w'], x['h']))
        px = []
        for v in idx:
            if x['fmt'] in (1, 6):
                ci = v & (31 if x['fmt'] == 1 else 7)
                al = (v >> 5) * 255 // 7 if x['fmt'] == 1 else (v >> 3) * 255 // 31
                c = pal[ci] if ci < len(pal) else (0, 0, 0)
                px.append(c + (al,))
            else:
                c = pal[v] if v < len(pal) else (255, 0, 255)
                px.append(c + (0 if (v == 0 and x['c0']) else 255,))
        im.putdata(px)
        return im


if __name__ == '__main__':
    b = BTX(open(sys.argv[1], 'rb').read())
    for t in b.textures:
        print(t)
    for p in b.palettes:
        print(p)


def redimensionar(data, w, h):
    """Rehace un BTX0 de una sola paleta con todas sus texturas a w x h (mismo formato y mismos nombres).

    Conserva tal cual los diccionarios (nombres y árbol de búsqueda) y solo cambia en cada entrada el
    tamaño y el desplazamiento; el bloque de píxeles se recrea vacío (índice 0 = transparente) y la paleta
    se copia. Sirve para pasar el protagonista de 32x32 a 64x64 y poner el sprite del kit a escala 1:1."""
    b = BTX(data)
    d = b.d
    t = b.t
    assert d[:4] == b'BTX0' and t == 0x14
    assert b.tex_info < b.pal_info < b.tex_data < b.pal_data, 'disposición inesperada'
    fmt = b.textures[0]['fmt']
    assert all(x['fmt'] == fmt for x in b.textures)
    bpp = FMT_BPP[fmt]
    size = w * h * bpp // 8
    sbits = {8: 0, 16: 1, 32: 2, 64: 3, 128: 4, 256: 5, 512: 6, 1024: 7}
    out = bytearray(d[:t + b.tex_data])            # cabeceras + diccionarios
    _, pos = _dict(d, t + b.tex_info, 8)
    for i, p in enumerate(pos):
        off, param = struct.unpack_from('<HH', out, p)
        param = (param & ~(0x3F << 4)) | (sbits[w] << 4) | (sbits[h] << 7)
        struct.pack_into('<HHHH', out, p, (i * size) >> 3, param, w, 0x8000 | (h // 32 if h >= 32 else 0))
    texdata = bytes(size * len(pos))
    pal = bytes(d[t + b.pal_data:t + b.pal_data + b.pal_size])
    pal_data = b.tex_data + len(texdata)
    out += texdata + pal
    struct.pack_into('<I', out, t + 0x04, len(out) - t)               # tamaño del bloque TEX0
    struct.pack_into('<H', out, t + 0x0C, len(texdata) >> 3)          # tamaño de los píxeles
    struct.pack_into('<I', out, t + 0x24, pal_data)                   # (comprimidas: vacío)
    struct.pack_into('<I', out, t + 0x28, pal_data)
    struct.pack_into('<I', out, t + 0x38, pal_data)                   # paleta
    struct.pack_into('<I', out, 0x08, len(out))                       # tamaño del archivo
    return bytes(out)
