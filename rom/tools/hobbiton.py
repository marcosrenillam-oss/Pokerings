"""Prueba 3: Hobbiton en el motor de HeartGold, construido a partir del arte aprobado.

El arte (public/assets/escenas/hobbiton/hobbiton.webp, 36 x 72 casillas de 16 px) es pixel art dibujado a
288 x 576 y ampliado x2. A esa resolución nativa cabe en la memoria de texturas de la DS, así que el mapa
reproduce el arte con las herramientas del propio motor:
- suelo: el terreno de cada bloque de 32 x 32 casillas son cuadriláteros de 4 x 4 casillas con texturas
  indexadas de 32 x 32 téxeles (16 colores, una paleta por textura) recortadas del arte;
- elementos altos (copas de árboles, colinas de los smials, Árbol de la Fiesta): la capa 'alto' del
  escenario marca qué tapa al personaje. Esos píxeles se repiten sobre planos casi verticales, uno por
  columna de casilla y apoyado en el pie del elemento, con prueba de profundidad: el personaje queda
  delante cuando está al sur del pie y detrás cuando está al norte, como con los edificios de HGSS.
  Sus téxeles van a un atlas y reutilizan la paleta del bloque de suelo del que salen;
- bordes de la matriz fuera del arte: el arte reflejado (mismas texturas, coordenadas invertidas);
- permisos (colisión) y puertas a partir de la rejilla 'col' y los eventos del escenario aprobado.
"""
import json
import math
import os
import struct

import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(__file__), '..', '..')
ARTE = os.path.join(RAIZ, 'public/assets/escenas/hobbiton/hobbiton.webp')
ALTO = os.path.join(RAIZ, 'public/assets/escenas/hobbiton/hobbiton.alto.png')
ESCENA = os.path.join(RAIZ, 'public/assets/escenas/hobbiton/hobbiton.json')

W, H = 36, 72            # casillas del arte
MW, MH = 2, 3            # bloques de 32 x 32 casillas de la matriz
OX, OY = 12, 12          # posición del arte dentro de la matriz (casillas; múltiplos de 4)
NAT = 2                  # 1 píxel nativo del arte = 2 x 2 píxeles del webp = 2 unidades del mundo
BLK = 32                 # téxeles por lado de cada textura de suelo (= 4 casillas)
COL = 8                  # ancho en téxeles de cada columna de la capa alta (= 1 casilla)
# Inclinación de los planos altos respecto a la vertical. Con la cámara del campo (cabeceo ~50 grados,
# medido: una casilla ocupa ~16 x 12,5 px en la fila del personaje) un punto a distancia d sobre un plano
# inclinado a grados se ve donde el suelo a distancia d si cos(a - 50) = sen 50, es decir a = 10.
INCLINACION = math.radians(10)

CABECERA = 60            # cabecera de mapa que se convierte en Hobbiton (antes Pueblo Primavera)
TABLA_CAB = 0xF6BC8      # tabla de cabeceras en el ARM9 descomprimido (24 bytes por cabecera)
EVENTOS_CAB = 57         # archivo de eventos de esa cabecera
# puertas con interior: (id de puerta del escenario, cabecera del interior). El orden fija el número de warp,
# que es el que esperan las salidas de esos interiores (todas vuelven a la cabecera 60, warp 0..4).
PUERTAS = [('puerta-04', 61), ('puerta-01', 63), ('puerta-05', 65), ('puerta-06', 66), ('puerta-07', 62)]
P_LIBRE, P_BLOQUEO, P_PUERTA = 0x0000, 0x8000, 0x8069

# materiales: suelo ('grass01' del mapa 0, con repetición) y planos altos (sin repetición)
MAT_SUELO = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000300ffffffff0000ce1f200020000010000000100000')
MAT_ALTO = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000000ffffffff0000ce1f200020000010000000100000')


def escena():
    return json.load(open(ESCENA))


