"""Piezas propias de Hobbiton dibujadas píxel a píxel con la paleta de los árboles y el césped de Esmeralda (paleta 2
del tileset General), con contorno oscuro y sombreado de 3 tonos, para que parezcan del juego.

Las superficies grandes (hierba de las colinas, hojas de las copas, tejados) usan texturas que se repiten cada 16
píxeles alineadas con la cuadrícula, como en Esmeralda: así se repiten baldosas y cabe todo en el tileset.

Índices de color de la paleta 2 de General:
 1 verde claro  2 verde  3 verde oscuro  4 contorno verde
 5 madera  6 madera gris  7 madera oscura  8 contorno marrón  9 crema
 10 puerta clara  11 puerta oscura (rojo en la paleta 2; las paletas 7, 11 y 12 los cambian por amarillo, azul, verde)
 12 césped claro  13 césped  14 césped oscuro  15 césped más oscuro
"""
import numpy as np

V1, V2, V3, VC = 1, 2, 3, 4
M, MG, MO, MC, CR = 5, 6, 7, 8, 9
P1, P2 = 10, 11
C1, C2, C3, C4 = 12, 13, 14, 15


def _elipse(h, w, cx, cy, rx, ry):
    y, x = np.mgrid[0:h, 0:w]
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def _borde(m):
    """Píxeles de m que tocan el exterior (contorno de 1 px)."""
    e = np.zeros_like(m)
    e[1:, :] |= ~m[:-1, :]; e[:-1, :] |= ~m[1:, :]; e[:, 1:] |= ~m[:, :-1]; e[:, :-1] |= ~m[:, 1:]
    e[0, :] = e[-1, :] = True; e[:, 0] = e[:, -1] = True
    return m & e


def _periodica(dibujo, p=16):
    """Dibuja en un lienzo 3x3 de p x p y se queda con el centro: textura que empalma consigo misma."""
    big = np.zeros((3 * p, 3 * p), np.uint8)
    dibujo(big, p)
    return big[p:2 * p, p:2 * p].copy()


def _mata(img, cx, cy, r, base, luz, sombra, linea, contorno=False):
    """Mata redonda de hojas o hierba al estilo de Esmeralda: base, brillo arriba a la izquierda, sombra y línea."""
    h, w = img.shape
    m = _elipse(h, w, cx, cy, r, r * 0.85)
    if contorno:
        img[m] = linea
        m = _elipse(h, w, cx, cy + 0.3, r - 1, r * 0.85 - 1)
    img[m] = base
    img[m & ~_elipse(h, w, cx - 0.7, cy - 1.2, r, r * 0.85)] = sombra
    img[m & _elipse(h, w, cx - r * 0.35, cy - r * 0.4, r * 0.45, r * 0.32)] = luz
    abajo = m & ~_elipse(h, w, cx, cy - 1, r, r * 0.85)
    img[abajo] = linea


