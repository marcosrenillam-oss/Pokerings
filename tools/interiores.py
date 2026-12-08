"""Interiores: escala de juego, entrada, colisión por suelo y capa frontal derivada.

Hobbiton: 18 láminas con hobbit de ~40 px -> escala 0,675.
Regiones: escala calculada comparando la lámina limpia con su vista 4:3 de zoom (hobbit incluido).
"""
import glob, json, os, re, sys
from collections import deque
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from common import REF, write_scene, bfs, TILE as T
from classify import cell_stats

DARK = 26


def content_bbox(a):
    m = a.astype(int).sum(-1) > DARK * 3
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max(), ys.max()


def scale_from_zoom(clean, zoom):
    """Ajusta la escala buscando el mejor encaje de la lámina limpia dentro de la vista de zoom."""
    c = np.array(clean.convert('RGB')).astype(float)
    z = np.array(zoom.convert('RGB')).astype(float)
    cb = content_bbox(c); zb = content_bbox(z)
    cw = cb[2] - cb[0] + 1; zw = zb[2] - zb[0] + 1
    ch = cb[3] - cb[1] + 1; zh = zb[3] - zb[1] + 1
    s0 = min(zw / cw, zh / ch)
    best = (1e18, s0)
    crop = clean.crop((cb[0], cb[1], cb[2] + 1, cb[3] + 1)).convert('RGB')
    for s in np.arange(s0 * 0.9, s0 * 1.1, 0.01):
        w, h = int(cw * s), int(ch * s)
        if w > z.shape[1] or h > z.shape[0]:
            continue
        r = np.array(crop.resize((w, h), Image.BOX)).astype(float)
        # posición: alinear con la caja de contenido del zoom
        best_e = None
        for oy in range(max(0, zb[1] - 3), min(z.shape[0] - h, zb[1] + 4) + 1):
            for ox in range(max(0, zb[0] - 3), min(z.shape[1] - w, zb[0] + 4) + 1):
                e = np.mean((z[oy:oy + h, ox:ox + w] - r) ** 2)
                if best_e is None or e < best_e:
                    best_e = e
        if best_e is not None and best_e < best[0]:
            best = (best_e, s)
    return float(best[1]), float(best[0])


