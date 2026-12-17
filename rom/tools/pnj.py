"""Personajes no jugadores de la demo de Hobbiton: sprites, guiones y textos propios.

Sprites: cada personaje del kit (referencias/03-kit-jugable/arte/marcha.png) se convierte con el mismo proceso
que Frodo (frodo.fotogramas + frodo.cuantizar) a un BTX de 16 texturas de 32x32 (norte, sur, oeste, este; 4 poses).
El BTX se AÑADE al NARC a/0/8/1 y la entrada del sprite en la tabla de gráficos del overlay 1 pasa a apuntar
a él: el archivo original sigue en la ROM, sin tocar.

Guiones: archivo nuevo en a/0/1/2 por mapa (tabla de desplazamientos relativos + 0xFD13 + órdenes de 16 bits),
con cabecera de guiones de nivel vacía (00000000, la que usan 176 mapas del juego). Textos: archivo nuevo en
a/0/2/7 (msgtext). Las cabeceras 60 y 63 apuntan a ellos.
"""
import os
import struct

import interiores
import sys

import ndspy.narc

sys.path.insert(0, os.path.dirname(__file__))
import frodo  # noqa: E402
import owtable  # noqa: E402
from btx import BTX  # noqa: E402
import msgtext  # noqa: E402

# sprite de la tabla (id) -> (fila del kit, altura en píxeles). Los hobbits miden como Frodo (23 px).
GANDALF = dict(cabeza=16, ancho_cabeza=21, ancho_cuerpo=17, corte=0.5)   # sombrero + cara + barba
SPRITES = {
    365: ('04-1-gandalf-el-gris', 27, GANDALF),   # antes gsmama (la madre): Gandalf en Bolsón Cerrado
    328: ('14-2-sam', 23, frodo.CHIBI),           # antes gsmiddleman1
    332: ('01-1-jardinero-hobbit', 23, frodo.CHIBI),   # antes gsbigman
    325: ('01-2-granjera-hobbit', 23, frodo.CHIBI),    # antes gswoman1
    317: ('14-4-pippin', 23, frodo.CHIBI),        # antes gsboy2
    326: ('01-3-tabernera-hobbit', 23, frodo.CHIBI),   # antes gswoman2: la tabernera del Dragón Verde
    318: ('14-3-merry', 23, frodo.CHIBI),         # antes gsboy3
    # Bree y el Poney Pisador (los hombres son más altos que los hobbits)
    319: ('01-4-cebadilla-mantecona', 26, frodo.CHIBI),
    320: ('01-5-viajera-de-bree', 26, frodo.CHIBI),
    321: ('01-6-guardia-de-bree', 27, frodo.CHIBI),
    322: ('02-4-montaraz-dunadan', 27, frodo.CHIBI),
    323: ('02-5-aragorn-trancos', 27, frodo.CHIBI),
}

SE_SELECCION = 1500     # SEQ_SE_DP_SELECT
FIN_TABLA = 0xFD13
NORTE, SUR, OESTE, ESTE = 0, 1, 2, 3
QUIETO, MIRA_ALREDEDOR = 0, 2

# Textos: \n salto de línea, \r nueva caja.
TEXTOS_HOBBITON = [
    # 0 Sam
    '¡Señor Frodo! Estaba podando\nlos setos de Bolsón Cerrado.\r'
    'Mi padre dice que un jardín\nbien cuidado es media vida.',
    # 1 jardinero
    'Las coles de este año van\ncrecidas como nunca.\r'
    'Si sigue el buen tiempo, habrá\nfiesta en el Campo de la Fiesta.',
    # 2 granjera
    '¿Vienes del molino? Dicen que\nel agua baja con fuerza.\r'
    'Ten cuidado en el puente,\nque los tablones resbalan.',
    # 3 Pippin
    '¿Has visto a Merry? Quedamos\nen ir al Dragón Verde.\r'
    '¡Una cerveza y una buena\ncena, que ya es casi la hora!',
]
TEXTOS_BOLSON = [
    # 0 Gandalf
    '¡Ah, Frodo! He venido a ver\na Bilbo y a sus fuegos artificiales.\r'
    'La Comarca sigue tan tranquila\ncomo siempre... por ahora.',
    # 1 bienvenida de Gandalf al bajar por primera vez (partida nueva)
    '¡Buenos días, Frodo! Bilbo me\npidió que te diera tu mochila.\r'
    'Guárdala bien: nunca se sabe\nadónde puede llevarte el camino.',
]

# La escena de la madre al bajar por primera vez (guion de nivel de la cabecera 63 cuando
# VAR_SCENE_PLAYERS_HOUSE_1F = 0) daba la Bolsa, la Ficha de Entrenador y los botones de Guardar y Opciones.
# Sin esos indicadores el menú no tiene Guardar: Gandalf hace lo mismo.
VAR_CASA_1F = 0x4106
INDICADORES_MENU = (0x11B, 0x11C, 0x11D, 0x11E)    # FLAG_GOT_BAG, _TRAINER_CARD, _SAVE_BUTTON, _OPTIONS_BUTTON

