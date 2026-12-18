"""Recorre un mapa en el emulador hasta unas casillas dadas (con la colisión del mapa para buscar el camino),
comprobando la posición real de Frodo en la memoria después de cada paso, y saca capturas en cada destino.

    python3 recorrido.py ROM ESTADO 'x,y x,y ...' PREFIJO [col.json]"""
import collections, json, os, subprocess, sys

EMU = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'gba', 'emu_gba')
POS = 0x02037360        # gObjectEvents[0].currentCoords (con MAP_OFFSET = 7)
TECLA = {(0, 1): 'down', (0, -1): 'up', (1, 0): 'right', (-1, 0): 'left'}


class Emu:
    def __init__(self, rom, estado):
        self.p = subprocess.Popen([EMU, rom, estado], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def orden(self, o):
        self.p.stdin.write(o + '\n'); self.p.stdin.flush()

    def pos(self):
        self.orden('lee %08x 4' % POS)
        b = self.p.stdout.readline().split(':')[1].split()
        x = int(b[0], 16) | int(b[1], 16) << 8
        y = int(b[2], 16) | int(b[3], 16) << 8
        return x - 7, y - 7

    def fin(self):
        self.orden('fin'); self.p.wait()


def camino(col, a, b):
    W, H = len(col[0]), len(col)
    ant = {a: None}
    q = collections.deque([a])
    while q:
        c = q.popleft()
        if c == b:
            break
        for d in TECLA:
            n = (c[0] + d[0], c[1] + d[1])
            if 0 <= n[0] < W and 0 <= n[1] < H and n not in ant and col[n[1]][n[0]] != '#':
                ant[n] = c
                q.append(n)
    if b not in ant:
        return None
    r = [b]
    while ant[r[-1]]:
        r.append(ant[r[-1]])
    return r[::-1]


def main():
    rom, estado, destinos, pref = sys.argv[1:5]
    col = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else None
    e = Emu(rom, estado)
    e.orden('w 10')
    for k, t in enumerate(destinos.split()):
        meta = tuple(int(v) for v in t.split(','))
        for intento in range(200):
            p = e.pos()
            if p == meta:
                break
            r = camino(col, p, meta)
            if not r:
                print('sin camino', p, meta); break
            d = (r[1][0] - p[0], r[1][1] - p[1])
            e.orden('p %s 14' % TECLA[d]); e.orden('w 2')
        print(t, '->', e.pos())
        e.orden('w 30')
        e.orden('s %s_%02d.ppm' % (pref, k))
    if os.environ.get('GUARDA'):
        e.orden('guarda ' + os.environ['GUARDA'])
    e.fin()


if __name__ == '__main__':
    main()
