"""Datos del mundo para el juego: zonas, conexiones, reparto por zona (public/assets/data/mundo.json)."""
import json, os, re, sys, csv
sys.path.insert(0, os.path.dirname(__file__))
from common import REF, OUT, ensure

HEAD = {
    'Hobbiton y la Comarca': 'hobbiton', 'Bosque Viejo y los Túmulos': 'oeste-comarca', 'Bree y Amon Sûl': 'bree-amon-sul',
    'Camino del Este y Eregion': 'eriador-este', 'Arnor, Fornost y Annúminas': 'arnor', 'Angmar, Forochel y Forodwaith': 'angmar-forodwaith',
    'Lindon, Forlond y Puertos Grises': 'lindon', 'Rivendel y el Bruinen': 'rivendel-bruinen', 'Moria y Caradhras': 'moria-caradhras',
    'Lothlórien': 'lothlorien', 'Bosque Negro': 'bosque-negro', 'Valles del norte del Anduin': 'valle-anduin-norte',
    'Erebor, Valle y Esgaroth': 'erebor-esgaroth', 'Rohan, Edoras y Abismo de Helm': 'rohan', 'Isengard y Fangorn': 'isengard-fangorn',
    'Anduin, Argonath y Emyn Muil': 'anduin', 'Sagrario y Senderos de los Muertos': 'sendero-muertos', 'Minas Tirith y Pelennor': 'minas-tirith',
    'Osgiliath, Pelargir y Gondor del Sur': 'gondor-sur', 'Rhûn y el mar de Rhûn': 'rhun', 'Cercano Harad y Umbar': 'harad-umbar',
    'Ithilien y Henneth Annûn': 'ithilien', 'Dagorlad y Ciénagas de los Muertos': 'dagorlad', 'Morannon y Gorgoroth': 'morannon',
    'Barad-dûr y Monte del Destino': 'barad-dur', 'Minas Morgul': 'minas-morgul', 'Cirith Ungol y la guarida': 'cirith-ungol',
}
GROUP = {
    'lindon': 'Occidente y Norte', 'oeste-comarca': 'Occidente y Norte', 'hobbiton': 'Occidente y Norte', 'arnor': 'Occidente y Norte',
    'angmar-forodwaith': 'Occidente y Norte', 'bree-amon-sul': 'Occidente y Norte', 'eriador-este': 'Occidente y Norte',
    'rivendel-bruinen': 'Montañas y Rhovanion', 'moria-caradhras': 'Montañas y Rhovanion', 'valle-anduin-norte': 'Montañas y Rhovanion',
    'bosque-negro': 'Montañas y Rhovanion', 'erebor-esgaroth': 'Montañas y Rhovanion', 'lothlorien': 'Montañas y Rhovanion',
    'anduin': 'Rohan y Gondor', 'isengard-fangorn': 'Rohan y Gondor', 'rohan': 'Rohan y Gondor', 'sendero-muertos': 'Rohan y Gondor',
    'gondor-sur': 'Rohan y Gondor', 'minas-tirith': 'Rohan y Gondor', 'ithilien': 'Mordor y sus lindes', 'dagorlad': 'Mordor y sus lindes',
    'morannon': 'Mordor y sus lindes', 'barad-dur': 'Mordor y sus lindes', 'minas-morgul': 'Mordor y sus lindes', 'cirith-ungol': 'Mordor y sus lindes',
    'rhun': 'Oriente y Sur', 'harad-umbar': 'Oriente y Sur',
}
MUSIC = {
    'verde': 'comarca', 'costa': 'costa', 'hielo': 'hielo', 'otono': 'elfico', 'mina': 'mina', 'bosque': 'bosque',
    'estepa': 'estepa', 'ciudad': 'ciudad', 'pantano': 'pantano', 'lava': 'mordor', 'morgul': 'mordor', 'arena': 'sur',
}


def build():
    w = json.load(open(os.path.join(REF, '03-kit-jugable/mundo.json')))
    names = {}
    with open(os.path.join(REF, '02-personajes/personajes.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            names[r['id']] = (r['carpeta PNG'].split('/')[-1], r['personaje'])
    cast, cur = {}, None
    for line in open(os.path.join(REF, '02-personajes/reparto-por-zona.txt'), encoding='utf-8'):
        line = line.rstrip()
        if line.strip() in HEAD:
            cur = HEAD[line.strip()]; cast[cur] = []
        m = re.match(r'\s+(\d+\.\d+) · (.+)', line)
        if m and cur:
            cast[cur].append(names[m.group(1)][0])
    zonas = {}
    for k, v in w['regiones'].items():
        zonas[k] = {
            'nombre': v['nombre'], 'grupo': GROUP[k], 'pos': v['pos'], 'bioma': v['bioma'], 'salidas': v['salidas'],
            'interiores': [[i, n] for i, n in v['interiores']], 'reparto': cast.get(k, []), 'musica': MUSIC.get(v['bioma'], 'comarca'),
        }
    data = {'zonas': zonas, 'conexiones': w['conexiones'], 'personajes': {k: n for k, n in names.values()}}
    ensure(os.path.join(OUT, 'data'))
    json.dump(data, open(os.path.join(OUT, 'data', 'mundo.json'), 'w'), ensure_ascii=False, indent=0)
    print('zonas', len(zonas), 'conexiones', len(data['conexiones']), 'reparto', sum(len(c) for c in cast.values()))


if __name__ == '__main__':
    build()
