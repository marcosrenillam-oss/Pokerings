"""Prueba 3: Hobbiton (exterior) y Bolsón Cerrado (interior) en el motor de HeartGold, a partir del arte aprobado.

Cada escenario se convierte en mapas del propio motor:
- suelo: el terreno de cada bloque de 32 x 32 casillas son cuadriláteros con texturas indexadas de
  32 x 32 téxeles (16 colores, una paleta por textura) recortadas del arte a su resolución de dibujo.
  El arte exterior es pixel art de 288 x 576 ampliado x2: a esa resolución (1 téxel = 2 unidades)
  cabe entero en la memoria de texturas. El interior (240 x 224) va a 1 téxel por unidad;
- elementos altos (copas de árboles, colinas de los smials, Árbol de la Fiesta, muro delantero del
  interior): la capa 'alto' / las 'piezas' del escenario marcan qué tapa al personaje. Esos píxeles se
  repiten sobre planos casi verticales, uno por columna de casilla y apoyado en el pie del elemento, con
  prueba de profundidad: el personaje queda delante cuando está al sur del pie y detrás cuando está al
  norte, como con los edificios de HGSS. Sus téxeles van a un atlas y reutilizan la paleta del bloque de
  suelo del que salen;
- exterior: bordes de la matriz con el arte reflejado (mismas texturas, coordenadas invertidas);
- permisos (colisión), puertas y salidas a partir de la rejilla 'col' y los eventos del escenario.
"""
import json
import math
import os
import struct
from dataclasses import dataclass

import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(__file__), '..', '..')
ESCENAS = os.path.join(RAIZ, 'public/assets/escenas')
DIR = os.path.join(ESCENAS, 'hobbiton')

BLK = 32                 # téxeles por lado de cada textura de suelo
# Inclinación de los planos altos respecto a la vertical. Con la cámara del campo (cabeceo ~50 grados,
# medido: una casilla ocupa ~16 x 12,5 px en la fila del personaje) un punto a distancia d sobre un plano
# inclinado a grados se ve donde el suelo a distancia d si cos(a - 50) = sen 50, es decir a = 10.
# Comprobado en el emulador: el plano coincide con el suelo (escala 1,0, desfase 0 px).
INCLINACION = math.radians(10)
TABLA_CAB = 0xF6BC8      # tabla de cabeceras en el ARM9 descomprimido (24 bytes por cabecera)
P_LIBRE, P_BLOQUEO, P_PUERTA, P_SALIDA_SUR = 0x0000, 0x8000, 0x8069, 0x0065

# materiales: suelo ('grass01' del mapa 0, con repetición) y planos altos (sin repetición)
MAT_SUELO = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000300ffffffff0000ce1f200020000010000000100000')
MAT_ALTO = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000000ffffffff0000ce1f200020000010000000100000')


