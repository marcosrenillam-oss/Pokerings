"""Emulador sin pantalla (DeSmuME vía py-desmume) para verificar ROMs: secuencias de botones y capturas.

Uso: python3 emu.py ROM SALIDA_PREFIJO GUION
GUION: órdenes separadas por ';'
    w N            esperar N fotogramas
    p BOT [N]      pulsar BOT (a,b,x,y,l,r,start,select,up,down,left,right) durante N fotogramas (6 por defecto)
    h BOT N        mantener BOT N fotogramas
    t X Y [N]      tocar la pantalla inferior en (X, Y) durante N fotogramas (6 por defecto)
    s NOMBRE       captura (ambas pantallas) -> PREFIJO_NOMBRE.png
    rep K (...)    repetir K veces el bloque entre paréntesis
    save F / load F  estado del emulador
"""
import os
import re
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

from desmume.controls import Keys, keymask  # noqa: E402
from desmume.emulator import DeSmuME  # noqa: E402

K = {'a': Keys.KEY_A, 'b': Keys.KEY_B, 'x': Keys.KEY_X, 'y': Keys.KEY_Y, 'l': Keys.KEY_L, 'r': Keys.KEY_R,
     'start': Keys.KEY_START, 'select': Keys.KEY_SELECT, 'up': Keys.KEY_UP, 'down': Keys.KEY_DOWN,
     'left': Keys.KEY_LEFT, 'right': Keys.KEY_RIGHT}


class Emu:
    def __init__(self, rom, prefix):
        self.e = DeSmuME()
        self.e.open(rom)
        self.e.volume_set(0)
        self.prefix = prefix
        self.frame = 0

    def wait(self, n, render_last=2):
        for k in range(n):
            if k < n - render_last:
                self.e.skip_next_frame()    # sin dibujar: mucho más rápido
            self.e.cycle(with_joystick=False)
            self.frame += 1

    def hold(self, b, n):
        self.e.input.keypad_add_key(keymask(K[b]))
        self.wait(n)
        self.e.input.keypad_rm_key(keymask(K[b]))

    def shot(self, name):
        self.e.screenshot().save(f'{self.prefix}_{name}.png')


def tokens(script):
    out = []
    for part in re.split(r';', script):
        part = part.strip()
        if part.startswith('rep') and part.endswith('('):
            out += [part[:-1].strip(), '(']
        elif part:
            out.append(part)
    return out


def run(emu, cmds):
    i = 0
    while i < len(cmds):
        c = cmds[i].split()
        op = c[0]
        if op == 'w':
            emu.wait(int(c[1]))
        elif op == 'p':
            emu.hold(c[1], int(c[2]) if len(c) > 2 else 6)
            emu.wait(4)
        elif op == 'h':
            emu.hold(c[1], int(c[2]))
        elif op == 't':      # tocar la pantalla inferior en (x, y) [durante N fotogramas]
            # DeSmuME 0.9.12 espera coordenadas con 4 bits de subpíxel (x<<4, y<<4)
            emu.e.input.touch_set_pos(int(c[1]) << 4, int(c[2]) << 4)
            emu.wait(int(c[3]) if len(c) > 3 else 6)
            emu.e.input.touch_release()
            emu.wait(4)
        elif op == 's':
            emu.shot(c[1])
        elif op == 'save':
            emu.e.savestate.save_file(c[1])
        elif op == 'load':
            emu.e.savestate.load_file(c[1])
        elif op == 'rep':
            k = int(c[1])
            # bloque: rep K ( ... ) en las órdenes siguientes hasta ')'
            j = i + 1
            depth = 0
            if j < len(cmds) and cmds[j] == '(':
                depth = 1
                j += 1
            block = []
            while j < len(cmds):
                if cmds[j] == '(' or (cmds[j].startswith('rep') and False):
                    depth += 1
                    block.append(cmds[j])
                elif cmds[j] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                    block.append(cmds[j])
                else:
                    block.append(cmds[j])
                j += 1
            for _ in range(k):
                run(emu, block)
            i = j
        i += 1


if __name__ == '__main__':
    rom, prefix, script = sys.argv[1], sys.argv[2], sys.argv[3]
    emu = Emu(rom, prefix)
    run(emu, tokens(script))
    print('fotogramas', emu.frame)