def find_door(a):
    """Entrada: columna central de la franja inferior del contenido."""
    H, W = a.shape[:2]
    m = a.astype(int).sum(-1) > DARK * 3
    rows = np.where(m.any(1))[0]
    bottom = rows.max()
    # buscar la protuberancia inferior (escalones de entrada)
    band = m[max(0, bottom - 10):bottom + 1]
    xs = np.where(band.any(0))[0]
    full = np.where(m[int(H * 0.5):].any(0))[0]
    if len(xs) and (xs.max() - xs.min()) < (full.max() - full.min()) * 0.6:
        cx = (xs.min() + xs.max()) / 2
    else:
        cx = (full.min() + full.max()) / 2
    return int(cx // T), int(bottom // T)


def floor_grid(a, door):
    H, W = a.shape[:2]
    gh, gw = H // T, W // T
    af = a[:gh * T, :gw * T].astype(float)
    lum = af.mean(-1)
    content = (lum > 30).reshape(gh, T, gw, T).mean((1, 3)) > 0.6
    rows = np.where(content.any(1))[0]; cols = np.where(content.any(0))[0]
    top, bot = rows.min(), rows.max()
    left, right = cols.min(), cols.max()
    dx, dy = door
    wall_rows = top + max(2, int(round((dy - top) * 0.28)))
    inner = np.zeros((gh, gw), bool)
    inner[wall_rows:min(dy, bot), left + 1:right] = True
    inner &= content
    # color de suelo dominante: mediana de píxeles de la zona interior
    px = af.reshape(gh, T, gw, T, 3).transpose(0, 2, 1, 3, 4)
    sel = px[inner].reshape(-1, 3)
    # moda aproximada por cuantización
    q = (sel // 24).astype(int)
    keys, counts = np.unique(q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2], return_counts=True)
    k = keys[counts.argmax()]
    floor = np.array([k // 10000, (k // 100) % 100, k % 100]) * 24 + 12
    near = np.sqrt(((px - floor) ** 2).sum(-1)) < 58
    frac = near.mean((2, 3))
    ok = inner & (frac > 0.3)
    seen = np.zeros_like(ok)
    cand = np.argwhere(ok)
    if len(cand):
        d = np.abs(cand[:, 0] - (dy - 1)) * 1.0 + np.abs(cand[:, 1] - dx) * 1.3
        sy, sx = cand[d.argmin()]
    else:
        sy, sx = max(0, dy - 2), dx
    # pasillo garantizado desde la entrada hasta el suelo más cercano
    yy = dy
    while yy > sy:
        ok[yy, dx] = True; yy -= 1
    xx = dx
    while xx != sx:
        ok[sy, xx] = True; xx += 1 if sx > xx else -1
    ok[sy, sx] = True
    start = (sy, sx)
    q = deque([start]); seen[start] = True
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < gh and 0 <= nx < gw and not seen[ny, nx] and ok[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    for _ in range(2):
        n = np.zeros_like(seen, dtype=int)
        n[1:] += seen[:-1]; n[:-1] += seen[1:]; n[:, 1:] += seen[:, :-1]; n[:, :-1] += seen[:, 1:]
        seen |= (~seen) & (n >= 3) & inner & (frac > 0.2)
    g = np.full((gh, gw), '#', dtype='<U1')
    g[seen] = '.'
    return g, wall_rows


def front_pieces(g, gw, gh):
    """Celdas bloqueadas que tapan al actor cuando este queda detrás (arriba) de ellas."""
    pieces = []
    for x in range(gw):
        y = 0
        while y < gh:
            if g[y, x] == '#':
                y0 = y
                while y < gh and g[y, x] == '#':
                    y += 1
                base = y * T
                # solo los dos últimos tramos del bloque pueden tapar al actor
                ys = max(y0, y - 3)
                if any(g[yy, x] == '.' for yy in range(max(0, y0 - 1), y0)) or y0 > 0:
                    pieces.append([x * T, ys * T, T, (y - ys) * T, base])
            else:
                y += 1
    # fusionar horizontalmente piezas con mismo y, alto y base
    pieces.sort(key=lambda p: (p[4], p[1], p[3], p[0]))
    merged = []
    for p in pieces:
        if merged and merged[-1][1] == p[1] and merged[-1][3] == p[3] and merged[-1][4] == p[4] and merged[-1][0] + merged[-1][2] == p[0]:
            merged[-1][2] += p[2]
        else:
            merged.append(list(p))
    return merged


def process(src, sid, zona, nombre, scale, back_portal, zoom_ref=None, verified=False, extra=None):
    im = Image.open(src).convert('RGB')
    w, h = round(im.width * scale), round(im.height * scale)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.array(im)
    gw, gh = -(-w // T), -(-h // T) + 1
    canvas = np.zeros((gh * T, gw * T, 3), 'uint8')
    canvas[:, :] = (12, 10, 14)
    canvas[:h, :w] = a
    door = find_door(canvas[:h + 2])
    g, wall_rows = floor_grid(canvas, door)
    dx, dy = door
    # casilla de salida bajo la entrada; garantizar acceso desde el suelo
    ex, ey = dx, min(dy + 1, gh - 1)
    for yy in range(ey, -1, -1):
        if g[yy, dx] == '.':
            break
        g[yy, dx] = '.'
    g[ey, ex] = '.'
    reach0 = bfs(''.join(''.join(r) for r in g), gw, gh, (ex, ey))
    if len(reach0) < 45:
        # el suelo no se distinguió de los muebles: sala diáfana bajo la franja del muro, dentro del contenido
        lum = canvas[:gh * T, :gw * T].astype(float).mean(-1)
        content = (lum > 30).reshape(gh, T, gw, T).mean((1, 3)) > 0.6
        rows = np.where(content.any(1))[0]; cols = np.where(content.any(0))[0]
        top = max(wall_rows, rows.min() + 2)
        px = canvas[:gh * T, :gw * T].astype(float).reshape(gh, T, gw, T, 3).transpose(0, 2, 1, 3, 4)
        # color del suelo: el que domina unas casillas por encima de la entrada
        sy0 = max(top, dy - 5)
        sample = px[sy0:dy - 1, max(0, dx - 2):dx + 3].reshape(-1, 3)
        floor = np.median(sample, 0)
        near = (np.sqrt(((px - floor) ** 2).sum(-1)) < 62).mean((2, 3))
        g2 = np.full((gh, gw), '#', dtype='<U1')
        box = np.zeros((gh, gw), bool)
        box[top:dy, cols.min() + 1:cols.max()] = True
        g2[box & content & (near > 0.4)] = '.'
        for yy in range(ey, sy0 - 1, -1):
            g2[yy, dx] = '.'
        r2 = bfs(''.join(''.join(r) for r in g2), gw, gh, (ex, ey))
        if len(r2) < 45:
            g2 = np.full((gh, gw), '#', dtype='<U1')
            g2[box & content] = '.'
            for yy in range(ey, top - 1, -1):
                g2[yy, dx] = '.'
        else:
            keep = np.zeros((gh, gw), bool)
            for (x, y) in r2:
                keep[y, x] = True
            g2[~keep] = '#'
        g = g2
    pieces = front_pieces(g, gw, gh)
    col = [list(r) for r in g]
    events = [{'t': 'salida', 'id': 'salida', 'x': int(ex), 'y': int(ey), 'a': back_portal[0], 'p': back_portal[1],
               'llega': 'n', 'nombre': 'Salir', 'pisar': True}]
    flat = ''.join(''.join(r) for r in col)
    reach = bfs(flat, gw, gh, (ex, ey))
    free = len([c for c in flat if c == '.'])
    scene = {'id': sid, 'zona': zona, 'tipo': 'interior', 'nombre': nombre, 'w': gw, 'h': gh,
             'inicio': [int(ex), int(ey - 1)], 'eventos': events, 'fx': {}, 'escala': round(scale, 3),
             'verificada': verified, 'fuente': os.path.relpath(src, REF), 'zoom': zoom_ref,
             'libres': len(reach)}
    if extra:
        scene.update(extra)
    write_scene(scene, canvas, None, pieces, col, fmt='webp')
    return scene, free


def slug_name(fn):
    base = re.sub(r'^\d+-', '', os.path.splitext(os.path.basename(fn))[0])
    return base


if __name__ == '__main__':
    import csv
    only = sys.argv[1:] or None
    out = {}
    # Hobbiton
    rows = list(csv.DictReader(open(os.path.join(REF, '01-mapas/hobbiton/puertas.csv'), encoding='utf-8-sig')))
    for r in rows:
        sid = f'hobbiton-interior-{int(r["id"])}'
        if only and sid not in only and 'hobbiton' not in only:
            continue
        src = os.path.join(REF, '01-mapas/hobbiton', r['imagen'].replace('.png', '.webp'))
        s, free = process(src, sid, 'hobbiton', r['edificio'], 0.675, ('hobbiton', f'puerta-{r["id"]}'),
                          zoom_ref='01-mapas/hobbiton/hobbiton-zoom-jugabilidad.webp')
        out[sid] = (s['w'], s['h'], s['libres'])
    # Regiones
    for d in sorted(glob.glob(os.path.join(REF, '01-mapas/regiones-wasd/*/*'))):
        if not os.path.isdir(d):
            continue
        zona = os.path.basename(d)
        if only and zona not in only and 'regiones' not in only:
            continue
        for i, f in enumerate(sorted(glob.glob(os.path.join(d, 'interiores/*.webp')))):
            sid = f'{zona}-interior-{i + 1}'
            zf = os.path.join(d, 'zoom-interiores', os.path.basename(f))
            s_, e = scale_from_zoom(Image.open(f), Image.open(zf)) if os.path.exists(zf) else (0.7, 0)
            nombre = slug_name(f).replace('-', ' ').capitalize()
            s, free = process(f, sid, zona, nombre, s_, (zona, f'puerta-{i + 1}'),
                              zoom_ref=os.path.relpath(zf, REF) if os.path.exists(zf) else None)
            out[sid] = (s['w'], s['h'], s['libres'], round(s_, 3), round(e))
    for k, v in out.items():
        print(k, v)
