"""Agujeros hobbit dibujados píxel a píxel con la paleta de los árboles y el césped de Esmeralda (paleta 2 del
tileset General), con su contorno oscuro y su sombreado de 3 tonos, para que parezcan un edificio más del juego.

Índices de color de la paleta 2 de General:
 1 verde claro  2 verde  3 verde oscuro  4 contorno verde
 5 madera  6 madera gris  7 madera oscura  8 contorno marrón  9 crema
 10 puerta clara  11 puerta oscura (rojo en la paleta 2; otras paletas cambian estos dos)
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


def _textura_hierba(img, m, sem=0):
    """Matas pequeñas como las de los setos de Esmeralda: arco claro arriba y sombra debajo."""
    h, w = m.shape
    rng = np.random.default_rng(sem)
    for yy in range(3, h - 3, 5):
        for xx in range((yy // 5) % 2 * 4 + 2, w - 3, 8):
            x0 = xx + rng.integers(-1, 2)
            if m[yy, x0] and m[yy + 1, x0 + 2] and img[yy, x0] == V2:
                img[yy, x0 + 1] = V1; img[yy, x0 + 2] = V1
                img[yy + 1, x0] = V3; img[yy + 1, x0 + 3] = V3
                img[yy + 2, x0 + 1] = V3; img[yy + 2, x0 + 2] = V3


def agujero(ancho=5, alto=4, ventanas=True, sem=0):
    """Devuelve (img, mascara) de ancho x alto casillas; la puerta queda en la casilla central de la última fila."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    cx = w / 2
    base = h - 3                                # el umbral de la puerta
    # colina: cúpula + laderas que bajan hasta el suelo con las esquinas redondeadas
    cup = _elipse(h, w, cx, h * 0.62, w / 2 - 0.5, h * 0.62 - 1)
    lad = (y >= h * 0.62) & (y < base + 1) & (x >= 1) & (x < w - 1)
    redondeo = _elipse(h, w, 7, base - 6, 7, 7) | (x >= 7) & (x < w - 7) | _elipse(h, w, w - 7, base - 6, 7, 7)
    lad &= redondeo | (y < base - 6)
    col = cup | lad
    img[col] = V2
    # luz arriba a la izquierda (franja curva), sombra en la parte baja
    d = ((x + 0.5 - cx * 0.85) / (w * 0.42)) ** 2 + ((y + 0.5 - h * 0.30) / (h * 0.30)) ** 2
    img[col & (d < 0.20)] = V1
    img[col & (d >= 0.20) & (d < 0.32) & ((x + y) % 2 == 0)] = V1
    img[col & (y > base - 9)] = V3
    img[col & (y > base - 12) & (y <= base - 9) & ((x + y) % 2 == 0)] = V3
    _textura_hierba(img, col & (img == V2), sem)
    img[_borde(col)] = VC
    # fachada hundida en la colina: arco de madera clara alrededor de la puerta
    fw = min(w - 16, 56)
    fx0, fx1 = int(cx - fw / 2), int(cx + fw / 2)
    fy0 = base - 26
    fach = (x >= fx0) & (x < fx1) & (y >= fy0 + 6) & (y < base)
    fach |= _elipse(h, w, cx, fy0 + 10, fw / 2, 10) & (y < fy0 + 10)
    img[fach] = CR
    img[fach & (y >= base - 4)] = M                     # zócalo de piedra
    img[fach & (y < fy0 + 12) & ~_elipse(h, w, cx, fy0 + 12, fw / 2 - 2, 10)] = V3   # sombra del alero
    img[_borde(fach)] = VC
    img[fach & (y == base - 1)] = MC
    # puerta redonda con marco de madera
    pcx, pcy, r = cx, base - 11, 10
    marco = _elipse(h, w, pcx, pcy, r + 2.5, r + 2.5) & (y < base)
    hoja = _elipse(h, w, pcx, pcy, r, r) & (y < base)
    img[marco] = MO
    img[marco & ~hoja & (x < pcx) & (y < pcy)] = M
    img[_borde(marco | (y >= base) & marco)] = MC
    img[hoja] = P1
    img[hoja & ((x + 0.5 - pcx) ** 2 + (y + 0.5 - pcy) ** 2 > (r - 3) ** 2) & ((x > pcx) | (y > pcy + 2))] = P2
    for xl in (pcx - 4, pcx + 4):                         # tablas
        img[hoja & (np.abs(x + 0.5 - xl) < 0.6)] = P2
    img[int(pcy):int(pcy) + 2, int(pcx) + 4:int(pcx) + 6] = CR   # pomo
    img[int(pcy) + 1, int(pcx) + 5] = MO
    # escalón de piedra
    esc = (y >= base - 1) & (y < h) & (np.abs(x + 0.5 - cx) < 11)
    img[esc] = MG
    img[esc & (y == h - 1)] = MC
    img[esc & (y == base - 1)] = CR
    # ventanas redondas a los lados de la puerta
    if ventanas:
        for vx in (cx - 20, cx + 20):
            if vx - 6 < fx0 or vx + 6 > fx1:
                continue
            vcy = base - 14
            vm = _elipse(h, w, vx, vcy, 5, 5)
            vv = _elipse(h, w, vx, vcy, 3.2, 3.2)
            img[vm] = MO
            img[vv] = C1
            img[vv & (x + y < vx + vcy - 1)] = 1
            img[vv & (np.abs(x + 0.5 - vx) < 0.6)] = MO
            img[_borde(vm)] = MC
            img[vm & (y == int(vcy + 5))] = MC
            # jardinera bajo la ventana
            jd = (np.abs(x + 0.5 - vx) < 6) & (y >= vcy + 6) & (y < vcy + 9)
            img[jd] = MO
            img[jd & (y == int(vcy + 6)) & (x % 2 == 0)] = P1
            img[jd & (y == int(vcy + 6)) & (x % 2 == 1)] = V2
    masc = img > 0
    return img, masc


