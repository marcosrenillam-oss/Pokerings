"""Tabla de gráficos de personajes de mundo de HGSS (ObjectEventGraphicsInfo), en el overlay 1.

Entradas de 6 bytes: u16 id de sprite, u16 archivo en a/0/8/1, u16 propiedades, y la tabla acaba en 0xFFFF.
En las propiedades, los bits 10-15 eligen el tamaño del cartel (billboard): 7 es 32x32 para el protagonista,
19 es 32x32 para la mayoría y 20 es 64x64 para Pokémon acompañantes y objetos grandes. Los bits 5-9 eligen
la animación (3 = la del protagonista).
El puntero a la tabla está en la RAM 0x021F931C (HG en español, según DSPRE RomInfo.cs).
"""
import struct

import ndspy.code

PUNTERO_ES = 0x021F931C


def _ov1(rom):
    ovs = rom.loadArm9Overlays()
    return ovs, ovs[1]


def leer(rom):
    _, o1 = _ov1(rom)
    d = o1.data
    off = struct.unpack_from('<I', d, PUNTERO_ES - o1.ramAddress)[0] - o1.ramAddress
    out = []
    while True:
        i, s, p = struct.unpack_from('<HHH', d, off)
        if i == 0xFFFF:
            return out
        out.append(dict(pos=off, id=i, archivo=s, props=p))
        off += 6


def cambiar_tamano(rom, archivos, f10):
    """Pone los bits 10-15 de las propiedades = f10 en todas las entradas que usan esos archivos."""
    ovs, o1 = _ov1(rom)
    d = bytearray(o1.data)
    off = struct.unpack_from('<I', d, PUNTERO_ES - o1.ramAddress)[0] - o1.ramAddress
    hechos = []
    while True:
        i, s, p = struct.unpack_from('<HHH', d, off)
        if i == 0xFFFF:
            break
        if s in archivos:
            nuevo = (p & 0x3FF) | (f10 << 10)
            struct.pack_into('<H', d, off + 4, nuevo)
            hechos.append((i, s, hex(p), hex(nuevo)))
        off += 6
    o1.data = bytes(d)
    rom.files[o1.fileID] = o1.save(compress=True)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(ovs)
    return hechos


CLASES_ES = 0x02207338   # tabla de 8 bytes por clase (bits 10-15): u16 ?, u8 tamaño/cartel, u8 animación, u32 rutina


def clase(rom, k):
    _, o1 = _ov1(rom)
    return o1.data[CLASES_ES - o1.ramAddress + 8 * k:CLASES_ES - o1.ramAddress + 8 * k + 8]


def poner_cartel(rom, k, valor):
    """Cambia el byte de tamaño de cartel de la clase k (0 = 32x32, 0x0a = 64x64 como la clase 20)."""
    ovs, o1 = _ov1(rom)
    d = bytearray(o1.data)
    d[CLASES_ES - o1.ramAddress + 8 * k + 2] = valor
    o1.data = bytes(d)
    rom.files[o1.fileID] = o1.save(compress=True)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(ovs)


def archivos_de_clase(rom, k):
    return sorted({e['archivo'] for e in leer(rom) if e['props'] >> 10 == k})


def poner_archivos(rom, cambios):
    """cambios: {id de sprite: archivo de a/0/8/1}. Cambia el archivo de esas entradas de la tabla."""
    ovs, o1 = _ov1(rom)
    d = bytearray(o1.data)
    off = struct.unpack_from('<I', d, PUNTERO_ES - o1.ramAddress)[0] - o1.ramAddress
    pend = dict(cambios)
    while True:
        i, s, p = struct.unpack_from('<HHH', d, off)
        if i == 0xFFFF:
            break
        if i in pend:
            struct.pack_into('<H', d, off + 2, pend.pop(i))
        off += 6
    assert not pend, pend
    o1.data = bytes(d)
    rom.files[o1.fileID] = o1.save(compress=True)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(ovs)