@dataclass
class Escena:
    id: str                  # escenario (archivo .json / .webp)
    nat: int                 # unidades del mundo por téxel
    ox: int                  # posición del arte en la matriz (casillas)
    oy: int
    mw: int                  # bloques de 32 x 32 casillas de la matriz
    mh: int
    pref: str                # prefijo de los nombres de textura
    espejo: bool             # rellenar la matriz fuera del arte con el arte reflejado
    suelo: int = 16          # altura del suelo (exteriores 16, interiores 0, como en los mapas originales)
    voltear: bool = False    # el arte en espejo (izquierda <-> derecha)

    @property
    def dir(self):
        """Carpeta de la zona ('bree-amon-sul-interior-3' -> escenas/bree-amon-sul)."""
        return os.path.join(ESCENAS, self.id.split('-interior')[0])

    def datos(self):
        d = json.load(open(os.path.join(self.dir, self.id + '.json')))
        if self.voltear:
            W = d['w']
            d['col'] = ''.join(d['col'][y * W:(y + 1) * W][::-1] for y in range(d['h']))
            for e in d['eventos']:
                e['x'] = W - 1 - e['x']
            d['piezas'] = [[W * 16 - p[0] - p[2]] + list(p[1:]) for p in d.get('piezas', [])]
        return d

    @property
    def w(self):
        return self.datos()['w']

    @property
    def h(self):
        return self.datos()['h']

    @property
    def col(self):
        return 16 // self.nat    # téxeles por casilla

    def arte(self):
        """Arte a la resolución de las texturas (téxeles), con ancho y alto múltiplos de BLK."""
        a = np.asarray(Image.open(os.path.join(self.dir, self.id + '.webp')).convert('RGB')).astype(np.float32)
        a = retoques(self.id, a)
        if self.voltear:
            a = a[:, ::-1]
        if self.nat > 1:
            n = self.nat
            a = a.reshape(a.shape[0] // n, n, a.shape[1] // n, n, 3).mean((1, 3))
        a = np.round(a).astype(np.int32)
        H, W = -(-a.shape[0] // BLK) * BLK, -(-a.shape[1] // BLK) * BLK
        out = np.zeros((H, W, 3), np.int32)
        out[:a.shape[0], :a.shape[1]] = a
        return out

    def alta(self, forma):
        """Máscara de lo que tapa al personaje, a la resolución de las texturas."""
        d = self.datos()
        m = np.zeros(forma, bool)
        ruta = os.path.join(self.dir, self.id + '.alto.png')
        if os.path.exists(ruta):
            a = np.asarray(Image.open(ruta).convert('RGBA'))[..., 3] > 0
            n = self.nat
            a = a.reshape(a.shape[0] // n, n, a.shape[1] // n, n).max((1, 3))
            m[:a.shape[0], :a.shape[1]] = a
        for x, y, w, h, *_ in d.get('piezas', []):
            n = self.nat
            m[y // n:(y + h) // n, x // n:(x + w) // n] = True
        return m


HOBBITON = Escena('hobbiton', nat=2, ox=12, oy=12, mw=2, mh=3, pref='h', espejo=True)
BOLSON = Escena('hobbiton-interior-1', nat=1, ox=0, oy=0, mw=1, mh=1, pref='b', espejo=False, suelo=0)
# Cuarto de Frodo (cabecera 64, donde empieza la partida nueva): el dormitorio-estudio del interior 15 en espejo
CUARTO = Escena('hobbiton-interior-15', nat=1, ox=0, oy=0, mw=1, mh=1, pref='c', espejo=False, suelo=0,
                voltear=True)


def interior(n):
    return Escena('hobbiton-interior-%d' % n, nat=1, ox=0, oy=0, mw=1, mh=1, pref='i', espejo=False, suelo=0)


# Centro (píxeles del arte) del Frodo que traen pintado los interiores 2..18 (el personaje es el sprite del juego)
FRODO_PINTADO = {2: (116, 137), 3: (109, 134), 4: (114, 140), 5: (109, 114), 6: (95, 109), 7: (131, 81),
                 8: (151, 142), 9: (120, 142), 10: (121, 117), 11: (116, 149), 12: (115, 126), 13: (127, 143),
                 14: (111, 146), 15: (111, 140), 16: (118, 129), 17: (113, 132), 18: (117, 151)}


def tapar(a, x0, y0, x1, y1, margen=3):
    """Tapa el rectángulo con el suelo de las mismas filas desplazado en horizontal: el desplazamiento cuyo
    contorno encaja mejor con el que rodea al rectángulo (las tablas del suelo van por filas)."""
    H, W = a.shape[:2]
    ya, yb, xa, xb = y0 - margen, y1 + margen, x0 - margen, x1 + margen
    anillo = np.ones((yb - ya, xb - xa), bool)
    anillo[margen:-margen, margen:-margen] = False
    ref = a[ya:yb, xa:xb]
    mejor = None
    for dx in list(range(-120, -(x1 - x0) - 4)) + list(range(x1 - x0 + 4, 121)):
        if xa + dx < 0 or xb + dx > W:
            continue
        src = a[ya:yb, xa + dx:xb + dx]
        dentro = src[margen:-margen, margen:-margen]
        # que lo copiado sea suelo liso: poca variación entre píxeles vecinos de una misma fila
        liso = float(((dentro[:, 1:] - dentro[:, :-1]) ** 2).sum(-1).mean())
        err = float(((src - ref) ** 2).sum(-1)[anillo].mean()) + 0.5 * liso + 0.02 * abs(dx)
        if mejor is None or err < mejor[0]:
            mejor = (err, dx)
    a[y0:y1, x0:x1] = a[y0:y1, x0 + mejor[1]:x1 + mejor[1]]
    return a


def puerta_interior(a, cx, pie, ancho=14, alto=27):
    """Puerta redonda de madera pintada en una pared del arte (centro x, fila del pie)."""
    r = ancho / 2
    top = pie - alto
    for y in range(top - 2, pie + 1):
        for x in range(int(cx - r - 2), int(cx + r + 2)):
            dx = x + 0.5 - cx
            dy = max(0.0, top + r - (y + 0.5))
            d = (dx * dx + dy * dy) ** 0.5
            if d > r + 1.6:
                continue
            if d > r:
                c = (74, 50, 33) if d < r + 0.9 else (40, 28, 20)          # marco
            else:
                c = (156, 101, 52) if int(dx + r) % 4 else (118, 74, 38)   # tablas
                if y == pie:
                    c = (92, 60, 33)
            a[y, x] = c
    a[pie - 12:pie - 10, int(cx + r - 4):int(cx + r - 2)] = (232, 196, 90)     # pomo
    return a


def retoques(id_, a):
    """Correcciones del arte: los interiores traen a Frodo pintado en el suelo; se tapa con las tablas del
    suelo de al lado (el personaje es el sprite del juego)."""
    if id_ == 'hobbiton-interior-1':
        a = a.copy()
        a[121:148, 108:130] = a[121:148, 142:164]
        a[116:121, 108:130] = a[116:121, 94:116]
        x, y = BOLSON_PUERTA_CUARTO
        puerta_interior(a, x * 16 + 8, y * 16 + 14)
    elif id_.startswith('hobbiton-interior-'):
        x, y = FRODO_PINTADO[int(id_.rsplit('-', 1)[1])]
        a = tapar(a.copy(), x - 13, y - 19, x + 13, y + 25)
    return a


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

def construir(esc):
    """Texturas, paletas y piezas altas de un escenario."""
    from scipy import ndimage
    art = esc.arte()
    alta = esc.alta(art.shape[:2])
    COL = esc.col
    nby, nbx = art.shape[0] // BLK, art.shape[1] // BLK
    texturas, paletas = [], []
    indices = np.zeros(art.shape[:2], np.int32)
    vista = np.zeros_like(art)
    pal_rgb = {}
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
            nombre = '%s%d_%02d' % (esc.pref, bx, by)
            texturas.append((nombre, 3, BLK, BLK, 0, _indices_4bpp(lab)))
            paletas.append((nombre + '_pl', _paleta_bytes(P)))
            pal_rgb[(bx, by)] = P
            indices[sl] = lab
            vista[sl] = _de555(P)[lab]
    # capa alta: piezas de una columna de casilla, partidas por bloque de suelo, con el pie de su mancha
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
                        P = pal_rgb[bloque]
                        alt = 1 + int(((P[1:] - P[0]) ** 2).sum(1).argmin())
                        idx = np.where(sub & (idx == 0), alt, idx)
                    piezas.append(dict(x=c * COL, y0=y, y1=y1, pie=pie, bloque=bloque, idx=idx))
                y = y1 + 1
    # atlas: columnas de COL + 2 téxeles (1 de margen a cada lado) con 1 fila de margen entre piezas;
    # se llena un atlas de 256 x 256 y lo que no cabe va a otro tan alto como haga falta
    ancho_col = COL + 2
    AW, AH_MAX = 256, 256
    ncol = AW // ancho_col
    piezas.sort(key=lambda p: -(p['y1'] - p['y0'] + 1))
    alturas = [[0] * ncol] if piezas else []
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
        texturas.append(('%s_alto%d' % (esc.pref, a), 3, AW, A.shape[0], 1, _indices_4bpp(A)))
    return dict(texturas=texturas, paletas=paletas, altos=piezas, atlas=[A.shape[::-1] for A in atlas],
                vista=vista, nbloques=(nbx, nby))


def _espejo(i, n):
    """Índice reflejado dentro de 0..n-1 y si hay que voltear."""
    if i < 0:
        return -1 - i, True
    if i >= n:
        return 2 * n - 1 - i, True
    return i, False


def modelos_bloques(esc, d):
    """Modelo (BMD0) de cada bloque de la matriz, fila a fila."""
    from terreno import modelo_quads
    nbx, nby = d['nbloques']
    T = BLK * esc.nat                               # unidades del mundo por textura de suelo
    assert (esc.ox * 16) % T == 0 and (esc.oy * 16) % T == 0
    ox, oy = esc.ox * 16 // T, esc.oy * 16 // T     # desplazamiento en texturas de suelo
    n = 512 // T                                    # texturas de suelo por lado de bloque de mapa
    COL, NAT, pref = esc.col, esc.nat, esc.pref
    cos_i, sin_i = math.cos(INCLINACION), math.sin(INCLINACION)
    out = []
    for cy in range(esc.mh):
        for cx in range(esc.mw):
            grupos = {}
            for j in range(n):
                for i in range(n):
                    bx, by = cx * n + i - ox, cy * n + j - oy
                    if not esc.espejo and not (0 <= bx < nbx and 0 <= by < nby):
                        continue
                    ax, fx = _espejo(bx, nbx)
                    ay, fy = _espejo(by, nby)
                    nombre = '%s%d_%02d' % (pref, ax, ay)
                    X0, Z0 = -256 + T * i, -256 + T * j
                    s0, s1 = (BLK, 0) if fx else (0, BLK)
                    t0, t1 = (BLK, 0) if fy else (0, BLK)
                    Y = esc.suelo
                    q = [(X0, Y, Z0 + T, s0, t1), (X0 + T, Y, Z0 + T, s1, t1),
                         (X0 + T, Y, Z0, s1, t0), (X0, Y, Z0, s0, t0)]
                    g = grupos.setdefault(('s', nombre),
                                          [nombre, MAT_SUELO, nombre, nombre + '_pl', BLK, BLK, True, []])
                    g[7].append(q)
            for p in d['altos']:
                wx0 = esc.ox * 16 + NAT * p['x']            # borde oeste de la columna
                wzp = esc.oy * 16 + NAT * (p['pie'] + 1)    # borde sur de la fila del pie
                if not (cx * 512 <= wx0 < (cx + 1) * 512 and cy * 512 <= wzp - 1 < (cy + 1) * 512):
                    continue
                pal = '%s%d_%02d_pl' % ((pref,) + p['bloque'])
                X0 = wx0 - cx * 512 - 256
                X1 = X0 + NAT * COL
                Zp = wzp - cy * 512 - 256
                h = p['y1'] - p['y0'] + 1

                def vert(X, fila_borde, s, t, p=p, Zp=Zp):
                    dist = NAT * (p['pie'] + 1 - fila_borde)
                    return (X, esc.suelo + dist * cos_i, Zp - dist * sin_i, s, t)
                u, v = p['u'], p['v']
                q = [vert(X0, p['y1'] + 1, u, v + h), vert(X1, p['y1'] + 1, u + COL, v + h),
                     vert(X1, p['y0'], u + COL, v), vert(X0, p['y0'], u, v)]
                a = p['atlas']
                AW, AH = d['atlas'][a]
                g = grupos.setdefault(('a%d' % a, pal), ['a%d%s' % (a, pal[len(pref):-3]), MAT_ALTO,
                                                         '%s_alto%d' % (pref, a), pal, AW, AH, False, []])
                g[7].append(q)
            orden = sorted(grupos, key=lambda k: (k[0] != 's', k[1]))
            out.append(modelo_quads([tuple(grupos[k]) for k in orden], '%s%d%d' % (esc.id[:12], cx, cy)))
    return out


# ---------------------------------------------------------------- permisos, matriz, eventos

def rejilla_permisos(esc, especiales=()):
    """Permisos de toda la matriz: 'col' del escenario; fuera del arte, bloqueo.
    especiales: [(x, y, valor)] en casillas del arte (puertas, salidas)."""
    d = esc.datos()
    col, W, H = d['col'], d['w'], d['h']
    g = [[P_BLOQUEO] * (esc.mw * 32) for _ in range(esc.mh * 32)]
    for y in range(H):
        for x in range(W):
            g[esc.oy + y][esc.ox + x] = P_BLOQUEO if col[y * W + x] == '#' else P_LIBRE
    for x, y, v in especiales:
        g[esc.oy + y][esc.ox + x] = v
        if v == P_PUERTA:
            # la rejilla del juego web deja pisar el porche de algunas puertas (se entraba al pisarlas);
            # en HGSS se entra empujando la puerta desde el sur: lo que hay al norte y a los lados es fachada
            for dx, dy in ((-1, 0), (1, 0), (-1, -1), (0, -1), (1, -1), (-1, -2), (0, -2), (1, -2)):
                yy, xx = esc.oy + y + dy, esc.ox + x + dx
                if g[yy][xx] == P_LIBRE:
                    g[yy][xx] = P_BLOQUEO
    return g


def bloques(esc, modelos, perm):
    """Archivos de mapa de los bloques de la matriz."""
    from terreno import bdhc_plano, permisos, archivo_mapa
    out = []
    for k, mdl in enumerate(modelos):
        cy, cx = divmod(k, esc.mw)
        pr = permisos([row[cx * 32:(cx + 1) * 32] for row in perm[cy * 32:(cy + 1) * 32]])
        bgs = struct.pack('<HH', 0x1234, 0)
        out.append(archivo_mapa(pr, b'', mdl, bdhc_plano(esc.suelo), bgs))
    return out


def matriz(nombre, mw, mh, mapas, cabecera=None):
    n = mw * mh
    nombre = nombre.encode()
    if cabecera is None:
        return bytes([mw, mh, 0, 0, len(nombre)]) + nombre + struct.pack('<%dH' % n, *mapas)
    return (bytes([mw, mh, 1, 1, len(nombre)]) + nombre + struct.pack('<%dH' % n, *[cabecera] * n) +
            bytes(n) + struct.pack('<%dH' % n, *mapas))


def archivo_eventos(objetos=(), warps=()):
    """objetos: bytes de ObjectEvent (32); warps: [(x, z, cabecera, ancla)]."""
    return (struct.pack('<I', 0) + struct.pack('<I', len(objetos)) + b''.join(objetos) +
            struct.pack('<I', len(warps)) + b''.join(struct.pack('<HHHHI', x, z, c, a, 0) for x, z, c, a in warps) +
            struct.pack('<I', 0))


def leer_objetos(ev):
    nb = struct.unpack_from('<I', ev, 0)[0]
    o = 4 + 20 * nb
    no = struct.unpack_from('<I', ev, o)[0]
    return [ev[o + 4 + 32 * i:o + 4 + 32 * (i + 1)] for i in range(no)]


# ---------------------------------------------------------------- ROM

# Hobbiton sustituye a Pueblo Primavera (cabecera 60) y Bolsón Cerrado a la casa de la planta baja en la
# que empieza el jugador (cabecera 63; su salida lleva a la cabecera 60, warp 1, y su warp 1 son las
# escaleras de la planta de arriba, cabecera 64).
CAB_HOBBITON, CAB_BOLSON = 60, 63
# Puertas de Hobbiton: (puerta del escenario, cabecera de su interior, número del arte del interior). La
# posición en la lista es el número de warp de Hobbiton, al que vuelve la salida de cada interior. Las cabeceras
# 61, 62, 65 y 66 son las casas de Pueblo Primavera; las demás, casas de ciudades lejanas de Johto (sin centro
# Pokémon ni tienda), que se reescriben con la plantilla de la 65 (casa sin guiones de nivel).
PUERTAS = [('puerta-01', 63, 1), ('puerta-02', 203, 2), ('puerta-03', 204, 3), ('puerta-04', 61, 4),
           ('puerta-05', 65, 5), ('puerta-06', 66, 6), ('puerta-07', 62, 7), ('puerta-08', 205, 8),
           ('puerta-09', 228, 9), ('puerta-10', 229, 10), ('puerta-11', 230, 11), ('puerta-12', 289, 12),
           ('puerta-13', 290, 13), ('puerta-14', 291, 14), ('puerta-15', 361, 15), ('puerta-16', 363, 16),
           ('puerta-17', 364, 17), ('puerta-18', 429, 18)]
CAB_PLANTILLA = 65
# salida este de Hobbiton (borde del camino): warp 18, lleva a la salida oeste de Bree
SALIDA_ESTE = 'a-bree-amon-sul'
WARP_ESTE = len(PUERTAS)
P_SALIDA_ESTE = 0x62
BOLSON_NPC = (10, 7)           # donde se coloca el personaje de la casa
BOLSON_PUERTA_CUARTO = (4, 2)  # puerta pintada en la pared del fondo: lleva al cuarto de Frodo (cabecera 64)
CAB_CUARTO = 64


class Cabeceras:
    def __init__(self, rom):
        import ndspy.code
        self.rom = rom
        self.arm9 = ndspy.code.MainCodeFile(rom.arm9, 0x02000000, rom.arm9CodeSettingsPointerAddress)
        self.data = bytearray(self.arm9.sections[0].data)

    def leer(self, n):
        o = TABLA_CAB + 24 * n
        return dict(area=self.data[o + 1], matriz=struct.unpack_from('<H', self.data, o + 4)[0],
                    eventos=struct.unpack_from('<H', self.data, o + 16)[0])

    def poner(self, n, area, matriz):
        o = TABLA_CAB + 24 * n
        assert area < 256
        self.data[o + 1] = area
        struct.pack_into('<H', self.data, o + 4, matriz)

    def copiar(self, n, plantilla):
        """La cabecera n pasa a ser como la plantilla, salvo su archivo de eventos."""
        o, p = TABLA_CAB + 24 * n, TABLA_CAB + 24 * plantilla
        ev = self.data[o + 16:o + 18]
        self.data[o:o + 24] = self.data[p:p + 24]
        self.data[o + 16:o + 18] = ev

    def poner_guiones(self, n, guiones, niveles, textos):
        struct.pack_into('<HHH', self.data, TABLA_CAB + 24 * n + 6, guiones, niveles, textos)

    def guardar(self):
        self.arm9.sections[0].data = bytes(self.data)
        self.rom.arm9 = self.arm9.save(compress=False)


def _narc(rom, ruta):
    import ndspy.narc
    return ndspy.narc.NARC(rom.getFileByName(ruta))


def _mapa(rom, esc, d, perm, area_base, id_ed, cab, cabecera_en_matriz):
    """Añade tileset, área, bloques y matriz de un escenario y apunta la cabecera 'cab' a ellos."""
    from btx import crear
    ts = _narc(rom, 'a/0/4/4')
    id_tex = len(ts.files)
    ts.files.append(crear(d['texturas'], d['paletas']))
    rom.setFileByName('a/0/4/4', ts.save())
    ar = _narc(rom, 'a/0/4/2')
    area = bytearray(ar.files[area_base])
    struct.pack_into('<HHH', area, 0, id_ed, id_tex, 0xFFFF)     # sin edificios ni animación de texturas
    id_area = len(ar.files)
    ar.files.append(bytes(area))
    rom.setFileByName('a/0/4/2', ar.save())
    lm = _narc(rom, 'a/0/6/5')
    primero = len(lm.files)
    lm.files += bloques(esc, d['modelos'] if 'modelos' in d else modelos_bloques(esc, d), perm)
    rom.setFileByName('a/0/6/5', lm.save())
    mx = _narc(rom, 'a/0/4/1')
    id_mx = len(mx.files)
    mx.files.append(matriz(esc.id[:16].replace('-', '_'), esc.mw, esc.mh,
                           list(range(primero, primero + esc.mw * esc.mh)),
                           cab if cabecera_en_matriz else None))
    rom.setFileByName('a/0/4/1', mx.save())
    return dict(tileset=id_tex, area=id_area, mapas=(primero, primero + esc.mw * esc.mh - 1), matriz=id_mx,
                bytes_texturas=sum(len(t[5]) for t in d['texturas']), texturas=len(d['texturas']),
                piezas_altas=len(d.get('altos', ())), **{k: v for k, v in d.get('info', {}).items() if k != 'bytes_texturas'})


def _mapa_interior(rom, esc, especiales, id_ed, cab):
    """Interior: con el kit 3D (suelo, paredes y muebles como objetos) si tiene disposición; si no, el arte."""
    import interiores as I
    if I.tiene(esc):
        salida = [e for e in esc.datos()['eventos'] if e.get('t') == 'salida'][0]
        dd = I.construir(esc)
        return _mapa(rom, esc, dd, I.permisos(esc, salida, dd, especiales), 25, id_ed, cab, False)
    return _mapa(rom, esc, construir(esc), rejilla_permisos(esc, especiales), 25, id_ed, cab, False)


def aplicar(rom):
    """Añade Hobbiton y Bolsón Cerrado a la ROM: solo añade archivos y cambia las cabeceras 60 y 63
    y sus archivos de eventos."""
    from btx import crear
    cab = Cabeceras(rom)
    h60, h63 = cab.leer(CAB_HOBBITON), cab.leer(CAB_BOLSON)
    assert h60['area'] == 2 and h60['matriz'] == 0, h60
    assert h63['area'] == 25 and h63['matriz'] == 71, h63
    # tileset de edificios vacío (lista sin modelos y BTX sin texturas): no se cargan los de Johto
    bt, cf = _narc(rom, 'a/0/7/0'), _narc(rom, 'a/0/4/3')
    assert len(bt.files) == len(cf.files)
    id_ed = len(bt.files)
    bt.files.append(crear([], []))
    cf.files.append(struct.pack('<H', 0))
    rom.setFileByName('a/0/7/0', bt.save())
    rom.setFileByName('a/0/4/3', cf.save())
    ev = _narc(rom, 'a/0/3/2')
    # Hobbiton
    dh = HOBBITON.datos()
    pos = {e['id']: (e['x'], e['y']) for e in dh['eventos']}
    puertas = [(e['x'], e['y'], P_PUERTA) for e in dh['eventos'] if e.get('t') == 'puerta']
    puertas.append(pos[SALIDA_ESTE] + (P_SALIDA_ESTE,))
    import comarca
    import bree
    r_h = _mapa(rom, HOBBITON, comarca.construir(rom), rejilla_permisos(HOBBITON, puertas), 2, id_ed,
                CAB_HOBBITON, True)
    ev.files[h60['eventos']] = archivo_eventos(
        warps=[(HOBBITON.ox + pos[p][0], HOBBITON.oy + pos[p][1], c, 0) for p, c, _n in PUERTAS] +
              [(HOBBITON.ox + pos[SALIDA_ESTE][0], HOBBITON.oy + pos[SALIDA_ESTE][1], bree.CAB_BREE,
                bree.WARP_OESTE)])
    cab.poner(CAB_HOBBITON, r_h['area'], r_h['matriz'])
    interiores = {}
    for k, (p, c, n) in enumerate(PUERTAS):
        esc = BOLSON if c == CAB_BOLSON else interior(n)
        d = esc.datos()
        salida = [e for e in d['eventos'] if e.get('t') == 'salida'][0]
        especiales = [(salida['x'], salida['y'], P_SALIDA_SUR)]
        warps = [(esc.ox + salida['x'], esc.oy + salida['y'], CAB_HOBBITON, k)]
        if c == CAB_BOLSON:
            especiales.append(BOLSON_PUERTA_CUARTO + (P_PUERTA,))
            warps.append((esc.ox + BOLSON_PUERTA_CUARTO[0], esc.oy + BOLSON_PUERTA_CUARTO[1], CAB_CUARTO, 0))
        else:
            cab.copiar(c, CAB_PLANTILLA)
        r = _mapa_interior(rom, esc, especiales, id_ed, c)
        objetos = []
        if c == CAB_BOLSON:
            for o in leer_objetos(ev.files[h63['eventos']]):
                o = bytearray(o)
                struct.pack_into('<HH', o, 24, BOLSON.ox + BOLSON_NPC[0], BOLSON.oy + BOLSON_NPC[1])
                objetos.append(bytes(o))
        ev.files[cab.leer(c)['eventos']] = archivo_eventos(objetos=objetos, warps=warps)
        cab.poner(c, r['area'], r['matriz'])
        interiores[p] = dict(cabecera=c, arte=n, area=r['area'], matriz=r['matriz'], texturas=r['texturas'])
    # cuarto de Frodo: su salida lleva a la puerta del fondo de Bolsón Cerrado (warp 1 de la cabecera 63)
    d = CUARTO.datos()
    salida = [e for e in d['eventos'] if e.get('t') == 'salida'][0]
    r_c = _mapa_interior(rom, CUARTO, [(salida['x'], salida['y'], P_SALIDA_SUR)], id_ed, CAB_CUARTO)
    ev.files[cab.leer(CAB_CUARTO)['eventos']] = archivo_eventos(
        warps=[(CUARTO.ox + salida['x'], CUARTO.oy + salida['y'], CAB_BOLSON, 1)])
    cab.poner(CAB_CUARTO, r_c['area'], r_c['matriz'])
    rom.setFileByName('a/0/3/2', ev.save())
    cab.guardar()
    nombre_lugar(rom, MAPSEC_HOBBITON, 'Hobbiton')
    r_b = bree.aplicar(rom, id_ed)
    return dict(hobbiton=r_h, interiores=interiores, cuarto=r_c, tileset_edif=id_ed, bree=r_b)


MAPSEC_HOBBITON = 126     # sección de mapa de las cabeceras 60, 63 y 64 (antes «Pueblo Primavera»)
TEXTO_LUGARES = 279       # a/0/2/7: nombres de lugar, indexados por sección de mapa


def nombre_lugar(rom, mapsec, texto):
    import msgtext
    n = _narc(rom, 'a/0/2/7')
    n.files[TEXTO_LUGARES] = msgtext.cambiar(n.files[TEXTO_LUGARES], {mapsec: texto})
    rom.setFileByName('a/0/2/7', n.save())
