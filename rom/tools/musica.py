"""Música propia de Hobbiton (un vals pastoral original en re mayor) y de Bree (una giga de taberna original en
mi menor, en 6/8), 16 compases que se repiten, escritas como secuencias SSEQ con los instrumentos del banco de música de campo de HeartGold (BANK_BGM_FIELD1, el de Pueblo
Primavera), de modo que el motor de sonido del juego la toca como cualquier otra música.

La secuencia se AÑADE al archivo de sonido (data/sound/gs_sound_data.sdat) con un nombre nuevo; las músicas
originales siguen en él sin tocar. Las cabeceras de Hobbiton, sus interiores y el cuarto de Frodo apuntan a
la primera; Bree y sus interiores, a la segunda (música de día y de noche).

Instrumentos del banco 702, deducidos de la tesitura con que los usa SEQ_GS_T_WAKABA: 33 voz principal,
0 acompañamiento, 19 bajo, 3 adorno agudo.
"""
import ndspy.soundArchive as SA
import ndspy.soundSequence as SS

SDAT = 'data/sound/gs_sound_data.sdat'
NOMBRE = 'SEQ_LOTR_HOBBITON'
PLANTILLA = 1018                 # SEQ_GS_T_WAKABA: banco, volumen, presiones y reproductor
NEGRA = 48                       # pulsos por negra en las SSEQ
TEMPO = 100
MELODIA, ACOMP, BAJO, ADORNO = 33, 0, 19, 3

# notas (MIDI)
A3, B3, D3, E3, Fs3, G3, A2 = 57, 59, 50, 52, 54, 55, 45
A4, B4, Cs5, D5, E5, Fs5, G5, A5, B5 = 69, 71, 73, 74, 76, 78, 79, 81, 83
D6 = 86

# acordes de cada compás (fundamental del bajo, notas del acompañamiento)
ACORDES = {
    'D': (D3, (62, 66, 69)), 'G': (G3, (62, 67, 71)), 'A': (A2, (61, 64, 69)), 'Bm': (B3 - 12, (62, 66, 71)),
    'Em': (E3, (64, 67, 71)),
}
PROGRESION = ['D', 'G', 'D', 'A', 'Bm', 'G', 'A', 'D', 'G', 'D', 'Em', 'A', 'D', 'G', 'A', 'D']
# melodía: (nota, tiempos) por compás de 3/4
TEMA = [
    [(A4, 1), (D5, 1), (E5, 1)], [(Fs5, 2), (E5, .5), (D5, .5)], [(E5, 1), (Fs5, 1), (A5, 1)], [(E5, 3)],
    [(Fs5, 1), (D5, 1), (B4, 1)], [(D5, 1.5), (E5, .5), (Fs5, 1)], [(E5, 1), (Cs5, 1), (A4, 1)], [(D5, 3)],
    [(B5, 1), (A5, 1), (G5, 1)], [(Fs5, 2), (A5, 1)], [(G5, 1), (Fs5, 1), (E5, 1)], [(Cs5, 1), (E5, 1), (A5, 1)],
    [(Fs5, 1.5), (G5, .5), (A5, 1)], [(B5, 1), (G5, 1), (E5, 1)], [(D5, 1), (E5, 1), (Cs5, 1)], [(D5, 3)],
]

# Bree: giga en 6/8 (un compás = 3 negras), mi menor con la sensible re sostenido en las cadencias
E3, B2, C3, G2 = 52, 47, 48, 43
B4b, C5, Ds5, E4 = 71, 72, 75, 64
ACORDES_BREE = {
    'Em': (E3, (64, 67, 71)), 'D': (D3, (62, 66, 69)), 'B': (B2, (63, 66, 71)), 'C': (C3, (64, 67, 72)),
    'G': (G2, (62, 67, 71)),
}
PROGRESION_BREE = ['Em', 'D', 'Em', 'B', 'Em', 'D', 'C', 'B', 'G', 'D', 'Em', 'B', 'Em', 'D', 'B', 'Em']
TEMA_BREE = [
    [(B4, 1), (E5, .5), (E5, .5), (Fs5, .5), (G5, .5)], [(Fs5, 1), (D5, .5), (A4, 1), (D5, .5)],
    [(E5, .5), (Fs5, .5), (G5, .5), (A5, 1), (G5, .5)], [(Fs5, 1.5), (Ds5, 1), (B4, .5)],
    [(B4, 1), (E5, .5), (G5, 1), (E5, .5)], [(Fs5, .5), (A5, .5), (Fs5, .5), (D5, 1), (A4, .5)],
    [(C5, 1), (E5, .5), (G5, 1), (E5, .5)], [(Fs5, 1.5), (B4, 1.5)],
    [(D5, 1), (G5, .5), (B5, 1), (G5, .5)], [(A5, 1), (Fs5, .5), (D5, 1), (Fs5, .5)],
    [(G5, .5), (Fs5, .5), (E5, .5), (B4, 1), (E5, .5)], [(Ds5, 1), (Fs5, .5), (B5, 1.5)],
    [(B5, .5), (A5, .5), (G5, .5), (E5, 1), (G5, .5)], [(Fs5, .5), (E5, .5), (D5, .5), (A4, 1), (D5, .5)],
    [(Fs5, 1), (Ds5, .5), (B4, 1), (Ds5, .5)], [(E5, 3)],
]
PIEZAS = {
    'hobbiton': dict(nombre='SEQ_LOTR_HOBBITON', tempo=TEMPO, acordes=ACORDES, progresion=PROGRESION, tema=TEMA,
                     compas='3/4'),
    'bree': dict(nombre='SEQ_LOTR_BREE', tempo=126, acordes=ACORDES_BREE, progresion=PROGRESION_BREE,
                 tema=TEMA_BREE, compas='6/8'),
}