def arte_nativo():
    """Arte a su resolución de dibujo (576 x 288 x 3, enteros)."""
    a = np.asarray(Image.open(ARTE).convert('RGB')).astype(np.float32)
    return np.round(a.reshape(H * 8, 2, W * 8, 2, 3).mean((1, 3))).astype(np.int32)


def mascara_alta():
    a = np.asarray(Image.open(ALTO).convert('RGBA'))[..., 3]
    return a.reshape(H * 8, 2, W * 8, 2).max((1, 3)) > 0


# ---------------------------------------------------------------- cuantización de bloques

def _a555(c):
    return np.clip(np.round(np.asarray(c, np.float32) * 31 / 255), 0, 31).astype(np.int32)


def _de555(q):
    return (np.asarray(q) * 255 + 15) // 31


def cuantiza(px, k=16, iters=12):
    """k-medias en RGB inicializado con corte de mediana. Devuelve (paleta k x 3 en 0..31, índices)."""
    n = len(px)
    im = Image.fromarray(px.reshape(1, n, 3).astype(np.uint8))
    q = im.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    C = np.array(q.getpalette()[:3 * k], np.float32).reshape(-1, 3)
    if len(C) < k:
        C = np.concatenate([C, np.repeat(C[:1], k - len(C), 0)])
    X = px.astype(np.float32)
    for _ in range(iters):
        lab = ((X[:, None] - C[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any():
                C[j] = X[lab == j].mean(0)
    P = _a555(C)
    lab = ((X[:, None] - _de555(P)[None].astype(np.float32)) ** 2).sum(2).argmin(1)
    return P, lab


def _paleta_bytes(P):
    return b''.join(struct.pack('<H', int(r) | int(g) << 5 | int(b) << 10) for r, g, b in P)


def _indices_4bpp(idx):
    idx = np.asarray(idx, np.uint8).ravel()
    return bytes((idx[0::2] | (idx[1::2] << 4)).tolist())


# ---------------------------------------------------------------- suelo y capa alta

def construir():
    """Texturas, paletas y piezas altas de todo Hobbiton."""
    from scipy import ndimage
    art = arte_nativo()
    alta = mascara_alta()
    nbx, nby = W * 8 // BLK, H * 8 // BLK                # 9 x 18 bloques de arte
    texturas, paletas = [], []
    indices = np.zeros(art.shape[:2], np.int32)
    vista = np.zeros_like(art)
    for by in range(nby):
        for bx in range(nbx):
            sl = np.s_[by * BLK:(by + 1) * BLK, bx * BLK:(bx + 1) * BLK]
            P, lab = cuantiza(art[sl].reshape(-1, 3))
            lab = lab.reshape(BLK, BLK)
            m = alta[sl]
            if m.any():
                # el índice 0 es el transparente del atlas alto: se le da el color menos usado por los
                # píxeles altos del bloque (los que lo usen tomarán otro en el atlas)
                uso = np.bincount(lab[m], minlength=16)
                cero = int(uso.argmin())
                orden = [cero] + [j for j in range(16) if j != cero]
                P = P[orden]
                lab = np.argsort(orden)[lab]
            nombre = 'h%d_%02d' % (bx, by)
            texturas.append((nombre, 3, BLK, BLK, 0, _indices_4bpp(lab)))
            paletas.append((nombre + '_pl', _paleta_bytes(P)))
            indices[sl] = lab
            vista[sl] = _de555(P)[lab]
    # capa alta: piezas de una columna de casilla, partidas por bloque de suelo, con el pie de su mancha
    pal_rgb = {}
    for (nombre, praw) in paletas:
        pal_rgb[nombre] = np.array([[(v & 31), (v >> 5) & 31, (v >> 10) & 31]
                                    for v in struct.unpack('<16H', praw)])
    lab_m, _ = ndimage.label(alta)
    piezas = []
    for i, s in enumerate(ndimage.find_objects(lab_m)):
        mancha = lab_m == i + 1
        for c in range(s[1].start // COL, (s[1].stop + COL - 1) // COL):
            colm = mancha[:, c * COL:(c + 1) * COL]
            filas = np.where(colm.any(1))[0]
            if not len(filas):
                continue
            top, pie = int(filas.min()), int(filas.max())
            y = top
            while y <= pie:
                y1 = min(pie, (y // BLK + 1) * BLK - 1)
                sub = colm[y:y1 + 1]
                if sub.any():
                    bloque = (c * COL // BLK, y // BLK)
                    idx = np.where(sub, indices[y:y1 + 1, c * COL:(c + 1) * COL], 0)
                    if (sub & (idx == 0)).any():
                        # color 0 del bloque -> el más parecido de los demás
                        P = pal_rgb['h%d_%02d_pl' % bloque]
                        alt = 1 + int(((P[1:] - P[0]) ** 2).sum(1).argmin())
                        idx = np.where(sub & (idx == 0), alt, idx)
                    piezas.append(dict(x=c * COL, y0=y, y1=y1, pie=pie, bloque=bloque, idx=idx))
                y = y1 + 1
    # atlas: columnas de COL + 2 téxeles (1 de margen a cada lado) con 1 fila de margen entre piezas;
    # se llena un atlas de 256 x 256 y lo que no cabe va a un segundo atlas tan alto como haga falta
    ancho_col = COL + 2
    AW, AH_MAX = 256, 256
    ncol = AW // ancho_col
    piezas.sort(key=lambda p: -(p['y1'] - p['y0'] + 1))
    alturas = [[0] * ncol]
    for p in piezas:
        h = p['y1'] - p['y0'] + 1 + 2
        for a, alt in enumerate(alturas):
            j = min(range(ncol), key=lambda k: alt[k])
            if alt[j] + h <= AH_MAX:
                break
        else:
            alturas.append([0] * ncol)
            a, alt, j = len(alturas) - 1, alturas[-1], 0
        p['atlas'], p['u'], p['v'] = a, j * ancho_col + 1, alt[j] + 1
        alt[j] += h
    atlas = []
    for a, alt in enumerate(alturas):
        ah = 8
        while ah < max(alt):
            ah *= 2
        atlas.append(np.zeros((ah, AW), np.int32))
    for p in piezas:
        h = p['y1'] - p['y0'] + 1
        u, v, idx, A = p['u'], p['v'], p['idx'], atlas[p['atlas']]
        A[v:v + h, u:u + COL] = idx
        A[v:v + h, u - 1] = idx[:, 0]
        A[v:v + h, u + COL] = idx[:, -1]
        A[v - 1, u - 1:u + COL + 1] = A[v, u - 1:u + COL + 1]
        A[v + h, u - 1:u + COL + 1] = A[v + h - 1, u - 1:u + COL + 1]
    for a, A in enumerate(atlas):
        texturas.append(('h_alto%d' % a, 3, AW, A.shape[0], 1, _indices_4bpp(A)))
    return dict(texturas=texturas, paletas=paletas, altos=piezas, atlas=[A.shape[::-1] for A in atlas], vista=vista,
                nbloques=(nbx, nby))


def _espejo(i, n):
    """Índice reflejado dentro de 0..n-1 y si hay que voltear."""
    if i < 0:
        return -1 - i, True
    if i >= n:
        return 2 * n - 1 - i, True
    return i, False


def modelos_bloques(d):
    """Modelo (BMD0) de cada bloque de la matriz, fila a fila."""
    from terreno import modelo_quads
    nbx, nby = d['nbloques']
    ox, oy = OX // 4, OY // 4                       # desplazamiento en texturas de suelo
    n = 32 // 4                                     # texturas de suelo por lado de bloque de mapa
    T = 64                                          # unidades del mundo por textura de suelo
    cos_i, sin_i = math.cos(INCLINACION), math.sin(INCLINACION)
    out = []
    for cy in range(MH):
        for cx in range(MW):
            grupos = {}
            for j in range(n):
                for i in range(n):
                    ax, fx = _espejo(cx * n + i - ox, nbx)
                    ay, fy = _espejo(cy * n + j - oy, nby)
                    nombre = 'h%d_%02d' % (ax, ay)
                    X0, Z0 = -256 + T * i, -256 + T * j
                    s0, s1 = (BLK, 0) if fx else (0, BLK)
                    t0, t1 = (BLK, 0) if fy else (0, BLK)
                    q = [(X0, 16, Z0 + T, s0, t1), (X0 + T, 16, Z0 + T, s1, t1),
                         (X0 + T, 16, Z0, s1, t0), (X0, 16, Z0, s0, t0)]
                    g = grupos.setdefault(('s', nombre),
                                          [nombre, MAT_SUELO, nombre, nombre + '_pl', BLK, BLK, True, []])
                    g[7].append(q)
            for p in d['altos']:
                wx0 = OX * 16 + NAT * p['x']                # borde oeste de la columna
                wzp = OY * 16 + NAT * (p['pie'] + 1)        # borde sur de la fila del pie
                if not (cx * 512 <= wx0 < (cx + 1) * 512 and cy * 512 <= wzp - 1 < (cy + 1) * 512):
                    continue
                pal = 'h%d_%02d_pl' % p['bloque']
                X0 = wx0 - cx * 512 - 256
                X1 = X0 + NAT * COL
                Zp = wzp - cy * 512 - 256
                h = p['y1'] - p['y0'] + 1

                def vert(X, fila_borde, s, t, p=p, Zp=Zp):
                    dist = NAT * (p['pie'] + 1 - fila_borde)
                    return (X, 16 + dist * cos_i, Zp - dist * sin_i, s, t)
                u, v = p['u'], p['v']
                q = [vert(X0, p['y1'] + 1, u, v + h), vert(X1, p['y1'] + 1, u + COL, v + h),
                     vert(X1, p['y0'], u + COL, v), vert(X0, p['y0'], u, v)]
                a = p['atlas']
                AW, AH = d['atlas'][a]
                g = grupos.setdefault(('a%d' % a, pal),
                                      ['a%d%s' % (a, pal[1:-3]), MAT_ALTO, 'h_alto%d' % a, pal, AW, AH, False, []])
                g[7].append(q)
            orden = sorted(grupos, key=lambda k: (k[0] != 's', k[1]))
            out.append(modelo_quads([tuple(grupos[k]) for k in orden], 'hobbiton%d%d' % (cx, cy)))
    return out


# ---------------------------------------------------------------- permisos, matriz, eventos

def rejilla_permisos():
    d = escena()
    col = d['col']
    gw, gh = MW * 32, MH * 32
    g = [[P_BLOQUEO] * gw for _ in range(gh)]
    for y in range(H):
        for x in range(W):
            g[OY + y][OX + x] = P_BLOQUEO if col[y * W + x] == '#' else P_LIBRE
    for e in d['eventos']:
        if e.get('t') == 'puerta':
            g[OY + e['y']][OX + e['x']] = P_PUERTA
    return g


def bloques(modelos, perm):
    """Archivos de mapa de los MW x MH bloques."""
    from terreno import bdhc_plano, permisos, archivo_mapa
    out = []
    for k, mdl in enumerate(modelos):
        cy, cx = divmod(k, MW)
        pr = permisos([row[cx * 32:(cx + 1) * 32] for row in perm[cy * 32:(cy + 1) * 32]])
        bgs = struct.pack('<HH', 0x1234, 0)
        out.append(archivo_mapa(pr, b'', mdl, bdhc_plano(), bgs))
    return out


def matriz(mapas):
    nombre = b'hobbiton'
    n = MW * MH
    return (bytes([MW, MH, 1, 1, len(nombre)]) + nombre + struct.pack('<%dH' % n, *[CABECERA] * n) +
            bytes(n) + struct.pack('<%dH' % n, *mapas))


def eventos():
    d = escena()
    pos = {e['id']: (e['x'], e['y']) for e in d['eventos']}
    warps = b''
    for pid, cab in PUERTAS:
        x, y = pos[pid]
        warps += struct.pack('<HHHHI', OX + x, OY + y, cab, 0, 0)
    return (struct.pack('<I', 0) + struct.pack('<I', 0) + struct.pack('<I', len(PUERTAS)) + warps +
            struct.pack('<I', 0))


# ---------------------------------------------------------------- ROM

def aplicar(rom):
    """Añade Hobbiton a la ROM: solo añade archivos y cambia la cabecera 60 y su archivo de eventos."""
    import ndspy.narc
    import ndspy.code
    from btx import crear
    d = construir()
    # tileset del mapa
    ts = ndspy.narc.NARC(rom.getFileByName('a/0/4/4'))
    id_tex = len(ts.files)
    ts.files.append(crear(d['texturas'], d['paletas']))
    rom.setFileByName('a/0/4/4', ts.save())
    # sin edificios: lista vacía y BTX vacío (no se cargan las texturas de los de Pueblo Primavera)
    bt = ndspy.narc.NARC(rom.getFileByName('a/0/7/0'))
    cf = ndspy.narc.NARC(rom.getFileByName('a/0/4/3'))
    assert len(bt.files) == len(cf.files)
    id_ed = len(bt.files)
    bt.files.append(crear([], []))
    cf.files.append(struct.pack('<H', 0))
    rom.setFileByName('a/0/7/0', bt.save())
    rom.setFileByName('a/0/4/3', cf.save())
    # área nueva: la del área 2 (exterior, luz de día) con el tileset nuevo y sin animación de texturas
    ar = ndspy.narc.NARC(rom.getFileByName('a/0/4/2'))
    area = bytearray(ar.files[2])
    struct.pack_into('<HHH', area, 0, id_ed, id_tex, 0xFFFF)
    id_area = len(ar.files)
    ar.files.append(bytes(area))
    rom.setFileByName('a/0/4/2', ar.save())
    # bloques de mapa
    lm = ndspy.narc.NARC(rom.getFileByName('a/0/6/5'))
    primero = len(lm.files)
    lm.files += bloques(modelos_bloques(d), rejilla_permisos())
    rom.setFileByName('a/0/6/5', lm.save())
    # matriz
    mx = ndspy.narc.NARC(rom.getFileByName('a/0/4/1'))
    id_mx = len(mx.files)
    mx.files.append(matriz(list(range(primero, primero + MW * MH))))
    rom.setFileByName('a/0/4/1', mx.save())
    # eventos (puertas)
    ev = ndspy.narc.NARC(rom.getFileByName('a/0/3/2'))
    ev.files[EVENTOS_CAB] = eventos()
    rom.setFileByName('a/0/3/2', ev.save())
    # cabecera 60 -> área y matriz nuevas
    arm9 = ndspy.code.MainCodeFile(rom.arm9, 0x02000000, rom.arm9CodeSettingsPointerAddress)
    sec = arm9.sections[0]
    data = bytearray(sec.data)
    off = TABLA_CAB + 24 * CABECERA
    # MapHeader: u8 encuentros, u8 área, u16 (modelos/mapa del mundo), u16 matriz, u16 scripts, ...
    assert data[off + 1] == 2 and struct.unpack_from('<H', data, off + 4)[0] == 0
    assert id_area < 256
    data[off + 1] = id_area
    struct.pack_into('<H', data, off + 4, id_mx)
    sec.data = bytes(data)
    rom.arm9 = arm9.save(compress=False)
    return dict(tileset=id_tex, tileset_edif=id_ed, area=id_area, mapas=(primero, primero + MW * MH - 1),
                matriz=id_mx, texturas=len(d['texturas']), bytes_texturas=sum(len(t[5]) for t in d['texturas']),
                piezas_altas=len(d['altos']), atlas=d['atlas'])
