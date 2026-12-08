"""Índice de escenas: id -> ruta del JSON, zona, tipo y nombre (lo carga el juego al arrancar)."""
import json, os, glob
from common import OUT

if __name__ == '__main__':
    idx = {}
    for f in sorted(glob.glob(os.path.join(OUT, 'escenas', '*', '*.json'))):
        d = json.load(open(f))
        idx[d['id']] = {'json': os.path.relpath(f, OUT).replace(os.sep, '/'), 'zona': d['zona'], 'tipo': d['tipo'],
                        'nombre': d['nombre'], 'verificada': bool(d.get('verificada'))}
    json.dump(idx, open(os.path.join(OUT, 'data', 'escenas.json'), 'w'), ensure_ascii=False, indent=0)
    print('escenas', len(idx))
