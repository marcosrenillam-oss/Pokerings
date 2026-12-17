"""Archivos de texto de la 4.ª generación (NARC a/0/2/7): lectura y escritura.

Formato: u16 número de cadenas, u16 semilla; tabla cifrada de (u32 desplazamiento, u32 longitud en u16);
cada cadena es una secuencia de u16 cifrada con una clave que avanza 0x493D por carácter y termina en 0xFFFF.
Las órdenes (0xFFFE, id, n, args...) se conservan tal cual; en texto se escriben como {FFFE:id:arg,arg}.
La tabla de caracteres es la de tools/msgenc/charmap.txt del proyecto pret/pokeheartgold.
"""
import os
import re
import struct

_MAPA = os.path.join(os.path.dirname(__file__), 'datos', 'charmap.txt')
A_TEXTO, B_TEXTO = {}, {}
for linea in open(_MAPA, encoding='utf-8'):
    linea = linea.rstrip('\n').lstrip(' \t')
    if not linea or linea.startswith('//') or '=' not in linea:
        continue
    cod, ch = linea.split('=', 1)
    if ch.startswith('{'):
        continue
    v = int(cod, 16)
    ch = {'\\n': '\n', '\\r': '\r', '\\f': '\f'}.get(ch, ch)
    A_TEXTO.setdefault(v, ch)
    B_TEXTO.setdefault(ch, v)


def leer(data):
    """-> (semilla, [lista de u16 por cadena, sin el 0xFFFF final])"""
    n, semilla = struct.unpack_from('<HH', data, 0)
    out = []
    for i in range(n):
        k = (semilla * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        off, ln = struct.unpack_from('<II', data, 4 + 8 * i)
        off ^= k2
        ln ^= k2
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        cs = []
        for j in range(ln):
            cs.append(struct.unpack_from('<H', data, off + 2 * j)[0] ^ key)
            key = (key + 0x493D) & 0xFFFF
        if cs and cs[-1] == 0xFFFF:
            cs.pop()
        out.append(cs)
    return semilla, out


def escribir(semilla, cadenas):
    n = len(cadenas)
    tabla = bytearray()
    cuerpo = bytearray()
    off = 4 + 8 * n
    for i, cs in enumerate(cadenas):
        cs = list(cs) + [0xFFFF]
        k = (semilla * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        tabla += struct.pack('<II', (off + len(cuerpo)) ^ k2, len(cs) ^ k2)
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        for c in cs:
            cuerpo += struct.pack('<H', c ^ key)
            key = (key + 0x493D) & 0xFFFF
    return struct.pack('<HH', n, semilla) + bytes(tabla) + bytes(cuerpo)


def a_texto(cs):
    s, i = [], 0
    while i < len(cs):
        c = cs[i]
        if c == 0xFFFE and i + 2 < len(cs):
            cid, na = cs[i + 1], cs[i + 2]
            args = cs[i + 3:i + 3 + na]
            s.append('{FFFE:%04X:%s}' % (cid, ','.join('%04X' % a for a in args)))
            i += 3 + na
            continue
        s.append(A_TEXTO.get(c, '{%04X}' % c))
        i += 1
    return ''.join(s)


def de_texto(s):
    cs = []
    for m in re.finditer(r'\{FFFE:([0-9A-F]{4}):([0-9A-F,]*)\}|\{([0-9A-F]{4})\}|(.)', s, re.S):
        if m.group(1):
            args = [int(a, 16) for a in m.group(2).split(',') if a]
            cs += [0xFFFE, int(m.group(1), 16), len(args)] + args
        elif m.group(3):
            cs.append(int(m.group(3), 16))
        else:
            cs.append(B_TEXTO[m.group(4)])
    return cs


def textos(data):
    return [a_texto(c) for c in leer(data)[1]]


def cambiar(data, cambios):
    """cambios: {índice: texto} -> nuevo archivo (misma semilla)."""
    semilla, cs = leer(data)
    for i, t in cambios.items():
        while i >= len(cs):
            cs.append([])
        cs[i] = de_texto(t)
    return escribir(semilla, cs)
