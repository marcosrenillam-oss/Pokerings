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

GENERAL, PETALIA, ARBORADA = 0x3df704, 0x3df71c, 0x3df7c4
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


# ---------------------------------------------------------------- el plano a partir del arte
def plano():
    arte = np.array(Image.open(os.path.join(HOBBITON, 'hobbiton.webp')).convert('RGB')).astype(int)
    alto = np.array(Image.open(os.path.join(HOBBITON, 'hobbiton.alto.png')))[..., 3] > 0
    d = json.load(open(os.path.join(HOBBITON, 'hobbiton.json')))
    r, g, b = arte[..., 0], arte[..., 1], arte[..., 2]
    agua = (b > r + 40) & (b > g)
    arena = (r > 170) & (g > 110) & (b < 130) & (r > g + 15)
    lum = (r * 3 + g * 6 + b) / 10
    oscuro = (g > r) & (g >= b) & (lum < 105)          # follaje oscuro: copas de árbol
    f = lambda m: m.reshape(H, 16, W, 16).mean(axis=(1, 3))
    fa, fp, fal, fo = f(agua), f(arena), f(alto), f(oscuro)
    sem = np.full((H, W), '.', '<U1')
    sem[(fal > 0.3) | (fo > 0.4)] = 'T'
    sem[fp > 0.22] = '='
    sem[fa > 0.25] = '~'
    # fuera manchas azules sueltas (puertas y flores azules): el río son grupos grandes
    from scipy import ndimage
    et, n = ndimage.label(sem == '~')
    for i in range(1, n + 1):
        if (et == i).sum() < 6:
            sem[et == i] = '.'
    return sem, d, dict(agua=fa, camino=fp, alto=fal)


# ---------------------------------------------------------------- casas
PUERTA_BOLSON = (17, 4)
CORRAL = (21, 62, 29, 66)               # x0, y0, x1, y1 del corral de las ovejas (valla)
CORRAL_PUERTA = (25,)
CASA_ESMERALDA = [[0x008, 0x009, 0x009, 0x00a], [0x010, 0x011, 0x011, 0x012],   # casa de tejado rojo de General
                  [0x018, 0x019, 0x00b, 0x01a], [0x020, 0x021, 0x013, 0x022]]   # puerta en la columna 1
COLOR_PUERTA = {'verde': 12, 'turquesa': 11, 'azul': 11, 'dorada': 7, 'ocre': 7, 'ámbar': 7, 'crema': 7,
                'roja': 2, 'rojo': 2}
DOOR_RGB = {2: None, 7: ((255, 222, 99), (214, 165, 41)), 11: ((99, 165, 239), (57, 99, 189)),
            12: ((115, 198, 74), (49, 123, 41))}


def casas(d):
    """Lista de edificios a partir de las puertas del arte."""
    lista = []
    for e in d['eventos']:
        if e['t'] != 'puerta':
            continue
        x, y = e['x'], e['y']
        nombre = e['nombre']
        if (x, y) == PUERTA_BOLSON:
            lista.append(dict(tipo='hobbit', x=x, y=y, an=7, al=5, pal=12, nombre=nombre))
        elif 'Taberna' in nombre:
            lista.append(dict(tipo='taberna', x=x, y=y, an=6, al=5, col=4, pal=7, nombre=nombre))
        elif 'Molino' in nombre:
            lista.append(dict(tipo='molino', x=x, y=y, an=5, al=4, col=1, pal=2, nombre=nombre))
        elif 'Almacén' in nombre:
            lista.append(dict(tipo='hobbit', x=x, y=y, an=3, al=3, pal=7, nombre=nombre))
        else:
            pal = 2
            for k, v in COLOR_PUERTA.items():
                if k in nombre.lower():
                    pal = v
            lista.append(dict(tipo='hobbit', x=x, y=y, an=5, al=4, pal=pal, nombre=nombre))
    for c in lista:
        if c['tipo'] == 'hobbit':
            c['x0'], c['y0'] = c['x'] - c['an'] // 2, c['y'] - (c['al'] - 1)
        else:
            c['x0'], c['y0'] = c['x'] - c['col'], c['y'] - (c['al'] - 1)
    # el Árbol de la Fiesta, en el centro del pueblo
    lista.append(dict(tipo='arbol', x=None, y=None, an=8, al=7, x0=13, y0=29, pal=2, nombre='Árbol de la Fiesta'))
    return lista


