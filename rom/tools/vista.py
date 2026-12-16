"""Vista cenital de un modelo de mapa (BMD0 + tileset BTX0), para comprobar lectura y escritura sin emulador.

Rasteriza en ortográfica los polígonos (x, z), ordenados por altura, con las texturas reales (repetición o
espejo según los bits de TEXIMAGE_PARAM) y alfa en el índice 0 si el color 0 es transparente.
"""
import struct

import numpy as np
from PIL import Image

from btx import BTX
from nsbmd import BMD, gx, triangulos


def sbc_pares(sbc):
    """(material, forma) en el orden en que el SBC los dibuja."""
    out, mat, p = [], None, 0
    largo = {0x00: 0, 0x01: 0, 0x02: 2, 0x03: 1, 0x04: 1, 0x24: 1, 0x44: 1, 0x05: 1, 0x06: 3, 0x26: 4, 0x46: 4,
             0x66: 5, 0x07: 1, 0x27: 2, 0x47: 2, 0x08: 1, 0x28: 2, 0x48: 2, 0x0B: 0, 0x2B: 0, 0x0C: 2, 0x0D: 2}
    while p < len(sbc):
        c = sbc[p]
        if c == 0x01:
            break
        if c in (0x04, 0x24, 0x44):
            mat = sbc[p + 1]
        elif c == 0x05:
            out.append((mat, sbc[p + 1]))
        if c == 0x09:                       # NODEMIX: longitud variable
            p += 3 + 2 * sbc[p + 2]
            continue
        p += 1 + largo.get(c, 0)
    return out


def texturas_material(m, tex):
    """material -> (imagen RGBA numpy, teximg) usando los diccionarios textura/paleta->material."""
    tnames = {t['name']: i for i, t in enumerate(tex.textures)}
    pnames = {p['name']: j for j, p in enumerate(tex.palettes)}
    t_of, p_of = {}, {}
    for n, idx, _ in m.tex_mat:
        for k in idx:
            t_of[k] = n
    for n, idx, _ in m.pal_mat:
        for k in idx:
            p_of[k] = n
    out = {}
    for k, mt in enumerate(m.materiales):
        tn, pn = t_of.get(k), p_of.get(k)
        if tn not in tnames:
            out[k] = None
            continue
        ti = tnames[tn]
        pj = pnames.get(pn, 0)
        im = np.array(tex.image(ti, pj))
        t = tex.textures[ti]
        if t['c0'] and t['fmt'] in (2, 3, 4):
            ix = np.array(tex.indices(ti)).reshape(t['h'], t['w'])
            im[ix == 0, 3] = 0
        out[k] = (im, mt['teximg'])
    return out


def muestrear(img, teximg, u, v):
    h, w = img.shape[:2]
    rs, rt = (teximg >> 16) & 1, (teximg >> 17) & 1
    fs, ft = (teximg >> 18) & 1, (teximg >> 19) & 1

    def ax(c, n, rep, flip):
        c = np.floor(c).astype(int)
        if not rep:
            return np.clip(c, 0, n - 1)
        if flip:
            p = np.mod(c, 2 * n)
            return np.where(p < n, p, 2 * n - 1 - p)
        return np.mod(c, n)
    return img[ax(v, h, rt, ft), ax(u, w, rs, fs)]


def render(bmd_bytes, tex_bytes, px_por_unidad=1.0, fondo=(0, 0, 0, 255)):
    b = BMD(bmd_bytes)
    m = b.modelos[0]
    tex = BTX(tex_bytes)
    mats = texturas_material(m, tex)
    polys = []
    for mat, shp in sbc_pares(m.sbc):
        for prim, vs in triangulos(gx(m.formas[shp]['dl']), m.pos_scale):
            tris = []
            if prim == 0:
                tris = [vs[i:i + 3] for i in range(0, len(vs) - 2, 3)]
            elif prim == 1:
                tris = [t for i in range(0, len(vs) - 3, 4) for t in ((vs[i], vs[i + 1], vs[i + 2]),
                                                                       (vs[i], vs[i + 2], vs[i + 3]))]
            elif prim == 2:
                tris = [(vs[i], vs[i + 1], vs[i + 2]) for i in range(len(vs) - 2)]
            elif prim == 3:
                tris = [t for i in range(0, len(vs) - 3, 2) for t in ((vs[i], vs[i + 1], vs[i + 3]),
                                                                       (vs[i], vs[i + 3], vs[i + 2]))]
            for t in tris:
                polys.append((max(p[1] for p in t), mat, t))
    allv = np.array([[p[0], p[2]] for _, _, t in polys for p in t])
    x0, z0 = allv.min(0)
    x1, z1 = allv.max(0)
    W = int(np.ceil((x1 - x0) * px_por_unidad))
    H = int(np.ceil((z1 - z0) * px_por_unidad))
    out = np.zeros((H, W, 4), np.uint8)
    out[:] = fondo
    polys.sort(key=lambda p: p[0])
    for _, mat, t in polys:
        tx = mats.get(mat)
        P = np.array([[(p[0] - x0) * px_por_unidad, (p[2] - z0) * px_por_unidad] for p in t])
        UV = np.array([[p[3], p[4]] for p in t])
        a, bb, c = P
        den = (bb[1] - c[1]) * (a[0] - c[0]) + (c[0] - bb[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        xmin, ymin = np.floor(P.min(0)).astype(int)
        xmax, ymax = np.ceil(P.max(0)).astype(int)
        xmin, ymin = max(xmin, 0), max(ymin, 0)
        xmax, ymax = min(xmax, W), min(ymax, H)
        if xmin >= xmax or ymin >= ymax:
            continue
        gx_, gy_ = np.meshgrid(np.arange(xmin, xmax) + 0.5, np.arange(ymin, ymax) + 0.5)
        l1 = ((bb[1] - c[1]) * (gx_ - c[0]) + (c[0] - bb[0]) * (gy_ - c[1])) / den
        l2 = ((c[1] - a[1]) * (gx_ - c[0]) + (a[0] - c[0]) * (gy_ - c[1])) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not ins.any():
            continue
        if tx is None:
            col = np.array([255, 0, 255, 255], np.uint8)
            region = out[ymin:ymax, xmin:xmax]
            region[ins] = col
            continue
        img, teximg = tx
        u = l1 * UV[0, 0] + l2 * UV[1, 0] + l3 * UV[2, 0]
        v = l1 * UV[0, 1] + l2 * UV[1, 1] + l3 * UV[2, 1]
        s = muestrear(img, teximg, u[ins], v[ins])
        region = out[ymin:ymax, xmin:xmax]
        sub = region[ins]
        op = s[:, 3] > 0
        sub[op] = s[op]
        region[ins] = sub
    return Image.fromarray(out), (x0, z0)
