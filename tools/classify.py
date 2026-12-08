"""Clasificación por casilla de los fondos aprobados (colisión provisional automática)."""
import numpy as np
from PIL import Image

T = 16


def hsv(a):
    a = a.astype(float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = m & (mx == r); gg = m & (mx == g) & ~rr; bb = m & ~rr & ~gg
    h[rr] = ((g - b)[rr] / d[rr]) % 6
    h[gg] = (b - r)[gg] / d[gg] + 2
    h[bb] = (r - g)[bb] / d[bb] + 4
    h *= 60
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def pixel_classes(a):
    h, s, v = hsv(a)
    L = a.astype(float).mean(-1)
    gy, gx = np.gradient(L)
    tex = np.abs(gx) + np.abs(gy)
    cls = {}
    cls['agua'] = (h > 165) & (h < 215) & (s > 0.28) & (v > 0.38)
    cls['lava'] = (h < 40) & (s > 0.62) & (v > 0.72) & ((a[..., 0].astype(int) - a[..., 1]) > 70)
    cls['piedra_clara'] = (s < 0.2) & (v > 0.6)
    cls['tierra'] = (h >= 22) & (h < 55) & (s > 0.2) & (s < 0.62) & (v > 0.52)
    cls['hierba'] = (h >= 55) & (h < 150) & (s > 0.25) & (v > 0.42) & (v < 0.9)
    cls['nieve'] = (s < 0.12) & (v > 0.82)
    cls['oscuro'] = v < 0.2
    cls['ceniza'] = (s < 0.25) & (v >= 0.2) & (v < 0.6)
    return cls, tex


def cell_stats(a):
    H, W = a.shape[:2]
    gh, gw = H // T, W // T
    cls, tex = pixel_classes(a)
    out = {}
    for k, m in cls.items():
        out[k] = m[:gh * T, :gw * T].reshape(gh, T, gw, T).mean((1, 3))
    out['tex'] = tex[:gh * T, :gw * T].reshape(gh, T, gw, T).mean((1, 3))
    out['mean'] = a[:gh * T, :gw * T].astype(float).reshape(gh, T, gw, T, 3).mean((1, 3))
    return out, gh, gw


def exterior_grid(a, profile):
    """Devuelve rejilla de caracteres: '.' libre, '~' agua, '!' lava, '#' bloqueo alto, '%' bloqueo bajo."""
    st, gh, gw = cell_stats(a)
    p = profile
    walk_score = (st['piedra_clara'] * p.get('w_piedra', 1.0) + st['tierra'] * p.get('w_tierra', 1.0)
                  + st['hierba'] * p.get('w_hierba', 0.8) + st['nieve'] * p.get('w_nieve', 1.0)
                  + st['ceniza'] * p.get('w_ceniza', 0.0))
    tex_lim = p.get('tex', 16)
    g = np.full((gh, gw), '#', dtype='<U1')
    walk = (walk_score > p.get('umbral', 0.55)) & (st['tex'] < tex_lim) & (st['oscuro'] < 0.25)
    g[walk] = '.'
    g[(st['agua'] > 0.5)] = '~'
    g[(st['lava'] > 0.35)] = '!'
    return g, st


def smooth(g, iters=1):
    """Elimina casillas libres aisladas y huecos de una casilla."""
    g = g.copy()
    H, W = g.shape
    for _ in range(iters):
        f = (g == '.')
        n = np.zeros_like(f, dtype=int)
        n[1:] += f[:-1]; n[:-1] += f[1:]; n[:, 1:] += f[:, :-1]; n[:, :-1] += f[:, 1:]
        g[(f) & (n == 0)] = '#'
        hole = (~f) & (n >= 4) & (g == '#')
        g[hole] = '.'
    return g


def interior_grid(a, door):
    """Suelo transitable por similitud con el suelo junto a la puerta, rellenado desde la puerta."""
    st, gh, gw = cell_stats(a)
    mean = st['mean']; tex = st['tex']
    dx, dy = door
    seeds = []
    for yy in range(max(0, dy - 4), dy):
        for xx in range(max(0, dx - 2), min(gw, dx + 3)):
            seeds.append(mean[yy, xx])
    seed = np.median(np.array(seeds), 0) if seeds else mean[dy, dx]
    dist = np.sqrt(((mean - seed) ** 2).sum(-1))
    lum = mean.mean(-1)
    floor = (dist < 55) & (tex < 22) & (lum > 30)
    # alfombras y suelos secundarios: celdas lisas rodeadas de suelo
    smoothc = (tex < 14) & (lum > 40)
    from collections import deque
    ok = floor | smoothc
    seen = np.zeros_like(ok)
    q = deque()
    start = (dy - 1, dx)
    for sy in range(dy, max(0, dy - 6), -1):
        if ok[sy, dx]:
            start = (sy, dx); break
    q.append(start); seen[start] = True
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < gh and 0 <= nx < gw and not seen[ny, nx] and ok[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    g = np.full((gh, gw), '#', dtype='<U1')
    g[seen] = '.'
    return g, st