def encajar(lista, sem):
    """Reduce las casas hobbit que pisan agua u otra casa (5x4 -> 5x3 -> 3x3)."""
    ocupado = np.zeros((H, W), bool)
    for c in sorted(lista, key=lambda c: -c['an'] * c['al']):
        if c['tipo'] == 'hobbit' and (c['x'], c['y']) != PUERTA_BOLSON:
            for an, al in ((c['an'], c['al']), (5, 3), (3, 3)):
                x0, y0 = c['x'] - an // 2, c['y'] - (al - 1)
                zona = (slice(max(y0, 0), y0 + al), slice(max(x0, 0), x0 + an))
                arriba = (slice(max(y0, 0), y0 + al - 1), zona[1])       # sin la fila de la puerta
                if x0 >= 0 and x0 + an <= W and not ocupado[zona].any() and not (sem[zona] == '~').any() and \
                        (sem[arriba] == '=').sum() <= 1:
                    break
            c.update(an=an, al=al, x0=x0, y0=y0)
        ocupado[c['y0']:c['y0'] + c['al'], c['x0']:c['x0'] + c['an']] = True
    return lista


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
        self.arborada = Tileset(rom, ARBORADA, 512)
        self.malvalona = Tileset(rom, 0x3df77c, 512)     # valla de madera de la Guardería    # de aquí salen los puentes de troncos (baldosas de General)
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

    def importar(self, ts, m):
        """Copia el metatile m de otro secundario de Esmeralda (con sus baldosas propias; paletas del primario)."""
        ent = []
        for e in ts.metas[m - 512]:
            t = e & 1023
            assert t < 512 or (e >> 12) < 6, 'paleta del secundario de origen'
            if t >= 512:
                a = ts.tile(t - 512)
                if e & 0x400: a = a[:, ::-1]
                if e & 0x800: a = a[::-1]
                e = self.sec.tile(a) | (e & 0xF000)
            ent.append(e)
        return self.sec.meta(ent, ts.attrs[m - 512])

    def encima(self, img, masc, pal, fondo_meta, attr=CUBIERTA << 12 | MB_NORMAL):
        """Metatiles con el fondo original del juego abajo (p. ej. agua) y la imagen en la capa de arriba."""
        h, w = img.shape
        ids = np.zeros((h // 16, w // 16), int)
        abajo = list(self.P.meta(fondo_meta)[:4])
        for cy in range(h // 16):
            for cx in range(w // 16):
                arriba = []
                for k in range(4):
                    oy, ox = cy * 16 + (k >> 1) * 8, cx * 16 + (k & 1) * 8
                    t = np.where(masc[oy:oy + 8, ox:ox + 8], img[oy:oy + 8, ox:ox + 8], 0).astype(np.uint8)
                    arriba.append(self.sec.tile(t) | pal << 12 if t.any() else 0)
                ids[cy, cx] = self.sec.meta(abajo + arriba, attr)
        return ids

    def imagen_a_metatiles(self, img, masc, pal, fondo_meta=CESPED, attr=CUBIERTA << 12 | MB_NORMAL):
        """Convierte una imagen (índices de la paleta 2) en metatiles nuevos sobre un fondo. Devuelve matriz de ids."""
        h, w = img.shape
        cesped = self.P.meta(fondo_meta)
        ids = np.zeros((h // 16, w // 16), int)
        for cy in range(h // 16):
            for cx in range(w // 16):
                ent = []
                for k in range(4):
                    oy, ox = cy * 16 + (k >> 1) * 8, cx * 16 + (k & 1) * 8
                    fondo = self.pri.tile(cesped[k] & 1023)
                    if cesped[k] & 0x400: fondo = fondo[:, ::-1]
                    if cesped[k] & 0x800: fondo = fondo[::-1]
                    t = fondo.copy()
                    mm = masc[oy:oy + 8, ox:ox + 8]
                    t[mm] = img[oy:oy + 8, ox:ox + 8][mm]
                    p = (cesped[k] >> 12) if not mm.any() else pal
                    ent.append(self.sec.tile(t) | p << 12)
                ids[cy, cx] = self.sec.meta(ent + [0, 0, 0, 0], attr)
        return ids


def _a555(c):
    r, g, b = (v * 31 // 255 for v in c)
    return [(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)]


def _unir_caminos(sem, arbol, edif):
    """Todos los senderos tienen que poder recorrerse: si árboles o arbustos dejan un trozo de camino aislado, se
    quitan los que hay entre medias (por el camino más corto desde la zona principal)."""
    import heapq
    inicio = (PUERTA_BOLSON[0], PUERTA_BOLSON[1] + 1)

    def coste(x, y):
        c = sem[y, x]
        if c in '.=P':
            return 1
        if c in 'Tb':
            return 25
        return None

    while True:
        vist, pila = {inicio}, [inicio]
        while pila:
            x, y = pila.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in vist and sem[n[1], n[0]] in '.=P' and \
                        arbol[n[1], n[0]] == 0:
                    vist.add(n); pila.append(n)
        sueltos = [(x, y) for y in range(H) for x in range(W) if sem[y, x] in '=P' and (x, y) not in vist]
        if not sueltos:
            return
        # Dijkstra desde la zona principal hasta el trozo suelto más cercano
        dist = {p: 0 for p in vist}
        ant = {}
        cola = [(0, p) for p in vist]
        heapq.heapify(cola)
        objetivo = set(sueltos)
        fin = None
        while cola:
            dd, (x, y) = heapq.heappop(cola)
            if (x, y) in objetivo:
                fin = (x, y); break
            if dd > dist.get((x, y), 1e9):
                continue
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= n[0] < W and 0 <= n[1] < H:
                    c = coste(*n)
                    if c is None:
                        continue
                    if arbol[n[1], n[0]]:
                        c = 25
                    if dd + c < dist.get(n, 1e9):
                        dist[n] = dd + c; ant[n] = (x, y)
                        heapq.heappush(cola, (dd + c, n))
        if fin is None:
            for x, y in sueltos:          # no hay manera: ese trozo deja de ser camino
                sem[y, x] = '.'
            continue
        p = fin
        while p in ant:
            x, y = p
            if arbol[y, x]:
                k = arbol[y, x]
                tx, ty = x - (k in (2, 4)), y - (k in (3, 4))
                arbol[ty:ty + 2, tx:tx + 2] = 0
                for yy in (ty, ty + 1):
                    for xx in (tx, tx + 1):
                        if sem[yy, xx] == 'T':
                            sem[yy, xx] = '.'
            if sem[y, x] in 'Tb':
                sem[y, x] = '.'
            p = ant[p]


def construir(rom):
    import casas_hobbit
    sem, d, fr = plano()
    M = Mapa(rom)
    edif = encajar(casas(d), sem)
    ocupado = np.zeros((H, W), bool)
    for c in edif:
        ocupado[c['y0']:c['y0'] + c['al'], c['x0']:c['x0'] + c['an']] = True
    # delante de cada puerta, camino
    for c in edif:
        if c['x'] is None:
            continue
        # camino desde la puerta hacia abajo hasta enlazar con un sendero (como en el arte)
        tramo = []
        for y in range(c['y'] + 1, min(H, c['y'] + 8)):
            if sem[y, c['x']] == '~' or ocupado[y, c['x']]:
                tramo = tramo[:1]
                break
            if sem[y, c['x']] == '=' and y > c['y'] + 1:
                break
            tramo.append(y)
        else:
            tramo = tramo[:1]
        for y in tramo:
            sem[y, c['x']] = '='
    sem[ocupado] = 'B'
    x0, y0, x1, y1 = CORRAL
    sem[y0:y1 + 1, x0:x1 + 1] = np.where(sem[y0:y1 + 1, x0:x1 + 1] == '~', '~', '.')
    # camino: quitar casillas sueltas
    for y in range(H):
        for x in range(W):
            if sem[y, x] == '=':
                n = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= x + dx < W and 0 <= y + dy < H and sem[y + dy, x + dx] == '=')
                if n == 0:
                    sem[y, x] = '.'
    # puentes: en el arte son tablas sobre el río, así que salen como camino con agua arriba y abajo
    puente = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            if sem[y, x] != '=':
                continue
            arriba = any(0 <= y - k and sem[y - k, x] == '~' for k in (1, 2))
            abajo = any(y + k < H and sem[y + k, x] == '~' for k in (1, 2))
            if arriba and abajo:
                puente[y, x] = True
    # los puentes de troncos miden 2 casillas de alto
    for y in range(H):
        for x in range(W):
            if puente[y, x] and not (y + 1 < H and puente[y + 1, x]) and not (y > 0 and puente[y - 1, x]):
                if y + 1 < H and sem[y + 1, x] in '~=':
                    puente[y + 1, x] = True
                elif y > 0 and sem[y - 1, x] in '~=':
                    puente[y - 1, x] = True
    sem[puente] = 'P'
    # árboles en bloques de 2x2
    arbol = np.zeros((H, W), int)      # 0 nada, 1 TL, 2 TR, 3 BL, 4 BR
    for y in range(H - 1):
        for x in range(W - 1):
            celdas = [(x + dx, y + dy) for dy in (0, 1) for dx in (0, 1)]
            if all(sem[cy, cx] in 'T.' and arbol[cy, cx] == 0 for cx, cy in celdas) and \
                    sum(sem[cy, cx] == 'T' for cx, cy in celdas) >= 3:
                arbol[y, x], arbol[y, x + 1], arbol[y + 1, x], arbol[y + 1, x + 1] = 1, 2, 3, 4
    sem[(sem == 'T') & (arbol == 0)] = 'b'      # matas sueltas: arbustos
    _unir_caminos(sem, arbol, edif)
    M.sem = sem
    es_arbol = arbol > 0
    agua = sem == '~'
    camino = (sem == '=') | (sem == 'P')

    def A(x, y, m):
        return m[y, x] if 0 <= x < W and 0 <= y < H else True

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
                col = 1
            elif s == '~':
                n, so = A(x, y - 1, agua), A(x, y + 1, agua)
                o, e = A(x - 1, y, agua), A(x + 1, y, agua)
                no, ne = A(x - 1, y - 1, agua), A(x + 1, y - 1, agua)
                fila = 1 if n else 0
                q = []
                for k in range(4):
                    lado = o if k in (0, 2) else e
                    c = 1 if lado else (0 if k in (0, 2) else 2)
                    f = fila if k < 2 else 1
                    mm = ESTANQUE[f][c]
                    if k < 2 and n and lado and not (no if k == 0 else ne):
                        mm = ESQ_INT[(k, 0)] if (k, 0) in ESQ_INT else mm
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
            elif s == '=':
                n, so = A(x, y - 1, camino), A(x, y + 1, camino)
                o, e = A(x - 1, y, camino), A(x + 1, y, camino)
                q = []
                for k in range(4):
                    v = n if k < 2 else so
                    hz = o if k in (0, 2) else e
                    f = 1 if v else (0 if k < 2 else 2)
                    c = 1 if hz else (0 if k in (0, 2) else 2)
                    q.append(CAMINO[f][c])
                m = M.compuesto(q)
            elif s == 'b':
                m = M.importar(M.sec.petalia, ARBUSTO)
                col = 1
            else:
                m = CESPED
                if A(x, y - 1, agua) and not A(x, y - 1, es_arbol):
                    m = CESPED_ORILLA
                elif y + 1 < H and arbol[y + 1, x] in (1, 2):
                    m = PUNTA_CESPED[arbol[y + 1, x] - 1]
            M.bloques[y, x] = m
            M.colision[y, x] = col
    # corral de las ovejas con la valla de madera de la Guardería de la Ruta 117
    x0, y0, x1, y1 = CORRAL
    v_h, v_ext, v_v = (M.importar(M.malvalona, m) for m in (0x291, 0x290, 0x288))
    for x in range(x0, x1 + 1):
        for y in (y0, y1):
            if y == y0 and x in CORRAL_PUERTA:
                continue
            M.bloques[y, x] = v_ext if x == x0 else v_h
            M.colision[y, x] = 1
    for y in range(y0 + 1, y1):
        for x in (x0, x1):
            M.bloques[y, x] = v_v
            M.colision[y, x] = 1
    # casas
    for c in edif:
        if c['tipo'] == 'hobbit':
            img, masc = casas_hobbit.agujero(c['an'], c['al'])
        elif c['tipo'] == 'taberna':
            img, masc = casas_hobbit.taberna(c['an'], c['al'], c['col'])
        elif c['tipo'] == 'molino':
            img, masc = casas_hobbit.molino(c['an'], c['al'])
        else:
            img, masc = casas_hobbit.arbol_grande(c['an'], c['al'])
        ids = M.imagen_a_metatiles(img, masc, c['pal'])
        if c['tipo'] == 'molino':                # la rueda, en el agua más cercana a un lado del molino
            sitio = None
            for dy in (2, 1, 0):
                for dx in range(0, 4):
                    for cand in (c['x0'] + c['an'] + dx, c['x0'] - 1 - dx):
                        if sitio is None and 0 <= cand < W and \
                                all(M.sem[c['y0'] + dy + k, cand] == '~' for k in range(2)):
                            sitio = (cand, c['y0'] + dy)
            if sitio is not None:
                img, masc = casas_hobbit.rueda(2)
                rid = M.encima(img, masc, 2, ESTANQUE[1][1])
                for k in range(2):
                    M.bloques[sitio[1] + k, sitio[0]] = rid[k, 0]
                    M.colision[sitio[1] + k, sitio[0]] = 1
        for cy in range(c['al']):
            for cx in range(c['an']):
                M.bloques[c['y0'] + cy, c['x0'] + cx] = ids[cy, cx]
                M.colision[c['y0'] + cy, c['x0'] + cx] = 1
        if c['x'] is None:
            continue
        px, py = c['x'], c['y']
        puerta = M.P.meta(int(M.bloques[py, px])) if M.bloques[py, px] < 512 else M.sec.metas[M.bloques[py, px] - 512]
        M.bloques[py, px] = M.sec.meta(puerta, (CUBIERTA << 12) | MB_PUERTA)
        M.colision[py, px] = 0
    M.edif = edif
    return M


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