# (sprite, x, y en casillas del arte, orientación, movimiento, nº de texto)
PNJ_HOBBITON = [
    (328, 18, 8, OESTE, QUIETO, 0),            # Sam, en el sendero bajo Bolsón Cerrado
    (332, 10, 15, SUR, MIRA_ALREDEDOR, 1),     # jardinero, en el camino de las casas del norte
    (325, 25, 15, SUR, MIRA_ALREDEDOR, 2),     # granjera
    (317, 15, 28, ESTE, QUIETO, 3),            # Pippin, en el cruce del sur
]
PNJ_BOLSON = [(365, None, None, OESTE, QUIETO, 0)]   # Gandalf, en BOLSON_NPC

# Taberna del Dragón Verde (puerta 18, arte hobbiton-interior-18)
TEXTOS_POSADA = [
    # 0 tabernera
    '¡Bienvenido al Dragón Verde!\nHoy hay cerveza nueva.\r'
    'Siéntate donde quieras, que\nla cocina no cierra hasta tarde.',
    # 1 Merry
    '¡Frodo! ¿Has visto a Pippin?\nSe suponía que invitaba él.\r'
    'Dicen que Bilbo prepara la\nmayor fiesta de la Comarca.',
]
PNJ_POSADA = [(326, 7, 4, SUR, QUIETO, 0), (318, 10, 9, OESTE, MIRA_ALREDEDOR, 1)]

# Bree (cabecera 67) y la sala del Poney Pisador (cabecera 68)
TEXTOS_BREE = [
    # 0 guardia de la puerta oeste
    '¡Alto! ¿Quién va? Ah, un\nhobbit de la Comarca.\r'
    'Pasa, pero no salgas del\ncamino al caer la noche.',
    # 1 viajera
    'Bree se llena de forasteros\nestos días.\r'
    'En el Poney siempre se oyen\nnoticias del Este.',
    # 2 montaraz
    'En Bree nos llaman\nmontaraces, y desconfían.\r'
    'Pero vigilamos los caminos\npara que ellos duerman.',
]
PNJ_BREE = [(321, 14, 19, SUR, QUIETO, 0), (320, 20, 17, SUR, MIRA_ALREDEDOR, 1),
            (322, 34, 18, OESTE, QUIETO, 2)]
TEXTOS_PONEY = [
    # 0 Cebadilla Mantecona
    '¡Bienvenido al Poney\nPisador! Soy Mantecona.\r'
    '¿Cama? ¿Cena? Aquí hay\nde todo. ¡Nob, atiende!',
    # 1 Trancos
    'Un hobbit de la Comarca...\nNo llames la atención.\r'
    'Me llaman Trancos. Si vas\nal Este, te hará falta guía.',
]
PNJ_PONEY = [(319, 12, 6, SUR, QUIETO, 0), (323, 2, 11, ESTE, QUIETO, 1)]


def sprite_btx(plantilla, personaje, alto, chibi=None):
    pal, idx = frodo.cuantizar(frodo.fotogramas(personaje), alto=alto, chibi=chibi)
    b = BTX(plantilla)
    orden = sorted(range(len(b.textures)), key=lambda k: int(b.textures[k]['name'].rsplit('.', 1)[1]))
    assert len(orden) == 16 and all(b.textures[k]['w'] == 32 and b.textures[k]['fmt'] == 3 for k in orden)
    for j, k in enumerate(orden):
        b.set_indices(k, idx[j])
    b.set_palette(0, pal)
    return bytes(b.d)


def aplicar_sprites(rom):
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    tabla = {e['id']: e for e in owtable.leer(rom)}
    nuevos = {}
    for sid, (personaje, alto, chibi) in SPRITES.items():
        nuevos[sid] = len(narc.files)
        narc.files.append(sprite_btx(narc.files[tabla[sid]['archivo']], personaje, alto, chibi))
    rom.setFileByName('a/0/8/1', narc.save())
    owtable.poner_archivos(rom, nuevos)
    return nuevos


def guion_hablar(n_texto):
    """Lo que hace SimpleNPCMsg: sonido, bloquear, mirar al jugador, texto, esperar botón, cerrar, soltar."""
    return struct.pack('<HH', 73, SE_SELECCION) + struct.pack('<HH', 96, 104) + struct.pack('<HB', 45, n_texto) + \
        struct.pack('<HHHH', 50, 53, 97, 2)     # NPCMsg ocupa 3 bytes; la orden siguiente va a continuación


def guion_bienvenida(n_texto):
    g = struct.pack('<H', 96) + struct.pack('<HB', 45, n_texto) + struct.pack('<H', 50)
    for f in INDICADORES_MENU:
        g += struct.pack('<HH', 30, f)
    return g + struct.pack('<HHH', 41, VAR_CASA_1F, 1) + struct.pack('<HHH', 53, 97, 2)


def cabecera_niveles(tabla):
    """Guiones de nivel con solo una tabla «en cada fotograma»: [(variable, valor, nº de guion)]."""
    if not tabla:
        return b'\x00\x00\x00\x00'
    return b'\x01' + struct.pack('<I', 1) + b'\x00' + \
        b''.join(struct.pack('<HHH', v, x, g) for v, x, g in tabla) + struct.pack('<H', 0)


