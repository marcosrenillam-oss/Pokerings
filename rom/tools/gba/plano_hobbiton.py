"""Plano de Hobbiton dibujado a mano (36 x 72 casillas), siguiendo la distribución del arte del usuario pero ordenado:
avenida central recta, calles rectas, una plaza redonda alrededor del Árbol de la Fiesta, ríos anchos, huertos, flores,
bosque espeso alrededor y las salidas previstas hacia Bree (este) y el Oeste de la Comarca (oeste).

Letras del plano (sem):
  T bosque (árboles de 2x2)   . césped   = camino   ~ agua   P puente de troncos (se cruza de este a oeste)
  r flores rojas  y flores amarillas  a flores azules   h huerto   v valla de madera   b arbusto   B edificio
Los edificios, los adornos de la fiesta y los carteles van en listas aparte.
"""
import numpy as np

W, H = 36, 72


class Plano:
    def __init__(self):
        self.s = np.full((H, W), 'T', '<U1')
        self.casas = []          # dict(tipo, x, y (puerta), an, al, pal, nombre)
        self.adornos = []        # dict(tipo, x0, y0, ...)
        self.carteles = []       # dict(x, y, texto)
        self.salidas = []        # dict(x, y, a, nombre)
        self.agua = np.zeros((H, W), bool)       # cauce del río (también bajo los puentes)
        self.ovejas = []

    # -- dibujo
    def rect(self, x0, y0, x1, y1, c, solo=None):
        z = self.s[y0:y1 + 1, x0:x1 + 1]
        if solo is None:
            z[:] = c
        else:
            z[np.isin(z, list(solo))] = c

    def h(self, x0, x1, y, c='=', ancho=1):
        self.rect(min(x0, x1), y, max(x0, x1), y + ancho - 1, c)

    def v(self, x, y0, y1, c='=', ancho=1):
        self.rect(x, min(y0, y1), x + ancho - 1, max(y0, y1), c)

    def anillo(self, cx, cy, r0, r1, c='='):
        y, x = np.mgrid[0:H, 0:W]
        d = np.hypot(x - cx, (y - cy))
        self.s[(d >= r0) & (d < r1)] = c

    def disco(self, cx, cy, r, c, solo=None):
        y, x = np.mgrid[0:H, 0:W]
        m = np.hypot(x - cx, y - cy) < r
        if solo is not None:
            m &= np.isin(self.s, list(solo))
        self.s[m] = c

    def rio(self, puntos, ancho=3):
        """Río por una línea quebrada de puntos (x, y) del centro del cauce."""
        for (xa, ya), (xb, yb) in zip(puntos, puntos[1:]):
            n = max(abs(xb - xa), abs(yb - ya)) * 4 + 1
            for t in np.linspace(0, 1, n):
                x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
                for dy in range(-ancho, ancho + 1):
                    for dx in range(-ancho, ancho + 1):
                        if abs(dx) <= (ancho - 1) / 2 and abs(dy) <= (ancho - 1) / 2:
                            xx, yy = int(round(x + dx)), int(round(y + dy))
                            if 0 <= xx < W and 0 <= yy < H:
                                self.s[yy, xx] = '~'
                                self.agua[yy, xx] = True

    def casa(self, tipo, x, y, an, al, pal, nombre, col=None, fachada=None):
        c = dict(tipo=tipo, x=x, y=y, an=an, al=al, pal=pal, nombre=nombre, fachada=fachada)
        if fachada:                               # casa de Fallarbor: la puerta es la 'p' de la fachada
            col = fachada.split('/')[-1].index('p') + 1
            assert all(len(f) + 2 == an for f in fachada.split('/'))
        if col is None:
            col = an // 2
        c['col'] = col
        c['x0'], c['y0'] = x - col, y - (al - 1)
        self.casas.append(c)
        self.rect(c['x0'], c['y0'], c['x0'] + an - 1, y, 'B')
        return c


