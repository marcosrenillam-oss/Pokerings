"""Bree y Amon Sûl con el aspecto de HeartGold (cabecera 67, antes Ciudad Cerezo) y sus 8 interiores.

Igual que Hobbiton (comarca.py), el exterior se reconstruye con los elementos del motor a partir del trazado del
escenario aprobado (rejilla 'col' y eventos):
- suelo de HGSS: hierba, caminos de tierra con su borde ondulado y, dentro de la empalizada, la plaza con los
  adoquines 'roadkk_01'; el arroyo nace al pie de la colina y pasa bajo el puente del camino del este;
- casas de Bree de entramado (revoco, vigas y zócalo de piedra) con tejado de pizarra, montadas por módulos de
  una casilla (pared, ventana, puerta, piso alto, cartel del Poney); el Poney Pisador es un edificio de tres
  plantas con un ala más baja, cada uno con su puerta;
- seto alrededor del pueblo, puerta oeste entre dos torres de piedra con faroles, farolas en la plaza;
- la colina de Amon Sûl tiene relieve de verdad: cuatro terrazas con paredes de roca ('wall01_d') y escaleras
  ('slope'), y el archivo de alturas (BDHC) del bloque sigue ese relieve, así que el personaje sube y baja;
  en la cima, la torre en ruinas (puerta del refugio) y los arcos caídos;
- el túmulo del noroeste es una loma con fachada de piedra, como los smials.
"""
import math
import struct

import numpy as np

import comarca as C
import hobbiton as H
from terreno import modelo_quads

BREE = H.Escena('bree-amon-sul', nat=1, ox=6, oy=14, mw=2, mh=2, pref='br', espejo=False)
SUELO = C.SUELO
CAB_BREE = 67
MAPSEC_BREE = 127                      # «Ciudad Cerezo» pasa a llamarse Bree
# Puertas: (evento del escenario, cabecera del interior, número del arte del interior). La posición en la lista
# es el warp de Bree al que vuelve cada interior; el warp 8 es la salida oeste (a Hobbiton).
PUERTAS = [('puerta-1', 68, 1), ('puerta-2', 69, 2), ('puerta-3', 70, 3), ('puerta-4', 71, 4),
           ('puerta-5', 72, 5), ('puerta-6', 82, 6), ('puerta-7', 84, 7), ('puerta-8', 85, 8)]
WARP_OESTE = len(PUERTAS)
P_SALIDA_ESTE, P_SALIDA_OESTE = 0x62, 0x63

# ---------------------------------------------------------------- trazado propio (casillas del arte)

# arroyo: nace al pie de la colina, cruza bajo el camino (puente) y baja al sureste
AGUA_EXTRA = [(39, 18), (40, 18), (39, 19), (40, 19), (39, 22), (40, 22), (40, 23), (41, 23)] + \
    [(x, y) for y in range(34, 50) for x in (30, 31)]                # sigue hacia el sur fuera del arte

# relieve de Amon Sûl: terrazas (fila0, fila1, x0, x1, nivel) y filas de rampa (fila, x0, x1, nivel norte, sur);
# un nivel son 16 unidades (una casilla). Las rampas que pisa el camino son escaleras.
TERRAZAS = [(-14, 6, 35, 47, 4), (8, 9, 35, 47, 3), (11, 12, 36, 47, 2), (14, 17, 37, 46, 1)]
RAMPAS = [(7, 35, 47, 4, 3), (10, 35, 47, 3, 2), (13, 36, 47, 2, 1), (18, 37, 46, 1, 0)]

# casas de Bree: puerta (x, y), casillas a cada lado (L, R), fondo, plantas y alto del tejado
CASAS = [dict(id='puerta-1', x=25, y=19, L=3, R=3, fondo=5, plantas=2, hr=34, chimenea=(0.25, 0.8)),
         dict(id='puerta-2', x=29, y=19, L=0, R=2, fondo=4, plantas=1, hr=18, cartel=True),
         dict(id='puerta-3', x=16, y=15, L=1, R=3, fondo=4, plantas=1, hr=24, chimenea=(0.3,)),
         dict(id='puerta-6', x=31, y=13, L=1, R=2, fondo=3, plantas=1, hr=20, chimenea=(0.65,)),
         dict(id='puerta-7', x=18, y=26, L=3, R=2, fondo=4, plantas=1, hr=24, chimenea=(0.6,)),
         dict(id='puerta-8', x=30, y=26, L=1, R=2, fondo=4, plantas=1, hr=24, chimenea=(0.4,))]
TORRE = dict(id='puerta-4', x=44, y=4, L=0, R=1, fondo=2, alto=60)
TUMULO = dict(id='puerta-5', x=9, y=6, semi=2, fondo=3, color=(96, 84, 74))
ARCOS = [(36, 39), (40, 43)]               # arcos caídos de la cima: pilares en estas columnas de la fila 3
FILA_ARCOS = 3
TORRES_PUERTA = [(11, 18), (11, 21)]       # torres de 2 x 2 de la puerta oeste (esquina noroeste)
FAROLAS = [(21, 12), (19, 18), (22, 23), (33, 15)]
SETO_X, SETO_Y = (12, 36), (9, 29)         # columnas y filas del seto
HUECOS_SETO = {(12, 18), (12, 19), (12, 20), (12, 21), (12, 22), (36, 20), (36, 21), (22, 9), (24, 29)}
PUEBLO = (13, 10, 35, 28)                   # plaza empedrada: x0, y0, x1, y1


def _m(x, y):
    return x + BREE.ox, y + BREE.oy


# ---------------------------------------------------------------- texturas propias

def _pal(cols):
    return list(cols) + [(0, 0, 0)] * (16 - len(cols))


PAL_CASA = _pal([(0, 0, 0), (238, 230, 208), (214, 204, 180), (104, 68, 42), (72, 47, 30), (156, 148, 138),
                 (112, 104, 98), (255, 216, 124), (230, 158, 74), (70, 98, 112), (214, 78, 66), (66, 128, 62),
                 (148, 98, 54), (104, 66, 38), (238, 205, 82), (40, 32, 28)])


