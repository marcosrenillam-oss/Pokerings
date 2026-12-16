"""BDHC: alturas del terreno de un mapa (placas planas por franjas)."""
import struct


def leer(d):
    assert d[:4] == b'BDHC'
    np_, nn, nc, npl, ns, na = struct.unpack_from('<6H', d, 4)
    p = 16
    pts = [struct.unpack_from('<ii', d, p + 8 * i) for i in range(np_)]
    p += 8 * np_
    nor = [struct.unpack_from('<iii', d, p + 12 * i) for i in range(nn)]
    p += 12 * nn
    con = [struct.unpack_from('<i', d, p + 4 * i)[0] for i in range(nc)]
    p += 4 * nc
    pl = [struct.unpack_from('<4H', d, p + 8 * i) for i in range(npl)]
    p += 8 * npl
    st = [struct.unpack_from('<iHH', d, p + 8 * i) for i in range(ns)]
    p += 8 * ns
    ac = [struct.unpack_from('<H', d, p + 2 * i)[0] for i in range(na)]
    p += 2 * na
    return dict(puntos=pts, normales=nor, constantes=con, placas=pl, franjas=st, acceso=ac, fin=p)


def escribir(b):
    out = b'BDHC' + struct.pack('<6H', len(b['puntos']), len(b['normales']), len(b['constantes']),
                                len(b['placas']), len(b['franjas']), len(b['acceso']))
    out += b''.join(struct.pack('<ii', *x) for x in b['puntos'])
    out += b''.join(struct.pack('<iii', *x) for x in b['normales'])
    out += b''.join(struct.pack('<i', x) for x in b['constantes'])
    out += b''.join(struct.pack('<4H', *x) for x in b['placas'])
    out += b''.join(struct.pack('<iHH', *x) for x in b['franjas'])
    out += b''.join(struct.pack('<H', x) for x in b['acceso'])
    return out
