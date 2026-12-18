"""Pasa el arte de las escenas a la escala de Pokémon Esmeralda.

Las escenas web están dibujadas con los muebles y las casas 1,5 veces más grandes que en Esmeralda (una cama de
casi 3 casillas, una puerta de 2 de ancho), y el personaje de 16x32 se veía pequeño. Todo el arte se reduce con
un factor común (FACTOR = 2/3: 3 casillas del arte son 2 del juego) para que casas, muebles y personajes queden
en la proporción de Esmeralda. Las retocaduras (quitar la puerta interior y poner un felpudo) se hacen sobre el
arte antes de reducirlo, a partir de sus propios píxeles."""
import numpy as np
from PIL import Image, ImageFilter

FACTOR = 2 / 3


def reducir(a, factor=FACTOR):
    """Reduce un arte RGB (alto, ancho, 3) con un filtro de área y un ligero realce para que siga nítido."""
    im = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
    w, h = round(im.width * factor), round(im.height * factor)
    im = im.resize((w, h), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=2))
    return np.asarray(im).astype(np.int32)


def encajar(a, izq, arriba, w, h, fondo=(10, 10, 12)):
    """Coloca el arte en un lienzo de w x h casillas, desplazado (izq, arriba) píxeles; lo que sobra es fondo."""
    out = np.zeros((h * 16, w * 16, 3), np.int32)
    out[:] = fondo
    ah, aw = a.shape[:2]
    y0, x0 = max(0, arriba), max(0, izq)
    sy, sx = y0 - arriba, x0 - izq
    hh, ww = min(ah - sy, h * 16 - y0), min(aw - sx, w * 16 - x0)
    out[y0:y0 + hh, x0:x0 + ww] = a[sy:sy + hh, sx:sx + ww]
    return out


def poner_felpudo(lienzo, felpudo, x, y):
    """Pone el felpudo del arte, reducido a 16 x 9 px, abajo en la casilla (x, y) del lienzo ya a escala."""
    im = Image.fromarray(np.clip(felpudo, 0, 255).astype(np.uint8)).resize((16, 9), Image.LANCZOS)
    lienzo = lienzo.copy()
    lienzo[y * 16 + 5:y * 16 + 14, x * 16:x * 16 + 16] = np.asarray(im)
    return lienzo


def tapar_franja(a, x0, x1, y0, y1, fx0, periodo):
    """Rellena a[y0:y1, x0:x1] repitiendo en horizontal la franja a[y0:y1, fx0:fx0+periodo] (suelo y pared)."""
    a = a.copy()
    for x in range(x0, x1):
        a[y0:y1, x] = a[y0:y1, fx0 + (x - x0) % periodo]
    return a


def quitar_circulo(a, x0, x1, y0, y1, salto, y_sombra):
    """Quita el círculo de la puerta (aro de piedra y hoja) de a[y0:y1, x0:x1] y deja la entrada abierta:
    el suelo de tablas entra hasta el felpudo. Cada fila se copia de la que está `salto` px más arriba (las
    tablas se repiten con ese paso), se oscurece poco a poco hacia dentro y, desde y_sombra (donde empieza la
    pared a los lados), los bordes del hueco llevan sombra."""
    a = a.copy()
    for y in range(y0, y1):
        a[y, x0:x1] = a[y - salto, x0:x1]
    for y in range(y0, y1):
        a[y, x0:x1] = (a[y, x0:x1] * (1 - 0.14 * (y - y0) / (y1 - y0))).astype(np.int32)
    for y in range(y_sombra, y1):
        for dx, f in ((0, .7), (1, .82), (2, .92)):
            a[y, x0 + dx] = (a[y, x0 + dx] * f).astype(np.int32)
            a[y, x1 - 1 - dx] = (a[y, x1 - 1 - dx] * f).astype(np.int32)
    return a


def bolson():
    """Bolsón Cerrado a escala de Esmeralda, 11 x 10: la entrada se queda como en el arte (hueco en la pared con
    su felpudo), solo sin el círculo de la puerta."""
    import hobbiton as H
    a = H.BOLSON.arte()[:224, :240].astype(np.int32)
    # alfombra redonda: la parte de abajo que tapaba Frodo se recompone con su simétrica de arriba
    cy = 93
    for y in range(104, 124):
        for x in range(100, 140):
            p = a[2 * cy - y, x]
            if p[1] > p[0] * 0.9 and p[1] > p[2]:      # verde de la alfombra
                a[y, x] = p
    a = quitar_circulo(a, 98, 138, 145, 179, 16, 158)
    r = reducir(a)                                   # 160 x 149
    return dict(arte=encajar(r, 8, 17, 11, 10), w=11, h=10)


def cuarto():
    """Cuarto de Frodo (dormitorio-estudio), a escala de Esmeralda, 11 x 10: entrada abierta con su felpudo."""
    import hobbiton as H
    a = H.CUARTO.arte()[:256, :240].astype(np.int32)
    # restos de Frodo pintado: el borde de abajo de la alfombra (simétrica) y una raya en el suelo
    for x in range(128, 162):
        a[114:129, x] = a[114:129, 254 - x]
    a[144:167, 135:144] = a[144:167, 149:158]
    a = quitar_circulo(a, 101, 150, 168, 211, 18, 184)
    r = reducir(a)                                   # 160 x 171
    return dict(arte=encajar(r, 5, 6, 11, 10), w=11, h=10)
