"""Frodo dibujado sobre Eco: los fotogramas del protagonista de HGSS (proporciones, contorno, animación y
sombreado) con otra paleta y otros colores por zona: la gorra pasa a ser pelo castaño rizado, la chaqueta roja
una chaqueta verde, la camiseta una camisa blanca, el pantalón corto un pantalón marrón y las zapatillas pies
descalzos. Así encaja con el resto de personajes del juego igual que el original y sirve para todos los
estados del protagonista (andar, correr, bici, surf, pesca...) que usan la misma paleta.
"""
import numpy as np

# paleta de Eco (índices):  0 fondo 1 gris oscuro 2 naranja 3 negro 4 gris azulado 5 amarillo 6 casi negro
# 7 granate 8 piel sombra 9 lila 10 blanco 11 piel 12 gris 13 gris claro 14 rojo 15 rojo claro
PALETA = [
    (197, 189, 156),   # 0 fondo (transparente)
    (66, 37, 24),      # 1 pelo muy oscuro
    (99, 58, 33),      # 2 pelo oscuro
    (0, 0, 0),         # 3 contorno
    (139, 90, 49),     # 4 pelo
    (189, 132, 74),    # 5 pelo claro (rizos)
    (41, 33, 41),      # 6 casi negro
    (66, 82, 41),      # 7 chaqueta oscura
    (222, 164, 123),   # 8 piel sombra
    (206, 198, 180),   # 9 camisa sombra
    (240, 236, 220),   # 10 camisa
    (255, 213, 189),   # 11 piel
    (82, 54, 33),      # 12 pantalón oscuro
    (123, 82, 49),     # 13 pantalón
    (99, 123, 57),     # 14 chaqueta
    (148, 164, 82),    # 15 chaqueta clara
]
#            0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
CABEZA = [0, 2, 2, 3, 4, 4, 1, 2, 8, 9, 10, 11, 13, 9, 4, 4]
CUERPO = [0, 12, 4, 3, 13, 5, 6, 7, 8, 12, 10, 11, 12, 13, 14, 15]
PIES = [0, 12, 13, 3, 12, 11, 6, 7, 8, 8, 11, 11, 8, 11, 14, 15]
FILAS_CABEZA = 13
FILAS_PIES = 2


def repintar(a, cabeza=FILAS_CABEZA, pies=FILAS_PIES, rizos=True):
    """a: índices (h, w) de un fotograma de Eco -> índices con la paleta de Frodo."""
    a = np.asarray(a)
    out = a.copy()
    filas = np.where((a != 0).any(1))[0]
    if not len(filas):
        return out
    top, bot = filas.min(), filas.max()
    r = np.arange(a.shape[0])[:, None]
    zona = np.where(r < top + cabeza, 0, np.where(r > bot - pies, 2, 1))
    zona = np.broadcast_to(zona, a.shape)
    for z, tabla in enumerate((CABEZA, CUERPO, PIES)):
        m = zona == z
        out[m] = np.array(tabla)[a[m]]
    if rizos:
        # rizos: un punto claro en diagonal sobre el pelo medio, con su sombra debajo
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        pelo = (out == 4) & (zona == 0)
        # rizo: pequeño arco claro (3 px) con sombra debajo, en rejilla al tresbolillo
        rizo = np.zeros_like(pelo)
        for dy, dx in ((0, 0), (0, 1), (1, -1)):
            rizo |= np.roll(np.roll(((yy % 4 == 0) & ((xx + 2 * (yy // 4)) % 4 == 0)), dy, 0), dx, 1)
        sombra = np.roll(rizo, 1, 0) & ~rizo
        out[pelo & rizo] = 5
        out[pelo & sombra] = 2
    return out


# Archivos de a/0/8/1 del protagonista: (chico, chica). Se repinta el del chico y se escribe en los dos, para
# que el protagonista sea Frodo se elija el género que se elija.
ESTADOS = [(69, 70), (71, 72), (73, 74), (79, 80), (81, 82), (85, 86), (87, 88), (89, 90), (207, 208),
           (213, 214)]


def _a_indices_eco(p_archivo, p_eco):
    """Para cada índice de la paleta del archivo, el índice de Eco con el color más cercano."""
    p_archivo, p_eco = np.asarray(p_archivo)[:, :3], np.asarray(p_eco)[:, :3]
    t = np.array([int(np.abs(p_eco[1:] - c).sum(1).argmin()) + 1 for c in p_archivo])
    t[0] = 0
    return t


def apply(rom):
    import ndspy.narc
    from btx import BTX
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    p_eco = BTX(narc.files[69]).palette(0)
    for chico, chica in ESTADOS:
        b = BTX(narc.files[chico])
        t = _a_indices_eco(b.palette(0), p_eco)
        nuevos = []
        for k, tex in enumerate(b.textures):
            a = t[np.array(b.indices(k)).reshape(tex['h'], tex['w'])]
            nuevos.append(repintar(a).flatten().tolist())
        for f in (chico, chica):
            d = BTX(narc.files[f])
            assert [(x['name'].rsplit('.', 1)[1], x['w'], x['h'], x['fmt']) for x in d.textures] == \
                [(x['name'].rsplit('.', 1)[1], x['w'], x['h'], x['fmt']) for x in b.textures], f
            for k in range(len(nuevos)):
                d.set_indices(k, nuevos[k])
            d.set_palette(0, PALETA)
            narc.files[f] = bytes(d.d)
    rom.setFileByName('a/0/8/1', narc.save())


def preview(rom, path):
    import ndspy.narc
    from btx import BTX
    from PIL import Image
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    filas = []
    for chico, _ in ESTADOS:
        b = BTX(narc.files[chico])
        filas.append([np.array(b.palette(0))[:, :3][np.array(b.indices(k)).reshape(32, 32)] * 0 +
                      np.array(b.palette(0))[:, :3][np.array(b.indices(k)).reshape(32, 32)]
                      for k in range(len(b.textures))])
        filas[-1] = (filas[-1], [np.array(b.indices(k)).reshape(32, 32) for k in range(len(b.textures))])
    ancho = max(len(f[1]) for f in filas)
    hoja = Image.new('RGB', (ancho * 32, len(filas) * 32), (90, 170, 110))
    for y, (imgs, idx) in enumerate(filas):
        for x, (im, a) in enumerate(zip(imgs, idx)):
            hoja.paste(Image.fromarray(im.astype(np.uint8)), (x * 32, y * 32),
                       Image.fromarray(((a != 0) * 255).astype(np.uint8)))
    hoja.resize((hoja.width * 3, hoja.height * 3), Image.NEAREST).save(path)
