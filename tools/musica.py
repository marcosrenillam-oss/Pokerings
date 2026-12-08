"""Partituras propias para el sintetizador del juego (public/assets/audio/<id>.json).
Melodías compuestas para este proyecto: grados de escala, corcheas; None = silencio."""
import json, os
from common import OUT

MAJ = [0, 2, 4, 5, 7, 9, 11]
MIN = [0, 2, 3, 5, 7, 8, 10]
DOR = [0, 2, 3, 5, 7, 9, 10]
PENT = [0, 2, 4, 7, 9]
PHR = [0, 1, 3, 5, 7, 8, 10]
_ = None


def bar(*notes):
    return list(notes)


SONGS = {
    # Comarca: alegre, flauta en mayor, ritmo de danza
    'comarca': dict(tempo=104, raiz=67, escala=MAJ, onda='triangle', ondaBajo='triangle',
        melodia=bar(0, _, 2, 4, 4, _, 2, 4, 5, 4, 2, _, 0, _, _, _, 1, _, 2, 3, 4, _, 2, 1, 0, _, -1, _, 0, _, _, _,
                    4, _, 5, 7, 7, _, 5, 4, 5, _, 4, 2, 4, _, _, _, 2, _, 4, 2, 1, _, 0, -1, 0, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, 4, _, _, _, 3, _, _, _, 4, _, _, _, -2, _, _, _, 1, _, _, _, 4, _, _, _, 0, _, _, _),
        arpegio=[0, 2, 4, 2], percusion='o...x...o.o.x...'),
    'titulo': dict(tempo=80, raiz=62, escala=MAJ, onda='triangle', ondaBajo='sine',
        melodia=bar(4, _, _, _, 2, _, 4, _, 5, _, _, _, 4, _, _, _, 2, _, _, _, 0, _, 1, _, 2, _, _, _, _, _, _, _,
                    4, _, _, _, 5, _, 7, _, 8, _, _, _, 7, _, 5, _, 4, _, _, _, 2, _, 1, _, 0, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, 3, _, _, _, _, _, _, _, 5, _, _, _, _, _, _, _, 4, _, _, _, _, _, _, _),
        arpegio=[0, 4, 7, 4]),
    'costa': dict(tempo=84, raiz=64, escala=MAJ, onda='sine', ondaBajo='triangle',
        melodia=bar(2, _, _, 4, 5, _, _, 4, 2, _, _, _, 1, _, _, _, 0, _, _, 2, 4, _, _, 2, 1, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, 5, _, _, _, _, _, _, _, 3, _, _, _, _, _, _, _, 4, _, _, _, _, _, _, _),
        arpegio=[0, 2, 4, 6]),
    'hielo': dict(tempo=70, raiz=62, escala=DOR, onda='sine', ondaBajo='sine',
        melodia=bar(7, _, _, _, 6, _, 4, _, 3, _, _, _, _, _, _, _, 4, _, _, _, 3, _, 1, _, 0, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, -2, _, _, _, _, _, _, _),
        arpegio=[0, 4, 7, 9]),
    'elfico': dict(tempo=76, raiz=65, escala=MAJ, onda='sine', ondaBajo='triangle',
        melodia=bar(4, _, 5, _, 7, _, _, _, 8, _, 7, _, 5, _, _, _, 4, _, 2, _, 4, _, 5, _, 4, _, _, _, _, _, _, _,
                    2, _, 4, _, 5, _, _, _, 7, _, 5, _, 4, _, 2, _, 1, _, 2, _, 0, _, _, _, _, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, 5, _, _, _, _, _, _, _, 3, _, _, _, _, _, _, _, 4, _, _, _, _, _, _, _),
        arpegio=[0, 2, 4, 7, 9, 7, 4, 2]),
    'mina': dict(tempo=72, raiz=57, escala=MIN, onda='square', ondaBajo='triangle',
        melodia=bar(0, _, _, _, _, _, 2, _, 3, _, _, _, 2, _, _, _, 0, _, _, _, -2, _, _, _, -1, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, 0, _, _, _, -3, _, _, _, -2, _, _, _),
        percusion='o.......o...x...'),
    'bosque': dict(tempo=78, raiz=62, escala=DOR, onda='triangle', ondaBajo='triangle',
        melodia=bar(0, _, 2, _, 3, _, _, _, 4, _, 3, _, 2, _, _, _, 0, _, _, _, 6, _, 4, _, 3, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, -2, _, _, _, _, _, _, _, -3, _, _, _, _, _, _, _, -1, _, _, _, _, _, _, _),
        arpegio=[0, 2, 4, 2]),
    'estepa': dict(tempo=112, raiz=62, escala=DOR, onda='sawtooth', ondaBajo='triangle',
        melodia=bar(0, _, 0, 2, 3, _, 4, _, 3, _, 2, _, 0, _, _, _, 4, _, 4, 5, 6, _, 7, _, 6, _, 4, _, 3, _, _, _),
        bajo=bar(0, _, 0, _, 0, _, 0, _, -2, _, -2, _, -3, _, -3, _),
        percusion='o.x.o.x.o.x.oox.'),
    'ciudad': dict(tempo=92, raiz=60, escala=MAJ, onda='square', ondaBajo='triangle',
        melodia=bar(0, _, _, 4, 7, _, _, _, 5, _, 4, _, 2, _, _, _, 3, _, _, 5, 8, _, _, _, 7, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, 0, _, _, _, 3, _, _, _, 4, _, _, _),
        percusion='o...o...o...o.o.'),
    'pantano': dict(tempo=60, raiz=55, escala=PHR, onda='sine', ondaBajo='sine',
        melodia=bar(0, _, _, _, 1, _, _, _, 0, _, _, _, _, _, _, _, -2, _, _, _, -1, _, _, _, 0, _, _, _, _, _, _, _),
        bajo=bar(0, _, _, _, _, _, _, _, _, _, _, _, _, _, _, _)),
    'mordor': dict(tempo=66, raiz=50, escala=PHR, onda='sawtooth', ondaBajo='square',
        melodia=bar(0, _, _, _, 1, _, _, _, 0, _, _, _, _, _, -1, _, 0, _, _, _, 3, _, 1, _, 0, _, _, _, _, _, _, _),
        bajo=bar(0, _, 0, _, _, _, 0, _, 1, _, _, _, 0, _, _, _),
        percusion='o.....o.o.......'),
    'sur': dict(tempo=96, raiz=62, escala=PHR, onda='triangle', ondaBajo='triangle',
        melodia=bar(0, 1, 2, _, 1, _, 0, _, 3, 2, 1, _, 0, _, _, _, 4, _, 3, 2, 1, _, 2, _, 1, _, 0, _, _, _, _, _),
        bajo=bar(0, _, _, 0, _, _, 0, _, 1, _, _, 1, _, _, 0, _),
        percusion='o..x..x.o..x.x..'),
    'encuentro': dict(tempo=138, raiz=57, escala=MIN, onda='square', ondaBajo='sawtooth',
        melodia=bar(0, _, 0, 2, 3, _, 2, 0, 4, _, 3, 2, 3, _, _, _, 0, _, 0, 2, 3, _, 4, 6, 7, _, 6, 4, 6, _, _, _),
        bajo=bar(0, 0, 7, 0, 0, 0, 7, 0, -2, -2, 5, -2, -1, -1, 6, -1),
        percusion='o.x.o.xxo.x.o.xx'),
}

if __name__ == '__main__':
    d = os.path.join(OUT, 'audio')
    os.makedirs(d, exist_ok=True)
    for k, v in SONGS.items():
        json.dump(v, open(os.path.join(d, k + '.json'), 'w'))
    print('canciones', len(SONGS))
