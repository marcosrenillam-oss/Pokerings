"""Superescalado ×4 de las láminas de referencia de baja resolución (Real-ESRGAN, CPU).

Las láminas del paquete compacto vienen reducidas (p. ej. mapa de Hobbiton 175×350 del original 887×1774).
Este paso reconstruye el detalle antes de llevar el arte a la escala de juego. Si existe la versión a
resolución completa (mismo nombre en .png), se usa ésa y no se superescala.

Requiere torch (CPU) y los pesos RealESRGAN_x4plus*.pth en tools/.work/sr/ (se descargan con
`python3 tools/superres.py --descargar`). El resultado se cachea en tools/.work/sr/cache/.
"""
import hashlib
import os
import sys

import numpy as np
from PIL import Image

from common import WORK

SR = os.path.join(WORK, 'sr')
PESOS = {
    'x4plus': ('RealESRGAN_x4plus.pth', 23, 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'),
    'anime': ('RealESRGAN_x4plus_anime_6B.pth', 6, 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth'),
}
_models = {}


def _net(nb):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class RDB(nn.Module):
        def __init__(s, nf=64, gc=32):
            super().__init__()
            s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1)
            s.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1); s.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1)
            s.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)

        def forward(s, x):
            x1 = s.l(s.conv1(x)); x2 = s.l(s.conv2(torch.cat((x, x1), 1)))
            x3 = s.l(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.l(s.conv4(torch.cat((x, x1, x2, x3), 1)))
            return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x

    class RRDB(nn.Module):
        def __init__(s):
            super().__init__(); s.rdb1 = RDB(); s.rdb2 = RDB(); s.rdb3 = RDB()

        def forward(s, x):
            return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.conv_first = nn.Conv2d(3, 64, 3, 1, 1)
            s.body = nn.Sequential(*[RRDB() for _ in range(nb)])
            s.conv_body = nn.Conv2d(64, 64, 3, 1, 1)
            s.conv_up1 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_up2 = nn.Conv2d(64, 64, 3, 1, 1)
            s.conv_hr = nn.Conv2d(64, 64, 3, 1, 1); s.conv_last = nn.Conv2d(64, 3, 3, 1, 1)
            s.l = nn.LeakyReLU(0.2, True)

        def forward(s, x):
            f = s.conv_first(x); f = f + s.conv_body(s.body(f))
            f = s.l(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest')))
            f = s.l(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
            return s.conv_last(s.l(s.conv_hr(f)))
    return Net()


def _model(kind):
    if kind not in _models:
        import torch
        fn, nb, _ = PESOS[kind]
        m = _net(nb)
        sd = torch.load(os.path.join(SR, fn), map_location='cpu', weights_only=True)
        m.load_state_dict(sd.get('params_ema', sd.get('params', sd)))
        m.eval(); torch.set_num_threads(os.cpu_count() or 4)
        _models[kind] = m
    return _models[kind]


def x4(img, kind='x4plus', tile=128):
    """Superescala ×4 una imagen PIL RGB (por teselas con solape para acotar memoria)."""
    import torch
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255
    H, W = a.shape[:2]
    out = np.zeros((H * 4, W * 4, 3), np.float32)
    pad = 10
    m = _model(kind)
    with torch.no_grad():
        for y in range(0, H, tile):
            for x in range(0, W, tile):
                y0, x0 = max(0, y - pad), max(0, x - pad)
                y1, x1 = min(H, y + tile + pad), min(W, x + tile + pad)
                t = torch.from_numpy(a[y0:y1, x0:x1].transpose(2, 0, 1)[None])
                r = m(t)[0].numpy().transpose(1, 2, 0)
                ty, tx = (y - y0) * 4, (x - x0) * 4
                th, tw = min(tile, H - y) * 4, min(tile, W - x) * 4
                out[y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[ty:ty + th, tx:tx + tw]
    return Image.fromarray((out.clip(0, 1) * 255 + 0.5).astype(np.uint8))


def fuente(path, kind='x4plus'):
    """Devuelve la lámina con el mayor detalle disponible: el PNG completo si existe; si no, la
    versión compacta superescalada ×4 (cacheada)."""
    full = os.path.splitext(path)[0] + '.png'
    if os.path.exists(full) and full != path:
        return Image.open(full).convert('RGB')
    img = Image.open(path).convert('RGB')
    h = hashlib.sha1(open(path, 'rb').read() + kind.encode()).hexdigest()[:12]
    cdir = os.path.join(SR, 'cache'); os.makedirs(cdir, exist_ok=True)
    cf = os.path.join(cdir, f'{os.path.basename(path)}.{h}.png')
    if os.path.exists(cf):
        return Image.open(cf).convert('RGB')
    if not all(os.path.exists(os.path.join(SR, PESOS[k][0])) for k in (kind,)):
        print('  (sin pesos de superescalado: se usa interpolación Lanczos)')
        return img.resize((img.width * 4, img.height * 4), Image.LANCZOS)
    r = x4(img, kind)
    r.save(cf)
    return r


def a_escala(img, W, H):
    """Lleva una imagen superescalada a la escala de juego sin emborronar el pixelado."""
    return img.resize((W, H), Image.LANCZOS if img.width > W else Image.NEAREST)


if __name__ == '__main__':
    if '--descargar' in sys.argv:
        import urllib.request
        os.makedirs(SR, exist_ok=True)
        for k, (fn, _, url) in PESOS.items():
            p = os.path.join(SR, fn)
            if not os.path.exists(p):
                print('descargando', fn); urllib.request.urlretrieve(url, p)
    for p in sys.argv[1:]:
        if not p.startswith('--'):
            fuente(p).save(os.path.join(SR, os.path.basename(p) + '.x4.png'))
