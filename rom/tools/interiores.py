"""Interiores hechos con piezas del motor, como los de HGSS: nada de la imagen del arte va al juego.

Cada interior es un modelo 3D del bloque de mapa:
- suelo de tablas (o losas) en mosaico, con su textura repetida;
- pared del fondo y paredes laterales verticales, con módulos por casilla (paneles, faroles, ventanas,
  escudo) y su remate oscuro, y un murete delantero con el hueco de la puerta;
- muebles como objetos 3D sueltos: mesas con patas, taburetes, barriles, mostrador, estanterías, chimenea
  con su hogar, escalera, camas, arcones, cajas, aparadores; velas y plantas como figuras de cara a la cámara.
Los muebles bloquean sus casillas (permisos del bloque) y tapan al personaje por profundidad, como en el juego.

La disposición de cada interior (DISPOSICION) se sacó a mano del arte de referencia: el arte solo indica dónde va
cada cosa; texturas y formas son del kit.
"""
import math

import numpy as np

import hobbiton as H
import comarca as C
from terreno import modelo_quads

ALTO_PARED = 48                    # unidades del mundo (3 casillas)
K = 2                              # téxeles por unidad en las texturas de detalle


# ---------------------------------------------------------------- paletas y utilidades

def _pal(cols):
    return list(cols) + [(0, 0, 0)] * (16 - len(cols))


def _ruido(forma, semilla):
    return np.random.default_rng(semilla).random(forma)


def _veta(h, w, semilla, n_fil=8, prob=0.18):
    """Vetas horizontales coherentes: por fila de tabla, trazos de largo variable."""
    rng = np.random.default_rng(semilla)
    m = np.zeros((h, w), np.int32)
    for y in range(h):
        x = int(rng.integers(0, w))
        while x < w + 8:
            largo = int(rng.integers(3, 9))
            tono = int(rng.choice([1, 2], p=[0.55, 0.45])) if rng.random() < prob * 3 else 0
            for i in range(largo):
                m[y, (x + i) % w] = tono
            x += largo + int(rng.integers(1, 6))
    return m


# madera cálida (suelo, muebles)
PAL_MADERA = _pal([(0, 0, 0), (58, 34, 18), (122, 76, 40), (140, 90, 48), (156, 102, 56), (176, 120, 68),
                   (196, 140, 84), (98, 60, 30), (214, 164, 104), (80, 48, 24), (40, 24, 14), (232, 196, 120),
                   (250, 226, 150), (110, 110, 104), (150, 146, 136), (70, 70, 66)])


def tablas():
    """Suelo de tablas: 32 x 32 téxeles = 2 x 2 casillas (1 téxel por unidad), tablas de 8 de ancho."""
    A = np.zeros((32, 32), np.int32)
    veta = _veta(32, 32, 11)
    base = [3, 4, 3, 5]
    for f in range(4):
        y0 = f * 8
        A[y0:y0 + 8] = base[f]
        sub = veta[y0:y0 + 8]
        A[y0:y0 + 8][sub == 1] = base[f] + 1
        A[y0:y0 + 8][sub == 2] = base[f] - 1
        A[y0] = 7                                   # junta entre tablas
        A[y0 + 1] = np.where(np.arange(32) % 2 == 0, base[f] + 1, A[y0 + 1])   # canto iluminado
        j = (f * 13 + 5) % 32                       # testa de la tabla
        A[y0 + 1:y0 + 8, j] = 7
        A[y0 + 4, (j + 3) % 32] = 9                 # clavo
    return A, PAL_MADERA


def madera():
    """Madera de muebles, vetas verticales (32 x 32, se repite)."""
    v = _veta(32, 32, 5).T
    A = np.full((32, 32), 4)
    A[v == 1] = 5
    A[v == 2] = 2
    A[:, ::8] = 7
    return A, PAL_MADERA


def tablero():
    """Tapa de mesa: tablas claras a lo largo (32 x 32, se repite)."""
    v = _veta(32, 32, 9)
    A = np.full((32, 32), 6)
    A[v == 1] = 8
    A[v == 2] = 5
    A[::8] = 4
    return A, PAL_MADERA


PAL_PARED = _pal([(0, 0, 0), (34, 20, 12), (72, 44, 24), (92, 58, 32), (110, 70, 38), (128, 84, 46),
                  (150, 102, 58), (52, 32, 18), (236, 206, 140), (255, 236, 170), (200, 140, 60),
                  (226, 214, 188), (200, 186, 158), (172, 158, 132), (120, 120, 112), (84, 84, 80)])


