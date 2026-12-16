"""Título del banner (menú de la consola / lista de los emuladores) y cabecera de la ROM."""
import struct


def crc16(data, crc=0xFFFF):
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def set_titles(rom, text):
    b = bytearray(rom.iconBanner)
    enc = text.encode('utf-16-le')[:0xFE]
    for k in range(6):  # japonés, inglés, francés, alemán, italiano, español
        off = 0x240 + k * 0x100
        b[off:off + 0x100] = enc + b'\0' * (0x100 - len(enc))
    struct.pack_into('<H', b, 2, crc16(b[0x20:0x840]))
    if b[0] >= 2 and len(b) >= 0x940:   # versión con título chino
        struct.pack_into('<H', b, 4, crc16(b[0x20:0x940]))
    if b[0] >= 3 and len(b) >= 0xA40:   # versión con título coreano
        struct.pack_into('<H', b, 6, crc16(b[0x20:0xA40]))
    rom.iconBanner = bytes(b)


def titles(rom):
    b = rom.iconBanner
    return [b[0x240 + k * 0x100:0x340 + k * 0x100].decode('utf-16-le').rstrip('\0') for k in range(6)]
