"""Escritura de estructuras Nitro comunes: diccionarios 3D con árbol PATRICIA (búsqueda por nombre).

El juego busca texturas y paletas por nombre (NNS_G3dGetResDictIdxByName) recorriendo el árbol, así que
el árbol debe ser correcto. dict_bytes() reproduce byte a byte los diccionarios de la ROM (comprobado con
los de texturas, paletas, materiales y modelos de HGSS).
"""
import struct


def _bits(name):
    b = name.encode('latin-1')[:16].ljust(16, b'\0')
    return int.from_bytes(b, 'little')


def _bit(k, i):
    return (k >> i) & 1


def _arbol(nombres):
    keys = [_bits(n) for n in nombres]
    # nodo: [refBit, izq, der, entrada]
    nodes = [[0x7F, 0, 0, 0]]
    key_of = [0]                        # clave asociada a cada nodo (raíz = todo ceros)
    for idx, k in enumerate(keys):
        # búsqueda: nodo hoja alcanzado
        p = nodes[0][1]
        bit = 0x7F
        while nodes[p][0] < bit:
            bit = nodes[p][0]
            p = nodes[p][2] if _bit(k, bit) else nodes[p][1]
        diff = k ^ key_of[p]
        if diff == 0:
            raise ValueError('nombre repetido: %r' % nombres[idx])
        b = diff.bit_length() - 1
        # punto de inserción
        parent, lado = 0, 1                 # la raíz enlaza por la izquierda
        p = nodes[0][1]
        bit = 0x7F
        while nodes[p][0] < bit and nodes[p][0] > b:
            bit = nodes[p][0]
            parent = p
            lado = 2 if _bit(k, bit) else 1
            p = nodes[p][lado]
        n = len(nodes)
        if _bit(k, b):
            nodes.append([b, p, n, idx])
        else:
            nodes.append([b, n, p, idx])
        key_of.append(k)
        nodes[parent][lado] = n
    # Nintendo numera los nodos en preorden (solo aristas hacia abajo: refBit del hijo < del padre)
    orden = [0]
    def visita(p):
        for lado in (1, 2):
            c = nodes[p][lado]
            if nodes[c][0] < nodes[p][0]:
                orden.append(c)
                visita(c)
    visita(0)
    nuevo = {v: i for i, v in enumerate(orden)}
    return [[nodes[v][0], nuevo[nodes[v][1]], nuevo[nodes[v][2]], nodes[v][3]] for v in orden]


def dict_bytes(nombres, entradas, esz):
    """Diccionario completo: cabecera, árbol, cabecera de datos, entradas (bytes de tamaño esz), nombres."""
    n = len(nombres)
    assert len(entradas) == n and all(len(e) == esz for e in entradas)
    nodes = _arbol(nombres)
    arbol = b''.join(bytes(x) for x in nodes)
    datos = struct.pack('<HH', esz, 4 + esz * n) + b''.join(entradas)
    noms = b''.join(x.encode('latin-1')[:16].ljust(16, b'\0') for x in nombres)
    off_datos = 4 + 4 + len(arbol)
    total = off_datos + len(datos) + len(noms)
    return (struct.pack('<BBH', 0, n, total) + struct.pack('<HH', 8, off_datos) + arbol + datos + noms)


def leer_dict(d, off):
    """(nombres, entradas, esz, tamaño) de un diccionario existente."""
    n = d[off + 1]
    total = struct.unpack_from('<H', d, off + 2)[0]
    p = off + struct.unpack_from('<H', d, off + 6)[0]
    esz = struct.unpack_from('<H', d, p)[0]
    p += 4
    ent = [bytes(d[p + i * esz:p + (i + 1) * esz]) for i in range(n)]
    p += n * esz
    noms = [bytes(d[p + 16 * i:p + 16 * (i + 1)]).rstrip(b'\0').decode('latin-1') for i in range(n)]
    return noms, ent, esz, total
