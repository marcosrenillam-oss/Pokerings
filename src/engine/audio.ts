import { loadJSON } from './assets';

/** Partitura propia, cargada por región: public/assets/audio/<id>.json */
export interface Song {
  tempo: number;
  raiz: number;          // nota MIDI de la tónica
  escala: number[];      // grados en semitonos
  melodia: (number | null)[]; // grados (índices de escala, admite negativos y >7), null = silencio
  bajo: (number | null)[];
  arpegio?: number[];
  onda: OscillatorType;
  ondaBajo: OscillatorType;
  percusion?: string;    // patrón: x = golpe, . = nada
}

const midi = (n: number) => 440 * Math.pow(2, (n - 69) / 12);

class Audio {
  ctx: AudioContext | null = null;
  master!: GainNode;
  musicBus!: GainNode;
  sfxBus!: GainNode;
  vol = { general: 0.8, musica: 0.55, efectos: 0.8 };
  private song: Song | null = null;
  private songId = '';
  private nextTime = 0;
  private step = 0;
  private timer: number | null = null;
  private noiseBuf: AudioBuffer | null = null;

  unlock() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    const AC = window.AudioContext || (window as any).webkitAudioContext;
    if (!AC) return;
    this.ctx = new AC();
    this.master = this.ctx.createGain();
    this.musicBus = this.ctx.createGain();
    this.sfxBus = this.ctx.createGain();
    this.musicBus.connect(this.master);
    this.sfxBus.connect(this.master);
    this.master.connect(this.ctx.destination);
    const len = this.ctx.sampleRate * 0.5;
    this.noiseBuf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
    const d = this.noiseBuf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    this.applyVolumes();
    if (this.songId) this.play(this.songId, true);
  }

  setVolumes(v: Partial<typeof this.vol>) {
    Object.assign(this.vol, v);
    this.applyVolumes();
  }

  private applyVolumes() {
    if (!this.ctx) return;
    this.master.gain.value = this.vol.general;
    this.musicBus.gain.value = this.vol.musica * 0.35;
    this.sfxBus.gain.value = this.vol.efectos * 0.5;
  }

  async play(id: string, force = false) {
    if (id === this.songId && !force && this.song) return;
    this.songId = id;
    if (!this.ctx) return;
    try {
      const s = await loadJSON<Song>('audio/' + id + '.json');
      if (this.songId !== id) return;
      this.song = s;
      this.step = 0;
      this.nextTime = this.ctx.currentTime + 0.1;
      if (this.timer == null) this.timer = window.setInterval(() => this.schedule(), 60);
    } catch { /* sin música: el juego continúa */ }
  }

  stop() { this.song = null; this.songId = ''; }

  private note(freq: number, t: number, dur: number, type: OscillatorType, gain: number, bus: GainNode) {
    const c = this.ctx!;
    const o = c.createOscillator();
    const g = c.createGain();
    o.type = type;
    o.frequency.value = freq;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(gain, t + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    o.connect(g); g.connect(bus);
    o.start(t); o.stop(t + dur + 0.05);
  }

  private noise(t: number, dur: number, gain: number, bus: GainNode, hp = 2000) {
    const c = this.ctx!;
    const s = c.createBufferSource();
    s.buffer = this.noiseBuf;
    const f = c.createBiquadFilter();
    f.type = 'highpass'; f.frequency.value = hp;
    const g = c.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    s.connect(f); f.connect(g); g.connect(bus);
    s.start(t); s.stop(t + dur + 0.02);
  }

  private deg(s: Song, d: number) {
    const n = s.escala.length;
    const oct = Math.floor(d / n);
    const i = ((d % n) + n) % n;
    return s.raiz + oct * 12 + s.escala[i];
  }

  private schedule() {
    const c = this.ctx; const s = this.song;
    if (!c || !s) return;
    const spb = 60 / s.tempo / 2; // corcheas
    while (this.nextTime < c.currentTime + 0.25) {
      const i = this.step;
      const m = s.melodia[i % s.melodia.length];
      if (m != null) this.note(midi(this.deg(s, m) + 12), this.nextTime, spb * 1.8, s.onda, 0.22, this.musicBus);
      const b = s.bajo[i % s.bajo.length];
      if (b != null) this.note(midi(this.deg(s, b) - 12), this.nextTime, spb * 2.6, s.ondaBajo, 0.3, this.musicBus);
      if (s.arpegio && i % 2 === 1) {
        const a = s.arpegio[(i >> 1) % s.arpegio.length];
        this.note(midi(this.deg(s, a)), this.nextTime, spb * 0.9, 'triangle', 0.08, this.musicBus);
      }
      if (s.percusion) {
        const p = s.percusion[i % s.percusion.length];
        if (p === 'x') this.noise(this.nextTime, 0.06, 0.12, this.musicBus, 3000);
        if (p === 'o') this.note(70, this.nextTime, 0.18, 'sine', 0.35, this.musicBus);
      }
      this.nextTime += spb;
      this.step++;
    }
  }

  sfx(name: string) {
    const c = this.ctx;
    if (!c) return;
    const t = c.currentTime + 0.005;
    const b = this.sfxBus;
    switch (name) {
      case 'paso': this.noise(t, 0.03, 0.05, b, 4000); break;
      case 'choque': this.note(90, t, 0.08, 'square', 0.2, b); break;
      case 'puerta': this.note(220, t, 0.12, 'triangle', 0.25, b); this.note(330, t + 0.08, 0.16, 'triangle', 0.2, b); break;
      case 'cofre': [523, 659, 784].forEach((f, k) => this.note(f, t + k * 0.07, 0.18, 'square', 0.12, b)); break;
      case 'objeto': [659, 880, 1047].forEach((f, k) => this.note(f, t + k * 0.06, 0.2, 'triangle', 0.22, b)); break;
      case 'texto': this.note(880, t, 0.025, 'square', 0.05, b); break;
      case 'cursor': this.note(1200, t, 0.03, 'square', 0.07, b); break;
      case 'ok': this.note(988, t, 0.05, 'square', 0.1, b); this.note(1319, t + 0.05, 0.08, 'square', 0.1, b); break;
      case 'no': this.note(220, t, 0.1, 'square', 0.12, b); break;
      case 'encuentro': [330, 311, 294, 277, 262].forEach((f, k) => this.note(f * 2, t + k * 0.05, 0.1, 'sawtooth', 0.1, b)); break;
      case 'golpe': this.noise(t, 0.12, 0.35, b, 600); this.note(110, t, 0.1, 'square', 0.2, b); break;
      case 'cura': [523, 659, 784, 1047].forEach((f, k) => this.note(f, t + k * 0.08, 0.25, 'sine', 0.2, b)); break;
      case 'vinculo': [392, 494, 587, 784, 988].forEach((f, k) => this.note(f, t + k * 0.09, 0.35, 'triangle', 0.22, b)); break;
      case 'mision': [523, 523, 784, 1047].forEach((f, k) => this.note(f, t + k * 0.1, 0.3, 'square', 0.12, b)); break;
    }
  }
}

export const audio = new Audio();
