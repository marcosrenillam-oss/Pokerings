"""Regenera todos los recursos derivados del juego a partir de referencias/ (los originales no se tocan).

Orden: datos del mundo -> sprites -> Hobbiton -> interiores -> cosido de fondos -> regiones -> Mordor
       -> música -> portada e iconos -> índice de escenas -> comprobación del mundo -> manifiesto.
Uso: python3 tools/build_all.py   (o npm run assets)
"""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ['mundo_data.py', 'sprites.py', 'extra_sprites.py', 'hobbiton.py', 'interiores.py', 'stitch.py',
         'regiones.py', 'mordor.py', 'musica.py', 'portada.py', 'escenas_index.py', 'check_world.py', 'manifiesto.py']

if __name__ == '__main__':
    for step in STEPS:
        t = time.time()
        print(f'== {step}', flush=True)
        r = subprocess.run([sys.executable, os.path.join(HERE, step)], cwd=HERE)
        if r.returncode:
            sys.exit(f'falló {step}')
        print(f'   {time.time() - t:.1f} s', flush=True)