def _modulo(tipo):
    """Módulo de fachada de 32 x 64 téxeles (una casilla de ancho, 32 unidades de alto)."""
    W, Hh = 32, 64
    yy, xx = np.mgrid[0:Hh, 0:W]
    rng = np.random.default_rng(len(tipo) * 7 + ord(tipo[0]))
    A = np.where(rng.random((Hh, W)) < 0.12, 2, 1)
    alto = tipo.startswith('piso')
    # entramado: postes, carreras y tornapuntas
    A[(xx <= 1) | (xx >= 30)] = 3
    A[(xx == 2) | (xx == 29)] = 4
    A[yy <= 2] = 3
    A[yy == 3] = 4
    if not alto:
        A[(yy >= 30) & (yy <= 32)] = 3
        A[yy == 33] = 4
        zocalo = yy >= 56
        A[zocalo] = 5
        A[zocalo & (((xx + (yy // 4) * 5) % 9 == 0) | (yy == 56) | (yy % 4 == 3))] = 6
    else:
        A[yy >= 61] = 3
    if tipo in ('pared', 'piso'):
        # cruz de San Andrés en el panel
        y0, y1 = (6, 28) if not alto else (8, 58)
        for k in range(y0, y1):
            f = (k - y0) / (y1 - y0)
            for xc in (int(3 + f * 25), int(28 - f * 25)):
                A[k, max(3, xc):min(29, xc + 2)] = 3
    if tipo in ('ventana', 'piso_v', 'cartel'):
        wy0, wy1 = (10, 28) if not alto else (14, 40)
        A[wy0 - 2:wy1 + 2, 6:26] = 3
        vid = (yy >= wy0) & (yy < wy1) & (xx >= 8) & (xx < 24)
        A[vid] = 7
        A[vid & ((xx - 8) + (yy - wy0) > 14)] = 8
        A[vid & ((xx == 15) | (xx == 16) | (yy == (wy0 + wy1) // 2))] = 4
        A[(yy >= wy0 - 2) & (yy < wy1 + 2) & ((xx == 4) | (xx == 5) | (xx == 26) | (xx == 27))] = 9   # postigos
        if not alto:
            A[(yy >= wy1 + 2) & (yy <= wy1 + 4) & (xx >= 6) & (xx < 26)] = 13                # jardinera
            A[(yy == wy1 + 1) & (xx >= 7) & (xx < 25) & (xx % 3 != 0)] = 11
            A[(yy == wy1) & (xx >= 7) & (xx < 25) & (xx % 4 == 1)] = 10
    if tipo == 'puerta':
        top = 22
        A[top - 3:56, 5:27] = 3
        hoja = (yy >= top) & (yy < 56) & (xx >= 8) & (xx < 24)
        A[hoja] = 12
        A[hoja & (xx % 4 == 3)] = 13
        A[hoja & ((yy == top + 8) | (yy == 46))] = 13
        A[(yy >= 38) & (yy <= 39) & (xx >= 20) & (xx <= 21)] = 14
        A[(yy >= 10) & (yy <= 17) & (xx >= 11) & (xx < 21)] = 7             # montante iluminado
        A[(yy >= 10) & (yy <= 17) & (xx == 16)] = 4
        A[(yy >= 56)] = 6
    if tipo == 'cartel':
        # cartel del Poney Pisador colgado de una ménsula
        A[36:38, 2:20] = 4
        tab = (yy >= 39) & (yy <= 54) & (xx >= 4) & (xx <= 19)
        A[tab] = 15
        A[tab & (yy >= 40) & (yy <= 53) & (xx >= 5) & (xx <= 18)] = 13
        cab = [(9, 43), (10, 42), (11, 42), (12, 43), (13, 44), (14, 45), (15, 46), (8, 46), (9, 46),
               (10, 46), (11, 46), (12, 46), (13, 46), (14, 46), (9, 47), (14, 47), (9, 48), (14, 48),
               (9, 49), (14, 49), (8, 44), (8, 45)]
        for x, y in cab:
            A[y, x] = 1
    return A.astype(np.int32)


def _torre_mod(puerta):
    """Muro de piedra de la torre (32 x 64), con la puerta en arco si se pide."""
    yy, xx = np.mgrid[0:64, 0:32]
    rng = np.random.default_rng(21 if puerta else 22)
    fila = yy // 6
    des = (fila % 2) * 5
    A = np.where(((xx + des) % 10 == 0) | (yy % 6 == 0), 6, 1)
    A[(A == 1) & (rng.random((64, 32)) < 0.25)] = 2
    A[(A == 1) & (((xx + des) // 10 * 3 + fila) % 4 == 0)] = 5
    A[(A == 1) & (rng.random((64, 32)) < 0.04)] = 11                    # musgo
    if puerta:
        d = np.hypot(xx - 15.5, np.maximum(0, 34 - yy))
        A[(d <= 10) & (yy >= 22)] = 6
        A[(d <= 8.5) & (yy >= 24)] = 15
    else:
        A[(yy >= 18) & (yy <= 30) & (xx >= 14) & (xx <= 17)] = 15          # aspillera
    return A.astype(np.int32)


PAL_PIEDRA = _pal([(0, 0, 0), (164, 160, 150), (140, 136, 128), (0, 0, 0), (0, 0, 0), (186, 182, 172),
                   (98, 94, 90), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (92, 132, 72), (0, 0, 0), (0, 0, 0),
                   (0, 0, 0), (36, 32, 30)])


def _pizarra():
    yy, xx = np.mgrid[0:32, 0:32]
    pal = _pal([(0, 0, 0), (82, 98, 136), (66, 80, 114), (104, 122, 160), (48, 58, 86), (122, 140, 176)])
    fila = yy // 5
    A = np.where((((xx + (fila % 2) * 4) % 8) == 0) | (yy % 5 == 4), 4, 1)
    A[(A == 1) & (yy % 5 == 0)] = 3
    A[(A == 1) & (((xx + (fila % 2) * 4) // 8 * 5 + fila) % 3 == 0)] = 2
    A[(A == 1) & (((xx + (fila % 2) * 4) // 8 * 7 + fila * 3) % 11 == 0)] = 5
    return A.astype(np.int32), pal


def _seto():
    rng = np.random.default_rng(31)
    pal = _pal([(0, 0, 0), (36, 84, 44), (52, 116, 56), (78, 150, 70), (116, 186, 92), (26, 60, 34)])
    A = np.full((32, 32), 2)
    for _ in range(90):
        x, y = rng.integers(0, 32, 2)
        A[y, x] = 4
        A[y, (x + 1) % 32] = 3
        A[(y + 1) % 32, x] = 3
        A[(y + 2) % 32, x] = 1
        A[(y + 2) % 32, (x + 1) % 32] = 1
    A[rng.random((32, 32)) < 0.04] = 5
    return A.astype(np.int32), pal


def _piedra():
    A = _torre_mod(False)[0:32].copy()
    A[A == 15] = 1
    return A, PAL_PIEDRA


def _farol():
    """Farola de 16 x 64 (índice 0 transparente): poste de hierro y farol encendido."""
    A = np.zeros((64, 16), np.int32)
    pal = _pal([(0, 0, 0), (40, 38, 44), (70, 68, 76), (255, 222, 132), (240, 170, 70), (110, 104, 96)])
    A[18:62, 7:9] = 1
    A[18:62, 7] = 2
    A[60:64, 5:11] = 5
    A[2:4, 6:10] = 1                                     # tapa
    A[4:6, 4:12] = 1
    A[6:16, 4:12] = 1
    A[7:15, 5:11] = 3
    A[11:15, 5:11] = 4
    A[6:16, 7:9] = 1
    A[16:18, 5:11] = 1
    return A, pal


# ---------------------------------------------------------------- relieve

def relieve():
    """Altura (absoluta) del borde norte y del borde sur de cada casilla de la matriz, y qué casillas son rampa."""
    MH, MW = BREE.mh * 32, BREE.mw * 32
    hn = np.full((MH, MW), float(SUELO))
    hs = hn.copy()
    rampa = np.zeros((MH, MW), bool)
    for y0, y1, x0, x1, n in TERRAZAS:
        (a, b), (c, d) = _m(x0, max(y0, -BREE.oy)), _m(x1, y1)
        hn[b:d + 1, a:c + 1] = hs[b:d + 1, a:c + 1] = SUELO + 16 * n
    for y, x0, x1, n_n, n_s in RAMPAS:
        (a, b), (c, _) = _m(x0, y), _m(x1, y)
        hn[b, a:c + 1] = SUELO + 16 * n_n
        hs[b, a:c + 1] = SUELO + 16 * n_s
        rampa[b, a:c + 1] = True
    return hn, hs, rampa


def bdhc_bloque(hn, hs, cx, cy):
    """Archivo de alturas de un bloque: placas rectangulares (planas o rampas hacia el norte)."""
    import bdhc
    from terreno import rectangulos
    F = 4096
    s = 1 / math.sqrt(2)
    clave = [[None] * 32 for _ in range(32)]
    for ly in range(32):
        for lx in range(32):
            a, b = hn[cy * 32 + ly, cx * 32 + lx], hs[cy * 32 + ly, cx * 32 + lx]
            clave[ly][lx] = ('f', a) if a == b else ('r', ly, a, b)
    puntos, normales, constantes, placas = [], [], [], []

    def idx(lista, v):
        if v not in lista:
            lista.append(v)
        return lista.index(v)
    for k, rects in rectangulos(clave, 32, 32).items():
        for x, y, w, h in rects:
            X0, Z0 = -256 + 16 * x, -256 + 16 * y
            X1, Z1 = X0 + 16 * w, Z0 + 16 * h
            if k[0] == 'f':
                n, c = (0, F, 0), int(round(-k[1] * F))
            else:
                n, c = (0, int(round(s * F)), int(round(s * F))), int(round(-s * (k[3] + Z1) * F))
            placas.append((idx(puntos, (X0 * F, Z0 * F)), idx(puntos, (X1 * F, Z1 * F)), idx(normales, n),
                           idx(constantes, c), Z0, Z1))
    zs = sorted({p[5] for p in placas})
    franjas, acceso, prev = [], [], -256
    for z in zs:
        dentro = [i for i, p in enumerate(placas) if p[4] <= z and p[5] >= prev]
        franjas.append((z * F, len(dentro), len(acceso)))
        acceso += dentro
        prev = z
    return bdhc.escribir(dict(puntos=puntos, normales=normales, constantes=constantes,
                              placas=[p[:4] for p in placas], franjas=franjas, acceso=acceso))


# ---------------------------------------------------------------- geometría

def _luz(n):
    n = np.asarray(n, float)
    return C._col(0.45 + 0.6 * C._sombra(n / np.linalg.norm(n)))


def geo_casa(c, Y0):
    """Casa de Bree: fachada por módulos, muros laterales, hastiales, tejado de pizarra y chimeneas."""
    x0, x1, zf, zn = c['x0'], c['x1'], c['zf'], c['zn']
    plantas, hr = c['plantas'], c['hr']
    Yw = Y0 + 32 * plantas
    Yr = Yw + hr
    zr = (zf + zn) / 2
    out = []
    lf, lo, le = _luz((0, 0, 1)), _luz((-1, 0, 0)), _luz((1, 0, 0))
    for i, mod in enumerate(c['modulos']):
        xa, xb = x0 + 16 * i, x0 + 16 * (i + 1)
        out.append((mod, [(xa, Y0, zf, 0, 64, lf), (xb, Y0, zf, 32, 64, lf), (xb, Y0 + 32, zf, 32, 0, lf),
                          (xa, Y0 + 32, zf, 0, 0, lf)]))
        for p in range(1, plantas):
            m2 = 'piso_v' if i % 2 == 0 else 'piso'
            ya = Y0 + 32 * p
            out.append((m2, [(xa, ya, zf, 0, 64, lf), (xb, ya, zf, 32, 64, lf), (xb, ya + 32, zf, 32, 0, lf),
                             (xa, ya + 32, zf, 0, 0, lf)]))
    nz = int(round((zf - zn) / 16))
    for j in range(nz):
        za, zb = zn + 16 * j, zn + 16 * (j + 1)
        for p in range(plantas):
            m = 'pared' if p == 0 else 'piso'
            ya = Y0 + 32 * p
            out.append((m, [(x0, ya, za, 0, 64, lo), (x0, ya, zb, 32, 64, lo), (x0, ya + 32, zb, 32, 0, lo),
                            (x0, ya + 32, za, 0, 0, lo)]))
            out.append((m, [(x1, ya, zb, 0, 64, le), (x1, ya, za, 32, 64, le), (x1, ya + 32, za, 32, 0, le),
                            (x1, ya + 32, zb, 0, 0, le)]))
    # hastiales (revoco del piso alto, mapeado por coordenadas)
    k = 2
    for X, l, orden in ((x0, lo, (zn, zf)), (x1, le, (zf, zn))):
        za, zb = orden
        out.append(('piso', [(X, Yw, za, 0, 60, l), (X, Yw, zb, (zf - zn) * k % 64, 60, l),
                             (X, Yr, zr, (zr - zn) * k % 64, 60 - hr * k / 2, l),
                             (X, Yr, zr, (zr - zn) * k % 64, 60 - hr * k / 2, l)]))
    # tejado con alero
    o = 6
    caida = o * hr / (zf - zr)
    kt = 1.5
    largo = math.hypot(zf + o - zr, hr + caida) * kt
    cd, ct = _luz((0, zf - zr, hr)), _luz((0, zf - zr, -hr))
    u0, u1 = (x0 - o) * kt, (x1 + o) * kt
    out.append(('pizarra', [(x0 - o, Yw - caida, zf + o, u0, largo, cd), (x1 + o, Yw - caida, zf + o, u1, largo, cd),
                            (x1 + o, Yr, zr, u1, 0, cd), (x0 - o, Yr, zr, u0, 0, cd)]))
    out.append(('pizarra', [(x1 + o, Yw - caida, zn - o, u0, largo, ct), (x0 - o, Yw - caida, zn - o, u1, largo, ct),
                            (x0 - o, Yr, zr, u1, 0, ct), (x1 + o, Yr, zr, u0, 0, ct)]))
    for f in c.get('chimenea', ()):
        cx = x0 + (x1 - x0) * f
        out += caja(cx - 6, cx + 6, zr - 2, zr + 8, Yr - 8, Yr + 14, 'piedra')
    return out


def caja(xa, xb, za, zb, ya, yb, mat, k=2, arriba=True):
    """Caja con cara sur, este, oeste y tapa (lo que ve la cámara)."""
    lf, lo, le, lt = _luz((0, 0, 1)), _luz((-1, 0, 0)), _luz((1, 0, 0)), _luz((0, 1, 0))
    h, w, d = (yb - ya) * k, (xb - xa) * k, (zb - za) * k
    out = [(mat, [(xa, ya, zb, 0, h, lf), (xb, ya, zb, w, h, lf), (xb, yb, zb, w, 0, lf), (xa, yb, zb, 0, 0, lf)]),
           (mat, [(xa, ya, za, 0, h, lo), (xa, ya, zb, d, h, lo), (xa, yb, zb, d, 0, lo), (xa, yb, za, 0, 0, lo)]),
           (mat, [(xb, ya, zb, 0, h, le), (xb, ya, za, d, h, le), (xb, yb, za, d, 0, le), (xb, yb, zb, 0, 0, le)])]
    if arriba:
        out.append((mat, [(xa, yb, zb, 0, d, lt), (xb, yb, zb, w, d, lt), (xb, yb, za, w, 0, lt),
                          (xa, yb, za, 0, 0, lt)]))
    return out


def geo_torre(t, Y0):
    """Torre en ruinas de la cima: muros de piedra con la puerta en arco y almenas rotas."""
    x0, x1, zf, zn, alto = t['x0'], t['x1'], t['zf'], t['zn'], t['alto']
    out = []
    lf, lo, le, lt = _luz((0, 0, 1)), _luz((-1, 0, 0)), _luz((1, 0, 0)), _luz((0, 1, 0))
    n = int((x1 - x0) // 16)
    for i in range(n):
        xa, xb = x0 + 16 * i, x0 + 16 * (i + 1)
        for p in range(int(alto // 32) + 1):
            ya, yb = Y0 + 32 * p, min(Y0 + alto, Y0 + 32 * (p + 1))
            if yb <= ya:
                continue
            m = 'torre_p' if (p == 0 and xa <= t['puerta_x'] < xb) else 'torre'
            v = 64 * (yb - ya) / 32
            out.append((m, [(xa, ya, zf, 0, 64, lf), (xb, ya, zf, 32, 64, lf), (xb, yb, zf, 32, 64 - v, lf),
                            (xa, yb, zf, 0, 64 - v, lf)]))
    out += caja(x0, x1, zn, zf, Y0, Y0 + alto, 'piedra', arriba=True)[1:]
    # almenas (la de la esquina este caída)
    for i, xa in enumerate(np.arange(x0, x1, 8)):
        if i % 2 == 0 and i < (x1 - x0) // 8 - 1:
            out += caja(xa, xa + 6, zf - 6, zf, Y0 + alto, Y0 + alto + 7, 'piedra')
    return out


def geo_arco(xa, xb, z, Y0):
    """Arco caído: dos pilares y el dintel."""
    out = caja(xa - 5, xa + 5, z - 8, z, Y0, Y0 + 38, 'piedra')
    out += caja(xb - 5, xb + 5, z - 8, z, Y0, Y0 + 30, 'piedra')
    out += caja(xa - 5, (xa + xb) / 2 + 4, z - 8, z, Y0 + 38, Y0 + 46, 'piedra')
    return out


def geo_farola(x, y, Y0):
    cx, zs = 16 * x + 8, 16 * y + 12
    b = (31, 31, 31)
    alto, atras, w = 44, 44 * 40.8 / 49.3, 6
    return [('farol', [(cx - w, Y0, zs, 0, 64, b), (cx + w, Y0, zs, 16, 64, b),
                       (cx + w, Y0 + alto, zs - atras, 16, 0, b), (cx - w, Y0 + alto, zs - atras, 0, 0, b)])]


def _desplaza(lista, dy):
    return [(m, [(X, Y + dy, Z, s, t, c) for X, Y, Z, s, t, c in q]) for m, q in lista]


# ---------------------------------------------------------------- modelo

def trazado():
    """Trazado de Bree (comarca.trazado con el arroyo, las huellas de las casas y la salida oeste)."""
    d = BREE.datos()
    agua = [p for p in d['fx']['agua'] if p[1] >= 23 and p[0] >= 37] + AGUA_EXTRA
    # huellas de las casas, la torre y el túmulo: todo bloqueado salvo la puerta
    extra = [(e['x'], e['y'], P_SALIDA_OESTE) for e in d['eventos'] if e['id'] == 'a-hobbiton']
    huellas = []
    for c in CASAS + [TORRE]:
        for y in range(c['y'] - c['fondo'] + 1, c['y'] + 1):
            for x in range(c['x'] - c['L'], c['x'] + c['R'] + 1):
                if (x, y) != (c['x'], c['y']):
                    huellas.append((x, y, H.P_BLOQUEO))
    return C.trazado(BREE, agua_arte=agua, especiales=huellas + extra)


def construir(rom):
    from scipy import ndimage
    J = C.Johto(rom)
    esc = BREE
    t = trazado()
    clase = t['clase']
    MH, MW = clase.shape
    hn, hs, rampa = relieve()
    ocupado = np.zeros(clase.shape, bool)
    casas = []
    for c in CASAS:
        c = dict(c)
        mx, my = _m(c['x'], c['y'])
        ocupado[my - c['fondo'] + 1:my + 1, mx - c['L']:mx + c['R'] + 1] = True
        c.update(x0=16 * (mx - c['L']), x1=16 * (mx + c['R'] + 1), zf=16 * (my + 1), zn=16 * (my + 1 - c['fondo']),
                 cx=16 * mx + 8, mx=mx, my=my)
        mods = []
        for i in range(c['L'] + c['R'] + 1):
            dx = i - c['L']
            if dx == 0:
                mods.append('puerta')
            elif c.get('cartel') and dx == 1:
                mods.append('cartel')
            else:
                mods.append('ventana' if (dx % 2 == 1 or abs(dx) == 1) else 'pared')
        c['modulos'] = mods
        casas.append(c)
    torre = dict(TORRE)
    mx, my = _m(torre['x'], torre['y'])
    ocupado[my - torre['fondo'] + 1:my + 1, mx - torre['L']:mx + torre['R'] + 1] = True
    torre.update(x0=16 * (mx - torre['L']), x1=16 * (mx + torre['R'] + 1), zf=16 * (my + 1),
                 zn=16 * (my + 1 - torre['fondo']), puerta_x=16 * mx + 8, mx=mx, my=my)
    tu = dict(TUMULO)
    mx, my = _m(tu['x'], tu['y'])
    tu.update(tipo='smial', x=mx, y=my, cx=16 * mx + 8, zf=16 * (my + 1), rx=16 * tu['semi'] + 6,
              rz=16 * tu['fondo'] * 0.6, alto=24 + 4 * tu['fondo'] + 2 * tu['semi'])
    ocupado[my - tu['fondo'] + 1:my + 1, mx - tu['semi']:mx + tu['semi'] + 1] = True
    # seto, torres de la puerta, arcos y farolas
    seto = np.zeros(clase.shape, bool)
    x0, y0, x1, y1 = SETO_X[0], SETO_Y[0], SETO_X[1], SETO_Y[1]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x in SETO_X or y in SETO_Y) and (x, y) not in HUECOS_SETO:
                mx, my = _m(x, y)
                if clase[my, mx] != C.LIBRE:
                    seto[my, mx] = True
    ocupado |= seto
    torres = []
    for x, y in TORRES_PUERTA:
        mx, my = _m(x, y)
        ocupado[my:my + 2, mx:mx + 2] = True
        torres.append((mx, my))
    for xa, xb in ARCOS:
        for x in range(xa, xb + 1):
            mx, my = _m(x, FILA_ARCOS)
            ocupado[my, mx] = True
    farolas = []
    for x, y in FAROLAS:
        mx, my = _m(x, y)
        if clase[my, mx] != C.LIBRE:
            ocupado[my, mx] = True
            farolas.append((mx, my))
    ocupado |= rampa & (clase != C.LIBRE)
    clase[ocupado & (clase == C.VEG)] = C.CASA
    bajo = np.zeros(clase.shape, bool)
    for c in casas:
        bajo[c['my'] + 1:c['my'] + 5, c['mx'] - c['L'] - 1:c['mx'] + c['R'] + 2] = True
        bajo[c['my'] - c['fondo'] - 2:c['my'] + 1, c['mx'] - c['L'] - 1:c['mx'] + c['R'] + 2] = True
    bajo[tu['y'] + 1:tu['y'] + 3, tu['x'] - 3:tu['x'] + 4] = True
    # en la colina, los árboles solo en terrazas (2 x 2 casillas al mismo nivel)
    # fuera del pueblo lo oscuro del arte es bosque (sombras, troncos, rocas), no huerto
    arte = C.arte_clases(t)
    (px0, py0), (px1, py1) = _m(PUEBLO[0], PUEBLO[1]), _m(PUEBLO[2], PUEBLO[3])
    fuera = np.ones(arte.shape, bool)
    fuera[py0:py1 + 1, px0:px1 + 1] = False
    arte[fuera & (arte == 'd')] = 'T'
    v = C.vegetacion(t, ocupado, bajo, fiesta=None, arte=arte)
    colina = (hn > SUELO) | (hs > SUELO)
    arboles = [(x, y, e) for x, y, e in v['arboles']
               if len({(hn[yy, xx], hs[yy, xx]) for yy in range(y, y + 2) for xx in range(x, x + 2)}) == 1]
    arbustos = [(x, y) for x, y in v['arbustos'] if not rampa[y, x]]
    huerto = v['huerto'] & ~colina
    flores = [f for f in v['flores'] if not rampa[f[1], f[0]]]
    vallas = [f for f in v['vallas'] if not colina[f[1], f[0]] and not seto[f[1], f[0]]]
    casas_suelo = [dict(tipo='casa', x0=c['x0'], x1=c['x1'], zn=c['zn'], zf=c['zf']) for c in casas]
    casas_suelo.append(dict(tipo='casa', x0=torre['x0'], x1=torre['x1'], zn=torre['zn'], zf=torre['zf']))
    casas_suelo.append(tu)
    img = C.suelo(J, t, [], casas_suelo, huerto)
    # plaza empedrada dentro del seto
    yy, xx = np.mgrid[0:MH * 16, 0:MW * 16]
    camino = ndimage.gaussian_filter(np.kron(clase == C.LIBRE, np.ones((16, 16), bool)).astype(np.float32),
                                     4.0) > 0.5
    dist = ndimage.distance_transform_edt(camino)
    (px0, py0), (px1, py1) = _m(PUEBLO[0], PUEBLO[1]), _m(PUEBLO[2] + 1, PUEBLO[3] + 1)
    plaza = camino & (dist > 5.5) & (xx >= 16 * px0) & (xx < 16 * px1) & (yy >= 16 * py0) & (yy < 16 * py1)
    adoq = J.rgb('roadkk_01', 'roadkk_01_pl')
    img[plaza] = adoq[yy[plaza] % 32, xx[plaza] % 32]
    tipo, unicas = C.casillas(img, J)
    # las casillas de rampa no usan el suelo (son roca o escalera)
    tipo = tipo.copy()
    for y, x in zip(*np.where(rampa)):
        tipo[y, x] = 'rampa'
    usadas = sorted({k for k in tipo.ravel() if not isinstance(k, str)})
    remap = {k: i for i, k in enumerate(usadas)}
    for y in range(MH):
        for x in range(MW):
            if not isinstance(tipo[y, x], str):
                tipo[y, x] = remap[tipo[y, x]]
    unicas = [unicas[k] for k in usadas]
    texturas, paletas, sitio = C.atlas(unicas, pref='ca')
    for tn, pn in (('grass01gs', 'grass01'), ('road01', 'road01'), ('pond_on', 'pond_on'),
                   ('tree01gs', 'tree01'), ('etc_a', 'etc_a_pl'), ('fence_b', 'fence_b_pl'),
                   ('flower01', 'flower01'), ('flower02', 'flower02'), ('wall01_d', 'wall01_d'),
                   ('slope', 'slope_pl')):
        tx, pl = J.copia(tn, pn)
        texturas.append(tx)
        paletas.append(pl)
    M = {
        'g': ('grass01', C.MAT_REP, 'grass01gs', 'grass01', 32, 32, True),
        'r': ('road01', C.MAT_REP, 'road01', 'road01', 32, 32, True),
        'w': ('pond_on', C.MAT_REP, 'pond_on', 'pond_on', 32, 32, True),
        'arbol': ('tree01', C.MAT_OBJ, 'tree01gs', 'tree01', 64, 64, 'c'),
        'arbusto': ('etc_a', C.MAT_OBJ, 'etc_a', 'etc_a_pl', 32, 32, 'c'),
        'valla': ('fence_b', C.MAT_REP, 'fence_b', 'fence_b_pl', 32, 32, 'c'),
        'flor1': ('flower01', C.MAT_REP, 'flower01', 'flower01', 16, 16, 'c'),
        'flor2': ('flower02', C.MAT_REP, 'flower02', 'flower02', 16, 16, 'c'),
        'roca': ('wall01_d', C.MAT_REP, 'wall01_d', 'wall01_d', 32, 32, 'c'),
        'escalon': ('slope', C.MAT_REP, 'slope', 'slope_pl', 32, 32, 'c'),
    }

    def nueva(nombre, A, pal, rep, c0=0):
        texturas.append((nombre, 3, A.shape[1], A.shape[0], c0, H._indices_4bpp(A)))
        paletas.append((nombre + '_pl', H._paleta_bytes(H._a555(np.array(pal)))))
        M[nombre] = (nombre, rep, nombre, nombre + '_pl', A.shape[1], A.shape[0], 'c')
    for mod in ('pared', 'ventana', 'puerta', 'piso', 'piso_v', 'cartel'):
        nueva(mod, _modulo(mod), PAL_CASA, C.MAT_OBJ)
    nueva('torre', _torre_mod(False), PAL_PIEDRA, C.MAT_REP)
    nueva('torre_p', _torre_mod(True), PAL_PIEDRA, C.MAT_OBJ)
    for nombre, fn in (('pizarra', _pizarra), ('seto', _seto), ('piedra', _piedra)):
        A, pal = fn()
        nueva(nombre, A, pal, C.MAT_REP)
    A, pal = _farol()
    nueva('farol', A, pal, C.MAT_OBJ, c0=1)
    A, pal = C.loma()
    nueva('loma', A, pal, C.MAT_REP)
    A, pal = C.fachada(tu['color'])
    nueva('tumulo', A, pal, C.MAT_OBJ)
    for tx in texturas:
        if tx[0].startswith('ca'):
            M[tx[0]] = (tx[0], C.MAT_OBJ, tx[0], tx[0] + '_pl', tx[2], tx[3], True)
    # objetos por bloque
    objetos = {}

    def poner(xa, za, lista):
        objetos.setdefault((int(xa // 512), int(za // 512)), []).extend(lista)

    def Y(x, y):
        return float(hn[y, x])
    for x, y, e in arboles:
        poner(16 * (x + e), 16 * (y + 2 * e) - 1, _desplaza(C.geo_arbol(x, y, 'arbol', e), Y(x, y) - SUELO))
    for x, y in arbustos:
        poner(16 * x + 8, 16 * y + 8, _desplaza(C.geo_arbusto(x, y, 'arbusto'), Y(x, y) - SUELO))
    for x, y, k in flores:
        poner(16 * x + 8, 16 * y + 8, _desplaza(C.geo_flor(x, y, 'flor%d' % k), Y(x, y) - SUELO))
    for x, y, lado in vallas:
        poner(16 * x + 8, 16 * y + 8, C.geo_valla(x, y, lado, 'valla'))
    for c in casas:
        poner(c['cx'], c['zf'] - 1, geo_casa(c, SUELO))
    poner(torre['puerta_x'], torre['zf'] - 1, geo_torre(torre, Y(torre['mx'], torre['my'])))
    poner(tu['cx'], tu['zf'] - 1, C.geo_smial(tu, 'loma', 'tumulo'))
    for xa, xb in ARCOS:
        (ma, my), (mb, _) = _m(xa, FILA_ARCOS), _m(xb, FILA_ARCOS)
        poner(16 * ma + 8, 16 * (my + 1) - 1, geo_arco(16 * ma + 8, 16 * mb + 8, 16 * (my + 1) - 2, Y(ma, my)))
    for mx, my in torres:
        q = caja(16 * mx, 16 * (mx + 2), 16 * my + 2, 16 * (my + 2), SUELO, SUELO + 44, 'piedra')
        q += caja(16 * mx - 2, 16 * (mx + 2) + 2, 16 * my, 16 * (my + 2) + 2, SUELO + 44, SUELO + 50, 'piedra')
        poner(16 * mx + 16, 16 * (my + 2) - 1, q)
    for mx, my in farolas:
        poner(16 * mx + 8, 16 * my + 8, geo_farola(mx, my, SUELO))
    # seto: cajas de una casilla (cara sur y laterales solo hacia fuera del seto)
    for y, x in zip(*np.where(seto)):
        q = caja(16 * x, 16 * x + 16, 16 * y + 1, 16 * y + 15, SUELO, SUELO + 20, 'seto', k=2)
        lados = [q[0] if not seto[y + 1, x] else None, q[1] if not seto[y, x - 1] else None,
                 q[2] if not seto[y, x + 1] else None, q[3]]
        poner(16 * x + 8, 16 * y + 8, [l for l in lados if l])
    # relieve: caras de roca entre casillas a distinta altura y rampas (roca o escalera)
    for y in range(MH):
        for x in range(MW):
            X0, X1, Zn, Zs = 16 * x, 16 * x + 16, 16 * y, 16 * y + 16
            lista = []
            if rampa[y, x]:
                mat = 'escalon' if clase[y, x] == C.LIBRE else 'roca'
                l = _luz((0, 1, 1))
                v0, v1 = (0, 24) if mat == 'escalon' else (0, 16)
                lista.append((mat, [(X0, hs[y, x], Zs, 8 if mat == 'escalon' else 16 * x % 32, v1, l),
                                    (X1, hs[y, x], Zs, 24 if mat == 'escalon' else 16 * x % 32 + 16, v1, l),
                                    (X1, hn[y, x], Zn, 24 if mat == 'escalon' else 16 * x % 32 + 16, v0, l),
                                    (X0, hn[y, x], Zn, 8 if mat == 'escalon' else 16 * x % 32, v0, l)]))
            if y + 1 < MH and hs[y, x] > hn[y + 1, x]:
                a, b = hn[y + 1, x], hs[y, x]
                l = _luz((0, 0, 1))
                lista.append(('roca', [(X0, a, Zs, 0, b - a, l), (X1, a, Zs, 16, b - a, l),
                                       (X1, b, Zs, 16, 0, l), (X0, b, Zs, 0, 0, l)]))
            for dx, Xc, l in ((1, X1, _luz((1, 0, 0))), (-1, X0, _luz((-1, 0, 0)))):
                if not 0 <= x + dx < MW:
                    continue
                an, as_ = hn[y, x], hs[y, x]
                bn, bs = hn[y, x + dx], hs[y, x + dx]
                if an <= bn and as_ <= bs:
                    continue
                tn, ts = max(an, bn), max(as_, bs)
                if dx == 1:   # cara este: de sur a norte vista desde el este
                    q = [(Xc, bs, Zs, 0, ts - bs, l), (Xc, bn, Zn, 16, tn - bn, l), (Xc, tn, Zn, 16, 0, l),
                         (Xc, ts, Zs, 0, 0, l)]
                else:
                    q = [(Xc, bn, Zn, 0, tn - bn, l), (Xc, bs, Zs, 16, ts - bs, l), (Xc, ts, Zs, 16, 0, l),
                         (Xc, tn, Zn, 0, 0, l)]
                lista.append(('roca', q))
            if lista:
                poner(X0 + 8, Zn + 8, lista)
    modelos = []
    for cy in range(esc.mh):
        for cx in range(esc.mw):
            grupos = {}
            OX, OZ = cx * 512 + 256, cy * 512 + 256
            sub = tipo[cy * 32:(cy + 1) * 32, cx * 32:(cx + 1) * 32]
            for y in range(32):
                x = 0
                while x < 32:
                    k = sub[y][x]
                    gy = cy * 32 + y
                    h = hn[gy, cx * 32 + x]
                    if not isinstance(k, str) or k == 'rampa':
                        x += 1
                        continue
                    x1 = x
                    while x1 < 32 and sub[y][x1] == k and hn[gy, cx * 32 + x1] == h:
                        x1 += 1
                    Zn, Zs = -256 + 16 * y, -256 + 16 * (y + 1)
                    tn, ts = (16 * y) % 32, (16 * y) % 32 + 16
                    tira = []
                    for i in range(x, x1 + 1):
                        X = -256 + 16 * i
                        tira += [(X, h, Zn, 16 * i, tn), (X, h, Zs, 16 * i, ts)]
                    grupos.setdefault(k, []).append(('tira', tira))
                    x = x1
            for y in range(32):
                for x in range(32):
                    k = sub[y][x]
                    if isinstance(k, str):
                        continue
                    h = hn[cy * 32 + y, cx * 32 + x]
                    nombre, u0, v0, AW, AH = sitio[k]
                    X0, Z0 = -256 + 16 * x, -256 + 16 * y
                    grupos.setdefault(nombre, []).append(
                        [(X0, h, Z0 + 16, u0, v0 + 16), (X0 + 16, h, Z0 + 16, u0 + 16, v0 + 16),
                         (X0 + 16, h, Z0, u0 + 16, v0), (X0, h, Z0, u0, v0)])
            for mat, q in objetos.get((cx, cy), []):
                grupos.setdefault(mat, []).append([(X - OX, Yv, Z - OZ, s, tt, c) for X, Yv, Z, s, tt, c in q])
            orden = sorted(grupos, key=lambda k: (M[k][6] is not True, k))
            modelos.append(modelo_quads([M[k][:7] + (grupos[k],) for k in orden], 'bree%d%d' % (cx, cy),
                                        corto=True))
    bdhcs = [bdhc_bloque(hn, hs, cx, cy) for cy in range(esc.mh) for cx in range(esc.mw)]
    info = dict(casillas_unicas=len(unicas), arboles=len(arboles), casas=len(casas),
                bytes_texturas=sum(len(x[5]) for x in texturas))
    return dict(texturas=texturas, paletas=paletas, modelos=modelos, bdhc=bdhcs, info=info, suelo=img,
                trazado=t, perm=t['perm'])


# ---------------------------------------------------------------- ROM

def interior(n):
    return H.Escena('bree-amon-sul-interior-%d' % n, nat=1, ox=0, oy=0, mw=1, mh=1, pref='i', espejo=False,
                    suelo=0)


def _bloques_bdhc(esc, modelos, perm, bdhcs):
    from terreno import permisos, archivo_mapa
    out = []
    for k, mdl in enumerate(modelos):
        cy, cx = divmod(k, esc.mw)
        pr = permisos([list(row[cx * 32:(cx + 1) * 32]) for row in perm[cy * 32:(cy + 1) * 32]])
        out.append(archivo_mapa(pr, b'', mdl, bdhcs[k], struct.pack('<HH', 0x1234, 0)))
    return out


def aplicar(rom, id_ed=None):
    """Bree (cabecera 67) y sus interiores; la salida este de Hobbiton lleva aquí (warp 8)."""
    from btx import crear
    import interiores as I
    cab = H.Cabeceras(rom)
    if id_ed is None:
        bt, cf = H._narc(rom, 'a/0/7/0'), H._narc(rom, 'a/0/4/3')
        id_ed = len(bt.files)
        bt.files.append(crear([], []))
        cf.files.append(struct.pack('<H', 0))
        rom.setFileByName('a/0/7/0', bt.save())
        rom.setFileByName('a/0/4/3', cf.save())
    ev = H._narc(rom, 'a/0/3/2')
    d = BREE.datos()
    pos = {e['id']: (e['x'], e['y']) for e in d['eventos']}
    r = construir(rom)
    # mapa exterior: tileset, área, bloques (con su relieve) y matriz
    ts = H._narc(rom, 'a/0/4/4')
    id_tex = len(ts.files)
    ts.files.append(crear(r['texturas'], r['paletas']))
    rom.setFileByName('a/0/4/4', ts.save())
    ar = H._narc(rom, 'a/0/4/2')
    area = bytearray(ar.files[2])
    struct.pack_into('<HHH', area, 0, id_ed, id_tex, 0xFFFF)
    id_area = len(ar.files)
    ar.files.append(bytes(area))
    rom.setFileByName('a/0/4/2', ar.save())
    lm = H._narc(rom, 'a/0/6/5')
    primero = len(lm.files)
    lm.files += _bloques_bdhc(BREE, r['modelos'], r['perm'].tolist(), r['bdhc'])
    rom.setFileByName('a/0/6/5', lm.save())
    mx = H._narc(rom, 'a/0/4/1')
    id_mx = len(mx.files)
    mx.files.append(H.matriz('bree', BREE.mw, BREE.mh, list(range(primero, primero + 4)), CAB_BREE))
    rom.setFileByName('a/0/4/1', mx.save())
    warps = [(BREE.ox + pos[p][0], BREE.oy + pos[p][1], c, 0) for p, c, _n in PUERTAS]
    x, y = pos['a-hobbiton']
    from hobbiton import WARP_ESTE
    warps.append((BREE.ox + x, BREE.oy + y, H.CAB_HOBBITON, WARP_ESTE))
    ev.files[cab.leer(CAB_BREE)['eventos']] = H.archivo_eventos(warps=warps)
    cab.poner(CAB_BREE, id_area, id_mx)
    interiores = {}
    for k, (p, c, n) in enumerate(PUERTAS):
        esc = interior(n)
        di = esc.datos()
        salida = [e for e in di['eventos'] if e.get('t') == 'salida'][0]
        cab.copiar(c, H.CAB_PLANTILLA)
        cab.data[H.TABLA_CAB + 24 * c + 18] = MAPSEC_BREE
        if I.tiene(esc):           # interior hecho con el kit de muebles 3D
            dd = I.construir(esc)
            ri = H._mapa(rom, esc, dd, I.permisos(esc, salida, dd), 25, id_ed, c, False)
        else:
            ri = H._mapa(rom, esc, H.construir(esc),
                         H.rejilla_permisos(esc, [(salida['x'], salida['y'], H.P_SALIDA_SUR)]), 25, id_ed, c, False)
        ev.files[cab.leer(c)['eventos']] = H.archivo_eventos(
            warps=[(esc.ox + salida['x'], esc.oy + salida['y'], CAB_BREE, k)])
        cab.poner(c, ri['area'], ri['matriz'])
        interiores[p] = dict(cabecera=c, arte=n, texturas=ri['texturas'])
    rom.setFileByName('a/0/3/2', ev.save())
    cab.guardar()
    H.nombre_lugar(rom, MAPSEC_BREE, 'Bree')
    return dict(bree=dict(tileset=id_tex, area=id_area, matriz=id_mx, mapas=(primero, primero + 3), **r['info']),
                interiores=interiores)