def _racimo(img, cx, cy, r, y, x, luz=0.5):
    """Racimo de hojas como los de las copas de Esmeralda. luz: 1 arriba a la izquierda de la copa, 0 abajo."""
    hh, ww = img.shape
    m = _elipse(hh, ww, cx, cy, r, r * 0.8)
    img[m] = V3
    if luz > 0.25:
        img[m & _elipse(hh, ww, cx - 0.5, cy - 2, r - 1.5, r * 0.8 - 2.5)] = V2
    if luz > 0.6:
        img[m & _elipse(hh, ww, cx - r * 0.3, cy - r * 0.35, r * 0.4, r * 0.3)] = V1
    img[m & ~_elipse(hh, ww, cx, cy - 1, r, r * 0.8)] = VC
    return m


def arbol_grande(ancho=8, alto=7):
    """El Árbol de la Fiesta: copa enorme de racimos, tronco grueso con raíces."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    cx = w / 2
    copa_h = h - 30
    # tronco y raíces
    tr = (np.abs(x + 0.5 - cx) < 9 + np.maximum(0, (y - (h - 14))) * 1.2) & (y >= copa_h - 10) & (y < h - 3)
    img[tr] = M
    img[tr & (x + 0.5 > cx + 2)] = MO
    img[tr & (np.abs(x + 0.5 - cx + 3) < 1)] = MO
    img[tr & (np.abs(x + 0.5 - cx - 6) < 1) & (y > h - 16)] = MC
    img[_borde(tr)] = MC
    # sombra en el suelo
    som = _elipse(h, w, cx, h - 5, w * 0.30, 5) & ~tr
    img[som & ((x + y) % 2 == 0)] = C4
    # copa: filas de racimos al tresbolillo, de atrás (arriba) hacia delante (abajo)
    forma = _elipse(h, w, cx, copa_h / 2 + 2, w / 2 - 2, copa_h / 2)
    rng = np.random.default_rng(5)
    filas = np.arange(7, copa_h, 8)
    for i, cy in enumerate(filas):
        for cxx in np.arange(3 + (i % 2) * 6, w, 12):
            jx, jy = rng.integers(-2, 3), rng.integers(-1, 2)
            if forma[int(min(cy, h - 1)), int(min(cxx, w - 1))]:
                luz = 1 - (0.75 * cy / copa_h + 0.35 * cxx / w) + rng.uniform(-0.15, 0.15)
                _racimo(img, cxx + jx, cy + jy, 7 + rng.uniform(-0.5, 1.5), y, x, luz)
    m = img > 0
    img[_borde(m) & (y < h - 12)] = VC
    return img, img > 0


def molino(ancho=5, alto=4):
    """Molino de madera con tejado de paja (la puerta en la columna 1 de la última fila)."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    # tejado de paja
    tej = (y >= 2) & (y < 30) & (x >= 1) & (x < w - 1)
    img[tej] = CR
    for yy in range(4, 30, 4):
        img[tej & (y == yy)] = M
    img[tej & (y >= 26)] = M
    img[tej & (y >= 2) & (y < 5)] = MO                  # cumbrera
    img[_borde(tej)] = MC
    # chimenea
    ch = (x >= w - 20) & (x < w - 12) & (y >= 0) & (y < 8)
    img[ch] = MG; img[_borde(ch)] = MC
    # fachada de tablas
    fa = (y >= 30) & (y < h - 1) & (x >= 3) & (x < w - 3)
    img[fa] = MO
    for xx in range(6, w - 3, 5):
        img[fa & (x == xx)] = MG
        img[fa & (x == xx + 1)] = M
    img[fa & (y < 33)] = MC
    img[fa & (y >= h - 6)] = MG                         # zócalo de piedra
    img[_borde(fa)] = MC
    # puerta (columna 1)
    pu = (x >= 19) & (x < 29) & (y >= h - 22) & (y < h - 1)
    img[pu] = MO
    img[pu & (x == 23)] = MC
    img[_borde(pu)] = MC
    # ventana
    ve = (x >= 40) & (x < 52) & (y >= 36) & (y < 46)
    img[ve] = C1; img[ve & ((x == 46) | (y == 41))] = MO; img[_borde(ve)] = MC
    # saco de harina
    sa = _elipse(h, w, 60, h - 8, 5, 6)
    img[sa] = CR; img[_borde(sa)] = MC
    return img, img > 0


