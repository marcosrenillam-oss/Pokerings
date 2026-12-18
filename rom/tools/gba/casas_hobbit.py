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
    """Hierba de la colina de una casa hobbit: matitas como las de los setos de Esmeralda."""
    fondo = [V3, V2, V1][nivel]
    luz = [V2, V1, V1][nivel]
    sombra = [VC, V3, V2][nivel]

    def d(big, p):
        big[:] = fondo
        for oy in range(0, 3 * p, p):
            for ox in range(0, 3 * p, p):
                for x0, y0 in ((2, 3), (10, 11)):
                    x, y = ox + x0, oy + y0
                    big[y, x + 1:x + 3] = luz
                    big[y + 1, x] = sombra; big[y + 1, x + 3] = sombra
                    big[y + 2, x + 1:x + 3] = sombra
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
    dl = ((x + 0.5 - cx * 0.8) / (w * 0.42)) ** 2 + ((y + 0.5 - h * 0.28) / (h * 0.3)) ** 2
    niv = np.where(y > base - 9, 0, np.where(dl < 0.45, 2, 1))
    _rellena_niveles(img, col, [textura_colina(n) for n in range(3)], niv)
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


# ---------------------------------------------------------------------------------------------------- molino y rueda
def molino(ancho=5, alto=4, puerta_col=1):
    """Molino de madera con tejado de paja, entramado y basamento de piedra."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    techo = 30
    # tejado de paja con aleros redondeados
    tej = (y >= 3) & (y < techo) & (x >= 1) & (x < w - 1)
    tej &= ~(_elipse(h, w, 0, 3, 6, 6) & (x < 4)) & ~(_elipse(h, w, w, 3, 6, 6) & (x > w - 4))
    _rellena(img, tej, textura_paja())
    img[tej & (y >= techo - 3)] = M
    img[tej & (y < 6)] = MO                              # cumbrera
    img[_borde(tej)] = MC
    # chimenea
    ch = (x >= w - 22) & (x < w - 14) & (y >= 0) & (y < 8)
    img[ch] = MG; img[ch & (y == 2)] = MO; img[_borde(ch)] = MC
    # muros: entramado de madera oscura con relleno de tablas
    fa = (y >= techo) & (y < h - 1) & (x >= 3) & (x < w - 3)
    _rellena(img, fa, textura_tablas(True))
    for xx in (3, 18, 34, 50, 66):
        img[fa & (x >= xx) & (x < xx + 2)] = MO
    img[fa & (y < techo + 2)] = MC
    img[fa & (y >= h - 7)] = MG                          # basamento de piedra
    img[fa & (y >= h - 7) & (((x // 5) + (y // 3)) % 2 == 0)] = CR
    img[fa & (y == h - 8)] = MC
    img[_borde(fa)] = MC
    # puerta
    pcx = puerta_col * 16 + 8
    pu = (np.abs(x + 0.5 - pcx) < 6) & (y >= h - 21) & (y < h - 1)
    img[pu] = MO
    img[pu & (np.abs(x + 0.5 - pcx) < 0.6)] = MC
    img[pu & (y == h - 12) & (x + 0.5 > pcx + 2) & (x + 0.5 < pcx + 4)] = CR
    img[_borde(pu)] = MC
    # ventanas con contraventanas
    for vx in (44, 60):
        if vx + 10 > w - 3:
            continue
        ve = (x >= vx) & (x < vx + 8) & (y >= techo + 6) & (y < techo + 14)
        img[ve] = P1
        img[ve & (x >= vx + 4)] = P2
        img[ve & ((x == vx + 4) | (y == techo + 10))] = MO
        img[_borde(ve)] = MC
        for sx in (vx - 3, vx + 8):
            sh = (x >= sx) & (x < sx + 3) & (y >= techo + 6) & (y < techo + 14)
            img[sh] = V3; img[_borde(sh)] = MC
    # sacos de harina junto a la puerta
    for sx in (pcx + 12, pcx + 19):
        sa = _elipse(h, w, sx, h - 7, 4, 5)
        img[sa] = CR; img[sa & (x + 0.5 > sx + 1)] = MG; img[_borde(sa)] = MC
    return img, img > 0


def rueda(alto=3):
    """Rueda del molino (1 casilla de ancho), de canto sobre el agua, con sus paletas."""
    w, h = 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    ru = _elipse(h, w, 8, h / 2, 7.5, h / 2 - 1)
    img[ru] = MO
    for yy in range(2, h, 4):
        img[ru & (y == yy)] = M
        img[ru & (y == yy + 1)] = MC
    img[ru & (np.abs(x + 0.5 - 8) < 1.5)] = MG
    img[ru & (np.abs(x + 0.5 - 8) < 1.5) & (np.abs(y + 0.5 - h / 2) < 3)] = MC
    img[_borde(ru)] = MC
    # espuma blanca abajo
    esp = (y >= h - 4) & ~ru
    img[esp & ((x + y) % 3 == 0)] = CR
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- taberna
def taberna(ancho=6, alto=5, puerta_col=3):
    """La taberna del Dragón Verde: tejado verde de tejas, dos hastiales con entramado, ventanas encendidas,
    farol y cartel del dragón. Con una paleta cuyos colores de puerta (10, 11) son amarillos."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    techo_h = 40
    tej = (y >= 6) & (y < techo_h) & (x >= 1) & (x < w - 1)
    _rellena(img, tej, textura_tejas_verdes())
    img[tej & (y < 9)] = V3
    img[tej & (y >= techo_h - 3)] = V3
    img[_borde(tej)] = VC
    # chimenea de piedra
    ch = (x >= 10) & (x < 18) & (y >= 0) & (y < 10)
    img[ch] = MG; img[ch & (y == 3)] = MO; img[_borde(ch)] = MC
    for gx in (w * 0.3, w * 0.72):                      # hastiales con entramado
        ha = (np.abs(x + 0.5 - gx) < (y - 8) * 0.75) & (y >= 8) & (y < techo_h + 1)
        img[ha] = CR
        img[ha & (np.abs(x + 0.5 - gx) < 1)] = MO
        img[ha & (np.abs(np.abs(x + 0.5 - gx) - (y - 8) * 0.35) < 0.8)] = MO
        img[_borde(ha)] = MO
        vg = _elipse(h, w, gx, 30, 3.5, 4)
        img[vg] = P1; img[vg & (x + 0.5 > gx)] = P2; img[_borde(vg)] = MC
    mu = (y >= techo_h) & (y < h - 1) & (x >= 3) & (x < w - 3)
    img[mu] = CR
    for xx in range(3, w - 3, 14):
        img[mu & (x >= xx) & (x < xx + 2)] = MO
    img[mu & (y >= techo_h) & (y < techo_h + 2)] = MO
    img[mu & (y >= h - 6)] = MG
    img[mu & (y >= h - 6) & (((x // 5) + (y // 3)) % 2 == 0)] = M
    img[_borde(mu)] = MC
    pcx = puerta_col * 16 + 8
    for vx in range(8, w - 12, 22):                     # ventanas encendidas
        if abs(vx + 5 - pcx) < 14:
            continue
        ve = (x >= vx) & (x < vx + 11) & (y >= techo_h + 6) & (y < techo_h + 17)
        img[ve] = P1
        img[ve & ((y > techo_h + 12) | (x > vx + 7))] = P2
        img[ve & ((x == vx + 5) | (y == techo_h + 11))] = MO
        img[_borde(ve)] = MC
    pu = ((np.abs(x + 0.5 - pcx) < 6) & (y >= h - 20) & (y < h - 1)) | _elipse(h, w, pcx, h - 20, 6, 5)
    img[pu] = MO
    img[pu & (np.abs(x + 0.5 - pcx) < 0.6)] = MC
    img[pu & (y == h - 11) & (x + 0.5 > pcx + 2) & (x + 0.5 < pcx + 4)] = P1
    img[_borde(pu)] = MC
    # farol encendido junto a la puerta
    fx = pcx - 12
    img[h - 25:h - 20, fx:fx + 4] = P1
    img[h - 26, fx:fx + 4] = MC; img[h - 20, fx:fx + 4] = MC
    # cartel colgante del dragón verde
    sx = pcx + 9
    img[techo_h + 2, sx - 1:sx + 9] = MC
    ca = (x >= sx) & (x < sx + 9) & (y >= techo_h + 4) & (y < techo_h + 12)
    img[ca] = CR
    img[ca & _elipse(h, w, sx + 4.5, techo_h + 8, 3, 2.5)] = V2
    img[ca & (x == sx + 6) & (y == techo_h + 6)] = V3
    img[_borde(ca)] = MC
    return img, img > 0


# ---------------------------------------------------------------------------------------------------- adornos
def mastil(alto=2):
    """Mástil con banderola de fiesta (los colores de puerta 10 y 11 de la paleta: cambian con ella)."""
    w, h = 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    img[2:h - 2, 6:8] = MO
    img[2:h - 2, 6] = M
    img[1, 6:8] = CR
    img[h - 3:h - 1, 4:10] = MC
    for yy in range(3, 12):                              # banderola triangular
        largo = 8 - abs(yy - 7)
        img[yy, 8:8 + largo] = P1
        img[yy, 8 + largo - 1:8 + largo] = P2
    img[3, 8:9] = P2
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
    w, h = 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    img[8:h - 2, 7:9] = MO
    img[h - 3:h - 1, 5:11] = MC
    img[2:8, 5:11] = P1
    img[4:8, 9:11] = P2
    img[1, 5:11] = MC; img[8, 5:11] = MC
    img[2:8, 5] = MC; img[2:8, 10] = MC
    img[0, 7:9] = MC
    return img, img > 0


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
