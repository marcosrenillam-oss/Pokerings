"""jugar.py ROM [ESTADO] 'orden; orden; ...' [PREFIJO]: ejecuta el guion en emu_gba y junta las capturas
(órdenes 's nombre') en PREFIJO_hoja.png. Abreviaturas: 'A' = pulsar A, 'xN' repite la orden anterior N veces."""
import os, subprocess, sys
from PIL import Image
EMU = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'gba', 'emu_gba')
rom = sys.argv[1]
estado = sys.argv[2] if len(sys.argv) > 4 else None
guion = sys.argv[3] if len(sys.argv) > 4 else sys.argv[2]
pref = sys.argv[4] if len(sys.argv) > 4 else sys.argv[3]
lineas, caps = [], []
ant = None
for o in [x.strip() for x in guion.split(';') if x.strip()]:
    if o.startswith('x') and o[1:].isdigit():
        lineas += [ant] * (int(o[1:]) - 1); continue
    if o == 'A': o = 'p a 4\nw 30'
    elif o == 'B': o = 'p b 4\nw 30'
    elif o.startswith('s '):
        caps.append(pref + '_' + o[2:] + '.ppm'); o = 's ' + caps[-1]
    lineas.append(o); ant = o
lineas.append('fin')
cmd = [EMU, rom] + ([estado] if estado else [])
r = subprocess.run(cmd, input='\n'.join(lineas) + '\n', text=True, capture_output=True)
if r.stdout.strip(): print(r.stdout.strip())
if r.returncode: print('error', r.returncode, r.stderr[-500:])
if caps:
    ims = [Image.open(c) for c in caps]
    cols = min(4, len(ims)); filas = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * 240, filas * 160))
    for i, im in enumerate(ims):
        S.paste(im, ((i % cols) * 240, (i // cols) * 160))
    S.resize((S.width * 2, S.height * 2), Image.NEAREST).save(pref + '_hoja.png')
    print('hoja', pref + '_hoja.png', len(ims))
