"""Utilidades de ROM (ndspy): listar, extraer y reempaquetar archivos del sistema de ficheros NDS."""
import sys, ndspy.rom, ndspy.narc

def load(path):
    return ndspy.rom.NintendoDSRom.fromFile(path)

if __name__ == '__main__':
    r = load(sys.argv[1])
    print(r.name, r.idCode, 'arm9', len(r.arm9), 'overlays9', len(r.loadArm9Overlays()) if hasattr(r,'loadArm9Overlays') else '?', 'files', len(r.files))
    if len(sys.argv) > 2 and sys.argv[2] == 'tree':
        print(r.filenames)
