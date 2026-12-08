"""Pintor de pixel art por casillas (16 px) para las escenas reconstruidas por planta.

Produce: fondo (suelo y objetos bajos), capa alta (copas, cúpulas de smial, tejados)
con piezas ordenadas por punto de apoyo, y la rejilla de colisión.
"""
import random
import numpy as np
from PIL import Image

T = 16


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


PALETTES = {
    'comarca': dict(
        grass=['#5fa83a', '#69b23f', '#72bb45', '#579b34'], grass_dark='#3f7f2a', tuft='#86c94f',
        path=['#e3b86e', '#dcae63', '#e9c482'], path_edge='#b98a4a', path_shadow='#4a8a2e', pebble='#c99a58',
        water=['#2f7fd6', '#3a8be0', '#2a72c6'], water_light='#7cc4f5', water_dark='#1d5aa8', bank='#5b7d3a', foam='#cfe9fb',
        canopy=['#2e7a2e', '#3c8f35', '#4fa640', '#79c24e'], canopy_out='#1b4a1e', trunk='#6b4423', trunk_dark='#4a2d15',
        mound=['#86c94f', '#7cbf47', '#93d25a'], mound_out='#3f7a27', stone='#a7a39a', stone_dark='#6f6b64',
        wood='#9a6a3a', wood_dark='#5e3d1e', wood_light='#c08a4e', thatch='#d8a94e', thatch_dark='#a0742c',
        wall='#efe2c0', beam='#6b4423', soil='#7a5233', soil_dark='#5c3b22', sprout='#5cb23e',
        flowers=['#ffffff', '#ffe066', '#ff8fb1', '#b58cff', '#ff6b5a'],
    ),
    'mordor': dict(
        grass=['#4a4442', '#544c48', '#403a39', '#5b524c'], grass_dark='#2b2625', tuft='#6a5f57',
        path=['#8f8476', '#9a8f80', '#857a6c'], path_edge='#5d5449', path_shadow='#231e1d', pebble='#6e6458',
        water=['#e8541c', '#f06a24', '#d94716'], water_light='#ffd36a', water_dark='#9c2a0c', bank='#2a2120', foam='#ffb347',
        canopy=['#3a3a3f', '#46464c', '#55555c', '#6b6b72'], canopy_out='#151518', trunk='#2b2522', trunk_dark='#171312',
        mound=['#3d3836', '#46403d', '#4f4844'], mound_out='#191515', stone='#6d6763', stone_dark='#3a3533',
        wood='#4b3a2e', wood_dark='#2a1f18', wood_light='#6b5240', thatch='#3a3330', thatch_dark='#241f1d',
        wall='#4e4845', beam='#262120', soil='#3a2f2a', soil_dark='#261e1a', sprout='#6b5d4a',
        flowers=['#ff7a2a', '#ffb347', '#c23b1a'],
    ),
    'ithilien': dict(
        grass=['#5a9a3a', '#64a43f', '#4f8f35', '#6eae47'], grass_dark='#356b26', tuft='#7cbc4a',
        path=['#d9a85c', '#cf9d52', '#e2b46b'], path_edge='#a87b3c', path_shadow='#3d7228', pebble='#b88a4c',
        water=['#2f8fb8', '#3a9ac2', '#2a7fa8'], water_light='#8ad4ee', water_dark='#1b5f80', bank='#4f6f34', foam='#d4f1fb',
        canopy=['#2d6b2a', '#3a7f33', '#4d963e', '#6fb24a'], canopy_out='#183f19', trunk='#5f3d22', trunk_dark='#3d2614',
        mound=['#7a7a70', '#858579', '#6e6e65'], mound_out='#3e3e38', stone='#9a978d', stone_dark='#5e5b54',
        wood='#8a5e34', wood_dark='#55381c', wood_light='#b07c46', thatch='#8a8a7c', thatch_dark='#5a5a50',
        wall='#c9c3b3', beam='#5a5a50', soil='#6a4a2e', soil_dark='#4a321e', sprout='#5aa83a',
        flowers=['#ffffff', '#ffe066', '#ff8fb1', '#b58cff'],
    ),
    'pantano': dict(
        grass=['#5f6a3a', '#68723f', '#555f35', '#727a47'], grass_dark='#3a4224', tuft='#848a52',
        path=['#9b7a52', '#8f6f4a', '#a6875e'], path_edge='#6a5236', path_shadow='#2f351d', pebble='#7f6444',
        water=['#3f5a3a', '#4a6644', '#364f33'], water_light='#9adf6a', water_dark='#243a22', bank='#3b3a22', foam='#b8e08a',
        canopy=['#4a5530', '#58643a', '#6b7745', '#8a9455'], canopy_out='#252b16', trunk='#4a3a26', trunk_dark='#2c2216',
        mound=['#6e6a55', '#7a7660', '#636050'], mound_out='#33301f', stone='#8a8577', stone_dark='#55514a',
        wood='#6a4f32', wood_dark='#3d2c1b', wood_light='#8a6a44', thatch='#6a6a50', thatch_dark='#45452f',
        wall='#9a937f', beam='#45452f', soil='#5a4a30', soil_dark='#3e321f', sprout='#7a8a3a',
        flowers=['#c8ff7a', '#e8e8a0'],
    ),
    'morgul': dict(
        grass=['#2c3a44', '#33424d', '#27343d', '#3a4a55'], grass_dark='#18222a', tuft='#4a5f6b',
        path=['#9fb3b0', '#a9bdba', '#93a7a4'], path_edge='#5f7370', path_shadow='#121a20', pebble='#7d918e',
        water=['#3fbf9a', '#4ad0aa', '#33a886'], water_light='#c8ffe8', water_dark='#1f6f5a', bank='#1c2a30', foam='#a8ffe0',
        canopy=['#2a3640', '#33414c', '#3e4e5a', '#566a77'], canopy_out='#0e151a', trunk='#262c30', trunk_dark='#14181b',
        mound=['#3f4c55', '#47555f', '#36434b'], mound_out='#141b20', stone='#8a9a98', stone_dark='#4c5a5a',
        wood='#3c4448', wood_dark='#1f2427', wood_light='#58636a', thatch='#2e383e', thatch_dark='#1a2125',
        wall='#7f9290', beam='#2a3236', soil='#2a3238', soil_dark='#1a2024', sprout='#4a6a5a',
        flowers=['#8affd0', '#c8fff0'],
    ),
}


