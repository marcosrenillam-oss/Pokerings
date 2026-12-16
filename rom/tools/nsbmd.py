"""Lector de modelos Nitro (BMD0/MDL0) para estudiar y reproducir los mapas de HGSS.

Formato: MDL0 -> diccionario de modelos -> modelo (info, nodos, SBC, materiales, formas con listas de
visualización GX). Las listas GX se decodifican a triángulos (posición, UV, color) para poder dibujarlas y
comprobar un escritor propio contra los originales.
"""
import struct

FX = 4096.0


def dic(d, off):
    """Diccionario 3D de Nitro: [(nombre, bytes_entrada)], tamaño total."""
    n = d[off + 1]
    dsize = struct.unpack_from('<H', d, off + 2)[0]
    tree = struct.unpack_from('<H', d, off + 6)[0]
    p = off + tree
    esz, dsz = struct.unpack_from('<HH', d, p)
    p += 4
    ents = [bytes(d[p + i * esz:p + (i + 1) * esz]) for i in range(n)]
    p += n * esz
    names = [d[p + 16 * i:p + 16 * (i + 1)].rstrip(b'\0').decode('latin-1') for i in range(n)]
    return list(zip(names, ents)), dsize


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s10(v):
    return v - 0x400 if v & 0x200 else v


# número de parámetros (palabras) por comando GX
NPAR = {0x00: 0, 0x10: 1, 0x11: 0, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 0, 0x16: 16, 0x17: 12, 0x18: 16, 0x19: 12,
        0x1A: 9, 0x1B: 3, 0x1C: 3, 0x20: 1, 0x21: 1, 0x22: 1, 0x23: 2, 0x24: 1, 0x25: 1, 0x26: 1, 0x27: 1,
        0x28: 1, 0x29: 1, 0x2A: 1, 0x2B: 1, 0x30: 1, 0x31: 1, 0x32: 1, 0x33: 1, 0x34: 32, 0x40: 1, 0x41: 0,
        0x50: 1, 0x60: 1, 0x70: 3, 0x71: 2, 0x72: 1}


def gx(dl):
    """Decodifica una lista GX empaquetada -> lista de (cmd, [params])."""
    out = []
    p = 0
    while p + 4 <= len(dl):
        cmds = list(dl[p:p + 4])
        p += 4
        for c in cmds:
            n = NPAR.get(c, 0)
            par = list(struct.unpack_from('<%dI' % n, dl, p)) if n else []
            p += 4 * n
            if c:
                out.append((c, par))
    return out


def triangulos(cmds, scale=1.0):
    """Ejecuta comandos de vértices y devuelve polígonos [(prim, [(x,y,z,u,v,(r,g,b))...])]."""
    polys = []
    prim = None
    cur = []
    x = y = z = 0.0
    u = v = 0.0
    col = (31, 31, 31)
    for c, par in cmds:
        if c == 0x40:
            prim = par[0] & 3
            cur = []
            polys.append((prim, cur))
        elif c == 0x41:
            pass
        elif c == 0x20:
            w = par[0]
            col = (w & 31, (w >> 5) & 31, (w >> 10) & 31)
        elif c == 0x22:
            w = par[0]
            u, v = s16(w & 0xFFFF) / 16.0, s16(w >> 16) / 16.0
        elif c == 0x23:
            a, b = par
            x, y, z = s16(a & 0xFFFF) / FX, s16(a >> 16) / FX, s16(b & 0xFFFF) / FX
            cur.append((x * scale, y * scale, z * scale, u, v, col))
        elif c == 0x24:
            w = par[0]
            x, y, z = s10(w & 0x3FF) / 64.0, s10((w >> 10) & 0x3FF) / 64.0, s10((w >> 20) & 0x3FF) / 64.0
            cur.append((x * scale, y * scale, z * scale, u, v, col))
        elif c == 0x25:
            w = par[0]
            x, y = s16(w & 0xFFFF) / FX, s16(w >> 16) / FX
            cur.append((x * scale, y * scale, z * scale, u, v, col))
        elif c == 0x26:
            w = par[0]
            x, z = s16(w & 0xFFFF) / FX, s16(w >> 16) / FX
            cur.append((x * scale, y * scale, z * scale, u, v, col))
        elif c == 0x27:
            w = par[0]
            y, z = s16(w & 0xFFFF) / FX, s16(w >> 16) / FX
            cur.append((x * scale, y * scale, z * scale, u, v, col))
        elif c == 0x28:
            w = par[0]
            dx, dy, dz = s10(w & 0x3FF) / FX, s10((w >> 10) & 0x3FF) / FX, s10((w >> 20) & 0x3FF) / FX
            x, y, z = x + dx, y + dy, z + dz
            cur.append((x * scale, y * scale, z * scale, u, v, col))
    return polys


