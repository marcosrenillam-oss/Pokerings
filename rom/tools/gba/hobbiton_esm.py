"""Hobbiton construido con los gráficos de Pokémon Esmeralda.

El arte del usuario (hobbiton.webp, 36 x 72 casillas de 16 px) es el plano: de él se saca qué hay en cada casilla
(camino, agua, árboles, casas hobbit, puentes...) y el mapa se monta con metatiles del propio juego:
tileset primario General y un secundario nuevo que parte del de Petalia (Petalburg) y añade lo que Esmeralda no
tiene (agujeros hobbit dibujados con las paletas y el estilo del juego, combinaciones de bordes de camino y agua).
"""
import json, os, struct
import numpy as np
from PIL import Image
from rom_gba import ROM, BASE
from tilesets import Tileset, Par, lz77

GENERAL, PETALIA, ARBORADA, FALLARBOR = 0x3df704, 0x3df71c, 0x3df7c4, 0x3df7ac
HOBBITON = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'assets', 'escenas',
                        'hobbiton')
W, H = 36, 72
N_META_PETALIA = 0x290 - 0x200          # metatiles válidos del secundario de Petalia

# capas de metatile (atributo bits 12-15)
NORMAL, CUBIERTA = 0, 1
# comportamientos
MB_NORMAL, MB_PUERTA = 0x00, 0x60

# ---------------------------------------------------------------- piezas de Esmeralda (tileset General)
CESPED = 0x001
CESPED_ORILLA = 0x002                   # césped con la orilla del estanque arriba
ARBOL = dict(si=0x1d6, si_b=0x1d4, sd=0x1d7, sd_b=0x1d5,          # mitad superior (izq./der.), _b = árbol al lado
             ii=0x1e6, ii_b=0x1e4, id=0x1e7, id_b=0x1e5,           # mitad inferior sin árbol debajo
             ii_d=0x1dc, id_d=0x1dd)                               # mitad inferior con árbol debajo
PUNTA_CESPED = (0x1ce, 0x1cf)           # césped con la copa del árbol de debajo asomando
CAMINO = [[0x118, 0x119, 0x11a], [0x120, 0x121, 0x122], [0x128, 0x129, 0x12a]]
ESTANQUE = [[0x0b0, 0x0b1, 0x0b2], [0x0b8, 0x0a1, 0x0ba]]
ESQ_INT = {(1, 0): 0x0c2, (0, 0): 0x0c0}   # esquinas interiores del estanque (césped en NE / NO)
PUENTE = dict(arriba=0x297, abajo=0x29f, izq_arriba=0x295, izq_abajo=0x29d, der_arriba=0x296, der_abajo=0x29e)
FLORES = 0x004
ARBUSTO = 0x202                         # Petalia: arbusto redondo
# casas de Fallarbor: piezas por fila y por columna (borde izq., pared lisa, puerta, ventana, borde der.)
FAL_COL = {'<': 0, '.': 1, 'p': 2, 'v': 3, '>': 4}
FAL = dict(cumbre=(0x322, 0x323, 0x323, 0x323, 0x324), paja=(0x285, 0x286, 0x286, 0x286, 0x287),
           alero=(0x28d, 0x28e, 0x29d, 0x29e, 0x28f), pared=(0x295, 0x296, 0x2a5, 0x2a6, 0x297))
SUELO_FALLARBOR = (0x205, 0x215)        # baldosas de tierra bajo las casas de Fallarbor
PUERTA_BOLSON = (17, 4)
# paletas propias: copias de la paleta 2 con otros colores de puerta (7 amarilla, 11 azul, 12 verde; 2 es la roja)
DOOR_RGB = {7: ((255, 222, 99), (214, 165, 41)), 11: ((99, 165, 239), (57, 99, 189)),
            12: ((115, 198, 74), (49, 123, 41))}