def rueda(alto=2):
    """Rueda del molino (1 casilla de ancho) sobre el agua."""
    w, h = 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    ru = _elipse(h, w, 8, h / 2, 7.5, h / 2 - 1)
    img[ru] = MO
    for yy in range(2, h, 4):
        img[ru & (y == yy)] = M
    img[ru & (np.abs(x + 0.5 - 8) < 1.2)] = MG
    img[_borde(ru)] = MC
    return img, img > 0


def taberna(ancho=6, alto=5, puerta_col=4):
    """La taberna del Dragón Verde: tejado verde a dos aguas, entramado de madera y ventanas encendidas.
    Usa una paleta cuyos colores de puerta (10, 11) son amarillos: ventanas iluminadas."""
    w, h = ancho * 16, alto * 16
    img = np.zeros((h, w), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    techo_h = 40
    # tejado verde con dos hastiales
    tej = (y >= 4) & (y < techo_h) & (x >= 1) & (x < w - 1)
    img[tej] = V2
    for yy in range(8, techo_h, 6):
        img[tej & (y == yy)] = V3
    img[tej & (y < 10)] = V1
    img[tej & (y >= techo_h - 4)] = V3
    img[_borde(tej)] = VC
    for gx in (w * 0.28, w * 0.72):                     # hastiales
        ha = (np.abs(x + 0.5 - gx) < (y - 10) * 0.7) & (y >= 10) & (y < techo_h + 2)
        img[ha] = CR
        img[ha & (np.abs(x + 0.5 - gx) < 1)] = MO
        img[_borde(ha)] = MO
        vg = _elipse(h, w, gx, 30, 3.5, 4)
        img[vg] = P1; img[_borde(vg)] = MC
    # muros de entramado
    mu = (y >= techo_h) & (y < h - 1) & (x >= 3) & (x < w - 3)
    img[mu] = CR
    for xx in range(3, w - 3, 12):
        img[mu & (x >= xx) & (x < xx + 2)] = MO
    img[mu & (y >= techo_h) & (y < techo_h + 2)] = MO
    img[mu & (y >= h - 5)] = MG
    img[_borde(mu)] = MC
    # ventanas iluminadas
    for vx in range(10, w - 10, 24):
        if abs(vx + 6 - (puerta_col * 16 + 8)) < 12:
            continue
        ve = (x >= vx) & (x < vx + 10) & (y >= techo_h + 6) & (y < techo_h + 16)
        img[ve] = P1
        img[ve & ((y > techo_h + 11) | (x > vx + 6))] = P2
        img[ve & (x == vx + 5)] = MO
        img[_borde(ve)] = MC
    # puerta de arco
    pcx = puerta_col * 16 + 8
    pu = ((np.abs(x + 0.5 - pcx) < 6) & (y >= h - 20) & (y < h - 1)) | _elipse(h, w, pcx, h - 20, 6, 5)
    img[pu] = MO
    img[pu & (np.abs(x + 0.5 - pcx) < 0.6)] = MC
    img[_borde(pu)] = MC
    # cartel del dragón
    ca = (x >= pcx + 9) & (x < pcx + 15) & (y >= h - 26) & (y < h - 20)
    img[ca] = V2; img[_borde(ca)] = MC
    return img, img > 0