class Modelo:
    def __init__(self, d, off, name):
        self.name = name
        self.d = d
        self.off = off
        (self.size, self.sbc_off, self.mat_off, self.shp_off, self.env_off) = struct.unpack_from('<5I', d, off)
        i = off + 0x14
        (self.sbc_type, self.scaling, self.texmtx, self.n_nodes, self.n_mat, self.n_shp, self.first_unused,
         _) = d[i:i + 8]
        self.pos_scale, self.inv_pos_scale = [v / FX for v in struct.unpack_from('<ii', d, i + 8)]
        (self.n_vtx, self.n_poly, self.n_tri, self.n_quad) = struct.unpack_from('<4H', d, i + 16)
        self.box = [s16(v) / FX for v in struct.unpack_from('<6H', d, i + 24)]
        self.box_scale = struct.unpack_from('<ii', d, i + 36)
        nodes, _ = dic(d, off + 0x40)
        self.nodes = [(n, struct.unpack_from('<I', e)[0]) for n, e in nodes]
        self.sbc = bytes(d[off + self.sbc_off:off + self.mat_off])
        # materiales
        m = off + self.mat_off
        tex_dict_off, pal_dict_off = struct.unpack_from('<HH', d, m)
        mats, _ = dic(d, m + 4)
        self.materiales = []
        for n, e in mats:
            mo = m + struct.unpack_from('<I', e)[0]
            tag, size = struct.unpack_from('<HH', d, mo)
            (dif_amb, spe_emi, poly_attr, poly_mask, teximg, teximg_mask, pltt_base, flag, ow, oh) = \
                struct.unpack_from('<6IHHHH', d, mo + 4)
            self.materiales.append(dict(nombre=n, off=mo, size=size, dif_amb=dif_amb, spe_emi=spe_emi,
                                        poly_attr=poly_attr, poly_mask=poly_mask, teximg=teximg,
                                        teximg_mask=teximg_mask, flag=flag, w=ow, h=oh,
                                        raw=bytes(d[mo:mo + size])))
        self.tex_mat = self._asoc(d, m, tex_dict_off)
        self.pal_mat = self._asoc(d, m, pal_dict_off)
        # formas
        s = off + self.shp_off
        shps, _ = dic(d, s)
        self.formas = []
        for n, e in shps:
            so = s + struct.unpack_from('<I', e)[0]
            tag, size, flag, dl_off, dl_size = struct.unpack_from('<HHIII', d, so)
            dl = bytes(d[so + dl_off:so + dl_off + dl_size])
            self.formas.append(dict(nombre=n, flag=flag, dl=dl))

    def _asoc(self, d, m, off):
        ents, _ = dic(d, m + off)
        out = []
        for n, e in ents:
            o, num, bound = struct.unpack_from('<HBB', e)
            idx = list(d[m + o:m + o + num])
            out.append((n, idx, bound))
        return out

    def resumen(self):
        return (f'{self.name}: nodos {self.n_nodes} mats {self.n_mat} formas {self.n_shp} vtx {self.n_vtx} '
                f'polys {self.n_poly} (tri {self.n_tri} quad {self.n_quad}) escala {self.pos_scale} caja {self.box}')


class BMD:
    def __init__(self, data):
        d = self.d = bytes(data)
        assert d[:4] == b'BMD0', d[:4]
        nsec = struct.unpack_from('<H', d, 0x0E)[0]
        secs = struct.unpack_from('<%dI' % nsec, d, 0x10)
        self.secciones = {d[s:s + 4].decode(): s for s in secs}
        mdl = self.secciones['MDL0']
        ms, _ = dic(d, mdl + 8)
        self.modelos = [Modelo(d, mdl + struct.unpack_from('<I', e)[0], n) for n, e in ms]


# ---------------------------------------------------------------- escritura
def _al4(b):
    return b + b'\0' * (-len(b) % 4)


