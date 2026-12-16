"""Recorre la introducción de HeartGold (ES) sin intervención y deja al jugador en su cuarto.

Uso: python3 intro.py ROM ESTADO_SALIDA [PREFIJO_CAPTURAS]

Arranque -> título -> tutorial (responde «Sí» y elige «NO NECESITO NADA» con la cruceta) ->
discurso del profesor -> chico -> nombre por defecto -> cuarto. Detecta cada pantalla por
píxeles de la pantalla inferior, así que sirve igual para la ROM base y para la modificada.
"""
import sys

from emu import Emu, run, tokens

INF = 192   # desplazamiento de la pantalla inferior en la captura


def px(im, x, y):
    return im.getpixel((x, INF + y))


def es_menu_tutorial(im):
    return px(im, 128, 40) == (24, 184, 192)          # botón cian «INFO. CONTROLES»


def es_cuarto(im):
    r, g, b = px(im, 60, 60)
    return g > 150 and r < 80 and b < 160              # pantalla inferior verde del menú de campo


def main(rom, out, prefix=None):
    e = Emu(rom, prefix or '/tmp/intro')
    run(e, tokens('w 900'))
    for k in range(400):
        im = e.e.screenshot()
        if es_cuarto(im):
            run(e, tokens('w 60'))
            e.e.savestate.save_file(out)
            print('cuarto alcanzado en el paso', k, 'fotograma', e.frame)
            return 0
        if es_menu_tutorial(im):
            run(e, tokens('w 30; p a 8; w 30; p down; w 20; p down; w 20; p a 8; w 90'))
        else:
            run(e, tokens('p a 8; w 40'))
        if prefix and k % 10 == 0:
            e.shot(f'{k:03d}')
    print('no se llegó al cuarto')
    return 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
