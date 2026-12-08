"""Comprobación del mundo: enlaces de ida y vuelta, llegada delante del portal y alcanzabilidad.

- Todo portal (puerta, salida, barca, escalera) apunta a una escena y a un portal que existen.
- La casilla de llegada (delante del portal de destino) es transitable.
- Todos los portales de una escena se alcanzan desde cualquier llegada (sin quedar encerrado).
- Cada vecino declarado en mundo.json tiene salida en ambos sentidos; cada interior tiene su puerta.
Sale con código 1 si hay fallos. Uso: python3 tools/check_world.py
"""
import json, os, sys
from common import OUT, bfs

D = {'s': (0, 1), 'n': (0, -1), 'e': (1, 0), 'o': (-1, 0)}
idx = json.load(open(os.path.join(OUT, 'data', 'escenas.json')))
mundo = json.load(open(os.path.join(OUT, 'data', 'mundo.json')))
S = {sid: json.load(open(os.path.join(OUT, v['json']))) for sid, v in idx.items()}
errors, warns = [], []


def free(sc, x, y):
    return 0 <= x < sc['w'] and 0 <= y < sc['h'] and sc['col'][y * sc['w'] + x] == '.'


for sid, sc in S.items():
    portals = [e for e in sc['eventos'] if e.get('a')]
    arrivals = []
    for e in portals:
        if e['a'] not in S:
            errors.append(f'{sid}:{e["id"]} -> escena inexistente {e["a"]}')
            continue
        tgt = S[e['a']]
        te = next((t for t in tgt['eventos'] if t['id'] == e.get('p')), None)
        if not te:
            errors.append(f'{sid}:{e["id"]} -> {e["a"]} no tiene portal {e.get("p")}')
            continue
        if te.get('a') != sid:
            warns.append(f'{sid}:{e["id"]} -> {e["a"]}:{te["id"]} vuelve a {te.get("a")} (no es ida y vuelta)')
        dx, dy = D[te.get('llega', 's')]
        if not free(tgt, te['x'] + dx, te['y'] + dy):
            errors.append(f'{e["a"]}:{te["id"]} llegada ({te["x"] + dx},{te["y"] + dy}) bloqueada')
        ddx, ddy = D[e.get('llega', 's')]
        arrivals.append((e['x'] + ddx, e['y'] + ddy))
    starts = arrivals or [tuple(sc['inicio'])]
    for st in starts:
        if not free(sc, *st):
            continue
        r = bfs(sc['col'], sc['w'], sc['h'], st)
        grow = True
        while grow:   # portales dentro de la misma escena (barcas)
            grow = False
            for e in portals:
                if e['a'] == sid and (e['x'], e['y']) in r:
                    te = next(t for t in sc['eventos'] if t['id'] == e['p'])
                    dx, dy = D[te.get('llega', 's')]
                    nxt = (te['x'] + dx, te['y'] + dy)
                    if nxt not in r:
                        r |= bfs(sc['col'], sc['w'], sc['h'], nxt) | {(te['x'], te['y'])}
                        grow = True
        miss = [e['id'] for e in portals if (e['x'], e['y']) not in r]
        if miss:
            errors.append(f'{sid}: desde {st} no se alcanza {miss}')
            break

for z, d in mundo['zonas'].items():
    if z not in S:
        errors.append(f'zona sin escena: {z}')
        continue
    ids = {e['id'] for e in S[z]['eventos']}
    for v in d['salidas']:
        if not any(e.get('a') == v for e in S[z]['eventos']):
            errors.append(f'{z}: falta salida hacia {v}')
    for sid, nombre in d['interiores']:
        if sid not in S:
            errors.append(f'{z}: interior {sid} sin escena')
        elif not any(e.get('a') == sid for s in S.values() for e in s['eventos']):
            errors.append(f'{z}: ninguna puerta lleva a {sid}')

ver = sum(1 for v in idx.values() if v['verificada'])
print(f'escenas {len(S)} (verificadas {ver}, provisionales {len(S) - ver}); fallos {len(errors)}, avisos {len(warns)}')
for e in errors:
    print('  ERROR', e)
for w in warns[:30]:
    print('  aviso', w)
sys.exit(1 if errors else 0)