class Secundario:
    """Secundario nuevo: el de Petalia más baldosas y metatiles propios."""

    def __init__(self, rom):
        self.pri = Tileset(rom, GENERAL, 512)
        self.petalia = Tileset(rom, PETALIA, N_META_PETALIA)
        self.tiles = []
        self.pal = [list(p) for p in self.petalia.pal]
        self.metas = []
        self.attrs = []
        self._cache = {}

    def par(self):
        sec = type('S', (), {})()
        sec.pal = self.pal
        sec.metas = self.metas
        sec.attrs = self.attrs
        sec.tile = lambda i: self.tiles[i] if i < len(self.tiles) else np.zeros((8, 8), np.uint8)
        return Par(self.pri, sec)

    def meta(self, entradas, attr):
        """Añade (o reutiliza) un metatile con 8 entradas de baldosa; devuelve su número (>= 512)."""
        clave = (tuple(entradas), attr)
        if clave in self._cache:
            return self._cache[clave]
        assert len(self.metas) < 512, 'secundario lleno'
        self.metas.append(tuple(entradas)); self.attrs.append(attr)
        n = 512 + len(self.metas) - 1
        self._cache[clave] = n
        return n

    def tile(self, a):
        """Añade una baldosa 8x8 (índices de color); reutiliza si ya existe (también volteada)."""
        a = np.asarray(a, np.uint8)
        for fl, b in ((0, a), (0x400, a[:, ::-1]), (0x800, a[::-1]), (0xC00, a[::-1, ::-1])):
            k = b.tobytes()
            if k in self._tcache:
                return self._tcache[k] | fl
        for fl, b in ((0, a), (0x400, a[:, ::-1]), (0x800, a[::-1]), (0xC00, a[::-1, ::-1])):
            k = b.tobytes()
            if k in self._pcache:                   # la misma baldosa ya está en el primario (General)
                return self._pcache[k] | fl
        assert len(self.tiles) < 512, 'baldosas del secundario llenas'
        self.tiles.append(a)
        n = 512 + len(self.tiles) - 1
        self._tcache[a.tobytes()] = n
        return n

    _tcache = None

    def preparar_cache(self):
        self._tcache = {}
        for i, t in enumerate(self.tiles):
            self._tcache.setdefault(t.tobytes(), 512 + i)
        # baldosas del primario que se pueden reutilizar: todas menos las animadas (agua, flores, cascadas: 432-511)
        self._pcache = {}
        for i in range(432):
            self._pcache.setdefault(self.pri.tile(i).tobytes(), i)