def _nota(p, tiempos, vel=100, legato=0.92):
    d = int(round(tiempos * NEGRA))
    return [SS.NoteSequenceEvent(p, vel, max(1, int(d * legato))), SS.RestSequenceEvent(d)]


def _silencio(tiempos):
    return [SS.RestSequenceEvent(int(round(tiempos * NEGRA)))]


def pistas(pieza=None):
    """Eventos de cada pista (sin el bucle)."""
    P = pieza or PIEZAS['hobbiton']
    mel, aco, baj, ado = [], [], [], []
    for c, (acorde, compas) in enumerate(zip(P['progresion'], P['tema'])):
        assert abs(sum(t for _, t in compas) - 3) < 1e-6, c
        for p, t in compas:
            mel += _nota(p, t, 110 if t >= 1 else 96)
        raiz, (n1, n2, n3) = P['acordes'][acorde]
        if P['compas'] == '3/4':
            baj += _nota(raiz, 2, 100, 0.95) + _nota(raiz + 7, 1, 84, 0.8)
            # vals: tónica en la parte fuerte, acorde en la 2 y la 3 (corcheas partidas)
            aco += _nota(n1, .5, 70) + _nota(n2, .5, 62) + _nota(n3, .5, 66) + _nota(n2, .5, 60) \
                + _nota(n3, .5, 64) + _nota(n2, .5, 58)
        else:
            # giga: bajo en las dos partes del compás, acorde a contratiempo (corcheas 2-3 y 5-6)
            baj += _nota(raiz, 1.5, 104, 0.7) + _nota(raiz + 7, 1, 88, 0.7) + _nota(raiz + 12, .5, 80, 0.7)
            aco += _silencio(.5) + _nota(n2, .5, 66, 0.6) + _nota(n3, .5, 62, 0.6) \
                + _silencio(.5) + _nota(n1, .5, 64, 0.6) + _nota(n3, .5, 60, 0.6)
        if c % 4 == 3:                         # adorno agudo al final de cada frase
            ado += [SS.RestSequenceEvent(2 * NEGRA)] + _nota(n3 + 24, .5, 60) + _nota(n2 + 24, .5, 54)
        else:
            ado += [SS.RestSequenceEvent(3 * NEGRA)]
    return mel, aco, baj, ado


def secuencia(plantilla, pieza=None):
    pieza = pieza or PIEZAS['hobbiton']
    mel, aco, baj, ado = pistas(pieza)
    ajustes = [
        (MELODIA, 112, 64, mel, True),
        (ACOMP, 74, 44, aco, False),
        (BAJO, 96, 70, baj, False),
        (ADORNO, 60, 88, ado, False),
    ]
    cuerpos = []
    for instr, vol, pan, notas, vibrato in ajustes:
        cab = [SS.InstrumentSwitchSequenceEvent(0, instr), SS.TrackVolumeSequenceEvent(vol),
               SS.PanSequenceEvent(pan)]
        if vibrato:
            cab += [SS.VibratoSpeedSequenceEvent(24), SS.VibratoDepthSequenceEvent(20),
                    SS.VibratoRangeSequenceEvent(1)]
        cuerpos.append((cab, notas))
    eventos = [SS.DefineTracksSequenceEvent({0, 1, 2, 3})]
    for i in range(1, 4):
        eventos.append(SS.BeginTrackSequenceEvent(i, cuerpos[i][0][0]))
    eventos.append(SS.TempoSequenceEvent(pieza['tempo']))
    for cab, notas in cuerpos:
        eventos += cab
        inicio = notas[0]
        eventos += notas
        eventos.append(SS.JumpSequenceEvent(inicio))        # bucle sin fin, como las músicas de campo
    return SS.SSEQ.fromEvents(eventos, plantilla.unk02, plantilla.bankID, plantilla.volume,
                              plantilla.channelPressure, plantilla.polyphonicPressure, plantilla.playerID)


def aplicar(rom):
    """Añade las músicas y apunta a ellas las cabeceras de Hobbiton (con sus interiores y el cuarto de Frodo) y
    de Bree (con sus interiores)."""
    import struct
    import bree
    import hobbiton as hb
    sdat = SA.SDAT(rom.getFileByName(SDAT))
    _, plantilla = sdat.sequences[PLANTILLA]
    zonas = {'hobbiton': [hb.CAB_HOBBITON, hb.CAB_CUARTO] + [c for _p, c, _n in hb.PUERTAS],
             'bree': [bree.CAB_BREE] + [c for _p, c, _n in bree.PUERTAS]}
    cab = hb.Cabeceras(rom)
    out = {}
    for zona, cabeceras in zonas.items():
        pieza = PIEZAS[zona]
        sid = len(sdat.sequences)
        sdat.sequences.append((pieza['nombre'], secuencia(plantilla, pieza)))
        for n in cabeceras:
            struct.pack_into('<HH', cab.data, hb.TABLA_CAB + 24 * n + 12, sid, sid)
        out[zona] = dict(secuencia=sid, cabeceras=len(cabeceras))
    rom.setFileByName(SDAT, sdat.save())
    cab.guardar()
    return out
