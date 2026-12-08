"""Genera docs/MANIFIESTO-ESCENAS.md: cada escena con su estado (verificada / provisional), fuente y medidas."""
import json, os
from common import OUT, ROOT

idx = json.load(open(os.path.join(OUT, 'data', 'escenas.json')))
mundo = json.load(open(os.path.join(OUT, 'data', 'mundo.json')))
rows = []
for sid, v in idx.items():
    sc = json.load(open(os.path.join(OUT, v['json'])))
    rows.append((v['zona'], 0 if sc['tipo'] == 'exterior' else 1, sid, sc))
rows.sort(key=lambda r: (list(mundo['zonas']).index(r[0]), r[1], r[2]))
ver = sum(1 for r in rows if r[3].get('verificada'))
ext = sum(1 for r in rows if r[1] == 0)
lines = [
    '# Manifiesto de escenas', '',
    'Generado por `tools/manifiesto.py` a partir de `public/assets/escenas/*/*.json`.', '',
    f'- Escenas: **{len(rows)}** ({ext} exteriores, {len(rows) - ext} interiores)',
    f'- Verificadas: **{ver}** · Provisionales: **{len(rows) - ver}**',
    '- **Verificada**: colisión, puertas y salidas trazadas a mano y comprobadas contra el zoom de referencia.',
    '- **Provisional**: jugable y conectada (lo comprueba `tools/check_world.py`), pero la colisión es automática o el arte es una reconstrucción simplificada.',
    '', '| Zona | Escena | Tipo | Estado | Casillas | Libres | Portales | Fuente |', '|---|---|---|---|---|---|---|---|',
]
for zona, _, sid, sc in rows:
    portals = sum(1 for e in sc['eventos'] if e.get('a'))
    estado = '✅ verificada' if sc.get('verificada') else '🟡 provisional'
    lines.append(f"| {mundo['zonas'][zona]['nombre']} | `{sid}` {sc['nombre']} | {sc['tipo']} | {estado} | {sc['w']}×{sc['h']} | "
                 f"{sc.get('libres', '')} | {portals} | {sc.get('fuente', '')} |")
open(os.path.join(ROOT, 'docs', 'MANIFIESTO-ESCENAS.md'), 'w').write('\n'.join(lines) + '\n')
print('manifiesto', len(rows), 'verificadas', ver)