def archivo_guiones(guiones):
    """guiones: lista de bytes (cada uno ya terminado en End). Los números de guion empiezan en 1."""
    tabla = 4 * len(guiones) + 2
    cuerpo = b''
    offs = []
    for g in guiones:
        if len(cuerpo) % 2:
            cuerpo += b'\x00'
        offs.append(tabla + len(cuerpo))
        cuerpo += g
    out = b''.join(struct.pack('<I', o - (4 * i + 4)) for i, o in enumerate(offs))
    return out + struct.pack('<H', FIN_TABLA) + cuerpo


def objeto(i, sid, x, z, cara, mov, guion):
    return struct.pack('<HHHHHHHHHHHHHHi', i, sid, mov, 0, 0, guion, cara, 0, 0, 0, 0, 0, x, z, 0)


def _anadir(rom, ruta, datos):
    n = ndspy.narc.NARC(rom.getFileByName(ruta))
    i = len(n.files)
    n.files.append(datos)
    rom.setFileByName(ruta, n.save())
    return i


def _textos(lista):
    return msgtext.escribir(0x5A3C, [msgtext.de_texto(t) for t in lista])


CAB_POSADA = 429


def _libre(esc, x, y):
    """La casilla libre más cercana a (x, y) que no está en el camino de la salida."""
    d = esc.datos()
    W, H = d['w'], d['h']
    sal = [e for e in d['eventos'] if e.get('t') == 'salida'][0]
    mejor = None
    for yy in range(H):
        for xx in range(W):
            if d['col'][yy * W + xx] == '#' or (abs(xx - sal['x']) <= 1 and yy >= sal['y'] - 3):
                continue
            dist = (xx - x) ** 2 + (yy - y) ** 2
            if mejor is None or dist < mejor[0]:
                mejor = (dist, xx, yy)
    return mejor[1], mejor[2]


def aplicar(rom):
    """Tras hobbiton.aplicar: sprites, guiones, textos y objetos de Hobbiton (cab. 60) y Bolsón (cab. 63)."""
    import hobbiton as hb
    import bree
    sprites = aplicar_sprites(rom)
    cab = hb.Cabeceras(rom)
    ev = ndspy.narc.NARC(rom.getFileByName('a/0/3/2'))
    vacio = _anadir(rom, 'a/0/1/2', b'\x00\x00\x00\x00')
    hechos = {}
    bienvenida = len(PNJ_BOLSON) + 1     # nº del guion de bienvenida en el archivo de Bolsón
    for n_cab, esc, pnjs, textos, extra, niveles in (
            (hb.CAB_HOBBITON, hb.HOBBITON, PNJ_HOBBITON, TEXTOS_HOBBITON, [], vacio),
            (hb.CAB_BOLSON, hb.BOLSON, PNJ_BOLSON, TEXTOS_BOLSON, [guion_bienvenida(1)],
             _anadir(rom, 'a/0/1/2', cabecera_niveles([(VAR_CASA_1F, 0, bienvenida)]))),
            (CAB_POSADA, hb.interior(18), PNJ_POSADA, TEXTOS_POSADA, [], vacio),
            (bree.CAB_BREE, bree.BREE, PNJ_BREE, TEXTOS_BREE, [], vacio),
            (bree.PUERTAS[0][1], bree.interior(1), PNJ_PONEY, TEXTOS_PONEY, [], vacio)):
        guiones = _anadir(rom, 'a/0/1/2', archivo_guiones([guion_hablar(p[5]) for p in pnjs] + extra))
        msg = _anadir(rom, 'a/0/2/7', _textos(textos))
        cab.poner_guiones(n_cab, guiones, niveles, msg)
        n_ev = cab.leer(n_cab)['eventos']
        d = ev.files[n_ev]
        nb = struct.unpack_from('<I', d, 0)[0]
        o = 4 + 20 * nb
        no = struct.unpack_from('<I', d, o)[0]
        resto = d[o + 4 + 32 * no:]           # warps y casillas de activación, tal cual
        objs = []
        for i, (sid, x, y, cara, mov, _t) in enumerate(pnjs):
            if x is None:
                x, y = hb.BOLSON_NPC
            if interiores.tiene(esc):                         # interior con muebles del kit: sitio fijo
                assert interiores.libre(esc, x, y), (esc.id, x, y)
            elif esc.suelo == 0 and n_cab != hb.CAB_BOLSON:      # interiores: la casilla libre más cercana
                x, y = _libre(esc, x, y)
            else:
                dd = esc.datos()
                assert dd['col'][y * dd['w'] + x] != '#', (esc.id, x, y)
            objs.append(objeto(i, sid, esc.ox + x, esc.oy + y, cara, mov, i + 1))
        ev.files[n_ev] = d[:o] + struct.pack('<I', len(objs)) + b''.join(objs) + resto
        hechos[n_cab] = dict(guiones=guiones, textos=msg, objetos=len(objs))
    rom.setFileByName('a/0/3/2', ev.save())
    cab.guardar()
    return dict(sprites=sprites, cabecera_niveles=vacio, mapas=hechos)
