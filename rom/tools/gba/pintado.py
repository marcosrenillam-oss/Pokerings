"""Mapas pintados: el arte entero como baldosas del juego, con todas sus baldosas distintas.

Esmeralda solo guarda 1024 baldosas de 8 x 8 en la VRAM para el mapa en curso; Hobbiton tiene unas 10.000
distintas. Estos mapas guardan sus baldosas casilla a casilla en la ROM y el motor las copia a la VRAM al dibujar
cada casilla (ver motor/pintado.c, que sustituye a DrawMetatileAt). La colisión, las puertas, los personajes y
todo lo demás siguen siendo los del juego: el mapa tiene sus bloques y metatiles normales; solo cambia de dónde
salen los gráficos.

Cada baldosa de 8 x 8 usa una de las 13 paletas de 15 colores del mapa. Las marcadas como 'alto' (copas de
árbol, tejados) se dibujan encima de los personajes."""
import os
import struct
import subprocess
import tempfile

import numpy as np

import baldosas as B

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = 0x08000000
DRAW_METATILE_AT = 0x089F10        # DrawMetatileAt en BPEE (desplazamiento en la ROM)
NPAL = 13


def _cuantizar(arte, npal=NPAL, vueltas=4):
    """Paletas para todas las baldosas de 8 x 8 del arte. Devuelve (paletas npal x 15 x 3, índices (n, 64), grupo (n,))."""
    H, W = arte.shape[:2]
    T = arte.reshape(H // 8, 8, W // 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 64, 3).astype(np.float32)
    firma = np.concatenate([T.mean(1), T.std(1)], 1)
    _, grupo = B._kmeans(firma, npal, iters=25, semilla=1)
    pals = np.zeros((npal, 15, 3), np.float32)
    for _ in range(vueltas):
        for g in range(npal):
            px = T[grupo == g].reshape(-1, 3)
            if len(px) == 0:
                px = T.reshape(-1, 3)[:256]
            uniq, cnt = np.unique(B.a555(px), axis=0, return_counts=True)
            if len(uniq) <= 15:
                P = np.zeros((15, 3)); P[:len(uniq)] = uniq; P[len(uniq):] = uniq[0]
            else:
                P, _ = B._kmeans(uniq, 15, iters=15, semilla=g, pesos=cnt)
            pals[g] = B.a555(P)
        err = np.zeros((len(T), npal), np.float32)
        for g in range(npal):
            D = ((T[:, :, None, :] - pals[g][None, None]) ** 2).sum(3)        # n x 64 x 15
            err[:, g] = D.min(2).sum(1)
        grupo = err.argmin(1)
    idx = np.zeros((len(T), 64), np.int32)
    for g in range(npal):
        m = grupo == g
        D = ((T[m][:, :, None, :] - pals[g][None, None]) ** 2).sum(3)
        idx[m] = D.argmin(2) + 1
    return pals.astype(np.int32), idx, grupo


def bosque(arte, alto, arboles, lado=128, paso=32, paso_y=20, semilla=3):
    """Textura de bosque que se repite sin costuras (lado x lado píxeles), hecha con árboles del propio arte:
    cada árbol es la copa recortada con su silueta de la capa 'alto' (arboles: esquinas (y, x) de copas de
    32 x 32), con una sombra debajo, colocados al tresbolillo sobre un fondo de sombra de bosque."""
    rng = np.random.default_rng(semilla)
    tex = np.zeros((lado, lado, 3), np.int32)
    tex[:] = (28, 64, 24)
    pos = []
    k = 0
    filas = lado // paso_y
    for j in range(filas):
        for i in range(lado // paso):
            x = i * paso + (paso // 2 if j % 2 else 0) + int(rng.integers(-3, 4))
            y = j * lado // filas + int(rng.integers(-2, 3))
            pos.append((y, x, arboles[k % len(arboles)]))
            k += 1
    pos.sort()
    yy, xx = np.mgrid[0:32, 0:32]
    for y, x, (sy, sx) in pos:
        copa = arte[sy:sy + 32, sx:sx + 32]
        m = alto[sy:sy + 32, sx:sx + 32]
        # sombra: la silueta desplazada abajo a la derecha, oscurecida
        for dy, dx in zip(*np.where(m)):
            ty, tx = (y + dy + 3) % lado, (x + dx + 2) % lado
            tex[ty, tx] = tex[ty, tx] * 6 // 10
        tex[(y + yy[m]) % lado, (x + xx[m]) % lado] = copa[m]
    return tex


def convertir(arte, alto=None, umbral_alto=0.5, borde=None):
    """arte (H, W, 3), alto (H, W) bool, borde: textura que se repite fuera del mapa (múltiplo de 16 de lado).
    Devuelve dict con tiles (bytes por casilla), info (bytes), pals y, si hay borde, sus casillas aparte."""
    arte = np.asarray(arte)[..., :3].astype(np.int32)
    H, W = arte.shape[:2]
    if borde is not None:
        bh, bw = borde.shape[:2]
        franja = np.zeros((bh, W, 3), np.int32)
        franja[:, :bw] = borde
        arte = np.concatenate([arte, franja], 0)
        alto = None if alto is None else np.concatenate([alto, np.zeros((bh, W), bool)], 0)
    pals, idx, grupo = _cuantizar(arte)
    HT = arte.shape[0]
    tw, th = W // 8, HT // 8
    if alto is None:
        alto = np.zeros((HT, W), bool)
    frac = np.asarray(alto, bool).reshape(th, 8, tw, 8).mean((1, 3)).reshape(-1)
    # 4bpp: dos píxeles por byte, el de la izquierda en los 4 bits bajos
    idx4 = (idx[:, 0::2] | (idx[:, 1::2] << 4)).astype(np.uint8)            # n x 32

    def casillas(y0, y1, x1):
        tiles, info = bytearray(), bytearray()
        for my in range(y0, y1):
            for mx in range(x1):
                for dy in (0, 1):
                    for dx in (0, 1):
                        t = (my * 2 + dy) * tw + mx * 2 + dx
                        tiles += idx4[t].tobytes()
                        info.append(int(grupo[t]) | (16 if frac[t] >= umbral_alto else 0))
        return bytes(tiles), bytes(info)

    tiles, info = casillas(0, H // 16, W // 16)
    extra = {}
    if borde is not None:
        bt, bi = casillas(H // 16, (H + bh) // 16, bw // 16)
        extra = dict(borde_tiles=bt, borde_info=bi, bw=bw // 16, bh=bh // 16)
    rec = np.zeros((H, W, 3), np.int32)
    full = np.concatenate([np.zeros((NPAL, 1, 3), np.int32), pals], 1)
    for t in range((H // 8) * tw):
        y, x = divmod(t, tw)
        rec[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = full[grupo[t]][idx[t]].reshape(8, 8, 3)
    return dict(w=W // 16, h=H // 16, tiles=tiles, info=info, pals=pals, reconstruida=rec, **extra)


def compilar_motor(dir_codigo, dir_tabla):
    """Compila motor/pintado.c para la dirección dir_codigo (en la ROM, con BASE) y devuelve los bytes."""
    src = os.path.join(AQUI, 'motor', 'pintado.c')
    with tempfile.TemporaryDirectory() as t:
        o, elf, binf = (os.path.join(t, n) for n in ('p.o', 'p.elf', 'p.bin'))
        cc = ['arm-none-eabi-gcc', '-mthumb', '-mcpu=arm7tdmi', '-O2', '-ffreestanding', '-fno-builtin',
              '-nostdlib', '-Wall', '-Werror']
        subprocess.run(cc + ['-c', src, '-o', o], check=True)
        subprocess.run(['arm-none-eabi-ld', '-Ttext=0x%08X' % dir_codigo, '--defsym',
                        'tabla_pintados=0x%08X' % dir_tabla, '-e', 'DrawMetatileAt', o, '-o', elf], check=True)
        subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', '-j', '.rodata', elf, binf],
                       check=True)
        sim = subprocess.run(['arm-none-eabi-nm', elf], check=True, capture_output=True, text=True).stdout
        entrada = int(next(l.split()[0] for l in sim.splitlines() if l.endswith(' DrawMetatileAt')), 16)
        return open(binf, 'rb').read(), entrada


def instalar(rom, es, mapas):
    """mapas: lista de (dirección del layout en la ROM, conversión). Escribe la tabla y el código y desvía
    DrawMetatileAt hacia él."""
    datos = []
    for lay, c in mapas:
        t = es.poner(c['tiles'])
        i = es.poner(c['info'])
        bt = es.poner(c['borde_tiles'])
        bi = es.poner(c['borde_info'])
        datos.append(struct.pack('<IHHIIHHII', BASE + lay, c['w'], c['h'], BASE + t, BASE + i, c['bw'], c['bh'],
                                 BASE + bt, BASE + bi))
    tabla = es.poner(b''.join(datos) + bytes(28))
    # el código va después; se compila para su dirección final
    es.p = (es.p + 15) // 16 * 16
    codigo, entrada = compilar_motor(BASE + es.p, BASE + tabla)
    o = es.poner(codigo, 16)
    assert BASE + o <= entrada < BASE + o + len(codigo), (hex(entrada), hex(BASE + o))
    # DrawMetatileAt: bx pc / nop / (ARM) ldr ip, [pc] / bx ip / .word entrada|1
    assert DRAW_METATILE_AT % 4 == 0
    rom.d[DRAW_METATILE_AT:DRAW_METATILE_AT + 16] = struct.pack('<HHIII', 0x4778, 0x46C0, 0xE59FC000, 0xE12FFF1C,
                                                                 entrada | 1)
    return dict(tabla=hex(BASE + tabla), codigo=hex(BASE + o), bytes_codigo=len(codigo))