def textura_hojas(nivel):
    """Copa de árbol: matas al tresbolillo. nivel 2 = al sol, 1 = medio, 0 = en sombra."""
    base, luz, sombra, linea = [(V3, V2, VC, VC), (V2, V1, V3, VC), (V2, V1, V1, V3)][nivel]

    def d(big, p):
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for cx, cy in ((4, 4), (12, 12), (12, 4), (4, 12)):
                    if (cx, cy) in ((12, 4), (4, 12)) and nivel == 2:
                        continue
                    _mata(big, ox + cx + (cy // 8), oy + cy, 5.2, base, luz, sombra, linea)
    return _periodica(d)


def textura_colina(nivel):
    """Hierba de la colina de una casa hobbit: fondo liso con matitas en uve, como la hierba de Esmeralda."""
    fondo = [V3, V2, V1][nivel]
    luz = [V2, V1, C1][nivel]
    sombra = [VC, V3, V2][nivel]

    def d(big, p):
        big[:] = fondo
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for x0, y0 in ((2, 3), (10, 6), (5, 11), (13, 13)):
                    x, y = ox + x0, oy + y0
                    big[y, x] = sombra; big[y, x + 2] = sombra
                    big[y + 1, x + 1] = sombra
                    big[y - 1, x + 1] = luz
    return _periodica(d)


def textura_paja(oscura=False):
    """Tejado de paja en hileras."""
    a, b, c = (M, MO, MC) if oscura else (CR, M, MO)

    def d(big, p):
        big[:] = a
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for yy in (5, 13):
                    big[oy + yy, ox:ox + p] = b
                    for xx in range(0, p, 4):
                        big[oy + yy - 1, ox + xx + (2 if yy == 13 else 0)] = b
                big[oy + 6, ox:ox + p:2] = c
                big[oy + 14, ox + 1:ox + p:2] = c
    return _periodica(d)


def textura_tejas_verdes():
    def d(big, p):
        big[:] = V2
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for yy, sx in ((3, 0), (11, 4)):
                    big[oy + yy, ox:ox + p] = V3
                    for xx in range(sx, p, 8):
                        big[oy + yy - 3:oy + yy, ox + xx] = V3
                    big[oy + yy - 3, ox:ox + p] = V1
    return _periodica(d)


def textura_tablas(vertical=True):
    def d(big, p):
        big[:] = M
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for k in (0, 8):
                    if vertical:
                        big[oy:oy + p, ox + k] = MC
                        big[oy:oy + p, ox + k + 1] = MO
                        big[oy + 3 + k // 2, ox + k + 5] = MO
                    else:
                        big[oy + k, ox:ox + p] = MC
                        big[oy + k + 1, ox:ox + p] = MO
                        big[oy + k + 4, ox + 5 + k // 2] = MO
    return _periodica(d)


def _rellena(img, masc, tex):
    """Pinta la textura (alineada con la cuadrícula) dentro de la máscara."""
    h, w = img.shape
    t = np.tile(tex, (h // 16 + 1, w // 16 + 1))[:h, :w]
    img[masc] = t[masc]


def _rellena_niveles(img, masc, texs, nivel):
    """Como _rellena pero con varias texturas según un mapa de niveles (0, 1, 2) por píxel."""
    h, w = img.shape
    for n, tex in enumerate(texs):
        t = np.tile(tex, (h // 16 + 1, w // 16 + 1))[:h, :w]
        mm = masc & (nivel == n)
        img[mm] = t[mm]


def _niveles_por_baldosa(h, w, f):
    """Nivel de luz constante dentro de cada baldosa de 8x8 (así las baldosas interiores se repiten)."""
    y, x = np.mgrid[0:h, 0:w]
    ty, tx = (y // 8) * 8 + 4, (x // 8) * 8 + 4
    return f(tx, ty)


# ---------------------------------------------------------------------------------------------------- casas hobbit
def agujero(ancho=5, alto=4, ventanas=True, chimenea=True, grande=False):
    """Casa hobbit (img, máscara) de ancho x alto casillas; la puerta en la casilla central de la última fila."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    cx = w / 2
    base = h - 3
    cup = _elipse(h, w, cx, h * 0.62, w / 2 - 0.5, h * 0.62 - 1)
    lad = (y >= h * 0.62) & (y < base + 1) & (x >= 1) & (x < w - 1)
    redondeo = _elipse(h, w, 7, base - 6, 7, 7) | (x >= 7) & (x < w - 7) | _elipse(h, w, w - 7, base - 6, 7, 7)
    lad &= redondeo | (y < base - 6)
    col = cup | lad
    # luz por baldosas: arriba a la izquierda al sol, la falda en sombra
    dl = ((x + 0.5 - cx * 0.8) / (w * 0.42)) ** 2 + ((y + 0.5 - h * 0.26) / (h * 0.3)) ** 2
    dd = ((x + 0.5 - cx) / (w / 2)) ** 2 + ((y + 0.5 - h * 0.62) / (h * 0.62)) ** 2
    niv = np.where((y > base - 9) | ((dd > 0.72) & (x > cx)), 0, np.where(dl < 0.3, 2, 1))
    _rellena_niveles(img, col, [textura_colina(n) for n in range(3)], niv)
    img[_borde(col)] = VC
    # borde de matas redondas, como las copas de los árboles de Esmeralda: cada mata con su brillo arriba a la
    # izquierda y su línea oscura debajo; un único contorno alrededor de todo
    ry_ = h * 0.62 - 1
    n_m = max(5, int(w / 8.5))
    matas = []
    for k in range(n_m):
        t = np.pi * (1.04 + 0.92 * k / (n_m - 1))
        matas.append((cx + (w / 2 - 5.0) * np.cos(t), h * 0.62 + (ry_ - 4.0) * np.sin(t)))
    for mx, my in sorted(matas, key=lambda p: p[1]):
        if mx < cx + w * 0.12:
            _mata(img, mx, my, 5.6, V1, V1, V2, V3)
        else:
            _mata(img, mx, my, 5.6, V2, V1, V3, VC)
    col = img > 0
    img[_borde(col)] = VC
    # chimenea de piedra que asoma de la colina
    if chimenea:
        chx = int(cx + w * 0.22)
        ch = (x >= chx) & (x < chx + 6) & (y >= 1) & (y < 10)
        ch &= ~_elipse(h, w, cx, h * 0.62, w / 2 - 0.5, h * 0.62 - 1) | (y < 10)
        img[ch] = MG
        img[ch & (x == chx + 4)] = MO
        img[ch & (y == 3)] = MO
        img[_borde(ch)] = MC
        img[(x >= chx - 1) & (x < chx + 7) & (y == 1)] = MC
    # fachada hundida en la colina
    fw = min(w - 16, 64 if grande else 56)
    fx0, fx1 = int(cx - fw / 2), int(cx + fw / 2)
    fy0 = base - (30 if grande else 26)
    fach = (x >= fx0) & (x < fx1) & (y >= fy0 + 6) & (y < base)
    fach |= _elipse(h, w, cx, fy0 + 10, fw / 2, 10) & (y < fy0 + 10)
    img[fach] = CR
    img[fach & (y >= base - 4)] = MG                    # zócalo de piedra
    img[fach & (y >= base - 4) & ((x // 4 + (y // 2)) % 2 == 0)] = M
    img[fach & (y < fy0 + 12) & ~_elipse(h, w, cx, fy0 + 12, fw / 2 - 2, 10)] = V3   # sombra del alero
    img[_borde(fach)] = VC
    img[fach & (y == base - 1)] = MC
    # viga de madera sobre la fachada
    viga = fach & (y >= fy0 + 9) & (y < fy0 + 12) & ~_elipse(h, w, cx, fy0 + 12, fw / 2 - 2, 10)
    img[fach & (np.abs(y - (fy0 + 13)) < 1)] = MO
    # puerta redonda con marco de madera
    r = 12 if grande else 10
    pcx, pcy = cx, base - r - 1
    marco = _elipse(h, w, pcx, pcy, r + 2.5, r + 2.5) & (y < base)
    hoja = _elipse(h, w, pcx, pcy, r, r) & (y < base)
    img[marco] = MO
    img[marco & ~hoja & (x < pcx) & (y < pcy)] = M
    img[_borde(marco | (y >= base) & marco)] = MC
    img[hoja] = P1
    img[hoja & ((x + 0.5 - pcx) ** 2 + (y + 0.5 - pcy) ** 2 > (r - 3) ** 2) & ((x > pcx) | (y > pcy + 2))] = P2
    for xl in (pcx - 4, pcx + 4):                         # tablas
        img[hoja & (np.abs(x + 0.5 - xl) < 0.6)] = P2
    img[int(pcy):int(pcy) + 3, int(pcx) - 1:int(pcx) + 1] = CR   # pomo en el centro, como la de Bolsón
    img[int(pcy) + 2, int(pcx) - 1:int(pcx) + 1] = MO
    # escalón de piedra
    esc = (y >= base - 1) & (y < h) & (np.abs(x + 0.5 - cx) < r + 1)
    img[esc] = MG
    img[esc & (y == h - 1)] = MC
    img[esc & (y == base - 1)] = CR
    # ventanas redondas con jardineras
    if ventanas:
        for vx in (cx - (24 if grande else 20), cx + (24 if grande else 20)):
            if vx - 6 < fx0 or vx + 6 > fx1:
                continue
            vcy = base - 14
            vm = _elipse(h, w, vx, vcy, 5, 5)
            vv = _elipse(h, w, vx, vcy, 3.2, 3.2)
            img[vm] = MO
            img[vv] = P1
            img[vv & (x + y > vx + vcy)] = P2
            img[vv & ((np.abs(x + 0.5 - vx) < 0.6) | (np.abs(y + 0.5 - vcy) < 0.6))] = MO
            img[_borde(vm)] = MC
            jd = (np.abs(x + 0.5 - vx) < 6) & (y >= vcy + 6) & (y < vcy + 9)
            img[jd] = MO
            img[jd & (y == int(vcy + 6)) & (x % 2 == 0)] = P1
            img[jd & (y == int(vcy + 6)) & (x % 2 == 1)] = V2
            img[_borde(jd)] = MC
    # flores del color de la puerta y un arbusto en la ladera
    for fxr, fyr in ((0.24, 0.4), (0.4, 0.3), (0.62, 0.36), (0.16, 0.6), (0.84, 0.58), (0.52, 0.48)):
        fx_, fy_ = int(w * fxr), int(h * fyr)
        if not col[fy_, fx_] or fach[max(fy_ - 3, 0):fy_ + 4, max(fx_ - 3, 0):fx_ + 4].any():
            continue
        img[fy_ - 1, fx_] = P1; img[fy_ + 1, fx_] = P2
        img[fy_, fx_ - 1] = P1; img[fy_, fx_ + 1] = P2
        img[fy_, fx_] = CR
    # parterre de flores al pie de la colina, a los dos lados de la fachada
    for xf in list(range(3, fx0 - 1, 3)) + list(range(fx1 + 2, w - 3, 3)):
        yf = base - 2 - (xf % 2)
        if not col[yf, xf]:
            continue
        img[yf, xf] = P1; img[yf - 1, xf] = CR if xf % 6 == 0 else P1; img[yf + 1, xf] = V3
        img[yf, xf + 1] = P2
    # farol junto a la puerta
    fx = int(pcx + r + 5)
    if fx + 3 < fx1:
        img[base - 18:base - 14, fx:fx + 3] = P1
        img[base - 19, fx:fx + 3] = MC
        img[base - 14, fx:fx + 3] = MC
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- árboles
def arbol_fiesta(ancho=9, alto=8):
    """El Árbol de la Fiesta: copa enorme de matas, tronco grueso con raíces y farolillos colgados.
    Va con una paleta cuyos colores de puerta (10, 11) son amarillos: los farolillos se ven encendidos."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    cx = w / 2
    copa_h = h - 34
    # tronco con raíces
    ancho_tr = 11 + np.maximum(0, y - (h - 18)) * 1.6
    tr = (np.abs(x + 0.5 - cx) < ancho_tr) & (y >= copa_h - 16) & (y < h - 4)
    img[tr] = M
    img[tr & (x + 0.5 > cx + 3)] = MO
    for xl, y0 in ((cx - 5, 0), (cx + 1, h - 26), (cx + 7, 0), (cx - 9, h - 14), (cx + 12, h - 12)):
        img[tr & (np.abs(x + 0.5 - xl) < 0.8) & (y > y0)] = MC
    img[tr & (y > h - 9) & ((x + y) % 5 == 0)] = MC
    img[_borde(tr)] = MC
    # sombra en el suelo
    som = _elipse(h, w, cx, h - 5, w * 0.36, 5) & ~tr
    img[som & ((x + y) % 2 == 0)] = C4
    # copa: borde de matas grandes alrededor de una elipse, relleno con la textura de hojas
    rx, ry = w / 2 - 6, copa_h / 2 - 3
    ccy = copa_h / 2 + 2
    forma = _elipse(h, w, cx, ccy, rx, ry)
    for t in np.linspace(0, 2 * np.pi, 22, endpoint=False):
        mx, my = cx + rx * np.cos(t), ccy + ry * np.sin(t)
        forma |= _elipse(h, w, mx, my, 9, 8)
    forma &= y < copa_h + 8
    # matas de hojas en rejilla fija (cada 16 px, filas desplazadas 8): las que comparten luz repiten baldosas
    copa = np.zeros((h, w), np.uint8)
    for fila, my in enumerate(range(-4, h, 10)):
        for mx in range(-8 + (fila % 2) * 8, w + 8, 16):
            l = (mx - cx) * 0.3 + (my - ccy)
            nivel = 2 if l < -ry * 0.35 else (1 if l < ry * 0.5 else 0)
            base_, luz_, sombra_, linea_ = [(V3, V2, VC, VC), (V2, V1, V3, VC), (V2, V1, V1, V3)][nivel]
            _mata(copa, mx + 8, my + 8, 9, base_, luz_, sombra_, linea_, contorno=True)
    img[forma] = np.where(copa[forma] > 0, copa[forma], V3)
    img[_borde(forma) & ~(tr & (y > copa_h))] = VC
    # farolillos colgando de la copa
    for fx, fy in ((cx - 34, ccy + 14), (cx - 12, ccy + 20), (cx + 14, ccy + 18), (cx + 36, ccy + 10),
                   (cx - 46, ccy - 2), (cx + 48, ccy - 4)):
        fx, fy = int(fx), int(fy)
        if 0 <= fx < w - 3 and 0 <= fy < h - 6:
            img[fy - 3:fy, fx + 1] = MC
            img[fy:fy + 4, fx:fx + 3] = P1
            img[fy + 2:fy + 4, fx + 2] = P2
            img[fy - 1, fx:fx + 3] = MC
            img[fy + 4, fx:fx + 3] = MC
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- molino y taberna
# Los dos edificios son casas de Fallarbor (tejado de paja, paredes de tablas verdes) montadas con los metatiles de
# Esmeralda en hobbiton_esm.py. Aquí sólo se dibujan los añadidos, con los colores de la paleta de las paredes de
# Fallarbor (en Hobbiton, la paleta 10):
#  1 crema  2 verde claro  3 verde  4 verde oscuro  5 gris  6 gris oscuro  7 contorno  8 contorno oscuro
#  9 agua  10 agua clara  11 amarillo  12 naranja  13 naranja oscuro  14 madera oscura
F_CREMA, F_V1, F_V2, F_V3, F_G1, F_G2, F_LIN, F_LIN2, F_AGUA, F_AGUA2, F_AM, F_NA, F_NA2, F_MAD = range(1, 15)


# Paleta del tejado de Fallarbor (en Hobbiton, la 9): maderas y cremas
#  5 crema  6 paja clara  7 paja  8 marrón muy oscuro  10 madera clara  11 madera  12 madera oscura  13 madera negra
#  14 piedra rosada  15 piedra oscura
T_CREMA, T_PAJA1, T_PAJA, T_LIN, T_M1, T_M2, T_M3, T_M4, T_P1, T_P2 = 5, 6, 7, 8, 10, 11, 12, 13, 14, 15


def _contorno(img, color):
    lleno = img > 0
    b = np.zeros_like(lleno)
    b[1:, :] |= lleno[:-1, :]; b[:-1, :] |= lleno[1:, :]; b[:, 1:] |= lleno[:, :-1]; b[:, :-1] |= lleno[:, 1:]
    img[b & ~lleno] = color


def rueda():
    """Rueda del molino vista de frente (2 x 3 casillas, paleta 9): llanta, radios, palas y cubo; abajo se hunde
    en el río y levanta espuma. A la izquierda, el eje que entra en la pared del molino."""
    w, h = 32, 48
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    cx, cy, R = 16.0, 22.0, 14.6
    dx, dy = x + 0.5 - cx, y + 0.5 - cy
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    agua = 36                                            # la línea del agua
    palas = np.zeros((h, w), bool)
    for k in range(12):
        a = k * np.pi / 6
        palas |= (np.abs(np.sin(ang - a)) * r < 1.7) & (np.cos(ang - a) > 0) & (r > R - 5.5) & (r <= R)
    llanta = (r > R - 4.2) & (r <= R - 2.2)
    img[palas] = T_M2
    img[palas & (dy < -2)] = T_M1                        # las de arriba, al sol
    img[palas & (dy > 4)] = T_M3
    img[llanta] = T_M3
    img[llanta & (dy < 0) & (dx < 0)] = T_M2
    for k in range(6):                                   # radios
        a = k * np.pi / 3 + np.pi / 6
        img[(np.abs(np.sin(ang - a)) * r < 0.85) & (np.cos(ang - a) > 0) & (r > 2.5) & (r < R - 4)] = T_M4
    img[(np.abs(dy) < 1.1) & (x < cx) & (x >= 0)] = T_M4  # el eje
    cubo = r <= 3.3
    img[cubo] = T_P2
    img[cubo & (dx + dy < -1)] = T_P1
    _contorno(img, T_LIN)
    img[y >= agua] = 0
    # espuma: una franja que rompe en la línea del agua, más ancha bajo la rueda
    rng = np.random.default_rng(5)
    for yy in range(agua - 1, agua + 6):
        semi = np.sqrt(max(R * R - (yy - cy) ** 2, 0)) + 3 - (yy - agua) * 0.8
        for xx in range(w):
            if abs(xx + 0.5 - cx) < semi:
                p = 0.9 if yy <= agua + 1 else 0.45
                if rng.random() < p:
                    img[yy, xx] = T_CREMA
    return img, img > 0


def sacos():
    """Sacos de harina apilados (paleta 9)."""
    img = np.zeros((16, 16), np.uint8)
    for cx, cy, rx, ry in ((5.0, 11.0, 4.2, 4.0), (11.0, 11.5, 4.2, 3.8), (8.0, 6.0, 4.0, 3.8)):
        e = _elipse(16, 16, cx, cy, rx, ry)
        img[e] = T_CREMA
        y, x = np.mgrid[0:16, 0:16]
        img[e & (x + 0.5 > cx + 1.2)] = T_PAJA1
        img[e & (y + 0.5 < cy - ry + 1.6)] = T_PAJA         # el nudo de arriba
        _contorno_m = _borde(e)
        img[_contorno_m] = T_PAJA
    _contorno(img, T_LIN)
    return img, img > 0


# Paleta de las paredes de Fallarbor (en Hobbiton, la 10)
F_CREMA, F_V1, F_V2, F_V3, F_G1, F_G2, F_LIN, F_LIN2, F_AGUA, F_AGUA2, F_AM, F_NA, F_NA2, F_MAD = range(1, 15)


def _dibujo(t, cod):
    filas = t.strip('\n').split('\n')
    return np.array([[cod[c] for c in f] for f in filas], np.uint8)


def cartel_dragon():
    """Cartel colgante de la taberna (1 casilla, paleta 10): un dragón verde sobre una tabla clara, colgado de una
    barra de hierro."""
    img = _dibujo("""
................
8888888888888...
.6........6.....
.6........6.....
7777777777777...
7DDDDDDDDDDD7...
7DC4CCCCC44D7...
7DC434CC434D7...
7D4Y33443334D...
7D433333333D7...
7DC44343343D7...
7DC4C4C4C4CD7...
7DDDDDDDDDDD7...
7777777777777...
................
................""", {'.': 0, '8': F_LIN2, '6': F_G2, '7': F_LIN, 'D': F_MAD, 'C': F_CREMA, '3': F_V2, '4': F_V3,
                     'Y': F_AM})
    return img, img > 0


def chimenea():
    """Chimenea de piedra sobre la cumbrera (paleta 10)."""
    img = _dibujo("""
....77777777....
....7GGGGGG7....
...7777777777...
...7GGgGGgGG7...
...7gGGGgGGg7...
...7GgGGGGgG7...
...7GGGgGGGG7...
...7gGGGGgGG7...
...7777777777...
................
................
................
................
................
................
................""", {'.': 0, '7': F_LIN, 'G': F_G1, 'g': F_G2})
    return img, img > 0


def farol_pared():
    """Farol de hierro encendido colgado en la pared (paleta 10)."""
    img = _dibujo("""
................
................
......8888......
.......77.......
......7777......
.....7AAAA7.....
.....7AYYA7.....
.....7AYYA7.....
.....7AAAA7.....
......7777......
.......77.......
................
................
................
................
................""", {'.': 0, '7': F_LIN, '8': F_LIN2, 'A': F_NA, 'Y': F_AM})
    return img, img > 0


def jardinera():
    """Jardinera bajo una ventana con flores de otoño (paleta 10)."""
    img = _dibujo("""
................
................
................
................
................
................
................
................
..A.N.A..N.A.N..
.3A3NA3A3NA3A3N.
.7777777777777..
.7MMMMMMMMMMM7..
.7777777777777..
................
................
................""", {'.': 0, '7': F_LIN, 'M': F_MAD, '3': F_V2, 'A': F_AM, 'N': F_NA2})
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- adornos
def mastil(alto=2):
    """Mástil de fiesta: palo de madera con remate dorado y un gallardete de dos puntas que ondea (colores de puerta
    10 y 11 de la paleta, que cambian con ella, y un sol crema en el centro)."""
    w, h = 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    # gallardete: de x=6 a 15, ondulado, con la cola en dos puntas
    ond = 0.9 * np.sin((x - 6) / 2.6)
    arriba, abajo = 4 + ond, 13 + ond - (x - 6) * 0.25
    ban = (x >= 6) & (x <= 15) & (y >= arriba) & (y <= abajo)
    medio = (arriba + abajo) / 2
    ban &= ~((x >= 12) & (np.abs(y - medio) < (x - 11) * 0.55))       # la muesca de la cola
    img[ban] = P1
    img[ban & (y > medio + 0.5)] = P2
    img[ban & ((x - 9) ** 2 + (y - medio + 0.5) ** 2 < 3.2)] = CR       # el sol
    img[ban & (np.abs(x - 6) < 0.5)] = P2
    # palo con remate
    img[3:h - 2, 4] = M
    img[3:h - 2, 5] = MO
    img[1:3, 4:6] = CR
    img[h - 3:h - 1, 3:7] = MG
    _contorno(img, MC)
    return img, img > 0


def guirnalda():
    """Cordel de banderines que cruza el camino (va en la capa de arriba: Frodo pasa por debajo)."""
    img = np.zeros((16, 16), np.uint8)
    cuerda = [1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 1, 1]
    for x in range(16):
        img[cuerda[x], x] = MC
    for k, x0 in enumerate((1, 9)):
        c = (P1, CR)[k] if True else P1
        for dy in range(5):
            for dx in range(5 - dy):
                xx = x0 + dx + dy // 2
                if xx < 16:
                    img[cuerda[min(xx, 15)] + 1 + dy, xx] = (P2 if dx == 4 - dy else c)
    return img, img > 0


def mesa():
    """Mesa larga de fiesta con mantel y comida (3 casillas de ancho)."""
    w, h = 48, 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    tab = (x >= 1) & (x < w - 1) & (y >= 3) & (y < 11)
    img[tab] = CR
    img[tab & (y >= 9)] = MG
    img[_borde(tab)] = MC
    for lx in (3, w - 5):
        img[11:15, lx:lx + 2] = MO
        img[14, lx:lx + 2] = MC
    for k, fx in enumerate(range(5, w - 6, 8)):          # pasteles, jarras y fruta
        if k % 3 == 0:
            p = _elipse(h, w, fx + 2, 6, 3, 2)
            img[p] = M; img[p & (y < 6)] = P1; img[_borde(p)] = MC
        elif k % 3 == 1:
            img[3:8, fx + 1:fx + 4] = MG; img[3, fx + 1:fx + 4] = CR; img[4:8, fx + 4] = MC
        else:
            for dx in (0, 3):
                p = _elipse(h, w, fx + 1 + dx, 6, 1.5, 1.5)
                img[p] = P2
    return img, img > 0


def farol(alto=2):
    """Farola de hierro con un farol encendido de cristales (colores 10 y 11 de la paleta amarilla) y pie de piedra."""
    img = _dibujo("""
................
.......88.......
......8998......
.....877778.....
....87777778....
....88888888....
....8ACCCCA8....
....8AYCCYA8....
....8AYYYYA8....
....8AYYYYA8....
....88888888....
.....877778.....
......8GM8......
......8GM8......
.....8.GM.8.....
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
......8GM8......
.....88GM88.....
.....8GGMM8.....
....8GGGMMM8....
....88888888....
................
................""", {'.': 0, '8': MC, '9': CR, '7': MO, 'A': P2, 'C': CR, 'Y': P1, 'G': MG, 'M': M})
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- puentes
# Puentes de piedra con los colores de las rocas de Esmeralda (paleta 3 del tileset General)
R_BL, R_G2, R_G3, R_G4, R_G5, R_LIN = 1, 2, 3, 4, 5, 8
R_9, R_10, R_11, R_12, R_13, R_14 = 9, 10, 11, 12, 13, 14


def _adoquines(h, w):
    y, x = np.mgrid[0:h, 0:w]
    banda = y // 4                                       # sillería que se repite cada 8 píxeles
    xo = (x + (banda % 2) * 4) % 8
    img = np.full((h, w), R_G3, np.uint8)
    img[(y % 4 == 0) | (xo == 0)] = R_G2
    img[(y % 4 == 3) | (xo == 7)] = R_G4
    return img


def _sillares(img, masc, x0=0):
    """Juntas de los sillares de un muro de piedra rosada."""
    h, w = img.shape
    y, x = np.mgrid[0:h, 0:w]
    junta = ((y % 4) == 3) | (((x + x0 + (y // 4 % 2) * 4) % 8) == 0)
    img[masc & junta] = R_12


def puente_piedra(cols, filas, horizontal, postes):
    """Puente de piedra de cols x filas casillas (incluidos pretiles y postes). horizontal: se cruza de oeste a
    este (pretil arriba, tablero, y abajo el pretil con el arco sobre el agua); si no, de norte a sur (pretiles a
    los lados). postes: casillas de las esquinas donde se puede poner un poste (las otras se dejan como están).
    Devuelve (img, masc, tablero): tablero es la máscara de casillas por las que se anda."""
    w, h = cols * 16, filas * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    tablero = np.zeros((filas, cols), bool)
    if horizontal:
        tablero[1:-1, 1:-1] = True
        tab = (y >= 16) & (y < h - 16) & (x >= 16) & (x < w - 16)
        img[tab] = _adoquines(h, w)[tab]
        img[tab & (y == 16)] = R_G5                       # sombra del pretil de atrás
        # pretil de atrás
        pa = (y >= 6) & (y < 16) & (x >= 16) & (x < w - 16)
        img[pa] = R_10; img[pa & (y < 9)] = R_9
        _sillares(img, pa & (y >= 9))
        # pretil de delante y el arco sobre el agua
        pd = (y >= h - 16) & (x >= 16) & (x < w - 16)
        img[pd] = R_11
        img[pd & (y < h - 13)] = R_9
        img[pd & (y >= h - 13) & (y < h - 10)] = R_10
        _sillares(img, pd & (y >= h - 10))
        cx, rx = w / 2, (cols - 2) * 8 - 3
        arco = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - h) / 7.5) ** 2 <= 1
        dovela = ((x + 0.5 - cx) / (rx + 2.2)) ** 2 + ((y + 0.5 - h) / 9.7) ** 2 <= 1
        img[pd & dovela & ~arco] = R_13
        img[pd & arco] = 0
        img[pd & arco & (((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - h) / 7.5) ** 2 > 0.72) & (y < h - 3)] = R_14
        esquinas = {'ai': (0, 0), 'ad': (cols - 1, 0), 'bi': (0, filas - 1), 'bd': (cols - 1, filas - 1)}
    else:
        tablero[1:-1, 1:-1] = True
        tab = (x >= 16) & (x < w - 16) & (y >= 16) & (y < h - 16)
        img[tab] = _adoquines(h, w)[tab]
        img[tab & ((x == 16) | (x == w - 17))] = R_G5
        for lado in (0, 1):
            if lado == 0:
                pr = (x >= 7) & (x < 16) & (y >= 16) & (y < h - 16)
                cara = pr & (x >= 13)
            else:
                pr = (x >= w - 16) & (x < w - 7) & (y >= 16) & (y < h - 16)
                cara = pr & (x < w - 13)
            img[pr] = R_9
            img[cara] = R_11
            img[pr & ~cara & ((y % 8) == 7)] = R_10
            img[cara & ((y % 8) == 7)] = R_12
        esquinas = {'ai': (0, 0), 'ad': (cols - 1, 0), 'bi': (0, filas - 1), 'bd': (cols - 1, filas - 1)}
    # postes en las esquinas
    for k, (cx_, cy_) in esquinas.items():
        if k not in postes:
            continue
        px = cx_ * 16 + (6 if cx_ == 0 else 0)
        py = cy_ * 16 + (2 if cy_ == 0 else 0)
        po = (x >= px) & (x < px + 10) & (y >= py) & (y < py + 13)
        img[po] = R_10
        img[po & (y < py + 4)] = R_9
        img[po & (y >= py + 10)] = R_12
        img[po & (x >= px + 7)] = R_11
    _contorno(img, R_LIN)
    # en los extremos del tablero sigue el camino: allí no se dibuja nada
    if horizontal:
        img[16:h - 16, :16] = 0; img[16:h - 16, w - 16:] = 0
    else:
        img[:16, 16:w - 16] = 0; img[h - 16:, 16:w - 16] = 0
    return img, img > 0, tablero


def banco(mira='sur'):
    """Banco de madera de dos plazas (2 casillas de ancho). mira='sur': el respaldo queda detrás, arriba;
    'norte': lo vemos por detrás, con el respaldo abajo."""
    img = _dibujo("""
................................
..888888888888888888888888888...
..8MMMMMMMMMMMMMMMMMMMMMMMMMM8..
..877777777777777777777777777 8.
..8MMMMMMMMMMMMMMMMMMMMMMMMMM8..
..877777777777777777777777777 8.
..888888888888888888888888888...
...8G8..................8G8.....
.888888888888888888888888888888.
.8MMMMMMMMMMMMMMMMMMMMMMMMMMMM8.
.8CCCCCCCCCCCCCCCCCCCCCCCCCCCC8.
.877777777777777777777777777778.
.888888888888888888888888888888.
..8G8.....................8G8...
..888.....................888...
................................""".replace(' ', '7'), {'.': 0, '8': MC, 'M': M, '7': MO, 'G': MG, 'C': CR})
    if mira == 'norte':
        img = img[::-1].copy()
        img[1:3] = img[0:2]
        img[0] = 0
    return img, img > 0


def _dibujo(t, cod):
    filas = t.strip('\n').split('\n')
    return np.array([[cod[c] for c in f] for f in filas], np.uint8)


def barril():
    img = np.zeros((16, 16), np.uint8)
    y, x = np.mgrid[0:16, 0:16]
    b = _elipse(16, 16, 8, 8.5, 6, 7)
    img[b] = M
    img[b & (x > 9)] = MO
    img[b & ((y == 4) | (y == 12))] = MC
    img[b & (y < 4)] = MO
    img[_borde(b)] = MC
    return img, img > 0


def huerto(variante=0):
    """Surcos de tierra con coles (0) o zanahorias (1), que se repiten casilla a casilla."""
    img = np.full((16, 16), MO, np.uint8)
    img[0:2, :] = M
    img[8:10, :] = M
    img[7, :] = MC
    img[15, :] = MC
    for yy in (2, 10):
        for xx in (1, 9):
            if variante == 0:
                c = _elipse(16, 16, xx + 3, yy + 2.5, 3, 2.5)
                img[c] = V2
                img[c & _elipse(16, 16, xx + 2, yy + 1.5, 1.5, 1.2)] = V1
                img[_borde(c) & (np.mgrid[0:16, 0:16][0] > yy + 2)] = V3
            else:
                img[yy:yy + 3, xx + 1] = V2
                img[yy:yy + 2, xx + 3] = V1
                img[yy + 1:yy + 3, xx + 5] = V2
                img[yy + 3, xx + 2:xx + 5] = P1
                img[yy + 4, xx + 3] = P2
    return img, np.ones((16, 16), bool)


def puente_tablas(lado):
    """Puente de tablas que se cruza de norte a sur. lado: 0 borde izquierdo, 1 centro, 2 borde derecho."""
    img = np.zeros((16, 16), np.uint8)
    img[:] = M
    for yy in range(0, 16, 4):
        img[yy, :] = MC
        img[yy + 1, :] = CR
        img[yy + 3, :] = MO
    if lado == 0:
        img[:, 0:3] = MO; img[:, 0] = MC; img[:, 2] = MC
        img[::8, 0:3] = MG
    if lado == 2:
        img[:, 13:16] = MO; img[:, 15] = MC; img[:, 13] = MC
        img[::8, 13:16] = MG
    return img, np.ones((16, 16), bool)


def espantapajaros():
    w, h = 16, 32
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    img[10:h - 2, 7:9] = MO
    img[13:15, 1:15] = MO
    img[13, 1:15] = M
    cab = _elipse(h, w, 8, 8, 4, 4)
    img[cab] = CR; img[_borde(cab)] = MC
    som = (y >= 1) & (y < 6) & (np.abs(x + 0.5 - 8) < 6 - (5 - y) * 0.2)
    img[som & (y >= 3)] = M
    img[(y == 5) & (x >= 1) & (x < 15)] = MO
    img[1:5, 5:11] = MO
    cam = (y >= 12) & (y < 20) & (x >= 4) & (x < 12)
    img[cam] = P1; img[cam & (x > 8)] = P2; img[_borde(cam)] = MC
    img[h - 2, 5:11] = MC
    return img, img > 0