def modulo_pared(tipo):
    """Módulo de pared de una casilla: 32 x 128 téxeles; se usan las 96 filas de abajo (48 unidades)."""
    W, Hh = 32, 128
    yy, xx = np.mgrid[0:Hh, 0:W]
    A = np.zeros((Hh, W), np.int32)
    y0 = Hh - ALTO_PARED * K                        # primera fila usada (32)
    rng = np.random.default_rng(len(tipo) * 31)
    if tipo.startswith('piedra'):
        A[:] = 14
        fila = (yy - y0) // 12
        jun = ((yy - y0) % 12 == 0) | (((xx + 9 * fila) % 20) == 0)
        A[jun] = 15
        A[(rng.random((Hh, W)) < 0.12) & ~jun] = 13
    elif tipo.startswith('yeso'):
        # smial: revoco claro con zócalo de madera
        A[:] = 11
        A[rng.random((Hh, W)) < 0.15] = 12
        A[rng.random((Hh, W)) < 0.04] = 13
        A[yy >= Hh - 22] = 4
        A[(yy >= Hh - 22) & (xx % 8 == 0)] = 3
        A[yy == Hh - 22] = 6
        A[yy == Hh - 23] = 2
    else:
        # entablado vertical oscuro con viga arriba y rodapié
        v = _veta(W, Hh, 3).T
        A[:] = 4
        A[v == 1] = 5
        A[v == 2] = 3
        A[:, ::8] = 2
        A[:, 1::8] = 6
    # viga superior y rodapié
    A[y0:y0 + 8] = 2
    A[y0 + 6:y0 + 8] = 1
    A[y0:y0 + 2] = 3
    A[Hh - 4:] = 2
    A[Hh - 4] = 1
    if tipo.endswith('farol'):
        # farol de pared encendido con su halo
        cx, cy = 16, y0 + 40
        halo = (xx - cx) ** 2 + ((yy - cy) * 0.8) ** 2
        A[(halo < 220) & (A != 1) & (A != 2)] = 6
        A[(halo < 120) & (A != 1) & (A != 2)] = 10
        A[cy - 12:cy - 9, 14:18] = 1                    # gancho
        A[cy - 9:cy - 7, 11:21] = 1                     # sombrerete
        A[cy - 7:cy + 6, 12:20] = 9
        A[cy - 7:cy + 6, 12] = 1
        A[cy - 7:cy + 6, 19] = 1
        A[cy - 3:cy + 3, 14:18] = 8
        A[cy + 6:cy + 8, 11:21] = 1
    if tipo.endswith('ventana'):
        wy0, wy1 = y0 + 20, y0 + 64
        A[wy0 - 3:wy1 + 3, 3:29] = 1
        vid = (yy >= wy0) & (yy < wy1) & (xx >= 6) & (xx < 26)
        A[vid] = 9
        A[vid & ((xx - 6) + (yy - wy0) // 2 > 12)] = 8
        A[vid & ((xx == 15) | (xx == 16) | (yy == (wy0 + wy1) // 2))] = 2
        A[wy1 + 3:wy1 + 6, 2:30] = 6                    # alféizar
    if tipo.endswith('escudo'):
        # escudo del Poney: blasón con el caballo blanco sobre rojo
        cx, cy = 16, y0 + 34
        esc = (np.abs(xx - cx) <= 11) & (yy >= cy - 14) & (yy <= cy + 8 + (11 - np.abs(xx - cx)) // 2)
        A[esc] = 1
        dentro = (np.abs(xx - cx) <= 9) & (yy >= cy - 12) & (yy <= cy + 6 + (9 - np.abs(xx - cx)) // 2)
        A[dentro] = 7
        A[dentro & ((xx + yy) % 2 == 0)] = 1
        caballo = [(-5, 0), (-4, 0), (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-4, -1), (-3, -1),
                   (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (3, -1), (3, -2), (4, -2), (4, -3), (5, -3),
                   (4, -4), (5, -4), (3, -4), (-4, 1), (-4, 2), (-4, 3), (-1, 1), (-1, 2), (-1, 3), (1, 1),
                   (1, 2), (1, 3), (2, 1), (2, 2), (2, 3), (-5, -1), (-6, -2), (-6, -1)]
        for dx, dy in caballo:
            A[cy + dy, cx + dx] = 11
    return A


PAL_PIEDRA = _pal([(0, 0, 0), (30, 28, 26), (92, 88, 82), (116, 112, 104), (140, 136, 126), (164, 160, 148),
                   (70, 66, 60), (64, 92, 52), (90, 124, 66), (255, 236, 150), (250, 180, 70), (220, 100, 40),
                   (150, 46, 26), (40, 22, 16), (190, 186, 176), (52, 50, 46)])


def piedra():
    """Sillares (32 x 32, se repite): chimeneas, muros de la torre."""
    yy, xx = np.mgrid[0:32, 0:32]
    A = np.full((32, 32), 4)
    rng = np.random.default_rng(2)
    A[rng.random((32, 32)) < 0.25] = 3
    A[rng.random((32, 32)) < 0.1] = 5
    fila = yy // 8
    jun = (yy % 8 == 0) | (((xx + 11 * fila) % 16) == 0)
    A[jun] = 15
    A[(yy % 8 == 1) & ~jun] = 14
    A[(rng.random((32, 32)) < 0.04) & ~jun] = 8                 # musgo
    return A, PAL_PIEDRA


def hogar():
    """Boca de la chimenea con el fuego (64 x 64 téxeles = 32 x 32 unidades), sobre la piedra."""
    A, _ = piedra()
    A = np.tile(A, (2, 2))
    yy, xx = np.mgrid[0:64, 0:64]
    boca = (np.abs(xx - 32) <= 22) & (yy >= 22) & ((yy >= 32) | ((xx - 32) ** 2 + (yy - 32) ** 2 <= 22 ** 2))
    marco = (np.abs(xx - 32) <= 25) & (yy >= 19) & ((yy >= 32) | ((xx - 32) ** 2 + (yy - 32) ** 2 <= 25 ** 2))
    A[marco] = 2
    A[boca] = 13
    rng = np.random.default_rng(4)
    for x in range(12, 53):
        alto = 16 + 9 * math.sin((x - 12) / 41 * math.pi) + rng.integers(-3, 4)
        for y in range(int(62 - alto), 62):
            r = (62 - y) / alto
            A[y, x] = 9 if r < 0.35 else (10 if r < 0.65 else (11 if r < 0.85 else 12))
    A[58:62, 14:50] = 1                                            # leños
    A[58:60, 16:48:6] = 6
    A[18:22, 2:62] = 5                                             # repisa
    A[17, 2:62] = 14
    A[22, 2:62] = 1
    for x in (8, 20, 44, 56):                                      # hiedra de la repisa
        A[14:18, x:x + 3] = 8
        A[16:18, x - 1:x + 4] = 7
    return A, PAL_PIEDRA


PAL_BARRIL = _pal([(0, 0, 0), (40, 24, 12), (118, 70, 34), (142, 88, 44), (166, 108, 58), (190, 132, 76),
                   (70, 66, 62), (120, 116, 108), (160, 156, 146), (96, 58, 28), (214, 160, 96)])


def barril():
    """Duelas con dos aros (32 x 32): se envuelve una vez alrededor del barril."""
    yy, xx = np.mgrid[0:32, 0:32]
    A = np.full((32, 32), 3)
    A[(xx % 4) == 0] = 9
    A[(xx % 4) == 1] = 4
    A[(xx % 4) == 2] = 5
    A[np.isin(yy, (5, 6, 25, 26))] = 7
    A[np.isin(yy, (4, 24))] = 8
    A[np.isin(yy, (7, 27))] = 6
    A[yy <= 1] = 2
    A[yy >= 30] = 1
    return A, PAL_BARRIL


def tapa_barril():
    yy, xx = np.mgrid[0:16, 0:16]
    r = np.hypot(xx - 7.5, yy - 7.5)
    A = np.full((16, 16), 4)
    A[(yy % 4) == 0] = 3
    A[r > 6] = 7
    A[r > 7.2] = 6
    A[(r < 1.2)] = 1
    return A, PAL_BARRIL


PAL_TELA = _pal([(0, 0, 0), (40, 20, 18), (150, 40, 36), (186, 62, 50), (214, 96, 70), (230, 206, 150),
                 (196, 168, 112), (238, 234, 222), (206, 200, 186), (48, 82, 120), (70, 116, 160), (104, 150, 190),
                 (60, 104, 52), (98, 144, 74), (250, 220, 120), (120, 30, 28)])


def alfombra(color=0):
    """Alfombra 32 x 32 con cenefa (se estira a la alfombra entera)."""
    yy, xx = np.mgrid[0:32, 0:32]
    b = np.minimum(np.minimum(xx, 31 - xx), np.minimum(yy, 31 - yy))
    c1, c2, c3 = ((2, 3, 4) if color == 0 else (9, 10, 11) if color == 1 else (12, 13, 6))
    A = np.full((32, 32), c2)
    A[(xx + yy) % 6 == 0] = c1
    A[(np.abs(xx - 15.5) + np.abs(yy - 15.5)) < 7] = c3
    A[(np.abs(xx - 15.5) + np.abs(yy - 15.5)) < 4] = 14
    A[b <= 4] = c1
    A[b == 2] = 6
    A[b == 0] = 1
    A[(b == 3) & ((xx + yy) % 4 == 0)] = 5
    return A, PAL_TELA


def manta(color=0):
    """Cama vista desde arriba: almohada al norte y manta (32 x 64 = 16 x 32 unidades)."""
    yy, xx = np.mgrid[0:64, 0:32]
    c1, c2, c3 = ((2, 3, 4) if color == 0 else (9, 10, 11) if color == 1 else (12, 13, 6))
    A = np.full((64, 32), c2)
    A[(xx // 4 + yy // 4) % 2 == 0] = c3
    A[(xx % 8 == 0) | (yy % 8 == 0)] = c1
    A[yy < 20] = 7
    A[(yy < 20) & ((xx < 3) | (xx > 28) | (yy < 3))] = 8
    A[(yy >= 6) & (yy < 16) & (xx >= 5) & (xx < 27)] = 8
    A[(yy >= 7) & (yy < 15) & (xx >= 6) & (xx < 26)] = 7
    A[(yy >= 20) & (yy < 24)] = 5                                 # embozo
    A[yy == 20] = 6
    A[(xx <= 1) | (xx >= 30)] = 1
    return A, PAL_TELA


PAL_ESTANTE = _pal([(0, 0, 0), (40, 24, 12), (98, 60, 30), (122, 76, 40), (150, 98, 54), (30, 18, 10),
                    (60, 120, 70), (40, 80, 120), (150, 40, 36), (220, 180, 90), (236, 226, 200), (130, 70, 140),
                    (200, 120, 50), (170, 200, 210), (90, 150, 90), (250, 240, 190)])


def estante(tipo='botellas'):
    """Frente de una estantería de una casilla: 32 x 128, se usan las 88 filas de abajo (44 unidades)."""
    W, Hh = 32, 128
    yy, xx = np.mgrid[0:Hh, 0:W]
    y0 = Hh - 88
    A = np.zeros((Hh, W), np.int32)
    A[y0:] = 5
    rng = np.random.default_rng({'botellas': 1, 'libros': 2, 'platos': 3, 'tarros': 4, 'verduras': 5}[tipo])
    baldas = [y0 + 2, y0 + 30, y0 + 58, Hh - 4]
    for a, b in zip(baldas[:-1], baldas[1:]):
        x = 3
        while x < 29:
            if tipo == 'libros':
                w = int(rng.integers(2, 5))
                h = int(rng.integers(16, 24))
                c = int(rng.choice([6, 7, 8, 11, 12, 3]))
                A[b - h:b, x:x + w] = c
                A[b - h:b, x] = 1
                A[b - h + 3, x:x + w] = 9
                x += w
            elif tipo == 'verduras':
                c = int(rng.choice([6, 12, 8, 14]))
                for k in range(3):
                    A[b - 7 - (k % 2) * 6:b - 1 - (k % 2) * 6, x + k * 3:x + k * 3 + 5] = c
                A[b - 14:b - 11, x + 2] = 6
                x += 10
            elif tipo == 'platos':
                A[b - 18:b, x:x + 7] = 10
                A[b - 18:b, x] = 13
                A[b - 12:b - 6, x + 2:x + 5] = 7
                x += 8
            else:
                w = 5 if tipo == 'botellas' else 7
                h = int(rng.integers(12, 20)) if tipo == 'botellas' else 12
                c = int(rng.choice([6, 7, 8, 12, 14]))
                if tipo == 'botellas':
                    A[b - h:b, x:x + w] = c
                    A[b - h - 4:b - h, x + 1:x + w - 1] = c
                    A[b - h - 5, x + 1:x + w - 1] = 9
                    A[b - h + 2:b - 2, x + 1] = 13
                else:
                    A[b - h:b, x:x + w] = 12
                    A[b - h - 2:b - h, x:x + w] = 10
                    A[b - h + 2:b - 2, x + 1] = 15
                x += w + 2
        A[b - 1:b + 3] = 4
        A[b + 2] = 2
    A[y0:, :3] = 3
    A[y0:, 29:] = 3
    A[y0:, 3] = 1
    A[y0:y0 + 3] = 4
    return A, PAL_ESTANTE


def mostrador():
    """Frente del mostrador: paneles (32 x 32 por casilla, 16 x 16 unidades... se usa la mitad de arriba)."""
    yy, xx = np.mgrid[0:32, 0:32]
    A = np.full((32, 32), 3)
    A[(xx >= 4) & (xx < 28) & (yy >= 6) & (yy < 28)] = 2
    A[(xx >= 6) & (xx < 26) & (yy >= 8) & (yy < 26)] = 3
    A[(xx == 4) | (yy == 6)] = 1
    A[yy < 3] = 5
    A[yy == 3] = 1
    A[yy >= 30] = 1
    return A, PAL_MADERA


def caja_madera():
    yy, xx = np.mgrid[0:32, 0:32]
    A = np.full((32, 32), 5)
    A[(yy % 8) == 0] = 2
    A[(xx <= 2) | (xx >= 29) | (yy <= 2) | (yy >= 29)] = 2
    A[np.abs(xx - yy) <= 1] = 2
    A[(xx <= 1) | (xx >= 30) | (yy <= 1) | (yy >= 30)] = 1
    return A, PAL_MADERA


def cofre():
    yy, xx = np.mgrid[0:32, 0:32]
    A = np.full((32, 32), 7)
    A[(yy % 6) == 0] = 9
    A[np.isin(xx, (4, 5, 26, 27))] = 15
    A[yy <= 10] = 2
    A[(yy == 10)] = 1
    A[13:19, 14:18] = 11
    A[15:17, 15:17] = 1
    return A, PAL_MADERA


def escalones():
    """Huella y tabica de un peldaño (32 x 16)."""
    yy, xx = np.mgrid[0:16, 0:32]
    A = np.full((16, 32), 4)
    A[yy < 2] = 6
    A[yy == 2] = 1
    A[(xx % 16) == 0] = 7
    return A, PAL_MADERA


def negro():
    return np.full((8, 8), 10), PAL_MADERA


def felpudo():
    A, pal = alfombra(0)
    return A, pal


PAL_FIG = _pal([(0, 0, 0), (30, 20, 14), (236, 230, 210), (255, 236, 150), (250, 180, 70), (120, 80, 40),
                (60, 110, 52), (90, 150, 70), (140, 190, 100), (170, 80, 50), (200, 110, 70), (90, 90, 90),
                (150, 150, 150), (110, 70, 36), (160, 110, 60), (40, 70, 40)])


def figura(tipo):
    """Figuras planas de cara a la cámara (índice 0 transparente)."""
    if tipo == 'vela':
        A = np.zeros((32, 16), np.int32)
        A[20:30, 6:10] = 2
        A[20:30, 9] = 12
        A[29:32, 3:13] = 11
        A[29, 3:13] = 12
        A[14:20, 7:9] = 3
        A[15:19, 6:10] = 4
        A[16:18, 7:9] = 3
        A[12:14, 7:9] = 4
        return A
    if tipo == 'candelabro':
        A = np.zeros((32, 32), np.int32)
        for cx in (7, 15, 23):
            A[16:26, cx:cx + 3] = 2
            A[10:16, cx:cx + 3] = 4
            A[11:14, cx + 1] = 3
        A[26:28, 5:28] = 11
        A[28:32, 14:18] = 11
        A[31, 10:22] = 11
        return A
    if tipo == 'planta':
        A = np.zeros((32, 32), np.int32)
        A[22:32, 9:23] = 9
        A[22:24, 8:24] = 10
        A[30:32, 10:22] = 5
        rng = np.random.default_rng(8)
        for _ in range(26):
            x, y = int(rng.integers(5, 27)), int(rng.integers(3, 22))
            A[y:y + 4, x:x + 3] = int(rng.choice([6, 7, 8]))
            A[y + 3, x + 1] = 15
        return A
    if tipo == 'rueca':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        r = np.hypot(xx - 13, yy - 12)
        A[(r > 8.5) & (r < 10.5)] = 13
        A[(np.abs(xx - 13) < 1) & (r < 9)] = 5
        A[(np.abs(yy - 12) < 1) & (r < 9)] = 5
        A[(np.abs(xx - 13 - (yy - 12)) < 1) & (r < 9)] = 5
        A[22:31, 11:15] = 13
        A[27:30, 4:28] = 14
        A[28:32, 5:7] = 5
        A[28:32, 25:27] = 5
        A[10:28, 24:26] = 13
        A[8:12, 23:28] = 2
        return A
    if tipo == 'yunque':
        A = np.zeros((32, 32), np.int32)
        A[12:17, 4:28] = 11
        A[12, 4:28] = 12
        A[17:23, 11:21] = 11
        A[23:32, 7:25] = 5
        A[23, 7:25] = 14
        return A
    if tipo == 'olla':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        A[((xx - 16) ** 2 / 120 + (yy - 22) ** 2 / 60) < 1] = 11
        A[((xx - 16) ** 2 / 120 + (yy - 22) ** 2 / 60) < 0.6] = 1
        A[14:16, 6:26] = 12
        A[27:32, 12:20] = 9
        A[28:31, 14:18] = 4
        return A
    if tipo == 'muela':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        r = np.hypot(xx - 14, yy - 13)
        A[r < 10] = 12
        A[r < 8] = 11
        A[r < 2] = 1
        A[20:24, 2:30] = 13
        A[24:32, 4:7] = 13
        A[24:32, 25:28] = 13
        A[11:15, 24:30] = 5
        return A
    if tipo == 'cuna':
        A = np.zeros((32, 32), np.int32)
        A[12:26, 3:29] = 13
        A[14:24, 5:27] = 2
        A[12:14, 3:29] = 14
        A[12:26, 3:5] = 14
        A[12:26, 27:29] = 14
        for x in range(7, 26, 4):
            A[14:24, x] = 13
        A[26:30, 2:30] = 13
        A[29:31, 1:5] = 14
        A[29:31, 27:31] = 14
        return A
    if tipo == 'caballito':
        A = np.zeros((32, 32), np.int32)
        dib = ['.......XX.......', '......XXXX......', '.....XXX.X......', '..XXXXXX........',
               '.XXXXXXXXXXXX...', '..XXXXXXXXXXXX..', '...X........X...', '...X........X...',
               '..XXXXXXXXXXXX..']
        for j, f in enumerate(dib):
            for i, c in enumerate(f):
                if c == 'X':
                    A[10 + j * 2:12 + j * 2, i * 2:i * 2 + 2] = 2 if j < 6 else 14
        A[12:14, 10:12] = 1
        return A
    if tipo == 'cesta':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        A[18:30, 5:27] = 14
        A[(yy >= 18) & (yy < 30) & (xx >= 5) & (xx < 27) & ((xx + yy) % 4 == 0)] = 13
        A[17:19, 4:28] = 5
        rng = np.random.default_rng(3)
        for _ in range(14):
            x, y = int(rng.integers(7, 23)), int(rng.integers(12, 17))
            A[y:y + 4, x:x + 4] = int(rng.choice([9, 10, 4]))
            A[y, x + 1] = 3
        return A
    if tipo == 'saco':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        cuerpo = ((xx - 16) ** 2 / 110 + (yy - 21) ** 2 / 100) < 1
        A[cuerpo] = 14
        A[cuerpo & ((xx + 2 * yy) % 7 == 0)] = 13
        A[8:12, 12:20] = 14
        A[11, 11:21] = 5
        A[6:9, 13:19] = 4
        return A
    if tipo == 'jarra':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        A[((xx - 10) ** 2 / 30 + (yy - 22) ** 2 / 60) < 1] = 12
        A[((xx - 10) ** 2 / 30 + (yy - 22) ** 2 / 60) < 0.5] = 11
        A[12:15, 7:13] = 12
        A[((xx - 23) ** 2 / 30 + (yy - 24) ** 2 / 40) < 1] = 10
        A[((xx - 23) ** 2 / 30 + (yy - 24) ** 2 / 40) < 0.4] = 9
        A[16:19, 21:25] = 10
        return A
    if tipo == 'hacha':
        A = np.zeros((32, 32), np.int32)
        A[18:32, 6:26] = 13
        A[18:20, 6:26] = 14
        A[24, 6:26] = 5
        for k in range(12):
            A[6 + k, 10 + k // 2] = 5
            A[6 + k, 11 + k // 2] = 5
        A[4:10, 4:12] = 12
        A[5:9, 3:5] = 11
        return A
    if tipo == 'brasero':
        A = np.zeros((32, 32), np.int32)
        A[20:26, 6:26] = 11
        A[20, 6:26] = 12
        A[26:32, 10:22] = 11
        rng = np.random.default_rng(6)
        for x in range(8, 24):
            h = int(8 + 6 * math.sin((x - 8) / 16 * math.pi) + rng.integers(-2, 3))
            for y in range(20 - h, 20):
                r = (20 - y) / h
                A[y, x] = 3 if r < 0.4 else (4 if r < 0.75 else 9)
        return A
    if tipo == 'nasa':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        forma = (yy >= 10) & (yy < 30) & ((xx - 16) ** 2 / 169 + (yy - 20) ** 2 / 100 < 1.2)
        A[forma & (((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0))] = 14
        A[forma & (xx % 6 == 0)] = 13
        return A
    if tipo == 'telar':
        A = np.zeros((32, 32), np.int32)
        A[2:32, 2:5] = 13
        A[2:32, 27:30] = 13
        A[2:5, 2:30] = 13
        A[24:27, 2:30] = 13
        A[6:23, 6:26] = 2
        for x in range(6, 26, 2):
            A[6:23, x] = 12
        A[13:21, 6:26] = 9
        A[15:19, 6:26:3] = 3
        A[13, 6:26] = 10
        return A
    if tipo == 'globo':
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        r = np.hypot(xx - 16, yy - 12)
        A[r < 9] = 7
        A[(r < 9) & ((xx * 3 + yy * 2) % 11 < 4)] = 6
        A[(r >= 9) & (r < 10.5)] = 4
        A[21:29, 15:17] = 5
        A[28:31, 10:22] = 5
        return A
    if tipo == 'flores':
        A = figura('planta')
        rng = np.random.default_rng(12)
        for _ in range(10):
            x, y = int(rng.integers(6, 25)), int(rng.integers(4, 18))
            A[y:y + 3, x:x + 3] = int(rng.choice([2, 3, 9, 10]))
        return A
    if tipo == 'escudo':
        # blasón del Poney Pisador: caballo blanco encabritado sobre rojo
        A = np.zeros((32, 32), np.int32)
        yy, xx = np.mgrid[0:32, 0:32]
        borde = (np.abs(xx - 15.5) <= 14) & (yy <= 31 - np.maximum(0, np.abs(xx - 15.5) - 4) * 0.9)
        A[borde] = 1
        dentro = (np.abs(xx - 15.5) <= 12) & (yy >= 2) & (yy <= 29 - np.maximum(0, np.abs(xx - 15.5) - 4) * 0.9)
        A[dentro] = 9
        A[dentro & ((xx + yy) % 3 == 0)] = 10
        caballo = ['....XX....', '...XXXX...', '..XXX.X...', '.XXXX.....', 'XXXXXX....', '..XXXXXXX.',
                   '...XXXXXXX', '...XXXXXX.', '...X..X.X.', '..X...X..X', '..X...X...']
        for j, fila in enumerate(caballo):
            for i, c in enumerate(fila):
                if c == 'X':
                    A[7 + j * 1, 11 + i] = 2
                    A[7 + j * 1, 11 + i] = 2
        A = np.repeat(np.repeat(A, 1, 0), 1, 1)
        return A
    raise KeyError(tipo)


def losas():
    """Suelo de losas de piedra (32 x 32 = 2 x 2 casillas)."""
    yy, xx = np.mgrid[0:32, 0:32]
    rng = np.random.default_rng(21)
    A = np.full((32, 32), 3)
    A[rng.random((32, 32)) < 0.3] = 4
    A[rng.random((32, 32)) < 0.12] = 2
    jun = ((yy % 16) == 0) | (((xx + 8 * (yy // 16)) % 16) == 0)
    A[jun] = 15
    A[((yy % 16) == 1) & ~jun] = 5
    A[(rng.random((32, 32)) < 0.03) & ~jun] = 7
    return A, PAL_PIEDRA


def tex_estante_extra(tipo):
    """Armero (lanzas) y leñera: frente de 32 x 128 como las estanterías."""
    W, Hh = 32, 128
    A = np.zeros((Hh, W), np.int32)
    y0 = Hh - 88
    if tipo == 'armas':
        A[y0:] = 5
        A[y0:, :3] = 3
        A[y0:, 29:] = 3
        A[y0 + 6:y0 + 9] = 4
        A[Hh - 30:Hh - 27] = 4
        for x in range(5, 28, 5):
            A[y0 + 2:Hh - 4, x] = 2                     # asta
            A[y0 + 2:Hh - 4, x + 1] = 3
            A[y0 - 1:y0 + 6, x] = 13                    # punta
            A[y0 + 1:y0 + 4, x - 1:x + 3] = 13
            A[y0 - 1, x] = 10
        A[Hh - 4:] = 2
    else:   # leña
        A[y0 + 30:] = 5
        A[y0 + 30:, :3] = 3
        A[y0 + 30:, 29:] = 3
        yy, xx = np.mgrid[0:8, 0:8]
        r = np.hypot(xx - 3.5, yy - 3.5)
        for fy in range(y0 + 34, Hh - 11, 8):
            for fx in range(4 + (fy // 8 % 2) * 4, 21, 8):
                blk = A[fy:fy + 8, fx:fx + 8]
                blk[r < 3.8] = 12
                blk[r < 2.5] = 9
                blk[r < 0.8] = 12
        A[Hh - 4:] = 2
    return A, PAL_ESTANTE


def pared_extra(tipo):
    """Muro de entramado (revoco con postes) y variantes, 32 x 128 como los demás módulos."""
    A = modulo_pared('yeso' + tipo)
    Hh = 128
    y0 = Hh - ALTO_PARED * K
    A[y0:Hh - 22, 0:3] = 2
    A[y0:Hh - 22, 29:] = 2
    A[y0:Hh - 22, 3] = 1
    if tipo == '_red':
        yy, xx = np.mgrid[0:Hh, 0:32]
        red = (yy >= y0 + 12) & (yy < y0 + 56) & (((xx + yy) % 6 == 0) | ((xx - yy) % 6 == 0))
        A[red & (xx > 3) & (xx < 29)] = 13
        for x in (6, 14, 22):
            A[y0 + 54:y0 + 58, x:x + 3] = 10
    return A



PAL_SMIAL = _pal([(0, 0, 0), (40, 24, 12), (96, 58, 28), (122, 76, 38), (148, 96, 52), (176, 122, 70),
                  (240, 226, 190), (222, 204, 164), (200, 180, 140), (255, 236, 170), (220, 160, 70),
                  (70, 120, 60), (110, 160, 80), (90, 140, 190), (150, 196, 220), (60, 104, 52)])


def modulo_smial(tipo):
    """Pared de smial: friso de madera abajo, revoco crema arriba y viga; 32 x 128 (se usan 96 filas)."""
    W, Hh = 32, 128
    yy, xx = np.mgrid[0:Hh, 0:W]
    y0 = Hh - ALTO_PARED * K
    rng = np.random.default_rng(7)
    A = np.full((Hh, W), 7)
    A[rng.random((Hh, W)) < 0.18] = 6
    A[rng.random((Hh, W)) < 0.06] = 8
    friso = yy >= Hh - 40
    v = _veta(W, Hh, 13).T
    A[friso] = 4
    A[friso & (v == 1)] = 5
    A[friso & (v == 2)] = 3
    A[friso & (xx % 16 == 0)] = 2
    A[yy == Hh - 40] = 2
    A[yy == Hh - 41] = 5
    A[(yy >= Hh - 42) & (yy < Hh - 40)] = 3
    A[y0:y0 + 7] = 3
    A[y0 + 7] = 1
    A[y0:y0 + 2] = 5
    A[Hh - 3:] = 1
    if tipo.endswith('cuadro'):
        A[y0 + 16:y0 + 38, 5:27] = 2
        A[y0 + 18:y0 + 36, 7:25] = 14
        A[y0 + 27:y0 + 36, 7:25] = 12
        A[(yy >= y0 + 24) & (yy < y0 + 36) & (xx >= 7) & (xx < 25) & ((yy - y0 - 24) > np.abs(xx - 13) // 2)] = 15
        A[y0 + 32:y0 + 36, 7:25] = 11
    if tipo.endswith('ventana'):
        cy, cx = y0 + 30, 16
        r = np.hypot(xx - cx + 0.5, (yy - cy) * 1.0)
        A[r < 13] = 2
        A[r < 11] = 14
        A[(r < 11) & (yy > cy + 3)] = 12
        A[(r < 11) & ((np.abs(xx - cx + 0.5) < 1) | (np.abs(yy - cy) < 1))] = 3
        A[(yy >= cy + 12) & (yy < cy + 15) & (np.abs(xx - cx) < 14)] = 5
    if tipo.endswith('farol'):
        cx, cy = 16, y0 + 30
        halo = (xx - cx) ** 2 + ((yy - cy) * 0.8) ** 2
        A[(halo < 200) & (A >= 6)] = 9
        A[cy - 9:cy - 7, 11:21] = 1
        A[cy - 7:cy + 6, 12:20] = 10
        A[cy - 7:cy + 6, 12] = 1
        A[cy - 7:cy + 6, 19] = 1
        A[cy - 3:cy + 3, 14:18] = 9
        A[cy + 6:cy + 8, 11:21] = 1
    if tipo.endswith('puerta'):
        # puerta redonda de madera verde con su pomo dorado
        cy, cx = Hh - 22, 16
        r = np.hypot(xx - cx + 0.5, yy - cy)
        arco = (r < 16) & (yy < Hh - 2)
        A[arco] = 2
        hoja = (r < 14) & (yy < Hh - 2)
        A[hoja] = 15
        A[hoja & (xx % 5 == 0)] = 11
        A[(np.abs(yy - cy - 2) < 2) & (np.abs(xx - cx) < 2)] = 10
    return A



# ---------------------------------------------------------------- geometría

def _luz(n, calido=True):
    n = np.asarray(n, float)
    v = 0.55 + 0.55 * C._sombra(n / np.linalg.norm(n))
    return C._col(v)


LF, LO, LE, LT = _luz((0, 0, 1)), _luz((-1, 0, 0)), _luz((1, 0, 0)), _luz((0, 1, 0))
INCL = 40.8 / 49.3                   # retroceso por unidad de alto de las figuras (de cara a la cámara)


def caja(xa, xb, za, zb, ya, yb, mat, k=K, frente=None, tapa=None, lados=True, atras=False):
    """Caja: cara sur, laterales y tapa (lo que se ve); frente/tapa con otro material si se pide."""
    h, w, d = (yb - ya) * k, (xb - xa) * k, (zb - za) * k
    out = [(frente or mat, [(xa, ya, zb, 0, h, LF), (xb, ya, zb, w, h, LF), (xb, yb, zb, w, 0, LF),
                            (xa, yb, zb, 0, 0, LF)])]
    if lados:
        out += [(mat, [(xa, ya, za, 0, h, LO), (xa, ya, zb, d, h, LO), (xa, yb, zb, d, 0, LO),
                       (xa, yb, za, 0, 0, LO)]),
                (mat, [(xb, ya, zb, 0, h, LE), (xb, ya, za, d, h, LE), (xb, yb, za, d, 0, LE),
                       (xb, yb, zb, 0, 0, LE)])]
    if tapa is not False:
        out.append((tapa or mat, [(xa, yb, zb, 0, d, LT), (xb, yb, zb, w, d, LT), (xb, yb, za, w, 0, LT),
                                  (xa, yb, za, 0, 0, LT)]))
    return out


def prisma(cx, cz, r, ya, yb, mat, tapa, n=8, tw=32, th=32):
    """Prisma de n lados (barriles, taburetes): caras que miran a la cámara y la tapa."""
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        x0, z0 = cx + r * math.sin(a0), cz + r * math.cos(a0)
        x1, z1 = cx + r * math.sin(a1), cz + r * math.cos(a1)
        nx, nz = math.sin((a0 + a1) / 2), math.cos((a0 + a1) / 2)
        if nz < -0.3:
            continue
        l = _luz((nx, 0, nz))
        u0, u1 = tw * i / n, tw * (i + 1) / n
        # recorrido de oeste a este por delante: (x1, z1) a la izquierda si la cara mira al sur
        out.append((mat, [(x0, ya, z0, u0, th, l), (x1, ya, z1, u1, th, l), (x1, yb, z1, u1, 0, l),
                          (x0, yb, z0, u0, 0, l)]))
    if tapa:
        pts = [(cx + r * math.sin(2 * math.pi * i / n), cz + r * math.cos(2 * math.pi * i / n)) for i in range(n)]
        s = 16 / (2 * r)
        for i in range(0, n - 2, 2):
            q = [pts[0], pts[i + 1], pts[i + 2], pts[min(i + 3, n - 1)]]
            out.append((tapa, [(x, yb, z, (x - cx + r) * s, (z - cz + r) * s, LT) for x, z in q]))
    return out


def figura_geo(cx, z, ancho, alto, mat, tw, th, y0=0):
    """Figura plana inclinada hacia atrás (de cara a la cámara), con el pie en (cx, y0, z)."""
    b = (31, 31, 31)
    w = ancho / 2
    return [(mat, [(cx - w, y0, z, 0, th, b), (cx + w, y0, z, tw, th, b), (cx + w, y0 + alto, z - alto * INCL, tw, 0, b),
                   (cx - w, y0 + alto, z - alto * INCL, 0, 0, b)])]


def _t(c):
    """Casilla -> unidades (borde oeste/norte)."""
    return 16 * c


def mesa(x, y, w, d, velas=1):
    xa, xb, za, zb = _t(x) + 2, _t(x + w) - 2, _t(y) + 2, _t(y + d) - 1
    out = caja(xa, xb, za, zb, 13, 17, 'madera', tapa='tablero')
    for px, pz in ((xa + 1, zb - 3), (xb - 4, zb - 3), (xa + 1, za + 1), (xb - 4, za + 1)):
        out += caja(px, px + 3, pz, pz + 2, 0, 13, 'madera', tapa=False)
    cx, cz = (xa + xb) / 2, (za + zb) / 2 + 2
    if velas == 1:
        out += figura_geo(cx, cz, 8, 14, 'vela', 16, 32, y0=17)
    elif velas >= 2:
        out += figura_geo(cx, cz, 14, 14, 'candelabro', 32, 32, y0=17)
    return out


def mesa_r(x, y, w=2, velas=1):
    """Mesa redonda de w x w casillas con su pie."""
    cx, cz = _t(x) + 8 * w, _t(y) + 8 * w
    r = 8 * w - 2
    out = prisma(cx, cz, r, 13, 17, 'madera', 'tablero', n=10)
    out += caja(cx - 2, cx + 2, cz - 2, cz + 2, 0, 13, 'madera', tapa=False)
    if velas == 1:
        out += figura_geo(cx, cz + 2, 8, 14, 'vela', 16, 32, y0=17)
    elif velas == 2:
        out += figura_geo(cx, cz + 2, 14, 14, 'flores', 32, 32, y0=17)
    return out


def silla(x, y, respaldo='n'):
    """Silla: asiento, patas y respaldo en el lado indicado (n, s, e, o)."""
    xa, xb, za, zb = _t(x) + 3, _t(x + 1) - 3, _t(y) + 4, _t(y + 1) - 2
    out = caja(xa, xb, za, zb, 8, 10, 'madera', tapa='tablero')
    out += caja(xa, xa + 2, zb - 2, zb, 0, 8, 'madera', tapa=False)
    out += caja(xb - 2, xb, zb - 2, zb, 0, 8, 'madera', tapa=False)
    if respaldo == 'n':
        out += caja(xa, xb, za, za + 2, 10, 22, 'madera')
    elif respaldo == 's':
        out += caja(xa, xb, zb - 2, zb, 10, 20, 'madera')
    elif respaldo == 'o':
        out += caja(xa, xa + 2, za, zb, 10, 22, 'madera')
    else:
        out += caja(xb - 2, xb, za, zb, 10, 22, 'madera')
    return out


def sillon(x, y, color=0):
    """Sillón tapizado con respaldo alto y brazos."""
    xa, xb, za, zb = _t(x) + 1, _t(x + 1) - 1, _t(y) + 2, _t(y + 1) - 1
    tela = 'tapiz%d' % color
    out = caja(xa, xb, za, zb, 0, 10, 'madera', tapa=tela)
    out += caja(xa, xb, za, za + 4, 10, 26, tela, k=1)
    out += caja(xa, xa + 3, za, zb, 10, 15, tela, k=1)
    out += caja(xb - 3, xb, za, zb, 10, 15, tela, k=1)
    return out


def taburete(x, y):
    cx, cz = _t(x) + 8, _t(y) + 9
    return prisma(cx, cz, 5, 0, 10, 'madera', 'tablero', n=6)


def barril_geo(x, y, alto=22):
    cx, cz = _t(x) + 8, _t(y) + 8
    return prisma(cx, cz, 7, 0, alto, 'barril', 'tapa_barril')


def tina(x, y, w=2):
    """Tina grande (barril ancho y bajo)."""
    cx, cz = _t(x) + 8 * w, _t(y) + 8 * w
    return prisma(cx, cz, 8 * w - 2, 0, 16, 'barril', 'tapa_barril', n=10)


def mostrador_geo(x, y, w, d=1):
    xa, xb, za, zb = _t(x), _t(x + w), _t(y) + 2, _t(y + d) - 1
    return caja(xa, xb, za, zb, 0, 20, 'madera', frente='mostrador', tapa='tablero', k=K)


def estante_geo(x, y, w, tipo='botellas', alto=44):
    xa, xb, za, zb = _t(x), _t(x + w), _t(y), _t(y) + 7
    out = []
    for i in range(w):
        q = [(xa + 16 * i, 0, zb, 0, 128, LF), (xa + 16 * (i + 1), 0, zb, 32, 128, LF),
             (xa + 16 * (i + 1), alto, zb, 32, 128 - alto * K, LF), (xa + 16 * i, alto, zb, 0, 128 - alto * K, LF)]
        out.append(('est_' + tipo, q))
    out += caja(xa, xb, za, zb, 0, alto, 'madera', tapa='madera')[1:]
    return out


def chimenea(x, y, w, alto=ALTO_PARED + 8, escudo=False, olla=False):
    """Chimenea de piedra contra la pared, con la boca del hogar y el fuego en el centro."""
    xa, xb, za, zb = _t(x), _t(x + w), _t(y) - 4, _t(y) + 12
    out = caja(xa, xb, za, zb, 0, alto, 'piedra', tapa='piedra', k=1)
    cx = (xa + xb) / 2
    q = [(cx - 16, 0, zb + 1, 0, 64, LF), (cx + 16, 0, zb + 1, 64, 64, LF), (cx + 16, 32, zb + 1, 64, 0, LF),
         (cx - 16, 32, zb + 1, 0, 0, LF)]
    out.append(('hogar', q))
    if escudo:
        out.append(('escudo', [(cx - 9, 34, zb + 1, 0, 32, LF), (cx + 9, 34, zb + 1, 32, 32, LF),
                               (cx + 9, 52, zb + 1, 32, 0, LF), (cx - 9, 52, zb + 1, 0, 0, LF)]))
    if olla:
        out += figura_geo(cx, zb + 3, 16, 16, 'olla', 32, 32)
    return out


def escalera(x, y, w, d, sube='oeste', alto=ALTO_PARED):
    """Escalera de peldaños (una caja cada uno), contra la pared, con barandilla."""
    out = []
    if sube in ('oeste', 'este'):
        n = w * 2
        paso = alto / n
        for i in range(n):
            j = (n - 1 - i) if sube == 'oeste' else i
            xa = _t(x) + 8 * j
            out += caja(xa, xa + 8, _t(y), _t(y + d), 0, paso * (i + 1), 'madera', tapa='escalon', k=K)
        out += caja(_t(x), _t(x + w), _t(y + d) - 2, _t(y + d), alto * 0.3, alto * 0.3 + 2, 'madera', tapa=False)
    else:   # sube hacia el norte: peldaños a lo ancho, más altos cuanto más al fondo
        n = d * 2
        paso = alto / n
        for i in range(n):
            zb = _t(y + d) - 8 * i
            out += caja(_t(x), _t(x + w), zb - 8, zb, 0, paso * (i + 1), 'madera', tapa='escalon', k=K)
        out += caja(_t(x + w) - 2, _t(x + w), _t(y), _t(y + d), 0, 4, 'madera', tapa=False)
    return out


def cama(x, y, color=0, w=1):
    xa, xb, za, zb = _t(x) + 1, _t(x + w) - 1, _t(y), _t(y + 2) - 1
    out = caja(xa, xb, za, zb, 0, 10, 'madera', tapa=False)
    for i in range(w):
        a, b = xa + (xb - xa) * i / w, xa + (xb - xa) * (i + 1) / w
        out.append(('manta%d' % color, [(a, 10, zb, 0, 64, LT), (b, 10, zb, 32, 64, LT), (b, 10, za, 32, 0, LT),
                                        (a, 10, za, 0, 0, LT)]))
    out += caja(xa, xb, za, za + 3, 0, 24, 'madera')          # cabecero
    return out


def arcon(x, y):
    return caja(_t(x) + 1, _t(x + 1) - 1, _t(y) + 4, _t(y + 1) - 1, 0, 12, 'madera', frente='cofre', tapa='madera')


def caja_geo(x, y, n=1):
    out = caja(_t(x) + 2, _t(x + 1) - 2, _t(y) + 3, _t(y + 1) - 1, 0, 12, 'caja', k=K)
    if n > 1:
        out += caja(_t(x) + 4, _t(x + 1) - 4, _t(y) + 5, _t(y + 1) - 3, 12, 21, 'caja', k=K)
    return out


def pedestal(x, y, tipo='brasero'):
    """Pilar de piedra con un brasero (o lo que se pida) encima."""
    out = caja(_t(x) + 2, _t(x + 1) - 2, _t(y) + 3, _t(y + 1) - 1, 0, 14, 'piedra', k=1)
    out += figura_geo(_t(x) + 8, _t(y) + 9, 14, 14, tipo, 32, 32, y0=14)
    return out


def alfombra_geo(x, y, w, d, color=0):
    xa, xb, za, zb = _t(x) + 1, _t(x + w) - 1, _t(y) + 1, _t(y + d) - 1
    return [('alf%d' % color, [(xa, 1, zb, 0, 32, LT), (xb, 1, zb, 32, 32, LT), (xb, 1, za, 32, 0, LT),
                               (xa, 1, za, 0, 0, LT)])]


def deco(x, y, tipo, w=1, alto=None):
    cx, z = _t(x) + 8 * w, _t(y) + 12
    ancho = 16 * w
    alto = alto or ancho
    return figura_geo(cx, z, ancho, alto, tipo, 32 if tipo != 'vela' else 16, 32)


# ---------------------------------------------------------------- disposición de cada interior

# casillas en coordenadas del arte. 'sala': (x0, y0, x1, y1) del suelo (pared del fondo en el borde norte de y0);
# la puerta es la casilla de salida del arte, con un pasillo desde el borde sur de la sala.
# muebles: (tipo, x, y, [ancho, fondo], {opciones}); bloquean todas sus casillas salvo las alfombras.
FIGURAS = ('planta', 'rueca', 'yunque', 'muela', 'cuna', 'caballito', 'cesta', 'saco', 'jarra', 'hacha', 'nasa',
           'telar', 'globo', 'flores')

DISPOSICION = {
    # El Poney Pisador: la sala, con chimenea, mostrador y mesas; Mantecona en la barra y Trancos en su rincón
    'bree-amon-sul-interior-1': dict(
        sala=(2, 5, 14, 13), suelo='tablas', pared='madera',
        modulos={5: 'madera_farol', 11: 'madera_farol'},
        muebles=[
            ('escalera', 2, 5, 3, 2, dict(sube='oeste')),
            ('chimenea', 6, 5, 5, dict(escudo=True)),
            ('barril', 5, 5), ('planta', 11, 5),
            ('estante', 12, 5, 3, dict(tipo='botellas')),
            ('mostrador', 12, 7, 3), ('taburete', 12, 8), ('taburete', 13, 8), ('taburete', 14, 8),
            ('barril', 2, 7), ('barril', 2, 8),
            ('mesa', 3, 10, 2, 2, dict(velas=1)),
            ('mesa', 6, 8, 3, 2, dict(velas=2)),
            ('taburete', 7, 7), ('taburete', 5, 9), ('taburete', 9, 8), ('taburete', 7, 10),
            ('mesa', 6, 11, 3, 2, dict(velas=2)),
            ('taburete', 5, 12),
            ('mesa', 11, 10, 3, 2, dict(velas=2)),
            ('taburete', 12, 9), ('taburete', 10, 11), ('taburete', 14, 10),
            ('barril', 14, 12), ('barril', 14, 13), ('barril', 13, 13),
            ('barril', 2, 13), ('caja', 3, 13, dict(n=2)),
            ('alfombra', 7, 6, 3, 1, dict(color=0)),
            ('alfombra', 3, 7, 2, 2, dict(color=1)),
        ]),
    # habitaciones de la posada: cuatro camas contra la pared, lavamanos y la escalera de la sala
    'bree-amon-sul-interior-2': dict(
        sala=(1, 5, 15, 13), suelo='tablas', pared='madera',
        modulos={1: 'madera_farol', 3: 'madera_ventana', 5: 'madera_farol', 7: 'madera_ventana',
                 10: 'madera_ventana', 12: 'madera_farol', 14: 'madera_ventana'},
        muebles=[
            ('mesa', 2, 5, 1, 1, dict(velas=1)), ('cama', 4, 5, dict(color=1)),
            ('cama', 7, 5, dict(color=1)), ('mesa', 8, 5, 1, 1, dict(velas=1)),
            ('cama', 10, 5, dict(color=1)), ('mesa', 12, 5, 1, 1, dict(velas=1)),
            ('cama', 14, 5, dict(color=0)),
            ('jarra', 1, 7), ('arcon', 6, 7), ('jarra', 12, 7), ('arcon', 15, 8),
            ('escalera', 1, 10, 2, 4, dict(sube='norte')),
            ('planta', 4, 12),
            ('alfombra', 6, 10, 5, 2, dict(color=2)),
            ('alfombra', 12, 10, 2, 3, dict(color=0)),
            ('barril', 15, 10), ('barril', 15, 12),
        ]),
    # vivienda: cama, despensa, chimenea, mesa de comedor y cocina
    'bree-amon-sul-interior-3': dict(
        sala=(1, 5, 15, 13), suelo='tablas', pared='madera',
        modulos={3: 'madera_ventana', 5: 'madera_farol', 13: 'madera_ventana'},
        muebles=[
            ('cama', 2, 5, dict(color=2, w=2)), ('mesa', 4, 5, 1, 1, dict(velas=1)),
            ('estante', 6, 5, 2, dict(tipo='tarros')),
            ('chimenea', 9, 5, 3),
            ('mesa', 12, 5, 2, 1, dict(velas=1)), ('estante', 14, 5, 2, dict(tipo='platos')),
            ('arcon', 3, 8),
            ('mesa', 6, 8, 3, 2, dict(velas=2)),
            ('taburete', 6, 7), ('taburete', 8, 7), ('taburete', 5, 9), ('taburete', 9, 9),
            ('taburete', 7, 10),
            ('alfombra', 11, 8, 2, 3, dict(color=0)), ('alfombra', 3, 10, 3, 2, dict(color=1)),
            ('mesa', 14, 8, 2, 2, dict(velas=0)), ('olla', 14, 12), ('jarra', 15, 12),
            ('barril', 1, 11), ('cesta', 2, 12), ('planta', 10, 12), ('caja', 5, 13),
            ('estante', 1, 8, 1, dict(tipo='libros')),
        ]),
    # refugio bajo la torre de Amon Sûl: cámara de piedra con escalera, barriles, mesas y braseros
    'bree-amon-sul-interior-4': dict(
        sala=(4, 5, 17, 10), suelo='losas', pared='piedra',
        modulos={8: 'piedra_farol', 13: 'piedra_farol'},
        muebles=[
            ('escalera', 6, 5, 2, 2, dict(sube='norte')),
            ('barril', 8, 5), ('barril', 9, 5), ('barril', 11, 5), ('caja', 12, 5, dict(n=2)),
            ('caja', 14, 5), ('arcon', 15, 5),
            ('mesa', 4, 7, 3, 1, dict(velas=1)), ('caja', 4, 9), ('caja', 5, 9, dict(n=2)),
            ('taburete', 7, 8),
            ('mesa', 14, 7, 2, 1, dict(velas=1)), ('barril', 17, 6), ('barril', 17, 7),
            ('arcon', 14, 9), ('saco', 15, 9),
            ('pedestal', 8, 10), ('pedestal', 12, 10),
        ]),
    # casa del portón oeste (cuerpo de guardia): armero, banco de trabajo, muela, mesa de mapas
    'bree-amon-sul-interior-5': dict(
        sala=(2, 4, 18, 11), suelo='losas', pared='entramado',
        modulos={5: 'entramado_ventana', 7: 'entramado_farol', 15: 'entramado_ventana'},
        muebles=[
            ('estante', 2, 4, 2, dict(tipo='armas')), ('barril', 4, 4), ('caja', 5, 4, dict(n=2)),
            ('caja', 6, 4),
            ('chimenea', 10, 4, 3),
            ('estante', 16, 4, 2, dict(tipo='lena')), ('barril', 18, 4),
            ('mesa', 3, 6, 3, 2, dict(velas=0)), ('yunque', 4, 8),
            ('muela', 2, 9, dict(w=2)),
            ('arcon', 6, 10),
            ('alfombra', 8, 6, 4, 2, dict(color=0)),
            ('mesa', 14, 5, 3, 2, dict(velas=1)), ('taburete', 14, 7), ('taburete', 16, 7),
            ('barril', 13, 10), ('hacha', 15, 10), ('caja', 16, 10, dict(n=2)), ('caja', 17, 10),
            ('estante', 18, 7, 1, dict(tipo='armas')),
        ]),
    # casa del camino del norte (familia): comedor, cuna, cama de matrimonio y cama pequeña
    'bree-amon-sul-interior-6': dict(
        sala=(2, 4, 17, 10), suelo='losas', pared='entramado',
        modulos={5: 'entramado_ventana', 7: 'entramado_farol', 13: 'entramado_ventana'},
        muebles=[
            ('estante', 2, 4, 2, dict(tipo='libros')), ('caja', 4, 4),
            ('chimenea', 8, 4, 3),
            ('estante', 12, 4, 1, dict(tipo='tarros')),
            ('cama', 14, 4, dict(color=1, w=2)), ('mesa', 16, 4, 1, 1, dict(velas=1)),
            ('alfombra', 3, 6, 5, 3, dict(color=2)),
            ('mesa', 4, 6, 3, 2, dict(velas=1)), ('taburete', 4, 5), ('taburete', 6, 5),
            ('taburete', 3, 7), ('taburete', 7, 7),
            ('cuna', 2, 9), ('caballito', 4, 9),
            ('alfombra', 12, 6, 2, 2, dict(color=1)), ('arcon', 15, 6),
            ('cama', 14, 8, dict(color=0)), ('cesta', 16, 10), ('planta', 17, 8),
        ]),
    # casa junto a la plaza (tejedora): telar, rueca, cocina con olla, mesa con pan
    'bree-amon-sul-interior-7': dict(
        sala=(2, 5, 19, 12), suelo='losas', pared='entramado',
        modulos={6: 'entramado_ventana', 15: 'entramado_ventana', 9: 'entramado_farol'},
        muebles=[
            ('estante', 2, 5, 1, dict(tipo='libros')),
            ('telar', 3, 5, dict(w=3)), ('arcon', 8, 5), ('caja', 9, 5),
            ('chimenea', 11, 5, 3, dict(olla=True)),
            ('barril', 15, 5), ('estante', 17, 5, 3, dict(tipo='platos')),
            ('cesta', 2, 7),
            ('alfombra', 7, 6, 1, 3, dict(color=1)),
            ('alfombra', 12, 7, 5, 3, dict(color=2)),
            ('mesa', 13, 7, 3, 2, dict(velas=1)), ('taburete', 13, 9), ('taburete', 15, 9),
            ('taburete', 16, 8), ('cesta', 18, 7), ('saco', 18, 9),
            ('rueca', 3, 10, dict(w=2)), ('cesta', 5, 10), ('planta', 2, 11), ('arcon', 7, 11),
            ('barril', 15, 11), ('cesta', 17, 11), ('cesta', 18, 11),
        ]),
    # casa junto al puente (pescador): redes, nasas, tina, mesa con pescado y despensa de tarros
    'bree-amon-sul-interior-8': dict(
        sala=(2, 5, 18, 11), suelo='losas', pared='entramado',
        modulos={3: 'entramado_red', 4: 'entramado_red', 8: 'entramado_ventana', 9: 'entramado_farol',
                 14: 'entramado_ventana'},
        muebles=[
            ('nasa', 2, 5), ('nasa', 4, 5), ('caja', 5, 5), ('barril', 8, 5),
            ('chimenea', 10, 5, 3),
            ('caja', 13, 5), ('estante', 15, 5, 3, dict(tipo='tarros')),
            ('nasa', 2, 7), ('alfombra', 5, 7, 6, 3, dict(color=0)),
            ('mesa', 6, 7, 4, 2, dict(velas=1)), ('tina', 2, 9), ('jarra', 4, 10), ('barril', 7, 9),
            ('barril', 14, 7), ('saco', 17, 7), ('taburete', 14, 8),
            ('caja', 15, 10, dict(n=2)), ('caja', 16, 10), ('barril', 18, 10),
        ]),
}


# ---------------------------------------------------------------- Hobbiton: smials (paredes de friso y revoco)

def _smial(sala, muebles, modulos=None, suelo='tablas', pared='smial'):
    return dict(sala=sala, suelo=suelo, pared=pared, modulos=modulos or {}, muebles=muebles)


R, A_, V = 0, 1, 2          # colores de tela: rojo, azul, verde
DISPOSICION.update({
    # Bolsón Cerrado: chimenea, mesa redonda sobre la alfombra verde, sillón azul; puerta redonda al cuarto (4, 2)
    'hobbiton-interior-1': _smial((1, 3, 13, 10), [
        ('estante', 1, 3, 2, dict(tipo='platos')), ('planta', 5, 3), ('chimenea', 6, 3, 3),
        ('jarra', 9, 3), ('estante', 10, 3, 3, dict(tipo='libros')), ('arcon', 13, 3),
        ('cama', 1, 5, dict(color=V)), ('mesa', 3, 6, 1, 1, dict(velas=1)),
        ('alfombra', 5, 5, 4, 3, dict(color=V)), ('mesa_r', 6, 5, 2, dict(velas=2)),
        ('silla', 5, 6, dict(r='o')), ('silla', 8, 6, dict(r='e')),
        ('sillon', 12, 6, dict(color=A_)), ('estante', 13, 6, 1, dict(tipo='tarros')),
        ('alfombra', 9, 8, 2, 1, dict(color=V)), ('arcon', 1, 8),
        ('planta', 6, 10), ('planta', 8, 10), ('jarra', 13, 9),
    ], {2: 'smial_cuadro', 4: 'smial_puerta', 9: 'smial_cuadro', 11: 'smial_farol', 13: 'smial_ventana'}),
    'hobbiton-interior-2': _smial((1, 4, 13, 10), [
        ('cama', 1, 4, dict(color=V)), ('arcon', 3, 4), ('planta', 4, 4), ('chimenea', 6, 4, 3),
        ('jarra', 9, 4), ('estante', 10, 4, 2, dict(tipo='libros')), ('estante', 12, 4, 2, dict(tipo='platos')),
        ('alfombra', 5, 6, 5, 3, dict(color=V)), ('mesa_r', 6, 6, 2, dict(velas=2)),
        ('silla', 5, 7, dict(r='o')), ('silla', 8, 7, dict(r='e')),
        ('mesa', 2, 7, 2, 1, dict(velas=1)), ('silla', 2, 8, dict(r='s')),
        ('sillon', 12, 7, dict(color=A_)), ('alfombra', 10, 9, 2, 1, dict(color=V)), ('arcon', 1, 10),
        ('planta', 6, 10), ('planta', 8, 10),
    ], {1: 'smial_ventana', 2: 'smial_ventana', 10: 'smial_cuadro', 13: 'smial_farol'}),
    'hobbiton-interior-3': _smial((2, 5, 12, 12), [
        ('cama', 2, 5, dict(color=R)), ('mesa', 4, 5, 1, 1, dict(velas=1)),
        ('estante', 8, 5, 4, dict(tipo='tarros')), ('cesta', 12, 5), ('cesta', 12, 7), ('cesta', 12, 9),
        ('alfombra', 5, 8, 4, 1, dict(color=V)),
        ('silla', 2, 9, dict(r='o')), ('silla', 2, 10, dict(r='o')), ('saco', 4, 10),
        ('flores', 12, 11), ('flores', 6, 12), ('flores', 8, 12),
    ], {3: 'smial_cuadro', 5: 'smial_ventana', 7: 'smial_farol', 12: 'smial_ventana'}),
    'hobbiton-interior-4': _smial((1, 4, 12, 10), [
        ('estante', 1, 4, 2, dict(tipo='tarros')), ('mostrador', 3, 4, 5), ('chimenea', 9, 4, 2, dict(olla=True)),
        ('estante', 11, 4, 1, dict(tipo='platos')), ('planta', 12, 4),
        ('mesa_r', 1, 6, 2, dict(velas=2)), ('silla', 3, 7, dict(r='e')), ('silla', 1, 8, dict(r='s')),
        ('mesa', 5, 6, 4, 1, dict(velas=1)),
        ('cesta', 12, 6), ('barril', 12, 8), ('caja', 11, 9),
        ('flores', 6, 10), ('flores', 8, 10),
    ], {1: 'smial_farol', 4: 'smial_cuadro', 8: 'smial_ventana'}),
    'hobbiton-interior-5': _smial((1, 4, 12, 10), [
        ('escalera', 1, 4, 2, 3, dict(sube='norte')), ('planta', 3, 4), ('estante', 4, 4, 5, dict(tipo='libros')),
        ('mesa', 5, 5, 3, 1, dict(velas=1)), ('silla', 6, 6, dict(r='s')),
        ('mesa', 9, 5, 1, 1, dict(velas=1)), ('cama', 10, 5, dict(color=R)),
        ('globo', 2, 8), ('sillon', 3, 8, dict(color=R)), ('alfombra', 9, 8, 2, 2, dict(color=R)),
        ('alfombra', 5, 9, 3, 1, dict(color=R)), ('mesa', 11, 9, 1, 1, dict(velas=0)),
        ('flores', 6, 10), ('flores', 8, 10),
    ], {10: 'smial_cuadro', 12: 'smial_farol'}),
    'hobbiton-interior-6': _smial((1, 4, 11, 11), [
        ('cama', 1, 4, dict(color=A_)), ('mesa', 3, 4, 1, 1, dict(velas=1)), ('arcon', 4, 4),
        ('estante', 6, 4, 3, dict(tipo='libros')), ('cesta', 10, 4), ('cesta', 11, 4),
        ('mesa', 7, 6, 3, 1, dict(velas=0)), ('taburete', 8, 7), ('rueca', 11, 6),
        ('cesta', 1, 10), ('caja', 2, 10), ('alfombra', 4, 9, 4, 1, dict(color=A_)),
        ('mesa', 10, 10, 1, 1, dict(velas=2)), ('flores', 11, 9),
        ('flores', 5, 11), ('flores', 7, 11),
    ], {2: 'smial_farol', 5: 'smial_cuadro', 9: 'smial_ventana'}),
    'hobbiton-interior-7': _smial((1, 4, 12, 10), [
        ('mesa', 1, 4, 1, 1, dict(velas=1)), ('planta', 2, 4), ('estante', 3, 4, 3, dict(tipo='platos')),
        ('chimenea', 7, 4, 2), ('cesta', 9, 4), ('estante', 11, 4, 2, dict(tipo='tarros')),
        ('alfombra', 2, 6, 5, 3, dict(color=R)), ('mesa', 3, 7, 3, 1, dict(velas=2)),
        ('silla', 3, 6, dict(r='n')), ('silla', 5, 6, dict(r='n')), ('silla', 3, 8, dict(r='s')),
        ('silla', 5, 8, dict(r='s')),
        ('mesa', 11, 6, 1, 3, dict(velas=0)), ('jarra', 12, 6),
        ('alfombra', 7, 5, 2, 1, dict(color=R)),
        ('flores', 6, 10), ('flores', 8, 10),
    ], {1: 'smial_cuadro', 6: 'smial_ventana', 10: 'smial_farol'}),
    'hobbiton-interior-8': _smial((1, 5, 12, 11), [
        ('estante', 1, 5, 2, dict(tipo='libros')), ('mesa', 3, 5, 1, 1, dict(velas=1)), ('planta', 4, 5),
        ('chimenea', 6, 5, 3), ('arcon', 9, 5), ('estante', 11, 5, 2, dict(tipo='platos')),
        ('cama', 1, 7, dict(color=V)), ('arcon', 1, 10),
        ('alfombra', 6, 7, 3, 2, dict(color=V)), ('mesa', 10, 9, 2, 1, dict(velas=1)), ('flores', 12, 9),
        ('planta', 6, 11), ('planta', 8, 11),
    ], {3: 'smial_ventana', 5: 'smial_farol', 9: 'smial_ventana', 10: 'smial_farol'}),
    'hobbiton-interior-9': _smial((1, 5, 12, 11), [
        ('cama', 1, 5, dict(color=A_)), ('mesa', 2, 5, 1, 1, dict(velas=1)), ('estante', 4, 5, 2, dict(tipo='libros')),
        ('estante', 7, 5, 2, dict(tipo='tarros')), ('estante', 9, 5, 2, dict(tipo='armas')),
        ('nasa', 11, 5), ('arcon', 12, 5),
        ('alfombra', 3, 7, 1, 2, dict(color=V)), ('silla', 1, 9, dict(r='o')), ('arcon', 1, 10),
        ('alfombra', 11, 9, 2, 1, dict(color=V)), ('caja', 12, 11),
        ('planta', 6, 11), ('planta', 8, 11),
    ], {3: 'smial_ventana', 6: 'smial_farol', 10: 'smial_cuadro'}),
    'hobbiton-interior-10': _smial((1, 4, 13, 11), [
        ('planta', 1, 4), ('arcon', 2, 4), ('arcon', 3, 4), ('arcon', 4, 4), ('planta', 6, 4), ('planta', 7, 4),
        ('mesa', 9, 4, 3, 1, dict(velas=2)), ('planta', 13, 4),
        ('planta', 1, 6), ('flores', 2, 6), ('mesa', 3, 7, 3, 1, dict(velas=0)), ('taburete', 4, 8),
        ('saco', 1, 9), ('saco', 2, 10), ('flores', 12, 8), ('planta', 13, 7), ('flores', 13, 10),
        ('planta', 6, 11), ('planta', 8, 11),
    ], {5: 'smial_ventana', 9: 'smial_cuadro', 12: 'smial_farol'}),
    'hobbiton-interior-11': _smial((1, 5, 13, 11), [
        ('mostrador', 1, 5, 3), ('estante', 4, 5, 1, dict(tipo='tarros')), ('chimenea', 6, 5, 3, dict(olla=True)),
        ('estante', 9, 5, 2, dict(tipo='tarros')), ('estante', 11, 5, 3, dict(tipo='verduras')),
        ('jarra', 1, 7), ('alfombra', 5, 7, 5, 3, dict(color=V)), ('mesa', 6, 8, 3, 1, dict(velas=2)),
        ('silla', 7, 7, dict(r='n')), ('silla', 6, 9, dict(r='s')), ('silla', 8, 9, dict(r='s')),
        ('barril', 1, 10), ('cesta', 12, 9), ('cesta', 13, 10),
        ('planta', 6, 11), ('planta', 8, 11),
    ], {2: 'smial_ventana', 4: 'smial_cuadro', 10: 'smial_farol'}),
    'hobbiton-interior-12': _smial((1, 4, 13, 10), [
        ('cama', 1, 4, dict(color=A_)), ('mesa', 3, 4, 1, 1, dict(velas=0)), ('estante', 5, 4, 2, dict(tipo='platos')),
        ('mostrador', 7, 4, 2), ('chimenea', 9, 4, 2, dict(olla=True)), ('estante', 12, 4, 2, dict(tipo='libros')),
        ('alfombra', 5, 6, 3, 2, dict(color=A_)), ('sillon', 12, 7, dict(color=A_)), ('mesa_r', 10, 7, 1),
        ('mesa', 1, 8, 2, 1, dict(velas=1)),
        ('planta', 6, 10), ('planta', 8, 10),
    ], {1: 'smial_cuadro', 3: 'smial_ventana', 11: 'smial_farol'}),
    'hobbiton-interior-13': _smial((1, 5, 13, 11), [
        ('estante', 1, 5, 3, dict(tipo='verduras')), ('estante', 5, 5, 1, dict(tipo='tarros')), ('barril', 9, 5),
        ('chimenea', 11, 5, 2), ('estante', 1, 7, 2, dict(tipo='verduras')),
        ('mesa', 6, 7, 3, 1, dict(velas=0)), ('taburete', 9, 8), ('alfombra', 11, 7, 2, 2, dict(color=R)),
        ('saco', 1, 10), ('saco', 2, 10), ('cesta', 11, 10), ('cesta', 12, 10), ('caja', 13, 11),
        ('flores', 6, 11), ('flores', 8, 11),
    ], {6: 'smial_farol', 8: 'smial_ventana'}),
    'hobbiton-interior-14': _smial((1, 5, 13, 11), [
        ('estante', 1, 5, 2, dict(tipo='tarros')), ('planta', 4, 5), ('chimenea', 5, 5, 3),
        ('estante', 10, 5, 3, dict(tipo='platos')),
        ('cama', 1, 6, dict(color=V)), ('alfombra', 4, 7, 5, 3, dict(color=V)), ('mesa_r', 5, 8, 2, dict(velas=2)),
        ('silla', 4, 8, dict(r='o')), ('silla', 7, 8, dict(r='e')),
        ('olla', 11, 8), ('jarra', 12, 10), ('caja', 1, 9), ('cesta', 1, 10),
        ('planta', 5, 11), ('planta', 7, 11),
    ], {2: 'smial_cuadro', 9: 'smial_cuadro', 13: 'smial_farol'}),
    # también el cuarto de Frodo, arriba de Bolsón
    'hobbiton-interior-15': _smial((1, 4, 12, 11), [
        ('cama', 1, 4, dict(color=R)), ('mesa', 3, 4, 1, 1, dict(velas=1)), ('estante', 5, 4, 5, dict(tipo='libros')),
        ('planta', 12, 4), ('alfombra', 5, 6, 3, 2, dict(color=R)), ('mesa', 12, 6, 1, 1, dict(velas=1)),
        ('planta', 1, 8), ('mesa', 2, 9, 2, 1, dict(velas=1)), ('silla', 2, 10, dict(r='s')),
        ('mesa', 10, 9, 2, 1, dict(velas=0)), ('silla', 9, 9, dict(r='o')), ('silla', 12, 9, dict(r='e')),
        ('flores', 6, 11), ('flores', 8, 11),
    ], {2: 'smial_ventana', 4: 'smial_cuadro', 11: 'smial_farol'}),
    'hobbiton-interior-16': _smial((1, 4, 13, 10), [
        ('estante', 1, 4, 3, dict(tipo='tarros')), ('saco', 4, 4), ('estante', 6, 4, 3, dict(tipo='armas')),
        ('estante', 10, 4, 3, dict(tipo='verduras')), ('saco', 13, 4),
        ('mesa', 5, 6, 4, 1, dict(velas=0)),
        ('caja', 12, 7, dict(n=2)), ('caja', 13, 7), ('saco', 12, 9), ('saco', 13, 9), ('saco', 13, 10),
        ('barril', 1, 9), ('barril', 2, 10), ('caja', 5, 10),
    ], {5: 'smial_farol', 9: 'smial_farol'}),
    # molino de agua: entramado, muelas tras la barandilla, sacos de harina
    'hobbiton-interior-17': _smial((1, 4, 12, 9), [
        ('saco', 1, 4), ('saco', 2, 4), ('saco', 3, 4), ('estante', 4, 4, 1, dict(tipo='tarros')),
        ('muela', 7, 4, dict(w=2)), ('muela', 9, 4, dict(w=2)), ('caja', 11, 4, dict(n=2)), ('caja', 12, 4),
        ('mostrador', 7, 6, 4),
        ('mesa', 2, 6, 2, 1, dict(velas=0)), ('taburete', 4, 7),
        ('barril', 11, 7), ('saco', 12, 7), ('saco', 12, 6),
        ('caja', 1, 8, dict(n=2)), ('saco', 3, 9), ('mesa', 10, 9, 2, 1, dict(velas=1)),
    ], {1: 'entramado_farol', 3: 'entramado_ventana', 6: 'entramado_farol', 10: 'entramado_ventana'},
        pared='entramado'),
    # Taberna del Dragón Verde: barra con el tabernero (7, 4) y un parroquiano en (10, 9)
    'hobbiton-interior-18': _smial((1, 4, 12, 10), [
        ('barril', 1, 4), ('barril', 2, 4), ('estante', 4, 4, 3, dict(tipo='botellas')),
        ('estante', 8, 4, 2, dict(tipo='botellas')), ('barril', 10, 4), ('chimenea', 11, 4, 2),
        ('mostrador', 4, 5, 3), ('mostrador', 8, 5, 2),
        ('mesa', 2, 6, 2, 1, dict(velas=1)), ('taburete', 1, 6), ('taburete', 4, 6),
        ('mesa', 10, 6, 2, 1, dict(velas=1)), ('taburete', 12, 6), ('taburete', 9, 6),
        ('alfombra', 6, 7, 3, 2, dict(color=V)),
        ('mesa', 2, 8, 2, 1, dict(velas=2)), ('taburete', 1, 8), ('taburete', 4, 8),
        ('mesa', 10, 8, 2, 1, dict(velas=2)), ('taburete', 12, 8),
        ('planta', 1, 10), ('barril', 12, 10),
    ], {1: 'madera_farol', 3: 'madera_ventana', 7: 'madera_farol', 10: 'madera_ventana'}, pared='madera'),
})


def construir_geo(disp):
    """Lista de (material, cuadrilátero) en unidades del mundo con origen en la esquina NO del bloque, y la
    huella bloqueada de los muebles."""
    x0, y0, x1, y1 = disp['sala']
    geo = []
    bloqueo = set()
    for m in disp['muebles']:
        tipo, *args = m
        op = args.pop() if args and isinstance(args[-1], dict) else {}
        w = d = 1
        if tipo == 'mesa':
            x, y, w, d = args
            geo += mesa(x, y, w, d, op.get('velas', 1))
        elif tipo == 'taburete':
            x, y = args
            geo += taburete(x, y)
        elif tipo == 'mesa_r':
            x, y = args[:2]
            w = d = args[2] if len(args) > 2 else 2
            geo += mesa_r(x, y, w, op.get('velas', 1))
        elif tipo == 'silla':
            x, y = args
            geo += silla(x, y, op.get('r', 'n'))
        elif tipo == 'sillon':
            x, y = args
            geo += sillon(x, y, op.get('color', 0))
        elif tipo == 'barril':
            x, y = args
            geo += barril_geo(x, y)
        elif tipo == 'tina':
            x, y = args
            w = d = 2
            geo += tina(x, y)
        elif tipo == 'mostrador':
            x, y, w = args
            geo += mostrador_geo(x, y, w)
        elif tipo == 'estante':
            x, y, w = args
            geo += estante_geo(x, y, w, op.get('tipo', 'botellas'))
        elif tipo == 'chimenea':
            x, y, w = args
            geo += chimenea(x, y, w, escudo=op.get('escudo', False), olla=op.get('olla', False))
        elif tipo == 'escalera':
            x, y, w, d = args
            geo += escalera(x, y, w, d, op.get('sube', 'oeste'))
        elif tipo == 'cama':
            x, y = args
            w, d = op.get('w', 1), 2
            geo += cama(x, y, op.get('color', 0), w)
        elif tipo == 'arcon':
            x, y = args
            geo += arcon(x, y)
        elif tipo == 'caja':
            x, y = args
            geo += caja_geo(x, y, op.get('n', 1))
        elif tipo == 'pedestal':
            x, y = args
            geo += pedestal(x, y)
        elif tipo == 'alfombra':
            x, y, w, d = args
            geo += alfombra_geo(x, y, w, d, op.get('color', 0))
            continue
        elif tipo in FIGURAS or tipo in ('olla', 'jarra'):
            x, y = args
            w = op.get('w', 1)
            alto = {'telar': 40, 'rueca': 26, 'muela': 22}.get(tipo)
            geo += deco(x, y, tipo, w, alto)
        else:
            raise KeyError(tipo)
        for j in range(d):
            for i in range(w):
                bloqueo.add((x + i, y + j))
    # suelo
    XA, XB, ZA, ZB = _t(x0), _t(x1 + 1), _t(y0), _t(y1 + 1)
    suelo = disp['suelo']
    geo.append((suelo, [(XA, 0, ZB, XA, ZB, LT), (XB, 0, ZB, XB, ZB, LT), (XB, 0, ZA, XB, ZA, LT),
                        (XA, 0, ZA, XA, ZA, LT)]))
    # paredes: fondo por módulos, laterales y remate
    Hh = ALTO_PARED
    for x in range(x0, x1 + 1):
        mod = disp.get('modulos', {}).get(x, disp['pared'])
        geo.append(('pm_' + mod, [(_t(x), 0, ZA, 0, 128, LF), (_t(x + 1), 0, ZA, 32, 128, LF),
                                  (_t(x + 1), Hh, ZA, 32, 128 - Hh * K, LF), (_t(x), Hh, ZA, 0, 128 - Hh * K, LF)]))
    base = disp['pared']
    for y in range(y0, y1 + 1):
        za, zb = _t(y), _t(y + 1)
        geo.append(('pm_' + base, [(XA, 0, zb, 0, 128, LE), (XA, 0, za, 32, 128, LE), (XA, Hh, za, 32, 128 - Hh * K, LE),
                                   (XA, Hh, zb, 0, 128 - Hh * K, LE)]))
        geo.append(('pm_' + base, [(XB, 0, za, 0, 128, LO), (XB, 0, zb, 32, 128, LO), (XB, Hh, zb, 32, 128 - Hh * K, LO),
                                   (XB, Hh, za, 0, 128 - Hh * K, LO)]))
    # murete delantero con el hueco de la puerta, pasillo hasta la salida y felpudo
    xp, yp = disp['puerta']
    ZP = _t(yp + 1)                                   # borde sur de la casilla de salida
    mur = 'madera' if suelo == 'tablas' else 'piedra'
    for xa, xb in ((XA - 6, _t(xp)), (_t(xp + 1), XB + 6)):
        geo += caja(xa, xb, ZB, ZB + 6, 0, 6, mur, tapa='negro', lados=False, k=1)
    geo.append((suelo, [(_t(xp), 0, ZP, _t(xp), ZP, LT), (_t(xp + 1), 0, ZP, _t(xp + 1), ZP, LT),
                        (_t(xp + 1), 0, ZB, _t(xp + 1), ZB, LT), (_t(xp), 0, ZB, _t(xp), ZB, LT)]))
    geo.append(('felpudo', [(_t(xp) + 1, 1, ZP - 1, 0, 32, LT), (_t(xp + 1) - 1, 1, ZP - 1, 32, 32, LT),
                            (_t(xp + 1) - 1, 1, ZP - 15, 32, 0, LT), (_t(xp) + 1, 1, ZP - 15, 0, 0, LT)]))
    # remates oscuros (grosor de los muros) en lo alto
    g = 6
    for q in ((XA - g, XB + g, ZA - g, ZA), (XA - g, XA, ZA, ZB), (XB, XB + g, ZA, ZB)):
        geo.append(('negro', [(q[0], Hh, q[3], 0, 8, LT), (q[1], Hh, q[3], 8, 8, LT), (q[1], Hh, q[2], 8, 0, LT),
                              (q[0], Hh, q[2], 0, 0, LT)]))
    # casillas pisables: la sala menos los muebles, y el pasillo de la puerta
    pisable = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)} - bloqueo
    pisable |= {(xp, y) for y in range(y1 + 1, yp + 1)}
    return geo, bloqueo, pisable


def kit():
    """{material: (A, paleta, repetir, c0)} de todo el kit."""
    t = {'tablas': tablas() + (True, 0), 'losas': losas() + (True, 0), 'madera': madera() + (True, 0),
         'tablero': tablero() + (True, 0), 'piedra': piedra() + (True, 0), 'hogar': hogar() + (False, 0),
         'barril': barril() + (True, 0), 'tapa_barril': tapa_barril() + (False, 0),
         'mostrador': mostrador() + (True, 0), 'caja': caja_madera() + (True, 0), 'cofre': cofre() + (False, 0),
         'escalon': escalones() + (True, 0), 'negro': negro() + (True, 0)}
    for c in range(3):
        t['alf%d' % c] = alfombra(c) + (False, 0)
        t['manta%d' % c] = manta(c) + (False, 0)
        t['tapiz%d' % c] = (manta(c)[0][24:56].copy(), PAL_TELA, True, 0)
    for tipo in ('botellas', 'libros', 'platos', 'tarros', 'verduras'):
        t['est_' + tipo] = estante(tipo) + (False, 0)
    for deco_ in ('', '_cuadro', '_ventana', '_farol', '_puerta'):
        t['pm_smial' + deco_] = (modulo_smial(deco_), PAL_SMIAL, False, 0)
    for tipo in ('armas', 'lena'):
        t['est_' + tipo] = tex_estante_extra(tipo) + (False, 0)
    for base in ('madera', 'piedra', 'yeso'):
        for deco_ in ('', '_farol', '_ventana'):
            t['pm_' + base + deco_] = (modulo_pared(base + deco_), PAL_PARED, False, 0)
    for deco_ in ('', '_farol', '_ventana', '_red'):
        t['pm_entramado' + deco_] = (pared_extra(deco_), PAL_PARED, False, 0)
    t['felpudo'] = alfombra(0) + (False, 0)
    for f in ('vela', 'candelabro', 'olla', 'escudo', 'brasero', 'jarra') + FIGURAS:
        t[f] = (figura(f), PAL_FIG, False, 1)
    return t


def _disp(esc):
    disp = dict(DISPOSICION[esc.id])
    sal = [e for e in esc.datos()['eventos'] if e.get('t') == 'salida'][0]
    disp['puerta'] = (sal['x'], sal['y'])
    return disp


def construir(esc):
    """Texturas, paletas y modelo del bloque de un interior con disposición propia; huella y casillas pisables."""
    disp = _disp(esc)
    geo, bloqueo, pisable = construir_geo(disp)
    k = kit()
    usados = sorted({m for m, _ in geo})
    texturas, paletas, M = [], [], {}
    for nombre in usados:
        A, pal, rep, c0 = k[nombre]
        texturas.append((nombre, 3, A.shape[1], A.shape[0], c0, H._indices_4bpp(A)))
        paletas.append((nombre + '_pl', H._paleta_bytes(H._a555(np.array(pal)))))
        M[nombre] = (nombre, C.MAT_REP if rep else C.MAT_OBJ, nombre, nombre + '_pl', A.shape[1], A.shape[0], 'c')
    grupos = {}
    for mat, q in geo:
        grupos.setdefault(mat, []).append([(X - 256, Y, Z - 256, s, t, c) for X, Y, Z, s, t, c in q])
    # opacos primero; figuras con transparencia al final
    orden = sorted(grupos, key=lambda n: (k[n][3] == 1, n))
    modelo = modelo_quads([M[n][:7] + (grupos[n],) for n in orden], esc.id[-12:].replace('-', ''), corto=True)
    return dict(texturas=texturas, paletas=paletas, modelos=[modelo], bloqueo=bloqueo, pisable=pisable,
                info=dict(bytes_texturas=sum(len(x[5]) for x in texturas), muebles=len(disp['muebles'])))


def tiene(esc):
    return esc.id in DISPOSICION


def permisos(esc, salida, d, especiales=()):
    """Permisos del interior sacados de la disposición: se pisa la sala sin los muebles y el pasillo de la
    puerta; la casilla de salida es la salida sur del juego; todo lo demás bloquea."""
    perm = [[H.P_BLOQUEO] * (esc.mw * 32) for _ in range(esc.mh * 32)]
    for x, y in d['pisable']:
        perm[esc.oy + y][esc.ox + x] = H.P_LIBRE
    perm[esc.oy + salida['y']][esc.ox + salida['x']] = H.P_SALIDA_SUR
    for x, y, v in especiales:
        perm[esc.oy + y][esc.ox + x] = v
    return perm


def libre(esc, x, y):
    """True si la casilla del arte se puede pisar con la disposición del interior."""
    if not tiene(esc):
        return None
    _, _, pisable = construir_geo(_disp(esc))
    return (x, y) in pisable