class Painter:
    def __init__(self, w, h, palette, seed=7):
        self.w, self.h = w, h
        self.P = {k: ([hexc(c) for c in v] if isinstance(v, list) else hexc(v)) for k, v in PALETTES[palette].items()}
        self.rng = random.Random(seed)
        self.nrng = np.random.default_rng(seed)
        self.ground = [['g'] * w for _ in range(h)]   # g grass, p path, w water, b bridge, s soil, o stone plaza
        self.col = [['.'] * w for _ in range(h)]
        self.bridge_dir = {}
        self.objs = []          # (kind, params)
        self.reserved = set()
        self.events = []
        self.fx = {'agua': [], 'antorchas': [], 'humo': [], 'lava': [], 'hojas': []}

    # ---------- autoría ----------
    def cell(self, x, y, kind):
        if 0 <= x < self.w and 0 <= y < self.h:
            if kind == 'p' and self.ground[y][x] == 'w':
                self.ground[y][x] = 'b'
            elif kind == 'w' and self.ground[y][x] in ('p', 'b'):
                self.ground[y][x] = 'b'
            else:
                self.ground[y][x] = kind

    def line(self, pts, kind='p', width=1):
        """Polilínea cardinal: cada tramo debe ser horizontal o vertical (o escalonado si no lo es)."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            x, y = x0, y0
            cells = [(x, y)]
            while (x, y) != (x1, y1):
                # escalonado: alterna ejes para tramos no alineados (ríos naturales)
                if x != x1 and (y == y1 or abs(x1 - x) >= abs(y1 - y)):
                    x += 1 if x1 > x else -1
                else:
                    y += 1 if y1 > y else -1
                cells.append((x, y))
            for (cx, cy) in cells:
                for dx in range(width):
                    for dy in range(width):
                        self.cell(cx + dx, cy + dy, kind)
                        if kind == 'p':
                            horiz = (y0 == y1)
                            if self.ground[cy + dy][cx + dx] == 'b' if 0 <= cy + dy < self.h and 0 <= cx + dx < self.w else False:
                                self.bridge_dir[(cx + dx, cy + dy)] = 'h' if horiz else 'v'

    def rect(self, x0, y0, x1, y1, kind):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.cell(x, y, kind)

    def reserve(self, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.reserved.add((x, y))

    def block(self, x0, y0, x1, y1, ch='#'):
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                self.col[y][x] = ch

    def add(self, kind, **kw):
        self.objs.append((kind, kw))

    # ---------- utilidades de dibujo ----------
    def _canvas(self):
        return np.zeros((self.h * T, self.w * T, 3)), np.zeros((self.h * T, self.w * T, 4))

    def _mask(self, kinds):
        m = np.zeros((self.h * T, self.w * T), bool)
        for y in range(self.h):
            for x in range(self.w):
                if self.ground[y][x] in kinds:
                    m[y * T:(y + 1) * T, x * T:(x + 1) * T] = True
        return m

    @staticmethod
    def _round(m, r=3):
        k = 2 * r + 1
        f = m.astype(float)
        # caja separable
        c = np.cumsum(np.pad(f, ((r + 1, r), (0, 0))), 0)
        f = (c[k:] - c[:-k]) / k
        c = np.cumsum(np.pad(f, ((0, 0), (r + 1, r))), 1)
        f = (c[:, k:] - c[:, :-k]) / k
        return f > 0.5

    @staticmethod
    def _edge(m):
        inner = m.copy()
        inner[1:] &= m[:-1]; inner[:-1] &= m[1:]; inner[:, 1:] &= m[:, :-1]; inner[:, :-1] &= m[:, 1:]
        return m & ~inner

    @staticmethod
    def _grow(m, n=1):
        g = m.copy()
        for _ in range(n):
            o = g.copy()
            o[1:] |= g[:-1]; o[:-1] |= g[1:]; o[:, 1:] |= g[:, :-1]; o[:, :-1] |= g[:, 1:]
            g = o
        return g

    def _texture(self, img, mask, cols, scale=1):
        H, W = mask.shape
        idx = self.nrng.integers(0, len(cols), size=(H // scale + 1, W // scale + 1))
        idx = np.kron(idx, np.ones((scale, scale), int))[:H, :W]
        # agrupar en manchas: suaviza el índice con la vecindad
        arr = np.array(cols)
        img[mask] = arr[idx[mask]]

    @staticmethod
    def _disk(img, cx, cy, r, col, alpha=None, ry=None):
        ry = r if ry is None else ry
        H, W = img.shape[:2]
        y0, y1 = int(max(0, cy - ry - 1)), int(min(H, cy + ry + 2))
        x0, x1 = int(max(0, cx - r - 1)), int(min(W, cx + r + 2))
        if y0 >= y1 or x0 >= x1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        m = ((xx + 0.5 - cx) / max(r, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2 <= 1
        if img.shape[2] == 4:
            img[y0:y1, x0:x1][m] = np.append(col, 255)
        else:
            img[y0:y1, x0:x1][m] = col

    @staticmethod
    def _rectpx(img, x0, y0, x1, y1, col):
        H, W = img.shape[:2]
        x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
        if x0 >= x1 or y0 >= y1:
            return
        if img.shape[2] == 4:
            img[y0:y1, x0:x1] = np.append(col, 255)
        else:
            img[y0:y1, x0:x1] = col

    # ---------- render ----------
    def render(self):
        P = self.P
        H, W = self.h * T, self.w * T
        img = np.zeros((H, W, 3))
        alto = np.zeros((H, W, 4))
        pieces = []
        # hierba
        self._texture(img, np.ones((H, W), bool), P['grass'], 2)
        # matas de hierba y flores
        for _ in range(self.w * self.h // 2):
            x, y = self.rng.randrange(2, W - 3), self.rng.randrange(3, H - 2)
            c = P['tuft'] if self.rng.random() < 0.7 else P['grass_dark']
            img[y, x] = c; img[y - 1, x - 1] = c; img[y - 1, x + 1] = c
        for _ in range(self.w * self.h // 5):
            x, y = self.rng.randrange(1, W - 2), self.rng.randrange(1, H - 2)
            c = self.rng.choice(P['flowers'])
            img[y, x] = c
            if self.rng.random() < 0.5:
                img[y, x + 1] = c * 0.8; img[y + 1, x] = c * 0.8
        # agua
        wm = self._round(self._mask('wb'), 5)
        bank = self._grow(wm, 2) & ~wm
        img[bank] = P['bank']
        self._texture(img, wm, P['water'], 2)
        for _ in range(self.w * self.h // 3):
            x, y = self.rng.randrange(0, W - 4), self.rng.randrange(0, H)
            if wm[y, x] and wm[y, x + 3]:
                img[y, x:x + 3] = P['water_light']
        we = self._edge(wm)
        img[we] = P['water_dark']
        # caminos
        pm = self._round(self._mask('pbo'), 3)
        shadow = self._grow(pm, 1) & ~pm & ~wm
        img[shadow] = P['path_shadow']
        self._texture(img, pm, P['path'], 1)
        for _ in range(self.w * self.h // 3):
            x, y = self.rng.randrange(0, W - 1), self.rng.randrange(0, H)
            if pm[y, x]:
                img[y, x] = P['pebble']
        img[self._edge(pm) & ~wm] = P['path_edge']
        # plaza de piedra
        om = self._mask('o')
        if om.any():
            for y in range(self.h):
                for x in range(self.w):
                    if self.ground[y][x] == 'o':
                        self._rectpx(img, x * T, y * T, x * T + T, y * T + T, P['stone'])
                        for k in range(0, T, 8):
                            img[y * T + k, x * T:x * T + T] = P['stone_dark']
                            img[y * T + k:y * T + k + 8, x * T + ((k // 8) % 2) * 8] = P['stone_dark']
        # huertos
        for y in range(self.h):
            for x in range(self.w):
                if self.ground[y][x] == 's':
                    self._rectpx(img, x * T, y * T, x * T + T, y * T + T, P['soil'])
                    for k in (3, 8, 13):
                        img[y * T + k, x * T:x * T + T] = P['soil_dark']
                        for kx in range(2, T, 5):
                            self._disk(img, x * T + kx + 1, y * T + k - 1, 1.6, P['sprout'])
                    self.col[y][x] = '#'
        # puentes
        for (x, y), d in self.bridge_dir.items():
            if self.ground[y][x] != 'b':
                continue
            x0, y0 = x * T, y * T
            self._rectpx(img, x0, y0, x0 + T, y0 + T, P['wood'])
            if d == 'h':
                for k in range(0, T, 4):
                    img[y0:y0 + T, x0 + k] = P['wood_dark']
                self._rectpx(img, x0, y0, x0 + T, y0 + 2, P['wood_light'])
                self._rectpx(img, x0, y0 + T - 2, x0 + T, y0 + T, P['wood_dark'])
            else:
                for k in range(0, T, 4):
                    img[y0 + k, x0:x0 + T] = P['wood_dark']
                self._rectpx(img, x0, y0, x0 + 2, y0 + T, P['wood_light'])
                self._rectpx(img, x0 + T - 2, y0, x0 + T, y0 + T, P['wood_dark'])
        # colisión de agua
        for y in range(self.h):
            for x in range(self.w):
                if self.ground[y][x] == 'w':
                    self.col[y][x] = '~'
                    self.fx['agua'].append([x, y])
        # objetos, ordenados por fila de apoyo
        self.objs.sort(key=lambda o: o[1].get('y', 0) + o[1].get('h', 1))
        for kind, kw in self.objs:
            getattr(self, 'draw_' + kind)(img, alto, pieces, **kw)
        return img.clip(0, 255).astype('uint8'), alto.clip(0, 255).astype('uint8'), pieces

    # ---------- objetos ----------
    def draw_tree(self, img, alto, pieces, x, y, big=False, h=1, **_):
        """Árbol 2x2: (x,y) es la casilla izquierda del tronco. Copa en la fila de encima."""
        P = self.P
        cx, base = x * T + T, (y + 1) * T
        r = 15 if not big else 18
        cy = base - 20
        # tronco (fondo)
        self._rectpx(img, cx - 3, base - 12, cx + 3, base - 1, P['trunk'])
        self._rectpx(img, cx + 1, base - 12, cx + 3, base - 1, P['trunk_dark'])
        img[base - 2:base, cx - 5:cx + 5] = P['trunk_dark']
        # sombra
        for yy in range(base - 3, base):
            for xx in range(cx - 9, cx + 9):
                if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1] and abs(xx - cx) < 9 - (base - yy):
                    img[yy, xx] = img[yy, xx] * 0.75
        self._canopy(alto, cx, cy, r)
        self._canopy(img, cx, cy, r)
        y0 = max(0, cy - r - 2)
        pieces.append([cx - r - 2, y0, 2 * r + 4, base - 10 - y0, base])
        self.block(x, y, x + 1, y)

    def _canopy(self, im, cx, cy, r):
        P = self.P
        self._disk(im, cx, cy + 1, r + 1, P['canopy_out'])
        self._disk(im, cx, cy, r, P['canopy'][0])
        rng = random.Random(cx * 131 + cy)
        for _ in range(9):
            ox, oy = rng.uniform(-r * 0.6, r * 0.5), rng.uniform(-r * 0.6, r * 0.3)
            self._disk(im, cx + ox, cy + oy, r * 0.42, P['canopy'][1])
        for _ in range(7):
            ox, oy = rng.uniform(-r * 0.6, r * 0.2), rng.uniform(-r * 0.7, -r * 0.05)
            self._disk(im, cx + ox, cy + oy, r * 0.28, P['canopy'][2])
        for _ in range(6):
            ox, oy = rng.uniform(-r * 0.55, 0), rng.uniform(-r * 0.75, -r * 0.3)
            self._disk(im, cx + ox, cy + oy, r * 0.12, P['canopy'][3])

    def draw_bigtree(self, img, alto, pieces, x, y, r=46, h=1, **_):
        """Árbol monumental: (x,y) centro del tronco."""
        P = self.P
        cx, base = x * T + T // 2, (y + 1) * T
        self._rectpx(img, cx - 10, base - 30, cx + 10, base - 1, P['trunk'])
        self._rectpx(img, cx + 3, base - 30, cx + 10, base - 1, P['trunk_dark'])
        for k in (-14, -8, 8, 14):
            self._rectpx(img, cx + k - 2, base - 6, cx + k + 2, base, P['trunk_dark'])
        cy = base - 30 - r * 0.55
        for tgt in (img, alto):
            self._disk(tgt, cx, cy + 2, r + 2, P['canopy_out'], ry=r * 0.78 + 2)
            self._disk(tgt, cx, cy, r, P['canopy'][0], ry=r * 0.78)
            rng = random.Random(99)
            for _ in range(30):
                ox, oy = rng.uniform(-r * 0.75, r * 0.7), rng.uniform(-r * 0.6, r * 0.45)
                self._disk(tgt, cx + ox, cy + oy, 11, P['canopy'][1])
            for _ in range(22):
                ox, oy = rng.uniform(-r * 0.7, r * 0.5), rng.uniform(-r * 0.65, 0)
                self._disk(tgt, cx + ox, cy + oy, 7, P['canopy'][2])
            for _ in range(14):
                ox, oy = rng.uniform(-r * 0.6, r * 0.2), rng.uniform(-r * 0.65, -r * 0.2)
                self._disk(tgt, cx + ox, cy + oy, 3, P['canopy'][3])
        y0 = int(cy - r * 0.78 - 3)
        pieces.append([int(cx - r - 3), y0, int(2 * r + 6), int(base - 26 - y0), base])

    def draw_mound(self, img, alto, pieces, x0, y0, x1, y1, door, color, h=1, y=0, windows=True, **_):
        """Smial: cúpula verde (filas y0..y1-1) y fachada en la fila y1 con puerta redonda."""
        P = self.P
        X0, Y0, X1, Y1 = x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T
        cx = (X0 + X1) / 2
        rx = (X1 - X0) / 2 + 2
        ry = (Y1 - Y0) * 0.95
        cyd = Y1 - 6
        dome = np.zeros((img.shape[0], img.shape[1]), bool)
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
        dome = (((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cyd) / ry) ** 2 <= 1) & (yy < Y1)
        edge = self._edge(dome)
        for tgt in (img, alto):
            cols = P['mound']
            sub = dome & (yy < Y1 - T)
            if tgt is img:
                self._texture(tgt, dome, cols, 2)
            else:
                arr = np.array(cols)
                idx = self.nrng.integers(0, len(cols), size=dome.shape)
                tgt[sub, :3] = arr[idx[sub]]
                tgt[sub, 3] = 255
            # luz superior
            hl = dome & (((xx + 0.5 - cx + rx * 0.25) / (rx * 0.6)) ** 2 + ((yy + 0.5 - (cyd - ry * 0.6)) / (ry * 0.35)) ** 2 <= 1)
            if tgt is img:
                tgt[hl] = P['tuft']
            else:
                m = hl & (yy < Y1 - T)
                tgt[m, :3] = P['tuft']; tgt[m, 3] = 255
            if tgt is img:
                tgt[edge] = P['mound_out']
            else:
                m = edge & (yy < Y1 - T)
                tgt[m, :3] = P['mound_out']; tgt[m, 3] = 255
        # flores en la cúpula
        rng = random.Random(x0 * 7 + y0)
        for _ in range((x1 - x0 + 1) * 3):
            px, py = rng.uniform(X0 + 6, X1 - 6), rng.uniform(Y0 + 4, Y1 - T - 2)
            if dome[int(py), int(px)]:
                c = rng.choice(P['flowers'])
                for tgt in (img, alto):
                    if tgt is img:
                        tgt[int(py), int(px)] = c
                    else:
                        tgt[int(py), int(px)] = np.append(c, 255)
        # fachada: muro de tierra y piedra con puerta redonda
        dx, dy = door
        dcx, dcy = dx * T + T / 2, dy * T + T / 2 + 1
        self._disk(img, dcx, dcy, 9.5, P['stone_dark'])
        self._disk(img, dcx, dcy, 8.5, P['stone'])
        for k in range(0, 360, 30):
            a = np.radians(k)
            img[int(dcy + 8.5 * np.sin(a) * 0.98), int(dcx + 8.5 * np.cos(a) * 0.98)] = P['stone_dark']
        dc = hexc(color)
        self._disk(img, dcx, dcy, 6.5, dc * 0.55)
        self._disk(img, dcx, dcy, 5.5, dc)
        self._disk(img, dcx - 1.5, dcy - 2, 2.5, np.minimum(dc * 1.25, 255))
        img[int(dcy), int(dcx)] = hexc('#f2d36b')
        img[int(dcy) + 1, int(dcx)] = hexc('#8a6a1e')
        self._rectpx(img, dcx - 9, dy * T + T - 2, dcx + 9, dy * T + T, P['stone_dark'])
        if windows:
            for wx in (dx - 2, dx + 2):
                if x0 <= wx <= x1 and abs(wx - dx) >= 2:
                    wcx, wcy = wx * T + T / 2, dy * T + T / 2
                    self._disk(img, wcx, wcy, 5, P['wood_dark'])
                    self._disk(img, wcx, wcy, 4, hexc('#f6e7a0'))
                    img[int(wcy), int(wcx - 4):int(wcx + 4)] = P['wood_dark']
                    img[int(wcy - 4):int(wcy + 4), int(wcx)] = P['wood_dark']
        # macetas junto a la puerta
        for fx in (dcx - 12, dcx + 12):
            self._rectpx(img, fx - 2, dy * T + 10, fx + 3, dy * T + 15, hexc('#b5653a'))
            self._disk(img, fx, dy * T + 9, 3.2, P['canopy'][2])
            img[dy * T + 8, int(fx)] = self.rng.choice(P['flowers'])
        self.block(x0, y0, x1, y1)
        self.col[dy][dx] = '.'
        pieces.append([X0 - 2, Y0 - 4, X1 - X0 + 4, (Y1 - T) - (Y0 - 4), Y1])

    def draw_building(self, img, alto, pieces, x0, y0, x1, y1, door, style='taberna', h=1, y=0, **_):
        """Edificio con tejado (filas superiores) y fachada en la fila inferior."""
        P = self.P
        X0, Y0, X1, Y1 = x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T
        wall_top = Y1 - int(T * 1.6)
        # muro
        wallc = P['wall'] if style != 'almacen' else P['wood_light']
        self._rectpx(img, X0 + 2, wall_top, X1 - 2, Y1, wallc)
        if style in ('taberna', 'molino'):
            for k in range(X0 + 2, X1 - 2, 12):
                self._rectpx(img, k, wall_top, k + 2, Y1, P['beam'])
            self._rectpx(img, X0 + 2, wall_top + 8, X1 - 2, wall_top + 10, P['beam'])
        else:
            for k in range(wall_top, Y1, 4):
                img[k, X0 + 2:X1 - 2] = P['wood_dark']
        self._rectpx(img, X0 + 2, Y1 - 2, X1 - 2, Y1, P['stone_dark'])
        # tejado de paja (en ambas capas)
        for tgt in (img, alto):
            for yy in range(Y0, wall_top + 2):
                inset = max(0, (yy - Y0) - (wall_top - Y0) + 6) // 2
                t = (yy - Y0) / max(1, wall_top - Y0)
                c = P['thatch'] * (0.85 + 0.2 * (1 - t))
                x_a, x_b = X0 + inset, X1 - inset
                if tgt is img:
                    tgt[yy, x_a:x_b] = c
                    tgt[yy, x_a:x_b:5] = P['thatch_dark']
                else:
                    tgt[yy, x_a:x_b, :3] = c
                    tgt[yy, x_a:x_b:5, :3] = P['thatch_dark']
                    tgt[yy, x_a:x_b, 3] = 255
            if tgt is img:
                tgt[wall_top:wall_top + 2, X0:X1] = P['thatch_dark']
                tgt[Y0, X0 + 3:X1 - 3] = P['thatch_dark']
            else:
                tgt[wall_top:wall_top + 2, X0:X1, :3] = P['thatch_dark']; tgt[wall_top:wall_top + 2, X0:X1, 3] = 255
        # chimenea con humo
        chx = X1 - 14
        self._rectpx(img, chx, Y0 - 4, chx + 6, Y0 + 8, P['stone_dark'])
        self._rectpx(alto, chx, Y0 - 4, chx + 6, Y0 + 8, P['stone_dark'])
        self.fx['humo'].append([chx + 3, Y0 - 5])
        # ventanas
        for wx in range(x0 + 1, x1, 2):
            if wx != door[0]:
                self._rectpx(img, wx * T + 3, wall_top + 3, wx * T + 13, wall_top + 12, P['wood_dark'])
                self._rectpx(img, wx * T + 4, wall_top + 4, wx * T + 12, wall_top + 11, hexc('#f6d77a'))
                img[wall_top + 7, wx * T + 4:wx * T + 12] = P['wood_dark']
        # puerta
        dx, dy = door
        self._rectpx(img, dx * T + 3, dy * T + 1, dx * T + 13, dy * T + T, P['wood_dark'])
        self._rectpx(img, dx * T + 4, dy * T + 2, dx * T + 12, dy * T + T, P['wood'])
        img[dy * T + 2:dy * T + T, dx * T + 8] = P['wood_dark']
        img[dy * T + 9, dx * T + 10] = hexc('#f2d36b')
        if style == 'taberna':
            # letrero colgante con dragón verde
            sx = dx * T + 18
            self._rectpx(img, sx, wall_top + 2, sx + 1, wall_top + 6, P['wood_dark'])
            self._rectpx(img, sx - 4, wall_top + 6, sx + 6, wall_top + 13, P['wood_dark'])
            self._rectpx(img, sx - 3, wall_top + 7, sx + 5, wall_top + 12, hexc('#2f8a3a'))
            self.fx['antorchas'].append([dx * T - 4, wall_top + 6])
        if style == 'molino':
            self.fx['rueda'] = self.fx.get('rueda', []) + [[X0 - 2, Y1 - 22]]
        self.block(x0, y0, x1, y1)
        self.col[dy][dx] = '.'
        pieces.append([X0, Y0 - 6, X1 - X0, wall_top + 2 - (Y0 - 6), Y1])

    def draw_fence(self, img, alto, pieces, x0, y0, x1, y1, h=1, y=0, gate=None, **_):
        P = self.P
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                if not (yy in (y0, y1) or xx in (x0, x1)):
                    continue
                if gate and (xx, yy) == tuple(gate):
                    continue
                X, Y = xx * T, yy * T
                if yy in (y0, y1):
                    self._rectpx(img, X, Y + 6, X + T, Y + 8, P['wood'])
                    self._rectpx(img, X, Y + 11, X + T, Y + 13, P['wood'])
                if xx in (x0, x1):
                    self._rectpx(img, X + 7, Y, X + 9, Y + T, P['wood'])
                self._rectpx(img, X + 6, Y + 3, X + 10, Y + 15, P['wood_dark'])
                self._rectpx(img, X + 7, Y + 3, X + 9, Y + 14, P['wood_light'])
                self.col[yy][xx] = '#'

    def draw_bush(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        cx, cy = x * T + 8, y * T + 9
        self._disk(img, cx, cy + 1, 7.5, P['canopy_out'])
        self._disk(img, cx, cy, 6.5, P['canopy'][1])
        self._disk(img, cx - 2, cy - 2, 3.2, P['canopy'][2])
        img[int(cy - 3), int(cx - 3)] = P['canopy'][3]
        if self.rng.random() < 0.4:
            img[int(cy), int(cx + 2)] = self.rng.choice(P['flowers'])
        self.col[y][x] = '#'

    def draw_rock(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        cx, cy = x * T + 8, y * T + 10
        self._disk(img, cx, cy + 1, 7, P['stone_dark'], ry=5.5)
        self._disk(img, cx, cy, 6, P['stone'], ry=4.5)
        self._disk(img, cx - 2, cy - 2, 2, P['stone'] * 1.15)
        self.col[y][x] = '#'

    def draw_bench(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X + 1, Y + 6, X + 15, Y + 10, P['wood'])
        self._rectpx(img, X + 1, Y + 9, X + 15, Y + 10, P['wood_dark'])
        self._rectpx(img, X + 2, Y + 10, X + 4, Y + 14, P['wood_dark'])
        self._rectpx(img, X + 12, Y + 10, X + 14, Y + 14, P['wood_dark'])
        self.col[y][x] = '#'

    def draw_sign(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X + 7, Y + 6, X + 9, Y + 16, P['wood_dark'])
        self._rectpx(img, X + 2, Y + 2, X + 14, Y + 9, P['wood_dark'])
        self._rectpx(img, X + 3, Y + 3, X + 13, Y + 8, P['wood_light'])
        img[Y + 5, X + 5:X + 11] = P['wood_dark']
        self.col[y][x] = '#'

    def draw_lamp(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X + 7, Y - 6, X + 9, Y + 15, P['stone_dark'])
        self._rectpx(img, X + 5, Y - 10, X + 11, Y - 5, P['stone_dark'])
        self._rectpx(img, X + 6, Y - 9, X + 10, Y - 6, hexc('#ffd56a'))
        self.fx['antorchas'].append([X + 8, Y - 8])
        self.col[y][x] = '#'

    def draw_wheel(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        cx, cy = x * T + 8, y * T + 8
        self._disk(img, cx, cy, 13, P['wood_dark'])
        self._disk(img, cx, cy, 11, P['wood'])
        self._disk(img, cx, cy, 4, P['wood_dark'])
        self.fx['rueda'] = self.fx.get('rueda', []) + [[cx, cy]]

    def draw_stall(self, img, alto, pieces, x, y, h=1, color='#c0392b', **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X, Y + 4, X + 2 * T, Y + T, P['wood'])
        self._rectpx(img, X, Y - 6, X + 2 * T, Y + 4, hexc(color))
        for k in range(0, 2 * T, 6):
            self._rectpx(img, X + k, Y - 6, X + k + 3, Y + 4, hexc('#f4ecd8'))
        self.block(x, y, x + 1, y)

    def draw_crate(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X + 2, Y + 3, X + 14, Y + 15, P['wood_dark'])
        self._rectpx(img, X + 3, Y + 4, X + 13, Y + 14, P['wood'])
        img[Y + 4:Y + 14, X + 8] = P['wood_dark']
        img[Y + 9, X + 3:X + 13] = P['wood_dark']
        self.col[y][x] = '#'

    def draw_tower(self, img, alto, pieces, x0, y0, x1, y1, door=None, glow='#ff5a1f', h=1, y=0, **_):
        """Torre o fortaleza oscura (Mordor): muro de piedra, almenas y ventanas encendidas."""
        P = self.P
        X0, Y0, X1, Y1 = x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T
        for tgt in (img, alto):
            self._rectpx(tgt, X0, Y0, X1, Y1 - T, P['stone_dark'])
            self._rectpx(tgt, X0 + 2, Y0 + 2, X1 - 2, Y1 - T, P['stone'] * 0.6)
            for k in range(X0, X1, 8):
                self._rectpx(tgt, k, Y0 - 4, k + 4, Y0, P['stone_dark'])
            for yy in range(Y0 + 8, Y1 - T - 4, 14):
                for xx in range(X0 + 6, X1 - 6, 12):
                    self._rectpx(tgt, xx, yy, xx + 3, yy + 6, hexc(glow))
        # pinchos en las almenas y estandartes con el ojo rojo
        for tgt in (img, alto):
            for k in range(X0 + 2, X1 - 2, 12):
                for j in range(8):
                    self._rectpx(tgt, k + j // 2, Y0 - 4 - j, k + 4 - j // 2, Y0 - 3 - j, hexc('#151012'))
            if X1 - X0 >= 4 * T:
                for k in range(X0 + 2 * T - 6, X1 - T, 4 * T):
                    self._rectpx(tgt, k, Y0 + 6, k + 12, Y0 + 30, hexc('#7a1410'))
                    self._rectpx(tgt, k + 1, Y0 + 7, k + 11, Y0 + 29, hexc('#a81c14'))
                    self._disk(tgt, k + 6, Y0 + 15, 3, hexc('#ff9a2a'), ry=2)
                    self._rectpx(tgt, k, Y0 + 30, k + 3, Y0 + 33, hexc('#7a1410'))
                    self._rectpx(tgt, k + 9, Y0 + 30, k + 12, Y0 + 33, hexc('#7a1410'))
        self._rectpx(img, X0, Y1 - T, X1, Y1, P['stone_dark'])
        self._rectpx(img, X0 + 2, Y1 - T, X1 - 2, Y1 - 2, P['stone'] * 0.6)
        if door:
            dx, dy = door
            self._rectpx(img, dx * T + 2, dy * T, dx * T + 14, dy * T + T, hexc('#0c0a0a'))
            self._rectpx(img, dx * T + 2, dy * T, dx * T + 14, dy * T + 2, P['stone_dark'])
            self.fx['antorchas'] += [[dx * T - 4, dy * T + 4], [dx * T + 20, dy * T + 4]]
        self.block(x0, y0, x1, y1)
        if door:
            self.col[door[1]][door[0]] = '.'
        pieces.append([X0, Y0 - 4, X1 - X0, (Y1 - T) - (Y0 - 4), Y1])

    def draw_spire(self, img, alto, pieces, x, y, h=1, **_):
        """Aguja de roca negra (obstáculo alto)."""
        P = self.P
        cx, base = x * T + 8, (y + 1) * T
        for tgt in (img, alto):
            for k in range(26):
                w = max(1, int(7 - k * 0.25))
                yy = base - 2 - k
                tgt[yy, cx - w:cx + w, :3] = (P['canopy'][1] if k % 5 else P['canopy'][0])
                tgt[yy, cx - w, :3] = P['canopy_out']
                if tgt.shape[2] == 4:
                    tgt[yy, cx - w:cx + w, 3] = 255
        pieces.append([cx - 8, base - 30, 16, 16, base])
        self.col[y][x] = '#'

    def draw_ruin(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        for tgt in (img, alto):
            self._rectpx(tgt, X + 3, Y - 10, X + 13, Y + 14, P['stone_dark'])
            self._rectpx(tgt, X + 4, Y - 9, X + 12, Y + 13, P['stone'])
            for k in range(Y - 6, Y + 12, 5):
                self._rectpx(tgt, X + 4, k, X + 12, k + 1, P['stone_dark'])
        pieces.append([X + 2, Y - 11, 12, 11, Y + T])
        self.col[y][x] = '#'

    def draw_torch(self, img, alto, pieces, x, y, h=1, **_):
        P = self.P
        X, Y = x * T, y * T
        self._rectpx(img, X + 7, Y + 4, X + 9, Y + 15, P['wood_dark'])
        self._rectpx(img, X + 6, Y + 2, X + 10, Y + 5, hexc('#ff9a2a'))
        self.fx['antorchas'].append([X + 8, Y + 2])
        self.col[y][x] = '#'

    def draw_statue(self, img, alto, pieces, x, y, h=1, **_):
        """Rey caído de Ithilien: estatua sobre pedestal (2x2)."""
        P = self.P
        X, Y = x * T, y * T
        for tgt in (img, alto):
            self._rectpx(tgt, X + 2, Y - 18, X + 30, Y + T, P['stone_dark'])
            self._rectpx(tgt, X + 4, Y - 16, X + 28, Y + T - 2, P['stone'])
            self._disk(tgt, X + 16, Y - 10, 7, P['stone'] * 1.1)
            self._disk(tgt, X + 16, Y - 10, 3, P['canopy'][2])
        pieces.append([X + 2, Y - 19, 28, 19, Y + T])
        self.block(x, y - 1, x + 1, y)

    # ---------- relleno automático ----------
    def auto_trees(self, tmask, density=1.0):
        """Coloca árboles 2x2 y arbustos donde la planta marca vegetación densa."""
        placed = 0
        occ = set()
        for y in range(self.h):
            for x in range(self.w):
                if self.col[y][x] != '.' or self.ground[y][x] != 'g' or (x, y) in self.reserved:
                    occ.add((x, y))
        for y in range(1, self.h):
            for x in range(0, self.w - 1):
                if not tmask[y][x] or self.rng.random() > density:
                    continue
                cells = [(x, y), (x + 1, y), (x, y - 1), (x + 1, y - 1)]
                if all(c not in occ for c in cells):
                    self.add('tree', x=x, y=y)
                    occ.update(cells)
                    # despejar alrededor del tronco para no crear muros continuos
                    placed += 1
        for y in range(self.h):
            for x in range(self.w):
                if tmask[y][x] and (x, y) not in occ and self.rng.random() < 0.35:
                    self.add('bush', x=x, y=y)
                    occ.add((x, y))
        return placed
