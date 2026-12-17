"""Lectura de las estructuras de mapas de Pokémon Esmeralda (BPEE) en la ROM."""
import struct

BASE = 0x08000000
MAP_GROUPS = 0x486578          # gMapGroups en BPEE


class ROM:
    def __init__(self, data):
        self.d = bytearray(data)

    def u8(self, o): return self.d[o]
    def u16(self, o): return struct.unpack_from('<H', self.d, o)[0]
    def u32(self, o): return struct.unpack_from('<I', self.d, o)[0]

    def ptr(self, o):
        p = self.u32(o)
        return p - BASE if BASE <= p < BASE + len(self.d) else None

    def grupo(self, g):
        return self.ptr(MAP_GROUPS + 4 * g)

    def cabecera(self, g, m):
        """Dirección de la cabecera de mapa (g, m)."""
        return self.ptr(self.grupo(g) + 4 * m)

    def mapa(self, g, m):
        h = self.cabecera(g, m)
        lay, ev, scr, con = (self.ptr(h + 4 * i) for i in range(4))
        return dict(dir=h, layout=lay, eventos=ev, guiones=scr, conexiones=con, musica=self.u16(h + 16),
                    layout_id=self.u16(h + 18), seccion=self.u8(h + 20), cueva=self.u8(h + 21),
                    clima=self.u8(h + 22), tipo=self.u8(h + 23), mostrar_nombre=self.u8(h + 26),
                    combate=self.u8(h + 27))

    def layout(self, o):
        w, h = struct.unpack_from('<ii', self.d, o)
        return dict(dir=o, w=w, h=h, borde=self.ptr(o + 8), bloques=self.ptr(o + 12), primario=self.ptr(o + 16),
                    secundario=self.ptr(o + 20), borde_w=self.u8(o + 24), borde_h=self.u8(o + 25))

    def tileset(self, o):
        return dict(dir=o, comprimido=self.u8(o), secundario=self.u8(o + 1), tiles=self.ptr(o + 4),
                    paletas=self.ptr(o + 8), metatiles=self.ptr(o + 12), atributos=self.ptr(o + 16),
                    callback=self.u32(o + 20))

    def eventos(self, o):
        n_obj, n_warp, n_coord, n_bg = self.d[o:o + 4]
        obj, warp, coord, bg = (self.ptr(o + 4 + 4 * i) for i in range(4))
        warps = [struct.unpack_from('<hhBBBB', self.d, warp + 8 * i) for i in range(n_warp)] if warp else []
        objs = [struct.unpack_from('<BBBBhhB', self.d, obj + 24 * i) for i in range(n_obj)] if obj else []
        return dict(dir=o, n_obj=n_obj, n_warp=n_warp, n_coord=n_coord, n_bg=n_bg, obj=obj, warp=warp,
                    coord=coord, bg=bg, warps=warps, objs=objs)