# ---------------------------------------------------------------- construcción del mapa
class Mapa:
    def __init__(self, rom):
        self.sec = Secundario(rom)
        self.sec.preparar_cache()
        self.P = self.sec.par()
        self.pri = self.sec.pri
        # paletas propias: copias de la paleta 2 (verdes y maderas) con otros colores de puerta
        base = self.pri.pal[2]
        for p, cols in DOOR_RGB.items():
            if cols is None:
                continue
            pal = [list(c) for c in base]
            pal[10] = list(cols[0]); pal[11] = list(cols[1])
            self.sec.pal[p] = [_a555(c) for c in pal]
        # copas otoñales: la paleta 2 con las hojas (colores 1-4) naranjas o doradas
        for p, hojas in OTONO_RGB.items():
            pal = [list(c) for c in base]
            pal[1:5] = [list(c) for c in hojas]
            self.sec.pal[p] = [_a555(c) for c in pal]
        self.arborada = Tileset(rom, ARBORADA, 512)      # puentes de troncos (baldosas de General)
        self.malvalona = Tileset(rom, 0x3df77c, 512)     # valla de madera de la Guardería
        # casas de Fallarbor (tejado de paja y paredes de tablas): sus paletas 6 y 7 pasan a las 9 y 10 de Hobbiton
        self.fallarbor = Tileset(rom, FALLARBOR, 512)
        self.sec.pal[9] = [list(c) for c in self.fallarbor.pal[6]]
        self.sec.pal[10] = [list(c) for c in self.fallarbor.pal[7]]
        self.bloques = np.zeros((H, W), np.uint16)      # metatile
        self.colision = np.zeros((H, W), np.uint8)

    # -- metatiles compuestos por cuartos: cuarto k (0 TL, 1 TR, 2 BL, 3 BR) tomado de la plantilla elegida
    def compuesto(self, fuentes, attr=0):
        ent = [0] * 8
        for k, m in enumerate(fuentes):
            e = self.P.meta(m)
            ent[k] = e[k]; ent[4 + k] = e[4 + k]
        if all(m < 512 for m in fuentes) and len(set(fuentes)) == 1:
            return fuentes[0]
        for m in set(fuentes):
            if tuple(ent) == tuple(self.P.meta(m)):
                return m
        return self.sec.meta(ent, attr)

    def importar(self, ts, m, paletas=None, attr=None, suelo=None):
        """Copia el metatile m de otro secundario de Esmeralda (con sus baldosas propias). paletas: qué paleta de
        este secundario hace de cada paleta del secundario de origen (p. ej. {6: 9, 7: 10} para Fallarbor)."""
        ent = []
        for k, e in enumerate(ts.metas[m - 512]):
            t = e & 1023
            if suelo is not None and k < 4 and t in SUELO_FALLARBOR:
                ent.append(suelo[k])                    # la tierra de Fallarbor se cambia por lo que haya aquí
                continue
            if e and (e >> 12) >= 6:
                assert paletas and (e >> 12) in paletas, 'paleta del secundario de origen'
                e = (e & 0x0FFF) | paletas[e >> 12] << 12
            if t >= 512:
                a = ts.tile(t - 512)
                if e & 0x400: a = a[:, ::-1]
                if e & 0x800: a = a[::-1]
                e = self.sec.tile(a) | (e & 0xF000)
            ent.append(e)
        return self.sec.meta(ent, ts.attrs[m - 512] if attr is None else attr)

    def fundir(self, img, masc, pal, x0, y0):
        """Como poner, pero mezcla el dibujo con lo que ya hay en la capa de arriba (p. ej. un cartel sobre la pared
        de una casa): las baldosas de arriba que ya existen tienen que usar la misma paleta."""
        h, w = img.shape
        for cy in range(h // 16):
            for cx in range(w // 16):
                x, y = x0 + cx, y0 + cy
                b = int(self.bloques[y, x])
                ent = list(self.P.meta(b))
                for k in range(4):
                    oy, ox = cy * 16 + (k >> 1) * 8, cx * 16 + (k & 1) * 8
                    mk = masc[oy:oy + 8, ox:ox + 8]
                    if not mk.any():
                        continue
                    e = ent[4 + k]
                    base = np.zeros((8, 8), np.uint8)
                    if e & 1023:
                        assert e >> 12 == pal, 'otra paleta en la capa de arriba'
                        base = self._baldosa(e)
                    ent[4 + k] = self.sec.tile(np.where(mk, img[oy:oy + 8, ox:ox + 8], base).astype(np.uint8)) | pal << 12
                self.bloques[y, x] = self.sec.meta(ent, self.P.attr(b))

    def _baldosa(self, e):
        t = e & 1023
        a = self.pri.tile(t) if t < 512 else self.sec.tiles[t - 512]
        if e & 0x400: a = a[:, ::-1]
        if e & 0x800: a = a[::-1]
        return np.array(a, np.uint8)

    def _baldosas(self, img, masc, cy, cx, pal):
        ent = []
        for k in range(4):
            oy, ox = cy * 16 + (k >> 1) * 8, cx * 16 + (k & 1) * 8
            t = np.where(masc[oy:oy + 8, ox:ox + 8], img[oy:oy + 8, ox:ox + 8], 0).astype(np.uint8)
            ent.append(self.sec.tile(t) | pal << 12 if t.any() else 0)
        return ent

    def imagen(self, img, masc, pal=2, attr=CUBIERTA << 12 | MB_NORMAL):
        """Una casilla opaca de 16x16 (p. ej. el huerto) como metatile de una sola capa."""
        return self.sec.meta(self._baldosas(img, masc, 0, 0, pal) + [0] * 4, attr)

    def poner(self, img, masc, pal, x0, y0, colision=True, capa=CUBIERTA, comp=MB_NORMAL):
        """Pone una imagen sobre el mapa: abajo queda lo que ya había (césped, camino, agua) y la imagen va en la
        capa de arriba. capa CUBIERTA: Frodo pasa por encima; NORMAL: la imagen tapa a Frodo."""
        h, w = img.shape
        for cy in range(h // 16):
            for cx in range(w // 16):
                x, y = x0 + cx, y0 + cy
                if not masc[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16].any():
                    continue
                abajo = list(self.P.meta(int(self.bloques[y, x]))[:4])
                self.bloques[y, x] = self.sec.meta(abajo + self._baldosas(img, masc, cy, cx, pal), capa << 12 | comp)
                if colision:
                    self.colision[y, x] = 1

OTONO_RGB = {6: ((255, 206, 99), (239, 140, 49), (189, 82, 33), (99, 41, 16)),
             8: ((255, 239, 132), (231, 198, 57), (173, 140, 24), (99, 74, 0))}


def casa_fallarbor(M, x0, y0, fachada, alto):
    """Casa de Fallarbor (Esmeralda) sobre el mapa, con el suelo de Hobbiton alrededor. fachada: columnas de cada
    planta entre los bordes, de arriba abajo y separadas por '/': '.' pared, 'p' puerta, 'v' ventana. El tejado de
    paja ocupa lo que sobra del alto."""
    plantas = fachada.split('/')
    pajas = alto - 1 - 2 * len(plantas)
    assert pajas >= 0
    filas = [('cumbre', plantas[0])] + [('paja', plantas[0])] * pajas
    for pl in plantas:
        filas += [('alero', pl), ('pared', pl)]
    for fy, (f, pl) in enumerate(filas):
        for fx, c in enumerate('<' + pl + '>'):
            x, y = x0 + fx, y0 + fy
            suelo = list(M.P.meta(int(M.bloques[y, x]))[:4])
            M.bloques[y, x] = M.importar(M.fallarbor, FAL[f][FAL_COL[c]], {6: 9, 7: 10}, suelo=suelo)
            M.colision[y, x] = 1


def _a555(c):
    r, g, b = (v * 31 // 255 for v in c)
    return [(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)]


OTONO = {1: 6, 2: 8}                    # paletas de las copas otoñales (naranja, dorada)
COLOR_FLOR = {'r': 2, 'y': 7, 'a': 11}  # flores rojas (las de Esmeralda), amarillas y azules (otra paleta)


def _cambia_paleta(entradas, de, a):
    return [(e & 0x0FFF) | (a << 12) if (e >> 12) == de and e & 1023 else e for e in entradas]


def construir(rom):
    import casas_hobbit as ch
    import plano_hobbiton as ph
    from scipy import ndimage
    p = ph.hobbiton()
    sem = p.s.copy()
    M = Mapa(rom)
    # -- puentes: el camino que cruza el río. De este a oeste, troncos de Arborada; de norte a sur, tablas
    sobre = (sem == '=') & p.agua
    et, n = ndimage.label(sobre)
    for i in range(1, n + 1):
        ys, xs = np.where(et == i)
        horiz = any(0 <= xs.min() - 1 and sem[y, xs.min() - 1] == '=' and not p.agua[y, xs.min() - 1]
                    for y in set(ys.tolist()))
        sem[et == i] = 'P' if horiz else 'Q'
    # -- árboles en bloques de 2x2; algunas arboledas otoñales
    arbol = np.zeros((H, W), int)
    color = np.zeros((H, W), int)
    rng = np.random.default_rng(11)
    gruesa = rng.random((H // 4 + 2, W // 4 + 2))
    for y in range(H - 1):
        for x in range(W - 1):
            if all(sem[y + dy, x + dx] == 'T' and arbol[y + dy, x + dx] == 0 for dy in (0, 1) for dx in (0, 1)):
                arbol[y, x], arbol[y, x + 1], arbol[y + 1, x], arbol[y + 1, x + 1] = 1, 2, 3, 4
                g = gruesa[y // 4, x // 4]
                color[y:y + 2, x:x + 2] = 1 if g < 0.16 else (2 if g < 0.27 else 0)
    sem[(sem == 'T') & (arbol == 0)] = 'b'
    # -- flores sueltas por el césped
    for y in range(H):
        for x in range(W):
            if sem[y, x] == '.' and rng.random() < 0.06:
                sem[y, x] = 'rya'[rng.integers(3)]
    M.sem = sem
    es_arbol = arbol > 0
    agua = (sem == '~')
    camino = np.isin(sem, list('=PQ'))

    def A(x, y, m):
        return m[y, x] if 0 <= x < W and 0 <= y < H else True

    huerto = [M.imagen(*ch.huerto(v)) for v in (0, 1)]
    tablas = [M.imagen(*ch.puente_tablas(k)) for k in range(3)]
    for y in range(H):
        for x in range(W):
            s = sem[y, x]
            a = arbol[y, x]
            col = 0
            if a:
                izq, der, abajo = A(x - 1, y, es_arbol), A(x + 1, y, es_arbol), A(x, y + 1, es_arbol)
                m = {1: ARBOL['si_b'] if izq else ARBOL['si'],
                     2: ARBOL['sd_b'] if der else ARBOL['sd'],
                     3: ARBOL['ii_d'] if abajo else (ARBOL['ii_b'] if izq else ARBOL['ii']),
                     4: ARBOL['id_d'] if abajo else (ARBOL['id_b'] if der else ARBOL['id'])}[a]
                if color[y, x]:
                    m = M.sec.meta(_cambia_paleta(M.P.meta(m), 2, OTONO[color[y, x]]), M.P.attr(m))
                col = 1
            elif s == '~':
                n_, o, e = A(x, y - 1, agua), A(x - 1, y, agua), A(x + 1, y, agua)
                no, ne = A(x - 1, y - 1, agua), A(x + 1, y - 1, agua)
                fila = 1 if n_ else 0
                q = []
                for k in range(4):
                    lado = o if k in (0, 2) else e
                    c = 1 if lado else (0 if k in (0, 2) else 2)
                    f = fila if k < 2 else 1
                    mm = ESTANQUE[f][c]
                    if k < 2 and n_ and lado and not (no if k == 0 else ne):
                        mm = ESQ_INT.get((k, 0), mm)
                    q.append(mm)
                m = M.compuesto(q)
                col = 1
            elif s == 'P':
                arriba = A(x, y - 1, sem == 'P')
                izq, der = A(x - 1, y, sem == 'P'), A(x + 1, y, sem == 'P')
                if not izq:
                    m = PUENTE['izq_abajo'] if arriba else PUENTE['izq_arriba']
                elif not der:
                    m = PUENTE['der_abajo'] if arriba else PUENTE['der_arriba']
                else:
                    m = PUENTE['abajo'] if arriba else PUENTE['arriba']
                m = M.sec.meta(M.arborada.metas[m - 512], (M.arborada.attrs[m - 512] & 0xFF) | CUBIERTA << 12)
            elif s == 'Q':
                k = 0 if not A(x - 1, y, sem == 'Q') else (2 if not A(x + 1, y, sem == 'Q') else 1)
                m = tablas[k]
            elif s == '=':
                n_, so = A(x, y - 1, camino), A(x, y + 1, camino)
                o, e = A(x - 1, y, camino), A(x + 1, y, camino)
                q = []
                for k in range(4):
                    v = n_ if k < 2 else so
                    hz = o if k in (0, 2) else e
                    q.append(CAMINO[1 if v else (0 if k < 2 else 2)][1 if hz else (0 if k in (0, 2) else 2)])
                m = M.compuesto(q)
            elif s == 'b':
                m = M.importar(M.sec.petalia, ARBUSTO)
                col = 1
            elif s == 'h':
                y0 = y
                while y0 > 0 and sem[y0 - 1, x] == 'h':
                    y0 -= 1
                m = huerto[(y - y0) % 2]
                col = 1
            elif s in COLOR_FLOR:
                m = FLORES
                if COLOR_FLOR[s] != 2:
                    ent = M.P.meta(FLORES)
                    m = M.sec.meta(list(ent[:4]) + _cambia_paleta(ent[4:], 2, COLOR_FLOR[s]), M.P.attr(FLORES))
            else:
                m = CESPED
                if A(x, y - 1, agua) and not A(x, y - 1, es_arbol):
                    m = CESPED_ORILLA
                elif y + 1 < H and arbol[y + 1, x] in (1, 2):
                    m = PUNTA_CESPED[arbol[y + 1, x] - 1]
                    if color[y + 1, x]:
                        m = M.sec.meta(_cambia_paleta(M.P.meta(m), 2, OTONO[color[y + 1, x]]), M.P.attr(m))
            M.bloques[y, x] = m
            M.colision[y, x] = col
    # -- corral de las ovejas, con la valla de madera de Malvalona y la entrada arriba en el centro
    x0, y0, x1, y1 = p.corral
    v_h, v_ext, v_v = (M.importar(M.malvalona, m) for m in (0x291, 0x290, 0x288))
    entrada = (x0 + x1) // 2
    for x in range(x0, x1 + 1):
        for y in (y0, y1):
            if y == y0 and x in (entrada, entrada + 1):
                continue
            M.bloques[y, x] = v_ext if x in (x0, x1) else v_h
            M.colision[y, x] = 1
    for y in range(y0 + 1, y1):
        for x in (x0, x1):
            M.bloques[y, x] = v_v
            M.colision[y, x] = 1
    # -- edificios (sobre el césped o lo que haya debajo)
    for c in p.casas:
        if c['tipo'] == 'hobbit':
            img, masc = ch.agujero(c['an'], c['al'], grande=c['an'] >= 7)
        elif c['tipo'] in ('taberna', 'molino'):
            casa_fallarbor(M, c['x0'], c['y0'], c['fachada'], c['al'])
            img = None
        else:
            img, masc = ch.arbol_fiesta(c['an'], c['al'])
            c['pal'] = 7                                     # farolillos amarillos
        if img is not None:
            M.poner(img, masc, c['pal'], c['x0'], c['y0'])
        if c['tipo'] == 'molino':                            # la rueda, en el agua junto al molino
            wx = c['x0'] + c['an']
            assert all(M.sem[c['y0'] + c['al'] - 4 + k, wx + d] == '~' for k in range(3) for d in (0, 1)), 'la rueda va en el agua'
            M.poner(*ch.rueda(), 9, wx, c['y0'] + c['al'] - 4)
            for k in range(3):
                M.colision[c['y0'] + c['al'] - 4 + k, wx:wx + 2] = 1
        if c['tipo'] == 'taberna':
            abajo = c['y0'] + c['al'] - 1
            M.fundir(*ch.cartel_dragon(), 10, c['x0'] + c['col'] + 1, abajo)     # el cartel del dragón
            M.fundir(*ch.farol_pared(), 10, c['x0'] + c['col'] - 1, abajo)       # farol al otro lado de la puerta
            M.fundir(*ch.chimenea(), 10, c['x0'] + 1, c['y0'])
            M.fundir(*ch.chimenea(), 10, c['x0'] + c['an'] - 2, c['y0'])
        if c['fachada']:                                     # jardineras bajo las ventanas de la planta baja
            for k, ch_ in enumerate(c['fachada'].split('/')[-1]):
                if ch_ == 'v':
                    M.fundir(*ch.jardinera(), 10, c['x0'] + 1 + k, c['y0'] + c['al'] - 1)
        if c['x'] is not None:
            px, py = c['x'], c['y']
            M.bloques[py, px] = M.sec.meta(M.P.meta(int(M.bloques[py, px])), (CUBIERTA << 12) | MB_PUERTA)
            M.colision[py, px] = 0
    # -- adornos
    for d in p.adornos:
        t, x, y, pal = d['tipo'], d['x'], d['y'], d['pal']
        if t in ('mastil', 'farol', 'espantapajaros'):
            img, masc = getattr(ch, t)()
            M.poner(img[:16], masc[:16], pal, x, y, colision=False, capa=NORMAL)    # lo de arriba tapa a Frodo
            M.poner(img[16:], masc[16:], pal, x, y + 1)
        elif t == 'guirnalda':
            M.poner(*ch.guirnalda(), pal, x, y, colision=False, capa=NORMAL)
        else:
            M.poner(*getattr(ch, t)(), pal, x, y)
    # -- carteles (el de madera de Esmeralda)
    for d in p.carteles:
        M.bloques[d['y'], d['x']] = 0x01b
        M.colision[d['y'], d['x']] = 1
    M.carteles, M.salidas, M.ovejas, M.corral = p.carteles, p.salidas, p.ovejas, p.corral
    M.edif = p.casas
    M.plano = p
    _comprobar(M)
    return M


def _comprobar(M):
    """Todo el pueblo se puede recorrer desde la puerta de Bolsón: cada puerta, cada salida y cada camino."""
    inicio = (PUERTA_BOLSON[0], PUERTA_BOLSON[1] + 1)
    vist, pila = {inicio}, [inicio]
    while pila:
        x, y = pila.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < W and 0 <= n[1] < H and n not in vist and not M.colision[n[1], n[0]]:
                vist.add(n); pila.append(n)
    malos = []
    for c in M.edif:
        if c['x'] is not None and (c['x'], c['y'] + 1) not in vist:
            malos.append(c['nombre'])
    for s in M.salidas:
        if (s['x'], s['y']) not in vist:
            malos.append('salida ' + s['nombre'])
    sueltos = [(x, y) for y in range(H) for x in range(W) if M.sem[y, x] in '=PQ' and not M.colision[y, x]
               and (x, y) not in vist]
    assert not malos and not sueltos, (malos, sueltos[:20])
    M.alcanzables = vist


def vista(M, ruta, escala=1):
    P = M.sec.par()
    img = np.zeros((H * 16, W * 16, 3), np.uint8)
    for y in range(H):
        for x in range(W):
            P.dibuja_meta(int(M.bloques[y, x]), img, x * 16, y * 16)
    im = Image.fromarray(img)
    if escala != 1:
        im = im.resize((W * 16 * escala, H * 16 * escala), Image.NEAREST)
    im.save(ruta)
    return im


if __name__ == '__main__':
    import sys
    rom = ROM(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'base', 'esmeralda-bpee.gba'),
                   'rb').read())
    M = construir(rom)
    vista(M, sys.argv[1] if len(sys.argv) > 1 else 'hobbiton_esm.png')
    print('metatiles secundario', len(M.sec.metas), 'baldosas', len(M.sec.tiles))


def rejilla_colision(M):
    """Filas de texto ('#' bloqueado) como las ve el juego, con las puertas cerradas salvo la de Bolsón."""
    col = [['#' if M.colision[y, x] else '.' for x in range(W)] for y in range(H)]
    for c in M.edif:
        if c['x'] is not None and (c['x'], c['y']) != PUERTA_BOLSON:
            col[c['y']][c['x']] = '#'
    return [''.join(f) for f in col]
