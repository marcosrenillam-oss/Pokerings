"""Utilidades compartidas del pipeline de assets."""
import os
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'referencias')
OUT = os.path.join(ROOT, 'public', 'assets')
WORK = os.path.join(ROOT, 'tools', '.work')
TILE = 16
# Escala de juego respecto a las láminas originales (encuadre 544x408 -> 350x263)
GAME_SCALE = 350 / 544


def ensure(p):
    os.makedirs(p, exist_ok=True)
    return p


def down_rgba(img, size):
    """Reducción con alfa premultiplicado y umbral para mantener el borde nítido."""
    c = np.array(img.convert('RGBA')).astype(float)
    pm = c.copy()
    pm[:, :, :3] *= pm[:, :, 3:4] / 255
    r = np.array(Image.fromarray(pm.clip(0, 255).astype('uint8'), 'RGBA').resize(size, Image.BOX)).astype(float)
    al = r[:, :, 3]
    rgb = np.where(al[:, :, None] > 0, r[:, :, :3] * 255 / np.maximum(al[:, :, None], 1), 0)
    alpha = np.where(al > 105, 255, 0)
    return Image.fromarray(np.dstack([rgb, alpha]).clip(0, 255).astype('uint8'), 'RGBA')


def outline(img, k=0.55):
    """Oscurece el anillo exterior de la silueta para que lea a escala pequeña."""
    a = np.array(img).astype(float)
    m = a[:, :, 3] > 0
    inner = m.copy()
    inner[1:, :] &= m[:-1, :]
    inner[:-1, :] &= m[1:, :]
    inner[:, 1:] &= m[:, :-1]
    inner[:, :-1] &= m[:, 1:]
    edge = m & ~inner
    a[edge, :3] *= k
    return Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')


def save_png(img, path):
    ensure(os.path.dirname(path))
    img.save(path, optimize=True)


def write_scene(scene, bg, alto=None, pieces=None, col=None, fmt='png'):
    """Guarda fondo, capa alta y JSON de escena en public/assets/escenas."""
    import json
    sid = scene['id']
    d = ensure(os.path.join(OUT, 'escenas', scene['zona']))
    bgname = f'{sid}.{fmt}'
    for old in (f'{sid}.png', f'{sid}.webp'):
        if os.path.exists(os.path.join(d, old)):
            os.remove(os.path.join(d, old))
    if fmt == 'webp':
        Image.fromarray(bg).save(os.path.join(d, bgname), quality=90, method=6)
    else:
        Image.fromarray(bg).save(os.path.join(d, bgname), optimize=True)
    scene['bg'] = f'escenas/{scene["zona"]}/{bgname}'
    if alto is not None and alto[:, :, 3].any():
        an = f'{sid}.alto.png'
        Image.fromarray(alto, 'RGBA').save(os.path.join(d, an), optimize=True)
        scene['alto'] = f'escenas/{scene["zona"]}/{an}'
    scene['piezas'] = [[int(v) for v in p] for p in (pieces or [])]
    if col is not None:
        scene['col'] = ''.join(''.join(r) for r in col)
    json.dump(scene, open(os.path.join(d, f'{sid}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    return scene


def bfs(col, w, h, start):
    from collections import deque
    seen = {tuple(start)}
    q = deque([tuple(start)])
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and col[ny * w + nx] == '.':
                seen.add((nx, ny)); q.append((nx, ny))
    return seen