def escribir_modelo(m):
    """Bytes de un modelo MDL0 a partir de un dict con: info (bytes 0x2c), nodo (nombre, datos), sbc,
    materiales [(nombre, raw)], tex_mat [(nombre, [mats], bound)], pal_mat igual, formas [(nombre, flag, dl)]."""
    from nitro import dict_bytes
    # nodos
    nodos = m['nodos']                       # [(nombre, datos)]
    base_nd = 0x40
    tam_nd = len(dict_bytes([n for n, _ in nodos], [b'\0' * 4] * len(nodos), 4))
    p = tam_nd
    ent = []
    for n, dat in nodos:
        ent.append(struct.pack('<I', p))
        p += len(dat)
    nd = dict_bytes([n for n, _ in nodos], ent, 4) + b''.join(d for _, d in nodos)
    sbc_off = base_nd + len(nd)
    sbc = m['sbc']
    mat_off = sbc_off + len(sbc)
    assert mat_off % 4 == 0
    # materiales
    mats = m['materiales']
    tam_md = len(dict_bytes([n for n, _ in mats], [b'\0' * 4] * len(mats), 4))
    tex, pal = m['tex_mat'], m['pal_mat']
    tam_td = len(dict_bytes([n for n, _, _ in tex], [b'\0' * 4] * len(tex), 4))
    tam_pd = len(dict_bytes([n for n, _, _ in pal], [b'\0' * 4] * len(pal), 4))
    td_off = 4 + tam_md
    pd_off = td_off + tam_td
    idx_off = pd_off + tam_pd
    idx = b''
    ent_t = []
    for n, ms, bound in tex:
        ent_t.append(struct.pack('<HBB', idx_off + len(idx), len(ms), bound))
        idx += bytes(ms)
    ent_p = []
    for n, ms, bound in pal:
        ent_p.append(struct.pack('<HBB', idx_off + len(idx), len(ms), bound))
        idx += bytes(ms)
    mat0 = idx_off + len(idx)
    mat0 += -mat0 % 4
    ent_m = []
    q = mat0
    for n, raw in mats:
        ent_m.append(struct.pack('<I', q))
        q += len(raw)
    sec_m = (struct.pack('<HH', td_off, pd_off) + dict_bytes([n for n, _ in mats], ent_m, 4) +
             dict_bytes([n for n, _, _ in tex], ent_t, 4) + dict_bytes([n for n, _, _ in pal], ent_p, 4) + idx)
    sec_m = sec_m.ljust(mat0, b'\0') + b''.join(r for _, r in mats)
    shp_off = mat_off + len(sec_m)
    # formas
    fs = m['formas']
    tam_fd = len(dict_bytes([n for n, _, _ in fs], [b'\0' * 4] * len(fs), 4))
    cab = b''
    dls = b''
    dl0 = tam_fd + 16 * len(fs)
    ent_f = []
    for i, (n, flag, dl) in enumerate(fs):
        h = tam_fd + 16 * i
        ent_f.append(struct.pack('<I', h))
        cab += struct.pack('<HHIII', 0, 16, flag, dl0 + len(dls) - h, len(dl))
        dls += _al4(dl)
    sec_f = dict_bytes([n for n, _, _ in fs], ent_f, 4) + cab + dls
    total = shp_off + len(sec_f)
    cabecera = struct.pack('<5I', total, sbc_off, mat_off, shp_off, total)
    return cabecera + m['info'] + nd + sbc + sec_m + sec_f


def escribir_bmd(nombre, modelo_bytes):
    from nitro import dict_bytes
    dm = dict_bytes([nombre], [struct.pack('<I', 0)], 4)
    off_mod = 8 + len(dm)
    dm = dict_bytes([nombre], [struct.pack('<I', off_mod)], 4)
    mdl = b'MDL0' + struct.pack('<I', off_mod + len(modelo_bytes)) + dm + modelo_bytes
    total = 0x14 + len(mdl)
    return b'BMD0' + struct.pack('<HHIHH', 0xFEFF, 2, total, 0x10, 1) + struct.pack('<I', 0x14) + mdl


def desmontar(mod):
    """Modelo leído -> dict para escribir_modelo (ida y vuelta)."""
    d = mod.d
    o = mod.off
    nodos_raw = []
    from nitro import leer_dict
    noms, ents, esz, tam = leer_dict(d, o + 0x40)
    offs = [struct.unpack('<I', e)[0] for e in ents] + [mod.sbc_off - 0x40]
    for i, n in enumerate(noms):
        nodos_raw.append((n, bytes(d[o + 0x40 + offs[i]:o + 0x40 + offs[i + 1]])))
    return dict(info=bytes(d[o + 0x14:o + 0x40]), nodos=nodos_raw, sbc=mod.sbc,
                materiales=[(x['nombre'], x['raw']) for x in mod.materiales],
                tex_mat=mod.tex_mat, pal_mat=mod.pal_mat,
                formas=[(f['nombre'], f['flag'], f['dl']) for f in mod.formas])
