"""Trazado de colisión, puertas y salidas sobre el arte original (tools/originales.py).
Coordenadas en casillas de 16 px de la escena ya escalada."""
from originales import hobbiton_puertas

SPEC = {}

SPEC['hobbiton'] = {
    'lamina': 'hobbiton', 'zona': 'hobbiton', 'nombre': 'Hobbiton', 'bioma': 'comarca', 'musica': 'comarca',
    'fuente': '01-mapas/hobbiton/mapa.webp + puertas.csv (arte original a escala de juego)',
    'zoom': '01-mapas/hobbiton/hobbiton-zoom-jugabilidad.webp',
    'auto': ['arena'], 'umbral': 0.3,
    'inicio': [17, 27],
    'bloques': [(27, 35, 34, 39)],   # tejado del molino
    'sendas': [
        [2, [(0, 55), (8, 55)]],          # puente del oeste
        [1, [(22, 40), (28, 40)]],        # puente del molino
        [1, [(26, 32), (35, 32)]],        # puente del noreste
        [1, [(12, 51), (16, 51)]],
        [1, [(9, 55), (11, 55), (11, 52), (12, 52), (12, 51)]],   # bajada lateral de la casa del canal        # enlace del barrio del canal con el camino del sur
        [1, [(8, 63), (11, 63), (11, 61), (14, 61)]],   # casa del huerto -> puente
        [1, [(19, 61), (19, 70)]],        # puente de piedra hacia la calle del vado
        [1, [(7, 68), (7, 70), (19, 70)]],
    ],
    'puertas': hobbiton_puertas(),
    'salidas': [
        [0, 55, 'o', 'oeste-comarca', 'Oeste de la Comarca'],
        [35, 32, 'e', 'bree-amon-sul', 'Bree y Amon Sûl'],
    ],
    'criaturas': [{'tipo': 'oveja', 'zona': [21, 62, 28, 66], 'n': 5}],
}
