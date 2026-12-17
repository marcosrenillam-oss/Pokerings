"""Construye «The Lord of the Rings.nds» a partir de la ROM base (que nunca se modifica).

Pasos (se añaden por pruebas):
  1. título del banner y de la cabecera
  2. protagonista: Frodo (sprite de mundo)
  3. Hobbiton: exterior (cabecera 60) e interior de Bolsón Cerrado (cabecera 63)
  4. personajes de Hobbiton y Bolsón Cerrado: sprites, guiones y textos
Genera también el parche xdelta (VCDIFF) que convierte la ROM base en la modificada, y comprueba que al
aplicarlo se obtiene exactamente el mismo archivo.
Uso: python3 build.py [--base ruta] [--out ruta] [--hasta N]
"""
import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import ndspy.rom

sys.path.insert(0, os.path.dirname(__file__))
from banner import crc16, set_titles  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'base', 'heartgold-ipks.nds')
OUT = os.path.join(ROOT, 'build', 'The Lord of the Rings.nds')
BASE_SHA1 = '29f9682b7f08f9ee94fe9fa74f2a6cb7c64b0505'   # Pokémon Oro HeartGold (España) IPKS rev0, 128 MiB


def check_base(path):
    h = hashlib.sha1(open(path, 'rb').read()).hexdigest()
    if h != BASE_SHA1:
        print(f'AVISO: la ROM base no es la esperada (sha1 {h})')
    return h


def prueba1(rom):
    set_titles(rom, 'The Lord of the Rings\nTierra Media')
    rom.name = b'LOTR TIERRA'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--hasta', type=int, default=99, help='aplica las pruebas 1..N')
    a = ap.parse_args()
    check_base(a.base)
    rom = ndspy.rom.NintendoDSRom.fromFile(a.base)
    pasos = [prueba1]
    if os.environ.get('FRODO_MODO') in ('hgss', 'original'):
        import frodo        # Frodo cuantizado desde el kit (versiones anteriores)
        pasos.append(frodo.apply)
    else:
        import frodo_eco    # Frodo dibujado sobre los fotogramas del protagonista de HGSS, en todos sus estados
        pasos.append(frodo_eco.apply)
    import hobbiton
    pasos.append(hobbiton.aplicar)
    import pnj
    pasos.append(pnj.aplicar)
    import musica
    pasos.append(musica.aplicar)
    for k, paso in enumerate(pasos, 1):
        if k <= a.hasta:
            r = paso(rom)
            print('aplicado', paso.__module__ + '.' + paso.__name__, r if r else '')
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    data = bytearray(rom.save())
    # CRC de cabecera (ndspy la recalcula, se comprueba igualmente)
    assert struct.unpack_from('<H', data, 0x15E)[0] == crc16(data[:0x15E]), 'CRC de cabecera'
    open(a.out, 'wb').write(data)
    print(a.out, len(data), hashlib.sha1(data).hexdigest())
    parche(a.base, a.out)


def parche(base, out):
    """Parche xdelta3 (formato VCDIFF; lo aplican xdelta UI, Delta Patcher, Rom Patcher JS, UniPatcher...)."""
    if not shutil.which('xdelta3'):
        print('AVISO: sin xdelta3 (apt-get install xdelta3): no se genera el parche')
        return
    xd = os.path.splitext(out)[0] + '.xdelta'
    subprocess.run(['xdelta3', '-e', '-9', '-f', '-S', 'djw', '-s', base, out, xd], check=True)
    with tempfile.TemporaryDirectory() as t:
        prueba = os.path.join(t, 'p.nds')
        subprocess.run(['xdelta3', '-d', '-f', '-s', base, xd, prueba], check=True)
        ok = open(prueba, 'rb').read() == open(out, 'rb').read()
    assert ok, 'el parche no reproduce la ROM'
    print(xd, os.path.getsize(xd), 'bytes · verificado')


if __name__ == '__main__':
    main()
