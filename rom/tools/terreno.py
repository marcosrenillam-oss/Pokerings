"""Generador de mapas de HGSS por casillas: modelo de terreno (BMD0), permisos, alturas (BDHC) y archivo de mapa.

Convenciones del juego (medidas en el mapa 0, Pueblo Primavera):
- un bloque de mapa son 32 x 32 casillas de 16 unidades; el modelo va de -256 a 256 en X y Z;
- el suelo está a Y = 16 y el modelo usa escala de posición 64 (vértice = unidades / 64);
- las texturas se aplican a 1 téxel por unidad (16 téxeles por casilla) y se repiten;
- cada cuadrilátero va SO -> SE -> NE -> NO (cara frontal hacia arriba).
Las casillas contiguas con la misma textura se fusionan en rectángulos, como en los mapas originales.
"""
import struct

from nsbmd import escribir_modelo, escribir_bmd
import bdhc as _bdhc

# material de suelo copiado de 'grass01' del mapa 0 (luz 0, cara frontal, niebla, alfa 31, repetición S/T)
MAT_SUELO = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000300ffffffff0000ce1f200020000010000000100000')
NODO = bytes.fromhex('07f80010')
VTX_SCALE = 64                      # escala de posición del modelo


def _s16(v):
    v = int(round(v))
    assert -32768 <= v <= 32767, v
    return v & 0xFFFF


class DL:
    """Lista de visualización GX empaquetada (4 órdenes por palabra, seguidas de sus parámetros)."""

    def __init__(self):
        self.cmds = []

    def add(self, c, *par):
        self.cmds.append((c, par))

    def bytes(self):
        out = b''
        for i in range(0, len(self.cmds), 4):
            g = self.cmds[i:i + 4]
            out += bytes([c for c, _ in g] + [0] * (4 - len(g)))
            for _, par in g:
                out += b''.join(struct.pack('<I', p & 0xFFFFFFFF) for p in par)
        return out


def rectangulos(grid, w, h):
    """Fusión voraz de casillas iguales: {clave: [(x, y, ancho, alto)]} (None = vacío)."""
    usado = [[False] * w for _ in range(h)]
    out = {}
    for y in range(h):
        for x in range(w):
            k = grid[y][x]
            if usado[y][x] or k is None:
                continue
            rw = 1
            while x + rw < w and not usado[y][x + rw] and grid[y][x + rw] == k:
                rw += 1
            rh = 1
            while y + rh < h and all(not usado[y + rh][x + i] and grid[y + rh][x + i] == k for i in range(rw)):
                rh += 1
            for j in range(rh):
                for i in range(rw):
                    usado[y + j][x + i] = True
            out.setdefault(k, []).append((x, y, rw, rh))
    return out


