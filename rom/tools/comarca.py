"""Hobbiton con el aspecto de HeartGold: suelo, caminos, agua, árboles y smials en 3D.

En lugar de pegar el arte del escenario como textura, el exterior se reconstruye con los elementos del propio
motor, igual que los mapas de Johto:
- suelo a 1 téxel por unidad (16 por casilla), con la hierba ('grass01gs') y la tierra de los caminos
  ('road01') del tileset 2 (Pueblo Primavera). El borde ondulado de los caminos sigue el perfil de la tira
  'road01_r' del juego: se calcula la distancia de cada téxel al camino y se toma el color de la tira a esa
  distancia, así que sirve para tramos rectos, esquinas y caminos de una casilla. El agua lleva 'pond_on' con
  orilla, los puentes tablones, y bajo cada árbol va su sombra ('tree01_un');
  las casillas de suelo iguales se comparten (atlas de casillas de 16 x 16) y las de hierba, tierra o agua
  lisas son rectángulos con la textura repetida;
- árboles: el cuadrilátero inclinado de 'tree01gs' con las medidas del mapa 0 (64 de ancho, base 6 unidades
  al norte del borde sur de su huella de 2 x 2 casillas, 49,3 de alto y 40,8 hacia atrás); los huecos de una
  casilla llevan un arbusto ('etc_a');
- smials (casas hobbit): una loma de hierba con forma de semielipsoide y la fachada vertical recortada en
  arco con la puerta redonda del color del arte, como modelos 3D sombreados por vértice;
- el trazado (caminos, agua, puertas y colisiones) es el del escenario aprobado: la rejilla 'col'.
"""
import math
import os
import struct

import numpy as np
from PIL import Image

import hobbiton as H
from terreno import modelo_quads

TS_JOHTO = 2                  # tileset de Pueblo Primavera (a/0/4/4)
SUELO = 16                    # altura del suelo de los exteriores
LUZ = np.array([-0.45, 1.0, 0.75])
LUZ = LUZ / np.linalg.norm(LUZ)

MAT_REP = H.MAT_SUELO        # repetición S/T, luz 0 (normal hacia arriba)
MAT_OBJ = bytes.fromhex('00002c0039e7ff7f0000000081801f00fff81f3f00000000ffffffff0000ce1f400040000010000000100000')


# ---------------------------------------------------------------- texturas del juego

class Johto:
    """Texturas del tileset 2 como índices + paleta, y sus bytes para copiarlas al tileset nuevo."""

    def __init__(self, rom):
        import ndspy.narc
        from btx import BTX
        self.b = BTX(ndspy.narc.NARC(rom.getFileByName('a/0/4/4')).files[TS_JOHTO])
        self.tn = [t['name'] for t in self.b.textures]
        self.pn = [p['name'] for p in self.b.palettes]

    def tex(self, t, p):
        """(índices h x w, paleta [(r,g,b)] , c0)."""
        i, j = self.tn.index(t), self.pn.index(p)
        x = self.b.textures[i]
        idx = np.array(self.b.indices(i), np.int32).reshape(x['h'], x['w'])
        return idx, self.b.palette(j, 16), x['c0']

    def rgb(self, t, p):
        idx, pal, _ = self.tex(t, p)
        return np.array(pal, np.int32)[idx]

    def copia(self, t, p):
        """Entradas para btx.crear con los mismos bytes."""
        i, j = self.tn.index(t), self.pn.index(p)
        x = self.b.textures[i]
        a, size = self.b.tex_bytes(i)
        pa = self.b.t + self.b.pal_data + self.b.palettes[j]['off']
        return ((t, x['fmt'], x['w'], x['h'], x['c0'], bytes(self.b.d[a:a + size])),
                (p, bytes(self.b.d[pa:pa + 32])))


# ---------------------------------------------------------------- trazado

LIBRE, AGUA, PUENTE, CASA, VEG = 0, 1, 2, 3, 4


def trazado(esc=None, agua_arte=None, especiales=()):
    """Rejillas de la matriz (casillas): clase de cada casilla, permisos y puertas.
    agua_arte: casillas de agua del arte (por defecto las de fx.agua); especiales: permisos extra."""
    esc = esc or H.HOBBITON
    d = esc.datos()
    puertas = [(e['x'], e['y'], H.P_PUERTA) for e in d['eventos'] if e.get('t') == 'puerta']
    perm = np.array(H.rejilla_permisos(esc, puertas + list(especiales)))
    MH, MW = perm.shape
    agua = np.zeros_like(perm, bool)
    for x, y in (d['fx'].get('agua', []) if agua_arte is None else agua_arte):
        agua[esc.oy + y, esc.ox + x] = True
    libre = (perm & 0x8000) == 0           # libres y salidas (alfombras, bordes)
    clase = np.full(perm.shape, VEG)
    clase[libre] = LIBRE
    clase[agua & ~libre] = AGUA
    # puentes: casillas libres con agua a menos de 3 casillas a ambos lados de un eje, con lo de en medio libre
    puente = np.zeros_like(agua)
    orient = {}
    for y, x in zip(*np.where(libre)):
        for eje, (ax, ay) in (('h', (0, 1)), ('v', (1, 0))):
            lados = []
            for s in (-1, 1):
                ok = False
                for k in (1, 2):
                    yy, xx = y + s * k * ay, x + s * k * ax
                    if not (0 <= yy < MH and 0 <= xx < MW):
                        break
                    if agua[yy, xx]:
                        ok = True
                        break
                    if not libre[yy, xx]:
                        break
                lados.append(ok)
            if all(lados):
                puente[y, x] = True
                orient[(x, y)] = eje        # 'h': se cruza de este a oeste (agua al norte y al sur)
    clase[puente] = PUENTE
    return dict(esc=esc, datos=d, perm=perm, clase=clase, agua=agua, puente=puente, orient=orient,
                puertas=[(esc.ox + e['x'], esc.oy + e['y'], e['id']) for e in d['eventos'] if e.get('t') == 'puerta'])


# ---------------------------------------------------------------- casas