VERDE, AMARILLA, AZUL, ROJA = 12, 7, 11, 2


def hobbiton():
    p = Plano()
    # ------------------------------------------------------------------ claros del pueblo (lo demás es bosque)
    p.rect(9, 0, 25, 8, '.')                  # jardín de Bolsón
    p.rect(2, 9, 33, 15, '.')                 # barrio norte
    p.rect(5, 16, 29, 47, '.')                # centro: huertos y plaza
    p.rect(3, 48, 29, 69, '.')                # sur
    p.rect(29, 31, 35, 34, '.')               # el camino a Bree sale por el este
    p.rect(0, 51, 4, 54, '.')                 # el camino a la Cuaderna del Oeste sale por el oeste
    # arboledas dentro del pueblo (para que no queden huecos vacíos)
    for r in ((9, 0, 10, 3), (24, 0, 25, 3), (2, 16, 4, 47), (7, 25, 10, 29), (23, 25, 26, 29), (26, 40, 29, 48),
              (3, 48, 4, 50), (3, 55, 6, 58), (12, 49, 15, 50), (12, 51, 13, 56), (19, 51, 19, 56),
              (27, 64, 29, 69), (13, 64, 15, 66), (19, 64, 20, 66)):
        p.rect(*r, 'T')
    # ------------------------------------------------------------------ río: entra por el noreste, mueve el molino
    # y gira hacia el oeste por el sur (3 casillas de ancho)
    p.rio([(35, 7), (33, 12), (32, 22), (31, 30), (31, 44), (30, 54), (28, 59), (24, 62), (12, 62), (8, 61),
           (4, 57), (2, 52), (1, 48), (0, 45)], 3)
    # ------------------------------------------------------------------ calles
    p.v(16, 5, 25, ancho=3)                   # avenida de Bolsón a la plaza (3 de ancho)
    p.h(3, 30, 14, ancho=2)                   # calle del norte
    p.v(5, 16, 53, ancho=2)                   # calle del oeste
    p.v(27, 16, 30, ancho=2)                  # calle del este
    # plaza redonda del Árbol de la Fiesta, centro (17, 32)
    p.disco(17, 32, 8.6, '.')
    p.anillo(17, 32, 6.6, 8.6)
    p.h(5, 10, 32, ancho=2)                   # de la calle del oeste a la plaza
    p.h(24, 35, 32, ancho=2)                  # de la plaza al este: el camino a Bree
    p.v(16, 40, 67, ancho=3)                  # avenida del sur (cruza el río por el vado)
    p.h(5, 15, 48, ancho=2)                   # calle del suroeste
    p.h(0, 5, 52, ancho=2)                    # camino a la Cuaderna del Oeste
    p.h(19, 28, 40, ancho=1)                  # calle del molino
    p.h(19, 25, 49)                           # calle del corral
    p.h(9, 24, 57, ancho=2)                   # calle del río
    p.h(5, 26, 68, ancho=2)                   # calle de la taberna
    # ------------------------------------------------------------------ casas (puerta en (x, y))
    p.casa('hobbit', 17, 4, 7, 5, VERDE, 'Bolsón Cerrado')
    p.v(17, 5, 5)
    for x, pal, n in ((4, VERDE, 'Casa verde del noroeste'), (10, AMARILLA, 'Casa dorada del norte'),
                      (23, ROJA, 'Casa ocre del norte'), (29, AZUL, 'Casa azul del noreste')):
        p.casa('hobbit', x, 12, 5, 4, pal, n)
        p.v(x, 13, 13)
    p.casa('hobbit', 10, 19, 5, 4, ROJA, 'Casa roja del Árbol')
    p.h(7, 10, 20)
    p.casa('hobbit', 23, 19, 5, 4, AMARILLA, 'Casa crema del puente')
    p.h(23, 26, 20)
    p.casa('hobbit', 10, 47, 5, 4, AZUL, 'Casa del jardín')
    p.casa('hobbit', 9, 55, 5, 4, VERDE, 'Casa azul del canal')
    p.v(9, 56, 56)
    p.casa('hobbit', 23, 48, 5, 4, AMARILLA, 'Casa dorada de la ribera')
    p.casa('molino', 27, 39, 4, 6, 10, 'Molino de agua', fachada='vv/pv')
    p.casa('taberna', 6, 67, 7, 5, 10, 'Taberna del Dragón Verde', fachada='v.p.v')
    p.casa('hobbit', 23, 67, 5, 4, ROJA, 'Casa ámbar del vado')
    p.casa('hobbit', 12, 67, 3, 3, AZUL, 'Almacén del vado')
    # el Árbol de la Fiesta (9 x 8) en el centro de la plaza
    p.casa('arbol', 17, 35, 9, 8, 2, 'Árbol de la Fiesta')
    p.casas[-1].update(x=None, y=None)
    # ------------------------------------------------------------------ huertos, corral y flores
    # huertos (las casillas de cultivo), cada uno rodeado de una valla con una portilla
    p.huertos = [(8, 22, 12, 23), (21, 22, 25, 23), (8, 41, 12, 42), (20, 42, 24, 43)]
    p.portillas = [(10, 21), (23, 21), (10, 40), (22, 41)]
    for x0, y0, x1, y1 in p.huertos:
        p.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, '.')
    for x0, y0, x1, y1 in p.huertos:
        p.rect(x0, y0, x1, y1, 'h', solo='.')
    p.corral = (20, 50, 28, 56)                # valla de las ovejas
    for c_, zs in {'r': [(14, 2, 14, 3), (20, 2, 20, 3), (6, 15, 7, 15)],
                   'y': [(12, 1, 13, 3), (21, 1, 22, 3)],
                   'a': [(11, 2, 11, 3), (23, 2, 23, 3)]}.items():
        for x0, y0, x1, y1 in zs:
            p.rect(x0, y0, x1, y1, c_, solo='.')
    # ------------------------------------------------------------------ la fiesta: mástiles, mesas, guirnaldas,
    # faroles; y algún detalle por el pueblo
    for (x, y), pal in zip(((12, 30), (22, 30), (12, 34), (22, 34)), (ROJA, AMARILLA, AZUL, VERDE)):
        p.adornos.append(dict(tipo='mastil', x=x, y=y, pal=pal))
    # alrededor del Árbol de la Fiesta: dos mesas de fiesta con sus bancos, y un banco a cada lado
    p.adornos += [dict(tipo='mesa', x=12, y=36, pal=AMARILLA), dict(tipo='mesa', x=20, y=36, pal=ROJA),
                  dict(tipo='banco', x=12, y=37, pal=2, args=dict(mira='norte')),
                  dict(tipo='banco', x=21, y=37, pal=2, args=dict(mira='norte')),
                  dict(tipo='banco', x=11, y=32, pal=2), dict(tipo='banco', x=22, y=32, pal=2)]
    for y in (21, 43):
        for x in range(16, 19):
            p.adornos.append(dict(tipo='guirnalda', x=x, y=y, pal=(ROJA, AMARILLA, AZUL)[x - 16]))
    for x, y in ((15, 22), (19, 22), (15, 41), (24, 38), (29, 29)):
        p.adornos.append(dict(tipo='farol', x=x, y=y, pal=AMARILLA))
    p.adornos += [dict(tipo='barril', x=10, y=67, pal=2), dict(tipo='barril', x=10, y=66, pal=2),
                  dict(tipo='sacos', x=25, y=39, pal=9),
                  dict(tipo='espantapajaros', x=11, y=22, pal=ROJA), dict(tipo='espantapajaros', x=22, y=22, pal=AZUL),
                  dict(tipo='espantapajaros', x=11, y=41, pal=AMARILLA)]
    p.carteles = [dict(x=15, y=6, texto='BOLSÓN CERRADO\nProhibida la entrada salvo por\nasuntos de la fiesta.'),
                  dict(x=34, y=31, texto='Al este: el Camino del Este,\nhacia Bree.'),
                  dict(x=7, y=51, texto='Al oeste: la Cuaderna del Oeste.'),
                  dict(x=17, y=37, texto='¡Feliz cumpleaños, señor Bilbo!\nFiesta en el Campo de la Fiesta.')]
    p.salidas = [dict(x=35, y=32, a='bree', nombre='Bree'), dict(x=0, y=52, a='oeste', nombre='Cuaderna del Oeste')]
    p.ovejas = [(22, 52), (25, 53), (27, 54), (23, 55)]
    # ------------------------------------------------------------------ vecinos (ver hobbits.py): dónde viven,
    # dónde están y cómo se mueven. mov: quieto mirando alrededor, pasea, sube y baja, va y viene.
    # rango: casillas que puede alejarse (x, y).
    p.vecinos = [
        dict(clave='gandalf', x=19, y=7, mov='mira', casa='de visita en Bolsón Cerrado (llega con su carro)'),
        dict(clave='sam', x=21, y=5, mov='pasea', rango=(2, 1), casa='Casa dorada del norte (Bolsón Bajo nº 3)'),
        dict(clave='lobelia', x=14, y=9, mov='sube_baja', rango=(0, 2),
             casa='de visita (vive en Sacovilla): ronda Bolsón Cerrado'),
        dict(clave='tio', x=11, y=13, mov='mira', casa='Casa dorada del norte (Bolsón Bajo nº 3)'),
        dict(clave='noakes', x=11, y=33, mov='mira', casa='Casa verde del noroeste'),
        dict(clave='bilbo', x=17, y=39, mov='pasea', rango=(1, 1), casa='Bolsón Cerrado (es su fiesta)'),
        dict(clave='merry', x=14, y=38, mov='pasea', rango=(1, 1), casa='invitado a la fiesta (Casa azul del noreste)'),
        dict(clave='pippin', x=21, y=39, mov='pasea', rango=(1, 1), casa='invitado a la fiesta (Casa azul del noreste)'),
        dict(clave='nina', x=11, y=27, mov='pasea', rango=(2, 2), casa='Casa roja del Árbol'),
        dict(clave='nino', x=23, y=29, mov='pasea', rango=(2, 2), casa='Casa crema del puente'),
        dict(clave='ted', x=26, y=40, mov='mira', casa='Molino de agua'),
        dict(clave='coto', x=22, y=41, mov='mira', casa='Casa dorada de la ribera'),
        dict(clave='senora', x=24, y=49, mov='va_viene', rango=(1, 0), casa='Casa dorada de la ribera'),
        dict(clave='tabernero', x=5, y=68, mov='mira', casa='Taberna del Dragón Verde'),
        dict(clave='rosita', x=9, y=68, mov='va_viene', rango=(2, 0),
             casa='Casa dorada de la ribera (sirve en la taberna)'),
    ]
    return p


def ver(p, ruta):
    from PIL import Image
    col = {'T': (34, 110, 50), '.': (120, 200, 120), '=': (225, 200, 120), '~': (70, 120, 230), 'P': (150, 90, 40),
           'B': (200, 90, 90), 'h': (120, 80, 40), 'r': (230, 60, 60), 'y': (240, 220, 60), 'a': (90, 90, 240),
           'v': (90, 60, 30), 'b': (60, 150, 60)}
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        for x in range(W):
            img[y, x] = col.get(p.s[y, x], (0, 0, 0))
    Image.fromarray(img).resize((W * 8, H * 8), Image.NEAREST).save(ruta)


if __name__ == '__main__':
    import sys
    p = hobbiton()
    ver(p, sys.argv[1])