def modelo_suelo(capas, nombre='hobbiton', y_suelo=16):
    """capas: [(material, textura, paleta, tw, th, [(x, y, w, h) en casillas])].  Devuelve BMD0."""
    mats, formas, tex_mat, pal_mat = [], [], {}, {}
    nv = nq = 0
    xs, zs = [], []
    for i, (mname, tname, pname, tw, th, rects) in enumerate(capas):
        raw = bytearray(MAT_SUELO)
        struct.pack_into('<HH', raw, 36, tw, th)
        mats.append((mname, bytes(raw)))
        tex_mat.setdefault(tname, []).append(i)
        pal_mat.setdefault(pname, []).append(i)
        dl = DL()
        dl.add(0x40, 1)                                  # BEGIN quads
        dl.add(0x21, 0x7FC00)                            # normal hacia arriba
        fy = y_suelo * 4096 // VTX_SCALE
        for (x, y, w, h) in rects:
            X0, X1 = -256 + 16 * x, -256 + 16 * (x + w)
            Z0, Z1 = -256 + 16 * y, -256 + 16 * (y + h)  # Z0 norte, Z1 sur
            s0 = (16 * x) % tw
            t0 = (16 * y) % th
            s1, t1 = s0 + 16 * w, t0 + 16 * h
            for (X, Z, s, t) in ((X0, Z1, s0, t1), (X1, Z1, s1, t1), (X1, Z0, s1, t0), (X0, Z0, s0, t0)):
                dl.add(0x22, _s16(s * 16) | _s16(t * 16) << 16)
                fx, fz = X * 4096 // VTX_SCALE, Z * 4096 // VTX_SCALE
                dl.add(0x23, _s16(fx) | _s16(fy) << 16, _s16(fz))
            nv += 4
            nq += 1
            xs += [X0, X1]
            zs += [Z0, Z1]
        dl.add(0x41)
        formas.append(('polygon%d' % i, 5, dl.bytes()))
    sbc = bytes.fromhex('26000000000200010b')
    for i in range(len(capas)):
        sbc += bytes([0x04, i, 0x05, i])
    sbc += b'\x2b\x01'
    sbc += b'\0' * (-len(sbc) % 4)
    bx = 128
    minx, minz = min(xs), min(zs)
    info = bytes([0, 0, 0, 1, len(mats), len(formas), 1, 0])
    info += struct.pack('<ii', VTX_SCALE * 4096, 4096 // VTX_SCALE)
    info += struct.pack('<4H', nv, nq, 0, nq)
    info += struct.pack('<6H', _s16(minx * 4096 / bx), _s16(y_suelo * 4096 / bx), _s16(minz * 4096 / bx),
                        _s16((max(xs) - minx) * 4096 / bx), _s16(1 * 4096 / bx), _s16((max(zs) - minz) * 4096 / bx))
    info += struct.pack('<ii', bx * 4096, 4096 // bx)
    m = dict(info=info, nodos=[('polySurface1', NODO)], sbc=sbc, materiales=mats,
             tex_mat=[(k, v, 0) for k, v in sorted(tex_mat.items())],
             pal_mat=[(k, v, 0) for k, v in sorted(pal_mat.items())], formas=formas)
    return escribir_bmd(nombre, escribir_modelo(m))


def bdhc_plano(y=16):
    """Altura única para todo el bloque."""
    F = 4096
    return _bdhc.escribir(dict(puntos=[(-256 * F, -256 * F), (256 * F, 256 * F)], normales=[(0, F, 0)],
                               constantes=[-y * F], placas=[(0, 1, 0, 0)], franjas=[(256 * F, 1, 0)],
                               acceso=[0]))


def permisos(grid):
    """grid 32x32 de u16 (byte bajo = comportamiento, bit 15 = bloqueo)."""
    return struct.pack('<1024H', *[grid[y][x] for y in range(32) for x in range(32)])


def archivo_mapa(perm, edificios, modelo, bdhc, bgs):
    return struct.pack('<4I', len(perm), len(edificios), len(modelo), len(bdhc)) + bgs + perm + edificios + modelo + bdhc


def edificio(modelo_id, x, z, y=1.0):
    """Entrada de edificio de 48 bytes. x, z: casillas desde el centro del bloque (pueden ser fraccionarias);
    y: altura en casillas (1 = suelo). Posición en 16.16; giros 0; escala 1.0 (20.12)."""
    return (struct.pack('<Iiii', modelo_id, int(round(x * 65536)), int(round(y * 65536)), int(round(z * 65536))) +
            bytes(12) + struct.pack('<3i', 4096, 4096, 4096) + bytes(8))


def modelo_quads(grupos, nombre='hobbiton', corto=False):
    """Modelo de bloque general: un material y una forma por grupo.
    grupos: [(material, raw_material, textura, paleta, tw, th, normal, quads)] con quads = [[(X, Y, Z, s, t) x 4]]
    en unidades del mundo relativas al centro del bloque (Y absoluta: el suelo está en 16) y téxeles.
    normal: True -> normal hacia arriba (suelo con luz); False -> color blanco (objetos sin luz);
    'c' -> color por vértice: cada vértice lleva un sexto elemento (r, g, b) en 0..31.
    corto: vértices con VTX_10 (4 bytes) cuando las coordenadas, redondeadas a la unidad, caben en 10 bits.
    Un elemento ('tira', [v0, v1, ...]) de quads es una tira de cuadriláteros (pares norte/sur hacia el este)."""
    mats, formas, tex_mat, pal_mat = [], [], {}, {}
    nv = nq = 0
    xs, ys, zs = [], [], []
    for i, (mname, raw, tname, pname, tw, th, normal, quads) in enumerate(grupos):
        raw = bytearray(raw)
        struct.pack_into('<HH', raw, 36, tw, th)
        mats.append((mname, bytes(raw)))
        tex_mat.setdefault(tname, []).append(i)
        pal_mat.setdefault(pname, []).append(i)
        dl = DL()
        if normal == 'c':
            pass
        elif normal:
            dl.add(0x21, 0x7FC00)
        else:
            dl.add(0x20, 0x7FFF)
        ultimo = [None]

        def vertice(v):
            X, Y, Z, s, t = v[:5]
            if normal == 'c' and v[5] != ultimo[0]:
                r, g, b = v[5]
                dl.add(0x20, r | g << 5 | b << 10)
                ultimo[0] = v[5]
            dl.add(0x22, _s16(s * 16) | _s16(t * 16) << 16)
            if corto and all(-512 <= round(c) <= 511 for c in (X, Y, Z)):
                # VTX_10: 4.6 en unidades del modelo = unidades del mundo con escala 64 (precisión 1)
                dl.add(0x24, (round(X) & 0x3FF) | (round(Y) & 0x3FF) << 10 | (round(Z) & 0x3FF) << 20)
            else:
                dl.add(0x23, _s16(X * 4096 / VTX_SCALE) | _s16(Y * 4096 / VTX_SCALE) << 16,
                       _s16(Z * 4096 / VTX_SCALE))
            xs.append(X)
            ys.append(Y)
            zs.append(Z)
        sueltos = [q for q in quads if not (isinstance(q, tuple) and q and q[0] == 'tira')]
        tiras = [q[1] for q in quads if isinstance(q, tuple) and q and q[0] == 'tira']
        if sueltos:
            dl.add(0x40, 1)
            for q in sueltos:
                for v in q:
                    vertice(v)
                nv += 4
                nq += 1
            dl.add(0x41)
        for tira in tiras:
            # tira de cuadriláteros (QUAD_STRIP): pares (norte, sur) de oeste a este
            dl.add(0x40, 3)
            for v in tira:
                vertice(v)
            dl.add(0x41)
            nv += len(tira)
            nq += len(tira) // 2 - 1
        formas.append(('polygon%d' % i, 5, dl.bytes()))
    assert len(mats) < 256
    sbc = bytes.fromhex('26000000000200010b')
    for i in range(len(grupos)):
        sbc += bytes([0x04, i, 0x05, i])
    sbc += b'\x2b\x01'
    sbc += b'\0' * (-len(sbc) % 4)
    bx = 128
    info = bytes([0, 0, 0, 1, len(mats), len(formas), 1, 0])
    info += struct.pack('<ii', VTX_SCALE * 4096, 4096 // VTX_SCALE)
    info += struct.pack('<4H', nv, nq, 0, nq)
    info += struct.pack('<6H', _s16(min(xs) * 4096 / bx), _s16(min(ys) * 4096 / bx), _s16(min(zs) * 4096 / bx),
                        _s16((max(xs) - min(xs)) * 4096 / bx), _s16(max(1, max(ys) - min(ys)) * 4096 / bx),
                        _s16((max(zs) - min(zs)) * 4096 / bx))
    info += struct.pack('<ii', bx * 4096, 4096 // bx)
    m = dict(info=info, nodos=[('polySurface1', NODO)], sbc=sbc, materiales=mats,
             tex_mat=[(k, v, 0) for k, v in sorted(tex_mat.items())],
             pal_mat=[(k, v, 0) for k, v in sorted(pal_mat.items())], formas=formas)
    return escribir_bmd(nombre, escribir_modelo(m))