def color_puerta(d, x, y, esc=None):
    """Color medio del centro de la puerta en el arte (casillas del arte)."""
    esc = esc or H.HOBBITON
    a = np.asarray(Image.open(os.path.join(esc.dir, esc.id + '.webp')).convert('RGB')).astype(np.float32)
    n = a.shape[1] // d['w']
    c = a[y * n + n // 4:y * n + 3 * n // 4, x * n + n // 4:x * n + 3 * n // 4].reshape(-1, 3)
    # el color más saturado de la puerta (no el marco)
    sat = c.max(1) - c.min(1)
    return tuple(int(v) for v in c[sat >= np.percentile(sat, 60)].mean(0))


# Edificios que no son smials: (tipo, máximo de casillas a cada lado de la puerta, fondo máximo)
EDIFICIOS = {'puerta-16': 'almacen', 'puerta-17': 'molino', 'puerta-18': 'posada'}
TAM_EDIFICIO = {'almacen': (2, 3), 'molino': (3, 4), 'posada': (4, 4)}


def smials(t):
    """Medidas de cada casa: centro, semiejes y altura en unidades del mundo. Los edificios (molino, posada,
    almacén) se colocan primero, con la mayor huella rectangular que no pisa caminos (puede quedar
    descentrada respecto a la puerta)."""
    clase = t['clase'].copy()
    out = []
    ocupado = np.zeros(clase.shape, bool)
    orden = sorted(t['puertas'], key=lambda p: (p[2] not in EDIFICIOS, p[1]))
    for (x, y, pid) in orden:
        if pid in EDIFICIOS:
            tipo = EDIFICIOS[pid]
            lado, fmax = TAM_EDIFICIO[tipo]
            mejor = None
            for L in range(lado + 1):
                for R in range(lado + 1):
                    if abs(L - R) > 2:
                        continue
                    for fondo in range(2, fmax + 1):
                        x0, x1, y0 = x - L, x + R, y - fondo + 1
                        zona = clase[y0:y + 1, x0:x1 + 1]
                        if zona.shape != (fondo, L + R + 1):
                            continue
                        libres = (zona == LIBRE) | (zona == PUENTE) | (zona == AGUA)
                        libres[-1, L] = False                       # la puerta
                        if libres.any() or ocupado[y0:y + 1, x0:x1 + 1].any():
                            continue
                        area = (L + R + 1) * fondo - 0.5 * abs(L - R)
                        if mejor is None or area > mejor[0]:
                            mejor = (area, L, R, fondo)
            _, L, R, fondo = mejor
            ocupado[y - fondo + 1:y + 1, x - L:x + R + 1] = True
            x0, x1 = 16 * (x - L), 16 * (x + R + 1)
            out.append(dict(id=pid, tipo=tipo, x=x, y=y, x0=x0, x1=x1, cx=(x0 + x1) / 2, puerta_x=16 * x + 8,
                            zf=16 * (y + 1), zn=16 * (y + 1 - fondo), rx=(x1 - x0) / 2, rz=16 * fondo * 0.6,
                            alto=40, semi=max(L, R), fondo=fondo, L=L, R=R))
            continue
        mejor = None
        for semi in (3, 2, 1):                    # casillas a cada lado de la puerta
            for fondo in (4, 3, 2):
                x0, x1, y0 = x - semi, x + semi, y - fondo + 1
                zona = clase[y0:y + 1, x0:x1 + 1]
                if zona.shape != (fondo, 2 * semi + 1):
                    continue
                libres = (zona == LIBRE) | (zona == PUENTE)
                if libres.any() or ocupado[y0:y + 1, x0:x1 + 1].any():
                    continue
                mejor = (semi, fondo)
                break
            if mejor:
                break
        semi, fondo = mejor or (1, 2)
        ocupado[y - fondo + 1:y + 1, x - semi:x + semi + 1] = True
        rx = 16 * semi + 6
        alto = 24 + 4 * fondo + 2 * semi
        out.append(dict(id=pid, tipo='smial', x=x, y=y, cx=16 * x + 8, zf=16 * (y + 1), rx=rx, rz=16 * fondo * 0.6,
                        alto=alto, semi=semi, fondo=fondo))
    return out, ocupado


# ---------------------------------------------------------------- suelo

ONDA = np.round(np.sin(np.arange(32) * 2 * np.pi / 32) * 1.2).astype(int)


def _tira(J):
    """Perfil del borde del camino: 'road01_r' (columnas 0..15) en RGB."""
    return J.rgb('road01_r', 'road01_r')[:, :16]


def suelo(J, t, sombras, casas=(), huerto=None):
    """Imagen RGB del suelo de toda la matriz a 1 téxel por unidad."""
    from scipy import ndimage
    clase = t['clase']
    MH, MW = clase.shape
    Hh, Ww = MH * 16, MW * 16
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    hierba = J.rgb('grass01gs', 'grass01')
    tierra = J.rgb('road01', 'road01')
    agua_t = J.rgb('pond_on', 'pond_on')
    img = hierba[yy % 32, xx % 32].copy()
    ampl = lambda m: np.kron(m, np.ones((16, 16), bool))
    # máscaras a 1 téxel por unidad, suavizadas: esquinas redondeadas y diagonales sin escalones
    camino = ndimage.gaussian_filter(ampl(clase == LIBRE).astype(np.float32), 4.0) > 0.5
    agua = ndimage.gaussian_filter(ampl(t['agua'] & (clase != LIBRE) | (clase == PUENTE)).astype(np.float32),
                                   3.5) > 0.5
    agua &= ~ampl(clase == LIBRE)
    tira = _tira(J)
    # borde del camino: distancia a la tierra (fuera) y a la hierba (dentro), con el eje del borde
    dist_f, (iy, ix) = ndimage.distance_transform_edt(~camino, return_indices=True)
    dist_d, (jy, jx) = ndimage.distance_transform_edt(camino, return_indices=True)
    fuera = ~camino & (dist_f <= 10.5)
    dentro = camino & (dist_d <= 6.5)
    for m, dist, py, px, signo in ((fuera, dist_f, iy, ix, -1), (dentro, dist_d, jy, jx, 1)):
        ys, xs = np.where(m)
        vy, vx = py[ys, xs] - ys, px[ys, xs] - xs
        a_lo_largo = np.where(np.abs(vx) >= np.abs(vy), ys, xs) % 32     # borde vertical: se recorre en z
        dd = np.floor(dist[ys, xs] + 0.5).astype(int)
        col = 10 + signo * dd if signo > 0 else 10 - dd
        col = np.clip(col - (1 if signo > 0 else 0), 0, 15)
        img[ys, xs] = tira[a_lo_largo, col]
    tierra_m = camino & (dist_d > 6.5)
    img[tierra_m] = tierra[yy[tierra_m] % 32, xx[tierra_m] % 32]
    # agua con orilla de tierra: bandas por distancia, onduladas a lo largo del borde (periodo 32 téxeles)
    da, (ay, ax) = ndimage.distance_transform_edt(~agua, return_indices=True)
    dw, (by, bx) = ndimage.distance_transform_edt(agua, return_indices=True)

    def onda(ys, xs, py, px):
        vy, vx = py[ys, xs] - ys, px[ys, xs] - xs
        a = np.where(np.abs(vx) >= np.abs(vy), ys, xs) % 32
        return ONDA[a]
    orilla = [(131, 90, 82), (164, 115, 98), (189, 139, 98), (98, 189, 156), (98, 189, 156)]
    ys, xs = np.where(~agua & ~camino & (da <= 7))
    k = np.floor(da[ys, xs] + 0.5).astype(int) - 1 + onda(ys, xs, ay, ax)
    ok = (k >= 0) & (k < len(orilla))
    img[ys[ok], xs[ok]] = np.array(orilla)[k[ok]]
    img[agua] = agua_t[yy[agua] % 32, xx[agua] % 32]
    ys, xs = np.where(agua & (dw <= 4))
    k = np.floor(dw[ys, xs] + 0.5).astype(int) - 1 - onda(ys, xs, by, bx)
    for n, c in ((0, (131, 90, 82)), (1, (57, 139, 238)), (2, (57, 164, 246))):
        m = k <= n if n == 0 else k == n
        img[ys[m], xs[m]] = c
    # puentes: tablones perpendiculares al paso, con los cantos oscuros
    madera = [(164, 131, 90), (180, 148, 106), (197, 164, 123), (189, 156, 115)]
    for (x, y), eje in t['orient'].items():
        if clase[y, x] != PUENTE:
            continue
        sy, sx = slice(16 * y, 16 * y + 16), slice(16 * x, 16 * x + 16)
        a = xx[sy, sx] if eje == 'h' else yy[sy, sx]
        b = yy[sy, sx] if eje == 'h' else xx[sy, sx]
        tab = np.array(madera, np.int32)[(a // 4) % 4]
        tab[(a % 4) == 3] = (123, 90, 74)
        borde = np.zeros(a.shape, bool)
        for s, (dx, dy) in ((0, (0, -1)), (15, (0, 1))) if eje == 'h' else ((0, (-1, 0)), (15, (1, 0))):
            if clase[y + dy, x + dx] != PUENTE and clase[y + dy, x + dx] != LIBRE:
                borde |= (b % 16 == s) | (b % 16 == (1 if s == 0 else 14))
        tab[borde] = (115, 82, 74)
        img[sy, sx] = tab
    # huertos: surcos de tierra y hileras de hojas
    if huerto is not None and huerto.any():
        hm = ampl(huerto)
        r = yy % 8
        hu = np.zeros(img.shape, np.int32)
        hu[:] = (74, 148, 74)
        hu[(r >= 3) & (xx % 4 == 1)] = (115, 189, 90)
        hu[r == 7] = (49, 115, 65)
        hu[(r == 1) | (r == 2)] = (148, 106, 74)
        hu[((r == 1) | (r == 2)) & ((xx * 3 + yy) % 7 == 0)] = (123, 82, 57)
        hu[r == 0] = (123, 82, 57)
        img[hm] = hu[hm]
    # sombra de contacto alrededor de la base de los smials
    for c in casas:
        if c.get('tipo', 'smial') != 'smial':
            # edificios: franja de sombra pegada al muro, por fuera de la huella
            caja = (xx >= c['x0'] - 3) & (xx < c['x1'] + 3) & (yy >= c['zn'] - 3) & (yy < c['zf'] + 2)
            img[caja & ~camino & ~agua] = (98, 189, 156)
            continue
        zc = c['zf'] - c['rz'] * 0.55
        u = (xx - c['cx']) / (c['rx'] + 3.0)
        w = (yy - zc) / (c['rz'] + 3.0)
        anillo = (u * u + w * w <= 1) & (yy < c['zf'] + 2) & ~camino & ~agua
        img[anillo] = (98, 189, 156)
    # sombras de los árboles: el anillo oscuro de 'tree01_un' (sin su hierba)
    som_idx, som_pal, _ = J.tex('tree01_un', 'tree01_un')
    fondo = som_idx[0, 0]
    som = np.array(som_pal, np.int32)[som_idx]
    msk = som_idx != fondo
    for (x0, y0, esc) in sombras:
        w = 32 * esc
        s = np.kron(som, np.ones((esc, esc, 1), np.int32)) if esc > 1 else som
        m = np.kron(msk, np.ones((esc, esc), bool)) if esc > 1 else msk
        X0, Y0 = 16 * x0, 16 * y0
        reg = img[Y0:Y0 + w, X0:X0 + w]
        if reg.shape[:2] != (w, w):
            continue
        reg[m] = s[m]
    return img


def casillas(img, J):
    """Reparte el suelo en casillas de 16 x 16: lisas (repetición) o del atlas (únicas, compartidas)."""
    hierba = J.rgb('grass01gs', 'grass01')
    tierra = J.rgb('road01', 'road01')
    agua_t = J.rgb('pond_on', 'pond_on')
    Hh, Ww = img.shape[:2]
    MH, MW = Hh // 16, Ww // 16
    tipo = np.empty((MH, MW), object)
    unicas = {}
    for y in range(MH):
        for x in range(MW):
            c = img[16 * y:16 * y + 16, 16 * x:16 * x + 16]
            oy, ox = (16 * y) % 32, (16 * x) % 32
            for nombre, tx in (('g', hierba), ('r', tierra), ('w', agua_t)):
                if np.array_equal(c, tx[oy:oy + 16, ox:ox + 16]):
                    tipo[y, x] = nombre
                    break
            else:
                k = c.astype(np.uint8).tobytes()
                if k not in unicas:
                    unicas[k] = len(unicas)
                tipo[y, x] = unicas[k]
    return tipo, [np.frombuffer(k, np.uint8).reshape(16, 16, 3).astype(np.int32) for k in unicas]


def _reducir(c, k=16):
    """Casilla con más de k colores: los menos usados pasan al más parecido de los k más usados."""
    px = c.reshape(-1, 3)
    cols, inv, cnt = np.unique(px, axis=0, return_inverse=True, return_counts=True)
    if len(cols) <= k:
        return c
    keep = cols[np.argsort(-cnt)[:k]]
    d = ((cols[:, None] - keep[None]) ** 2).sum(2).argmin(1)
    return keep[d][inv.ravel()].reshape(c.shape)


def atlas(unicas, pref='ca'):
    """Agrupa las casillas únicas en atlas de 16 colores (4 bpp). Devuelve (texturas, paletas, sitio)."""
    unicas = [_reducir(c) for c in unicas]
    colores = [set(map(tuple, c.reshape(-1, 3))) for c in unicas]
    grupos = []                                     # [conjunto de colores, [casillas]]
    for i in sorted(range(len(unicas)), key=lambda i: -len(colores[i])):
        for g in grupos:
            if len(g[0] | colores[i]) <= 16:
                g[0] |= colores[i]
                g[1].append(i)
                break
        else:
            assert len(colores[i]) <= 16, len(colores[i])
            grupos.append([set(colores[i]), [i]])
    texturas, paletas, sitio = [], [], {}
    for a, (cols, miembros) in enumerate(grupos):
        pal = sorted(cols)
        pal += [pal[0]] * (16 - len(pal))
        lut = {c: k for k, c in enumerate(pal[:len(cols)])}
        n = len(miembros)
        AW = 256
        filas = -(-n // (AW // 16))
        AH = 16
        while AH < 16 * filas:
            AH *= 2
        A = np.zeros((AH, AW), np.int32)
        for k, i in enumerate(miembros):
            fy, fx = divmod(k, AW // 16)
            A[16 * fy:16 * fy + 16, 16 * fx:16 * fx + 16] = [[lut[tuple(p)] for p in fila] for fila in unicas[i]]
            sitio[i] = ('%s%d' % (pref, a), 16 * fx, 16 * fy, AW, AH)
        nombre = '%s%d' % (pref, a)
        texturas.append((nombre, 3, AW, AH, 0, H._indices_4bpp(A)))
        paletas.append((nombre + '_pl', H._paleta_bytes(H._a555(np.array(pal)))))
    return texturas, paletas, sitio


# ---------------------------------------------------------------- loma

def loma():
    """Hierba de las lomas de los smials (32 x 32): más verde y con matas, para que se lean como volumen."""
    rng = np.random.default_rng(3)
    pal = [(74, 148, 98), (98, 180, 115), (115, 205, 131), (139, 222, 148)] + [(0, 0, 0)] * 12
    A = np.full((32, 32), 2)
    for _ in range(70):                                # matas: un trazo claro con su sombra debajo
        x, y = rng.integers(0, 32, 2)
        A[y, x] = 3
        A[y, (x + 1) % 32] = 3
        A[(y + 1) % 32, x] = 1
        A[(y + 1) % 32, (x + 1) % 32] = 1
    A[rng.random((32, 32)) < 0.05] = 0
    return A, pal


# ---------------------------------------------------------------- fachadas

def _a5(c):
    return tuple(int(round(v * 31 / 255)) for v in c)


def fachada(color):
    """Fachada de smial de 128 x 64 téxeles (fila 63 = suelo): revoco, piedra al pie, puerta redonda del
    color dado con su marco de madera y dos ventanas redondas. Devuelve (índices, paleta RGB)."""
    W, Hh = 128, 64
    yy, xx = np.mgrid[0:Hh, 0:W]
    rng = np.random.default_rng(7)
    pal = [(0, 0, 0)] * 16
    pal[1:4] = [(222, 205, 164), (205, 189, 148), (180, 164, 131)]          # revoco
    pal[4:6] = [(156, 148, 139), (115, 106, 98)]                            # piedra
    pal[6:9] = [(148, 98, 57), (115, 74, 41), (82, 57, 32)]                  # madera
    c = np.array(color, np.float32)
    pal[9] = tuple(int(v) for v in np.clip(c * 1.15 + 10, 0, 255))
    pal[10] = tuple(int(v) for v in np.clip(c, 0, 255))
    pal[11] = tuple(int(v) for v in np.clip(c * 0.7, 0, 255))
    pal[12] = (238, 205, 82)                                                # pomo de latón
    pal[13:16] = [(74, 98, 123), (131, 172, 197), (49, 57, 74)]             # cristal
    A = np.where(rng.random((Hh, W)) < 0.12, 2, 1)
    A[(yy % 8 == 0) & (rng.random((Hh, W)) < 0.5)] = 2
    A[(xx + 3 * (yy // 6)) % 23 == 0] = 3
    # zócalo de piedras
    pie = yy >= Hh - 5
    A[pie] = 4
    A[pie & (((xx + (yy // 3) * 4) % 9 == 0) | (yy == Hh - 5))] = 5
    cx, cy = W // 2, Hh - 1 - 12                    # centro de la puerta
    r = np.hypot(xx - cx + 0.5, (yy - cy) * 1.0)
    marco = (r <= 14.5) & (yy <= Hh - 2)
    A[marco] = 7
    A[marco & (r > 13.5)] = 8
    puerta = (r <= 12.0) & (yy <= Hh - 2)
    A[puerta] = 10
    A[puerta & ((xx - cx) % 4 == 0)] = 11
    A[puerta & (r > 11.0)] = 11
    A[puerta & (xx < cx - 2) & (r < 9) & (yy < cy - 2)] = 9
    A[(np.hypot(xx - cx, yy - cy - 1) <= 1.3)] = 12
    A[yy == Hh - 1] = 5
    for wx in (cx - 30, cx + 30):
        wy = Hh - 1 - 18
        rv = np.hypot(xx - wx + 0.5, yy - wy + 0.5)
        A[rv <= 7.5] = 6
        A[rv <= 6.0] = 13
        A[(rv <= 6.0) & ((xx == wx) | (yy == wy))] = 7
        A[(rv <= 4.5) & (xx < wx) & (yy < wy)] = 14
        A[(rv <= 6.0) & (rv > 5.2)] = 15
        # jardinera
        A[(yy >= wy + 8) & (yy <= wy + 10) & (np.abs(xx - wx) <= 8)] = 7
    return A, pal


# ---------------------------------------------------------------- edificios (molino, posada, almacén)

def _paleta16(cols):
    return list(cols) + [(0, 0, 0)] * (16 - len(cols))


def frente(tipo):
    """Fachada de 256 x 64 téxeles (fila 63 = suelo) con la puerta centrada en u = 128 (1,5 téxeles por unidad).
    Devuelve (índices, paleta RGB)."""
    W, Hh = 256, 64
    yy, xx = np.mgrid[0:Hh, 0:W]
    rng = np.random.default_rng({'posada': 11, 'molino': 12, 'almacen': 13}[tipo])
    cx = 128
    if tipo == 'posada':
        # entramado de madera sobre revoco blanco, zócalo de piedra
        pal = _paleta16([(0, 0, 0), (236, 226, 198), (214, 202, 172), (110, 72, 44), (82, 52, 32),
                         (150, 142, 132), (112, 104, 98), (156, 104, 56), (124, 80, 42), (255, 214, 120),
                         (230, 160, 70), (60, 120, 60), (40, 84, 44), (238, 205, 82), (58, 44, 34), (196, 186, 160)])
        A = np.where(rng.random((Hh, W)) < 0.1, 2, 1)
        A[(xx % 32 < 3)] = 3
        A[(yy % 22 < 2)] = 3
        diag = ((xx % 32) - (yy % 22) * 32 / 22)
        A[(np.abs(diag) < 1.5) & (yy < Hh - 14)] = 4
        pie = yy >= Hh - 12
        A[pie] = 5
        A[pie & (((xx + (yy // 4) * 5) % 11 == 0) | (yy % 4 == 0))] = 6
        puerta_w, puerta_h, color = 15, 34, (7, 8)
        ventanas = [(cx - 52, 26), (cx + 52, 26), (cx - 96, 26), (cx + 96, 26)]
        luz = (9, 10)
    elif tipo == 'molino':
        pal = _paleta16([(0, 0, 0), (168, 160, 150), (142, 134, 126), (114, 106, 100), (88, 82, 78),
                         (196, 190, 180), (156, 104, 56), (124, 80, 42), (92, 60, 33), (74, 98, 123),
                         (131, 172, 197), (49, 57, 74), (238, 205, 82), (200, 196, 186), (64, 60, 58), (0, 0, 0)])
        # piedras irregulares
        fila = yy // 7
        des = (fila % 2) * 6
        A = np.where(((xx + des) % 12 == 0) | (yy % 7 == 0), 4, 1)
        A[(A == 1) & (rng.random((Hh, W)) < 0.25)] = 2
        A[(A == 1) & (((xx + des) // 12 + fila) % 3 == 0)] = 3
        A[(A == 1) & (((xx + des) // 12 * 7 + fila * 3) % 5 == 0)] = 5
        puerta_w, puerta_h, color = 14, 36, (6, 7)
        ventanas = [(cx - 50, 24), (cx + 50, 24), (cx + 92, 24)]
        luz = (9, 10)
    else:   # almacén: tablas verticales
        pal = _paleta16([(0, 0, 0), (170, 116, 66), (150, 100, 56), (126, 82, 44), (98, 62, 33),
                         (72, 46, 26), (196, 146, 92), (150, 142, 132), (112, 104, 98), (74, 98, 123),
                         (131, 172, 197), (49, 57, 74), (238, 205, 82), (0, 0, 0), (0, 0, 0), (0, 0, 0)])
        tabla = xx // 8
        A = np.where(xx % 8 == 0, 5, 1 + (tabla * 7 + 3) % 3)
        A[(xx % 8 == 1)] = 6
        A[(yy % 21 == 0) & (xx % 8 != 0)] = 4
        A[yy >= Hh - 4] = 7
        A[yy == Hh - 4] = 8
        puerta_w, puerta_h, color = 20, 40, (3, 4)
        ventanas = [(cx - 52, 22), (cx + 52, 22)]
        luz = (9, 10)
    # puerta (arco de medio punto)
    r = puerta_w
    top = Hh - 1 - puerta_h
    dx = xx - cx + 0.5
    dy = np.maximum(0, top + r - yy)
    d = np.hypot(dx, dy)
    marco = (d <= r + 3) & (yy <= Hh - 2) & (yy >= top - 3)
    A[marco] = color[1] if tipo != 'almacen' else 5
    hoja = (d <= r) & (yy <= Hh - 2)
    A[hoja] = color[0]
    A[hoja & (xx % 5 == 0)] = color[1]
    if tipo == 'almacen':
        A[hoja & (np.abs(dx) < 1)] = 5                       # puerta doble
        A[hoja & (np.abs((yy - top - r) - (np.abs(dx) * 1.2)) < 1.2)] = 5      # cruz de refuerzo
    A[np.hypot(xx - cx - r + 5, yy - (Hh - 1 - puerta_h * 0.45)) <= 1.5] = 12 if tipo != 'posada' else 13
    # ventanas con postigos y luz cálida (posada) o cristal
    for wx, wy in ventanas:
        if not (0 <= wx < W):
            continue
        cuad = (np.abs(xx - wx) <= 9) & (np.abs(yy - wy) <= 9)
        A[cuad] = color[1] if tipo != 'almacen' else 5
        vid = (np.abs(xx - wx) <= 7) & (np.abs(yy - wy) <= 7)
        A[vid] = luz[0]
        A[vid & ((xx - wx) + (yy - wy) > 2)] = luz[1]
        A[vid & ((xx == wx) | (yy == wy))] = color[1] if tipo != 'almacen' else 5
        if tipo == 'posada':                                 # jardinera con flores
            A[(np.abs(xx - wx) <= 10) & (yy >= wy + 9) & (yy <= wy + 11)] = 8
            A[(np.abs(xx - wx) <= 9) & (yy == wy + 8) & (xx % 3 != 0)] = 11
    if tipo == 'posada':
        # cartel del Dragón Verde colgado junto a la puerta
        sx, sy = cx - 30, 14
        A[(yy >= sy - 9) & (yy <= sy - 8) & (np.abs(xx - sx) <= 8)] = 4
        tab = (np.abs(xx - sx) <= 8) & (yy >= sy - 6) & (yy <= sy + 7)
        A[tab] = 14
        A[(np.abs(xx - sx) <= 7) & (yy >= sy - 5) & (yy <= sy + 6)] = 15
        dragon = tab & (np.hypot((xx - sx) * 0.9, (yy - sy) * 1.3) <= 5) & ((xx + yy) % 3 != 0)
        A[dragon] = 11
        A[dragon & (yy > sy + 1)] = 12
    return A.astype(np.int32), pal


def pared(tipo):
    """Muro lateral 32 x 32 (se repite)."""
    A, pal = frente(tipo)
    return A[32:64, 0:32].copy() if tipo != 'posada' else A[20:52, 0:32].copy(), pal


def tejado(tipo):
    """Tejado 32 x 32 (se repite): paja (posada), pizarra (molino) o tablillas (almacén)."""
    yy, xx = np.mgrid[0:32, 0:32]
    rng = np.random.default_rng(5)
    if tipo == 'posada':
        pal = _paleta16([(0, 0, 0), (214, 176, 98), (190, 150, 76), (158, 120, 58), (232, 200, 124), (120, 90, 44)])
        A = np.where(rng.random((32, 32)) < 0.5, 1, 2)
        A[(xx + 3 * yy) % 7 == 0] = 3
        A[(xx * 5 + yy) % 11 == 0] = 4
        A[yy % 8 == 7] = 5
        A[yy % 8 == 6] = 3
    elif tipo == 'molino':
        pal = _paleta16([(0, 0, 0), (148, 84, 66), (124, 66, 52), (98, 50, 40), (176, 108, 84), (70, 36, 30)])
        fila = yy // 6
        A = np.where((((xx + (fila % 2) * 5) % 10) == 0) | (yy % 6 == 5), 5, 1)
        A[(A == 1) & (yy % 6 == 0)] = 4
        A[(A == 1) & (yy % 6 == 4)] = 2
        A[(A == 1) & (((xx + (fila % 2) * 5) // 10 + fila) % 4 == 0)] = 3
    else:
        pal = _paleta16([(0, 0, 0), (120, 88, 62), (100, 72, 50), (82, 58, 40), (144, 110, 80), (60, 42, 30)])
        fila = yy // 8
        A = np.where((((xx + (fila % 2) * 4) % 8) == 0) | (yy % 8 == 7), 5, 1)
        A[(A == 1) & (yy % 8 == 0)] = 4
        A[(A == 1) & (yy % 8 >= 5)] = 2
        A[(A == 1) & (((xx + (fila % 2) * 4) // 8 * 3 + fila) % 5 == 0)] = 3
    return A.astype(np.int32), pal


def rueda():
    """Rueda de molino de 64 x 64 (índice 0 transparente)."""
    yy, xx = np.mgrid[0:64, 0:64]
    pal = _paleta16([(0, 0, 0), (126, 82, 44), (92, 60, 33), (156, 104, 56), (64, 42, 24), (150, 142, 132)])
    d = np.hypot(xx - 31.5, yy - 31.5)
    ang = np.arctan2(yy - 31.5, xx - 31.5)
    A = np.zeros((64, 64), np.int32)
    A[(d <= 31) & (d >= 26)] = 1
    A[(d <= 31) & (d >= 30)] = 4
    A[(d <= 26.5) & (d >= 25.5)] = 2
    palas = (d <= 31) & (d >= 22) & (np.abs(((ang * 12 / (2 * np.pi)) % 1) - 0.5) < 0.12)
    A[palas] = 3
    radios = (d <= 26) & (np.abs(((ang * 8 / (2 * np.pi)) % 1) - 0.5) < 0.05 + 1.2 / np.maximum(d, 1))
    A[radios] = 2
    A[d <= 5] = 4
    A[d <= 3] = 5
    return A, pal


MEDIDAS = {'posada': (36, 24), 'molino': (40, 22), 'almacen': (28, 16)}   # alto del muro, alto del tejado


def geo_edificio(s, m):
    """Cuadriláteros de un edificio: fachada con la puerta en su casilla, muros laterales, tejado a dos aguas con
    alero, hastiales, chimenea (posada) y rueda (molino). m: materiales {'frente', 'pared', 'tejado', 'rueda'}."""
    tipo = s['tipo']
    hw, hr = MEDIDAS[tipo]
    x0, x1, zf, zn, xd = s['x0'], s['x1'], s['zf'], s['zn'], s['puerta_x']
    zr = (zf + zn) / 2
    Y0, Yw, Yr = SUELO, SUELO + hw, SUELO + hw + hr
    o = 5                                                      # alero
    k = 1.5                                                    # téxeles por unidad
    out = []
    luz_f = _col(0.5 + 0.55 * _sombra(np.array([0, 0, 1.0])))
    # fachada: a cada lado de la puerta (u = 128 en la puerta)
    for xa, xb in ((x0, xd), (xd, x1)):
        ua, ub = 128 + (xa - xd) * k, 128 + (xb - xd) * k
        out.append((m['frente'], [(xa, Y0, zf, ua, 64, luz_f), (xb, Y0, zf, ub, 64, luz_f),
                                  (xb, Yw, zf, ub, 0, luz_f), (xa, Yw, zf, ua, 0, luz_f)]))
    # muros laterales (con su hastial)
    lo, le = _col(0.45 + 0.6 * _sombra(np.array([-1.0, 0, 0]))), _col(0.45 + 0.6 * _sombra(np.array([1.0, 0, 0])))
    hv = 32 * hw / 32
    out.append((m['pared'], [(x0, Y0, zn, 0, hv, lo), (x0, Y0, zf, (zf - zn) * k, hv, lo),
                             (x0, Yw, zf, (zf - zn) * k, 0, lo), (x0, Yw, zn, 0, 0, lo)]))
    out.append((m['pared'], [(x1, Y0, zf, 0, hv, le), (x1, Y0, zn, (zf - zn) * k, hv, le),
                             (x1, Yw, zn, (zf - zn) * k, 0, le), (x1, Yw, zf, 0, 0, le)]))
    sr = (zf - zr) * k
    out.append((m['pared'], [(x0, Yw, zn, 0, 0, lo), (x0, Yw, zf, 2 * sr, 0, lo),
                             (x0, Yr, zr, sr, -hr * k, lo), (x0, Yr, zr, sr, -hr * k, lo)]))
    out.append((m['pared'], [(x1, Yw, zf, 0, 0, le), (x1, Yw, zn, 2 * sr, 0, le),
                             (x1, Yr, zr, sr, -hr * k, le), (x1, Yr, zr, sr, -hr * k, le)]))
    # tejado: faldón delantero y trasero con alero (bajan un poco por debajo del muro)
    caida = o * hr / (zf - zr)
    largo = math.hypot(zf + o - zr, hr + caida) * k
    nd = np.array([0, zf - zr, hr]); nd = nd / np.linalg.norm(nd)
    nt = np.array([0, zf - zr, -hr]); nt = nt / np.linalg.norm(nt)
    cd, ct = _col(0.35 + 0.75 * _sombra(nd)), _col(0.3 + 0.7 * _sombra(nt))
    u0, u1 = (x0 - o) * k, (x1 + o) * k
    out.append((m['tejado'], [(x0 - o, Yw - caida, zf + o, u0, largo, cd), (x1 + o, Yw - caida, zf + o, u1, largo, cd),
                              (x1 + o, Yr, zr, u1, 0, cd), (x0 - o, Yr, zr, u0, 0, cd)]))
    out.append((m['tejado'], [(x1 + o, Yw - caida, zn - o, u0, largo, ct), (x0 - o, Yw - caida, zn - o, u1, largo, ct),
                              (x0 - o, Yr, zr, u1, 0, ct), (x1 + o, Yr, zr, u0, 0, ct)]))
    if tipo == 'posada':
        # chimenea de piedra sobre el faldón trasero
        cx0, cx1 = x0 + 10, x0 + 22
        zc0, zc1 = zr - 14, zr - 4
        ytop = Yr + 10
        cp = _col(0.9)
        out.append((m['pared'], [(cx0, Yr - 6, zc1, 0, 24, cp), (cx1, Yr - 6, zc1, 18, 24, cp),
                                 (cx1, ytop, zc1, 18, 0, cp), (cx0, ytop, zc1, 0, 0, cp)]))
        out.append((m['pared'], [(cx0, ytop, zc1, 0, 14, _col(0.7)), (cx1, ytop, zc1, 18, 14, _col(0.7)),
                                 (cx1, ytop, zc0, 18, 0, _col(0.7)), (cx0, ytop, zc0, 0, 0, _col(0.7))]))
    if tipo == 'molino' and 'rueda' in m:
        # rueda vertical de cara al sur, junto al muro del lado del agua
        r = 20
        xc = x0 - 10 if s.get('rueda', 'o') == 'o' else x1 + 10
        zc = zf - 10
        b = (31, 31, 31)
        out.append((m['rueda'], [(xc - r, SUELO - 6, zc, 0, 64, b), (xc + r, SUELO - 6, zc, 64, 64, b),
                                 (xc + r, SUELO - 6 + 2 * r, zc, 64, 0, b), (xc - r, SUELO - 6 + 2 * r, zc, 0, 0, b)]))
    return out


# ---------------------------------------------------------------- geometría

def _sombra(n):
    return max(0.0, float(np.dot(n, LUZ)))


def _col(f):
    v = int(round(31 * min(1.0, f)))
    return (v, v, v)


def geo_smial(s, mat_cesped, mat_fachada):
    """Cuadriláteros (coordenadas del mundo) de la loma y la fachada de un smial."""
    cx, zf, rx, rz, h = s['cx'], s['zf'], s['rx'], s['rz'], s['alto']
    zc = zf - rz * 0.55                 # el corte de la fachada queda delante del centro
    quads_c, quads_f = [], []
    nu, nv = 10, 6

    def punto(i, j):
        u = -1 + 2 * i / nu
        w = (zf - zc) / rz - ((zf - zc) / rz + 1) * j / nv          # de la fachada (j=0) hacia atrás
        r2 = u * u + w * w
        if r2 > 1:
            k = 1 / math.sqrt(r2)
            u, w = u * k, w * k
            r2 = 1
        X, Z = cx + u * rx, zc + w * rz
        y = h * math.sqrt(max(0.0, 1 - r2))
        n = np.array([u / rx, y / (h * h) if h else 0, w / rz])
        n = n / (np.linalg.norm(n) or 1)
        if r2 >= 0.999:
            n = np.array([u, 0.6, w])
            n = n / np.linalg.norm(n)
        f = 0.42 + 0.62 * _sombra(n)
        return (X, SUELO + y, Z, X, Z, _col(f))
    P = [[punto(i, j) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]
            if a[1] == b[1] == c[1] == d[1] == SUELO:
                continue
            quads_c.append([a, b, c, d])            # SO, SE, NE, NO visto desde arriba
    # fachada: franjas verticales bajo el arco del corte
    wf = (zf - zc) / rz
    semi = rx * math.sqrt(max(0.0, 1 - wf * wf))
    nf = 8
    luz_f = 0.5 + 0.55 * _sombra(np.array([0, 0, 1.0]))
    for i in range(nf):
        xa = cx - semi + 2 * semi * i / nf
        xb = cx - semi + 2 * semi * (i + 1) / nf
        ya = h * math.sqrt(max(0.0, 1 - ((xa - cx) / rx) ** 2 - wf * wf))
        yb = h * math.sqrt(max(0.0, 1 - ((xb - cx) / rx) ** 2 - wf * wf))
        sa, sb = xa - cx + 64, xb - cx + 64
        cf = _col(luz_f)
        quads_f.append([(xa, SUELO, zf, sa, 64, cf), (xb, SUELO, zf, sb, 64, cf),
                        (xb, SUELO + yb, zf, sb, 64 - yb, cf), (xa, SUELO + ya, zf, sa, 64 - ya, cf)])
    return [(mat_cesped, q) for q in quads_c] + [(mat_fachada, q) for q in quads_f]


def geo_arbol(x, y, mat, esc=1):
    """Árbol de HGSS con la huella de esc*2 x esc*2 casillas que empieza en la casilla (x, y)."""
    cx = 16 * (x + esc)
    zs = 16 * (y + 2 * esc) - 6 * esc
    w, alto, atras = 32 * esc, 49.3 * esc, 40.8 * esc
    b = (31, 31, 31)
    return [(mat, [(cx - w, SUELO, zs, 0, 64, b), (cx + w, SUELO, zs, 64, 64, b),
                   (cx + w, SUELO + alto, zs - atras, 64, 0, b), (cx - w, SUELO + alto, zs - atras, 0, 0, b)])]


def geo_arbusto(x, y, mat):
    """Arbusto de 'etc_a' (16 x 16 téxeles de arriba a la derecha) en la casilla (x, y)."""
    X0, X1 = 16 * x, 16 * x + 16
    zs = 16 * (y + 1) - 2
    b = (31, 31, 31)
    return [(mat, [(X0, SUELO, zs, 16, 16, b), (X1, SUELO, zs, 32, 16, b),
                   (X1, SUELO + 13, zs - 10, 32, 0, b), (X0, SUELO + 13, zs - 10, 16, 0, b)])]


def geo_flor(x, y, mat):
    """Flores de HGSS sobre la casilla, 1 unidad por encima del suelo (como en el mapa 0)."""
    X0, Z0, b = 16 * x, 16 * y, (31, 31, 31)
    return [(mat, [(X0, SUELO + 1, Z0 + 16, 0, 16, b), (X0 + 16, SUELO + 1, Z0 + 16, 16, 16, b),
                   (X0 + 16, SUELO + 1, Z0, 16, 0, b), (X0, SUELO + 1, Z0, 0, 0, b)])]


def geo_valla(x, y, lado, mat):
    """Valla de troncos ('fence_b') en un lado de la casilla, con la geometría del mapa 0: los tramos este-oeste
    son planos inclinados 45 grados (11 de alto); los norte-sur, la vista de arriba de los postes a 6 de altura."""
    X0, Z0, b = 16 * x, 16 * y, (31, 31, 31)
    if lado in 'sn':
        zs = Z0 + 15 if lado == 's' else Z0 + 12
        return [(mat, [(X0, SUELO, zs, 8, 16, b), (X0 + 16, SUELO, zs, 24, 16, b),
                       (X0 + 16, SUELO + 11, zs - 11, 24, 0, b), (X0, SUELO + 11, zs - 11, 8, 0, b)])]
    xe = X0 + 3 if lado == 'o' else X0 + 13
    return [(mat, [(xe - 4, SUELO + 6, Z0 + 16, Z0 + 16, 28, b), (xe + 4, SUELO + 6, Z0 + 16, Z0 + 16, 20, b),
                   (xe + 4, SUELO + 6, Z0, Z0, 20, b), (xe - 4, SUELO + 6, Z0, Z0, 28, b)])]


# ---------------------------------------------------------------- vegetación

FIESTA = (16, 34, 2)          # Árbol de la Fiesta: casilla del arte (noroeste de su huella) y escala


def arte_clases(t):
    """Qué dibuja el arte en cada casilla de la matriz: 'T' copas de árbol (verde oscuro), 'd' tierra, huerto o
    piedra (oscuro, poco verde), 'g' / 'o' césped claro. Fuera del arte, bosque ('T')."""
    esc, d = t['esc'], t['datos']
    a = np.asarray(Image.open(os.path.join(esc.dir, esc.id + '.webp')).convert('RGB')).astype(np.float32)
    n = a.shape[1] // d['w']
    m = a.reshape(d['h'], n, d['w'], n, 3).mean((1, 3))
    L = m.sum(2) / 3
    verde = m[..., 1] - m[..., 0]
    c = np.where(L < 105, np.where(verde > 25, 'T', 'd'), np.where(verde > 40, 'g', 'o'))
    out = np.full(t['clase'].shape, 'T')
    out[esc.oy:esc.oy + d['h'], esc.ox:esc.ox + d['w']] = c
    return out


def vegetacion(t, ocupado, bajo, fiesta=FIESTA, arte=None):
    """Lo que llena las casillas bloqueadas que no son casa ni agua, según el arte: árboles (2 x 2 casillas)
    donde hay copas, arbustos en las sueltas, y jardines (césped con flores o huerto) con valla de madera
    en los lados que dan a un camino."""
    clase = t['clase']
    esc = t['esc']
    arte = arte_clases(t) if arte is None else arte
    veg = (clase == VEG) & ~ocupado
    arbolado = veg & (arte == 'T') & ~bajo
    jardin = veg & ~arbolado
    arboles, arbustos = [], []
    libre = arbolado.copy()
    if fiesta:
        fx, fy, fe = fiesta
        fx, fy = fx + esc.ox, fy + esc.oy
    if fiesta and veg[fy:fy + 2 * fe, fx:fx + 2 * fe].all():
        libre[fy:fy + 2 * fe, fx:fx + 2 * fe] = False
        jardin[fy:fy + 2 * fe, fx:fx + 2 * fe] = False
        arboles.append((fx, fy, fe))
    MH, MW = clase.shape
    for y in range(MH - 1):
        for x in range(MW - 1):
            if libre[y:y + 2, x:x + 2].all():
                libre[y:y + 2, x:x + 2] = False
                arboles.append((x, y, 1))
    for y, x in zip(*np.where(libre)):
        arbustos.append((x, y))
    from scipy import ndimage
    lab, n = ndimage.label(jardin)
    tam = ndimage.sum(jardin, lab, range(1, n + 1))
    peque = np.isin(lab, 1 + np.where(tam < 4)[0]) & jardin
    for y, x in zip(*np.where(peque)):
        arbustos.append((x, y))
    jardin &= ~peque
    huerto = jardin & (arte == 'd')
    cesped = jardin & ~huerto
    flores = [(x, y, 1 + (x * 7 + y * 3) % 2) for y, x in zip(*np.where(cesped)) if (x * 5 + y * 11) % 3]
    paso = (clase == LIBRE) | (clase == PUENTE)
    vallas = []
    for y, x in zip(*np.where(jardin)):
        for lado, (dx, dy) in (('s', (0, 1)), ('n', (0, -1)), ('o', (-1, 0)), ('e', (1, 0))):
            if 0 <= y + dy < MH and 0 <= x + dx < MW and paso[y + dy, x + dx]:
                vallas.append((x, y, lado))
    return dict(arboles=arboles, arbustos=arbustos, huerto=huerto, flores=flores, vallas=vallas)


# ---------------------------------------------------------------- modelo

def construir(rom):
    """Texturas, paletas y modelos de los bloques de Hobbiton al estilo de HGSS."""
    J = Johto(rom)
    t = trazado()
    casas, ocupado = smials(t)
    for s in casas:
        e = next(e for e in t['datos']['eventos'] if e['id'] == s['id'])
        s['color'] = color_puerta(t['datos'], e['x'], e['y'])
    t['clase'][ocupado & (t['clase'] == VEG)] = CASA
    bajo = np.zeros(ocupado.shape, bool)              # delante de las puertas: solo arbustos (no tapan)
    for c in casas:
        if c['tipo'] == 'smial':
            bajo[c['y'] + 1:c['y'] + 4, c['x'] - c['semi'] - 1:c['x'] + c['semi'] + 2] = True
        else:
            # edificios: más altos, se despeja más delante y a los lados
            bajo[c['y'] + 1:c['y'] + 6, c['x'] - c['L'] - 2:c['x'] + c['R'] + 3] = True
            bajo[c['y'] - c['fondo'] - 1:c['y'] + 1, c['x'] - c['L'] - 1:c['x'] + c['R'] + 2] = True
    v = vegetacion(t, ocupado, bajo)
    arboles, arbustos = v['arboles'], v['arbustos']
    img = suelo(J, t, [], casas, v['huerto'])
    tipo, unicas = casillas(img, J)
    texturas, paletas, sitio = atlas(unicas)
    for tn, pn in (('grass01gs', 'grass01'), ('road01', 'road01'), ('pond_on', 'pond_on'),
                   ('tree01gs', 'tree01'), ('etc_a', 'etc_a_pl'), ('fence_b', 'fence_b_pl'),
                   ('flower01', 'flower01'), ('flower02', 'flower02')):
        tx, pl = J.copia(tn, pn)
        texturas.append(tx)
        paletas.append(pl)
    A, pal = loma()
    texturas.append(('loma', 3, 32, 32, 0, H._indices_4bpp(A)))
    paletas.append(('loma_pl', H._paleta_bytes(H._a555(np.array(pal)))))
    # fachadas por color de puerta
    fach = {}
    for s in casas:
        if s['tipo'] != 'smial':
            continue
        k = _a5(s['color'])
        if k not in fach:
            A, pal = fachada(s['color'])     # mismos índices para todas: el BTX comparte los píxeles
            n = 'smial%d' % len(fach)
            texturas.append((n, 3, 128, 64, 0, H._indices_4bpp(A)))
            paletas.append((n + '_pl', H._paleta_bytes(H._a555(np.array(pal)))))
            fach[k] = n
        s['fachada'] = fach[k]
    # materiales: (nombre, raw, textura, paleta, tw, th, modo)
    M = {
        'g': ('grass01', MAT_REP, 'grass01gs', 'grass01', 32, 32, True),
        'r': ('road01', MAT_REP, 'road01', 'road01', 32, 32, True),
        'w': ('pond_on', MAT_REP, 'pond_on', 'pond_on', 32, 32, True),
        'arbol': ('tree01', MAT_OBJ, 'tree01gs', 'tree01', 64, 64, 'c'),
        'arbusto': ('etc_a', MAT_OBJ, 'etc_a', 'etc_a_pl', 32, 32, 'c'),
        'cesped': ('loma', MAT_REP, 'loma', 'loma_pl', 32, 32, 'c'),
        'valla': ('fence_b', MAT_REP, 'fence_b', 'fence_b_pl', 32, 32, 'c'),
        'flor1': ('flower01', MAT_REP, 'flower01', 'flower01', 16, 16, 'c'),
        'flor2': ('flower02', MAT_REP, 'flower02', 'flower02', 16, 16, 'c'),
    }
    for n in fach.values():
        M[n] = (n, MAT_OBJ, n, n + '_pl', 128, 64, 'c')
    # edificios: fachada, muro, tejado (y rueda del molino)
    for s in casas:
        if s['tipo'] == 'smial':
            continue
        tp = s['tipo']
        for parte, fn, (w, h), modo, rep in (('frente', frente, (256, 64), 0, MAT_OBJ),
                                            ('pared', pared, (32, 32), 0, MAT_REP),
                                            ('tejado', tejado, (32, 32), 0, MAT_REP)):
            n = '%s_%s' % (tp[:4], parte)
            A, pal = fn(tp)
            texturas.append((n, 3, w, h, modo, H._indices_4bpp(A)))
            paletas.append((n + '_pl', H._paleta_bytes(H._a555(np.array(pal)))))
            M[n] = (n, rep, n, n + '_pl', w, h, 'c')
            s.setdefault('mats', {})[parte] = n
        if tp == 'molino':
            A, pal = rueda()
            texturas.append(('rueda', 3, 64, 64, 1, H._indices_4bpp(A)))
            paletas.append(('rueda_pl', H._paleta_bytes(H._a555(np.array(pal)))))
            M['rueda'] = ('rueda', MAT_OBJ, 'rueda', 'rueda_pl', 64, 64, 'c')
            s['mats']['rueda'] = 'rueda'
            oeste = (t['clase'][s['y'] - s['fondo']:s['y'] + 2, s['x'] - s['L'] - 4:s['x'] - s['L']] == AGUA).sum()
            este = (t['clase'][s['y'] - s['fondo']:s['y'] + 2, s['x'] + s['R'] + 1:s['x'] + s['R'] + 5] == AGUA).sum()
            s['rueda'] = 'o' if oeste >= este else 'e'
    for tx in texturas:
        if tx[0].startswith('ca'):
            M[tx[0]] = (tx[0], MAT_OBJ, tx[0], tx[0] + '_pl', tx[2], tx[3], True)
    # objetos por bloque (por su punto de anclaje)
    esc = t['esc']
    objetos = {}

    def poner(xa, za, lista):
        k = (int(xa // 512), int(za // 512))
        objetos.setdefault(k, []).extend(lista)
    for x, y, e in arboles:
        poner(16 * (x + e), 16 * (y + 2 * e) - 1, geo_arbol(x, y, 'arbol', e))
    for x, y in arbustos:
        poner(16 * x + 8, 16 * y + 8, geo_arbusto(x, y, 'arbusto'))
    for x, y, k in v['flores']:
        poner(16 * x + 8, 16 * y + 8, geo_flor(x, y, 'flor%d' % k))
    for x, y, lado in v['vallas']:
        poner(16 * x + 8, 16 * y + 8, geo_valla(x, y, lado, 'valla'))
    for s in casas:
        if s['tipo'] == 'smial':
            poner(s['cx'], s['zf'] - 1, geo_smial(s, 'cesped', s['fachada']))
        else:
            poner(s['cx'], s['zf'] - 1, geo_edificio(s, s['mats']))
    modelos = []
    for cy in range(esc.mh):
        for cx in range(esc.mw):
            grupos = {}
            OX, OZ = cx * 512 + 256, cy * 512 + 256
            # suelo: rectángulos lisos y casillas del atlas
            sub = tipo[cy * 32:(cy + 1) * 32, cx * 32:(cx + 1) * 32]
            # casillas lisas: una tira por tramo de la misma textura en cada fila (vértices en todas las
            # esquinas de casilla: sin uniones en T, que en la DS dejan grietas de un píxel)
            for y in range(32):
                x = 0
                while x < 32:
                    k = sub[y][x]
                    if not isinstance(k, str):
                        x += 1
                        continue
                    x1 = x
                    while x1 < 32 and sub[y][x1] == k:
                        x1 += 1
                    Zn, Zs = -256 + 16 * y, -256 + 16 * (y + 1)
                    tn, ts = (16 * y) % 32, (16 * y) % 32 + 16
                    tira = []
                    for i in range(x, x1 + 1):
                        X = -256 + 16 * i
                        u = 16 * i
                        tira += [(X, SUELO, Zn, u, tn), (X, SUELO, Zs, u, ts)]
                    grupos.setdefault(k, []).append(('tira', tira))
                    x = x1
            for y in range(32):
                for x in range(32):
                    v = sub[y][x]
                    if isinstance(v, str):
                        continue
                    nombre, u0, v0, AW, AH = sitio[v]
                    X0, Z0 = -256 + 16 * x, -256 + 16 * y
                    q = [(X0, SUELO, Z0 + 16, u0, v0 + 16), (X0 + 16, SUELO, Z0 + 16, u0 + 16, v0 + 16),
                         (X0 + 16, SUELO, Z0, u0 + 16, v0), (X0, SUELO, Z0, u0, v0)]
                    grupos.setdefault(nombre, []).append(q)
            for mat, q in objetos.get((cx, cy), []):
                grupos.setdefault(mat, []).append([(X - OX, Y, Z - OZ, s, tt, c) for X, Y, Z, s, tt, c in q])
            orden = sorted(grupos, key=lambda k: (M[k][6] is not True, k))
            modelos.append(modelo_quads([M[k][:7] + (grupos[k],) for k in orden], 'hobbiton%d%d' % (cx, cy),
                                        corto=True))
    info = dict(casillas_unicas=len(unicas), atlas=len([x for x in texturas if x[0].startswith('ca')]),
                arboles=len(arboles), arbustos=len(arbustos), smials=len(casas),
                bytes_texturas=sum(len(x[5]) for x in texturas))
    return dict(texturas=texturas, paletas=paletas, modelos=modelos, info=info, suelo=img, casas=casas,
                arboles=arboles, arbustos=arbustos, trazado=t)
