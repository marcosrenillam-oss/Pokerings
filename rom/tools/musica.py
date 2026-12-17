"""Música propia de Hobbiton: un vals pastoral original en re mayor (16 compases que se repiten), escrito como
secuencia SSEQ con los instrumentos del banco de música de campo de HeartGold (BANK_BGM_FIELD1, el de Pueblo
Primavera), de modo que el motor de sonido del juego la toca como cualquier otra música.

La secuencia se AÑADE al archivo de sonido (data/sound/gs_sound_data.sdat) con un nombre nuevo; las músicas
originales siguen en él sin tocar. Las cabeceras de Hobbiton, sus interiores y el cuarto de Frodo apuntan a
ella (música de día y de noche).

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


def _nota(p, tiempos, vel=100, legato=0.92):
    d = int(round(tiempos * NEGRA))
    return [SS.NoteSequenceEvent(p, vel, max(1, int(d * legato))), SS.RestSequenceEvent(d)]


def pistas():
    """Eventos de cada pista (sin el bucle)."""
    mel, aco, baj, ado = [], [], [], []
    for c, (acorde, compas) in enumerate(zip(PROGRESION, TEMA)):
        assert abs(sum(t for _, t in compas) - 3) < 1e-6, c
        for p, t in compas:
            mel += _nota(p, t, 110 if t >= 1 else 96)
        raiz, (n1, n2, n3) = ACORDES[acorde]
        baj += _nota(raiz, 2, 100, 0.95) + _nota(raiz + 7, 1, 84, 0.8)
        # vals: tónica en la parte fuerte, acorde en la 2 y la 3 (corcheas partidas)
        aco += _nota(n1, .5, 70) + _nota(n2, .5, 62) + _nota(n3, .5, 66) + _nota(n2, .5, 60) \
            + _nota(n3, .5, 64) + _nota(n2, .5, 58)
        if c % 4 == 3:                         # adorno agudo al final de cada frase
            ado += [SS.RestSequenceEvent(2 * NEGRA)] + _nota(n3 + 24, .5, 60) + _nota(n2 + 24, .5, 54)
        else:
            ado += [SS.RestSequenceEvent(3 * NEGRA)]
    return mel, aco, baj, ado


def secuencia(plantilla):
    mel, aco, baj, ado = pistas()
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
    eventos.append(SS.TempoSequenceEvent(TEMPO))
    for cab, notas in cuerpos:
        eventos += cab
        inicio = notas[0]
        eventos += notas
        eventos.append(SS.JumpSequenceEvent(inicio))        # bucle sin fin, como las músicas de campo
    return SS.SSEQ.fromEvents(eventos, plantilla.unk02, plantilla.bankID, plantilla.volume,
                              plantilla.channelPressure, plantilla.polyphonicPressure, plantilla.playerID)


def aplicar(rom):
    """Añade la música y apunta a ella las cabeceras de Hobbiton, sus interiores y el cuarto de Frodo."""
    import struct
    import hobbiton as hb
    sdat = SA.SDAT(rom.getFileByName(SDAT))
    _, plantilla = sdat.sequences[PLANTILLA]
    seq = secuencia(plantilla)
    sid = len(sdat.sequences)
    sdat.sequences.append((NOMBRE, seq))
    rom.setFileByName(SDAT, sdat.save())
    cab = hb.Cabeceras(rom)
    cabeceras = [hb.CAB_HOBBITON, hb.CAB_CUARTO] + [c for _p, c, _n in hb.PUERTAS]
    for n in cabeceras:
        struct.pack_into('<HH', cab.data, hb.TABLA_CAB + 24 * n + 12, sid, sid)
    cab.guardar()
    return dict(secuencia=sid, cabeceras=len(cabeceras))
