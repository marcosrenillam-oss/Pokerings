"""Reducción de sprites a la rejilla de HGSS conservando colores planos y contorno (sin promediar)."""
import numpy as np
from PIL import Image


def kmeans(px, n, it=25, seed=0):
    px = px.astype(float)
    rng = np.random.default_rng(seed)
    # inicialización k-means++
    C = [px[rng.integers(len(px))]]
    for _ in range(n - 1):
        d = np.min(((px[:, None] - np.array(C)[None]) ** 2).sum(-1), 1)
        C.append(px[rng.choice(len(px), p=d / d.sum())])
    C = np.array(C)
    for _ in range(it):
        l = ((px[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        for j in range(n):
            if (l == j).any():
                C[j] = px[l == j].mean(0)
    return C


def reduce_mode(img, size, pal, alpha_thr=128, dark=None, w_dark=1.0):
    """Cada píxel destino toma el color de paleta más frecuente en su región de origen.

    Con dark/w_dark se rebaja el voto del color de contorno: al reducir, la línea negra de 1 px del
    original ocupa más proporción y se comería los colores interiores (chaleco, piel...)."""
    a = np.array(img.convert('RGBA')).astype(float)
    H, W = a.shape[:2]
    tw, th = size
    P = np.array(pal, float)
    idx = ((a[:, :, None, :3] - P[None, None]) ** 2).sum(-1).argmin(-1)
    op = a[:, :, 3] > alpha_thr
    out = np.zeros((th, tw), int) - 1
    for ty in range(th):
        y0, y1 = int(ty * H / th), max(int(ty * H / th) + 1, int((ty + 1) * H / th))
        for tx in range(tw):
            x0, x1 = int(tx * W / tw), max(int(tx * W / tw) + 1, int((tx + 1) * W / tw))
            reg_op = op[y0:y1, x0:x1]
            if reg_op.mean() < 0.45:
                continue
            vals = idx[y0:y1, x0:x1][reg_op]
            votes = np.bincount(vals, minlength=len(P)).astype(float)
            if dark is not None:
                votes[dark] *= w_dark
            out[ty, tx] = votes.argmax()
    return out


def outline(ix, dark):
    """Asegura un contorno de 1 px con el color más oscuro alrededor de la silueta."""
    m = ix >= 0
    inner = m.copy()
    inner[1:, :] &= m[:-1, :]; inner[:-1, :] &= m[1:, :]; inner[:, 1:] &= m[:, :-1]; inner[:, :-1] &= m[:, 1:]
    edge = m & ~inner
    ix = ix.copy()
    ix[edge] = dark
    return ix


def _lab(c):
    c = np.asarray(c, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def paleta(px, n):
    """Paleta de n colores para la DS: k-means en Lab sobre los colores únicos de 15 bits, pesados por
    la raíz de su frecuencia. Así los tonos minoritarios pero importantes (el rojo del chaleco, el
    verde de la capa, el broche dorado) no se los comen los marrones mayoritarios."""
    u, cnt = np.unique(np.asarray(px) // 8, axis=0, return_counts=True)
    uc = (u * 8 + 4).astype(float)
    w = np.sqrt(cnt)
    rep = np.repeat(np.arange(len(u)), np.maximum(1, (w / w.min()).round().astype(int)))
    C = kmeans(_lab(uc[rep]), n)
    lbl = ((_lab(uc)[:, None] - C[None]) ** 2).sum(-1).argmin(1)
    return np.array([(uc[lbl == j] * cnt[lbl == j, None]).sum(0) / cnt[lbl == j].sum()
                     for j in range(n) if (lbl == j).any()])
