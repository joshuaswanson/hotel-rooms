import { Waltz } from './musette.js';
import { Turntable } from './turntable.js';

/** Carols as [note, beats]; C5 is 0. */
const CAROLS = [
  { beat: 0.62, notes: [[-5, 1.5], [-3, 0.5], [-5, 1], [-8, 3], [-5, 1.5], [-3, 0.5], [-5, 1], [-8, 3], [2, 2], [2, 1], [-1, 3], [0, 2], [0, 1], [-5, 3], [-3, 2], [-3, 1], [0, 1.5], [-1, 0.5], [-3, 1], [-5, 1.5], [-3, 0.5], [-5, 1], [-8, 3], [-3, 2], [-3, 1], [0, 1.5], [-1, 0.5], [-3, 1], [-5, 1.5], [-3, 0.5], [-5, 1], [-8, 3], [2, 2], [2, 1], [5, 1.5], [2, 0.5], [-1, 1], [0, 3], [4, 3], [0, 1], [-5, 1], [-8, 1], [-5, 1.5], [-7, 0.5], [-10, 1], [-12, 4]] },
  { beat: 0.34, notes: [[4, 1], [4, 1], [4, 2], [4, 1], [4, 1], [4, 2], [4, 1], [7, 1], [0, 1.5], [2, 0.5], [4, 4], [5, 1], [5, 1], [5, 1.5], [5, 0.5], [5, 1], [4, 1], [4, 1], [4, 0.5], [4, 0.5], [4, 1], [2, 1], [2, 1], [4, 1], [2, 2], [7, 2], [4, 1], [4, 1], [4, 2], [4, 1], [4, 1], [4, 2], [4, 1], [7, 1], [0, 1.5], [2, 0.5], [4, 4], [5, 1], [5, 1], [5, 1.5], [5, 0.5], [5, 1], [4, 1], [4, 1], [4, 0.5], [4, 0.5], [7, 1], [7, 1], [5, 1], [2, 1], [0, 4]] },
  { beat: 0.6, notes: [[-5, 1], [0, 0.75], [0, 0.25], [0, 1.5], [2, 0.5], [4, 0.75], [4, 0.25], [4, 1.5], [4, 0.5], [2, 0.5], [4, 0.5], [5, 1], [-1, 1], [2, 1], [0, 1.5], [7, 0.5], [7, 0.5], [4, 0.5], [9, 1.5], [7, 0.5], [7, 0.5], [5, 0.5], [5, 1.5], [5, 0.5], [5, 0.5], [2, 0.5], [7, 1.5], [5, 0.5], [5, 0.5], [4, 0.5], [4, 1], [-5, 1], [0, 0.75], [0, 0.25], [0, 1.5], [2, 0.5], [4, 0.75], [4, 0.25], [4, 1.5], [4, 0.5], [2, 0.5], [4, 0.5], [5, 1], [-1, 1], [2, 1], [0, 3]] },
];

/** Everything audible is synthesised, so there are no sound files. */
export class Audio {
  constructor() {
    this.context = null;
    this.mix = { corridor: 0, space: 0, ocean: 0, treehouse: 0, mouse: 0, villa: 0, cabin: 0, hideout: 0, train: 0, wizard: 0, ryokan: 0, saloon: 0, hanok: 0, lighthouse: 0, escher: 0, chalet: 0, bunker: 0, cablecar: 0, disco: 0, heaven: 0, lair: 0, diner: 0, castle: 0, gingerbread: 0, france: 0 };
    this.exposed = 0;
    this.bleak = 0;
    this.aloft = 0;
    this.dancing = 0;
    this.grace = 0.5;
    this.rushing = 0;
    this.seething = 1;
    this.plashing = 0;
    this.hauling = 0;
    this.gusting = 0;
    this.buried = 1;
    this.tapes = {};
    this.deck = new Turntable(0.62);
    this.jukebox = new Turntable(0.40);
    this.atHearth = this.abroad = this.wings = 0;
    this.sweet = { airy: 0, oven: 0, fountain: 0, river: 0 };
    this.pipes = null;
    this.above = this.passing = this.atGrate = this.atHorn = 0;
    this.strolling = 0;
    this.doorAjar = 0;
    this.atGrill = 0;
    this.tunnel = 0;
    this.humming = 0;
    this.carol = 0;
    this.surf = 0;
    this.plunging = 0;
    this.airy = 0;
    this.splashing = 0;
    this.climbing = 0;
    this.evening = 0;
    this.purring = 0;
    this.muffled = 0;
    this.showering = 0;
    this.bathing = 0;
  }

  start() {
    if (this.context) return this.context.resume();
    const context = (this.context = new AudioContext());
    this.master = context.createGain();
    this.master.gain.value = 0;
    this.master.gain.linearRampToValueAtTime(0.75, context.currentTime + 2.5);
    this.master.connect(context.destination);
    this.noise = this.noiseBuffer(6);
    this.hall = this.reverb(1.1, 5200);
    this.deep = this.reverb(5.5, 1500);

    this.beds = {};
    for (const name of Object.keys(this.mix)) {
      const bed = context.createGain();
      bed.gain.value = 0;
      bed.connect(this.master);
      this.beds[name] = bed;
    }
    this.hiss(this.beds.corridor, 'lowpass', 260, 0.13);
    this.hiss(this.beds.corridor, 'bandpass', 1900, 0.006);
    this.hum(this.beds.corridor, 60, 0.008);
    this.motor = context.createGain();
    this.motor.gain.value = 0;
    this.motor.connect(this.master);
    this.hum(this.motor, 74, 0.05, 0.06), this.hum(this.motor, 148, 0.016);
    this.hiss(this.motor, 'lowpass', 320, 0.16, 0.2);

    this.hum(this.beds.space, 41, 0.11), this.hum(this.beds.space, 61.7, 0.05), this.hum(this.beds.space, 82.4, 0.028, 0.07);
    this.hiss(this.beds.space, 'lowpass', 190, 0.2);
    this.hiss(this.beds.space, 'bandpass', 3400, 0.0035);

    this.hiss(this.beds.escher, 'lowpass', 190, 0.06, 0.07), this.hiss(this.beds.escher, 'bandpass', 900, 0.012, 0.23), this.hum(this.beds.escher, 98, 0.005, 0.05);
    this.plunge = context.createGain();
    this.plunge.gain.value = 0;
    this.plunge.connect(this.beds.escher);
    this.hiss(this.plunge, 'lowpass', 420, 0.34, 0.31), this.hiss(this.plunge, 'bandpass', 1300, 0.15, 0.43), this.hiss(this.plunge, 'bandpass', 4200, 0.05, 0.9);
    this.every(0.03, 0.22, () => this.mix.escher > 0.05 && this.seep());
    this.openBunker();
    this.openCableCar();
    this.openDisco();
    this.openHeaven();
    this.openLair();
    this.openDiner();
    this.openCastle();
    this.openGingerbread();
    this.openFrance();
    this.meadow = context.createGain();
    this.meadow.gain.value = 0;
    this.meadow.connect(this.beds.chalet);
    this.hiss(this.meadow, 'bandpass', 2100, 0.010, 0.13), this.hiss(this.meadow, 'bandpass', 620, 0.016, 0.07), this.hiss(this.meadow, 'bandpass', 5600, 0.0022, 0.5);
    this.hiss(this.beds.chalet, 'lowpass', 180, 0.05, 0.05);
    this.brook = context.createGain();
    this.brook.gain.value = 0;
    this.brook.connect(this.beds.chalet);
    this.hiss(this.brook, 'bandpass', 1500, 0.10, 0.9), this.hiss(this.brook, 'bandpass', 3600, 0.035, 1.7);
    this.climb = context.createGain();
    this.climb.gain.value = 0;
    this.climb.connect(this.beds.chalet);
    this.hum(this.climb, 98, 0.05), this.hum(this.climb, 196.5, 0.022, 0.3), this.hiss(this.climb, 'bandpass', 430, 0.22, 7.5), this.hiss(this.climb, 'lowpass', 210, 0.3, 0.9);
    this.every(0.05, 0.2, () => this.splashing > 0.02 && this.tone({ from: 480 + 1100 * Math.random(), to: 1500 + 700 * Math.random(), duration: 0.05, level: 0.02 * Math.random() ** 2 * this.splashing * this.mix.chalet }));
    this.every(2.5, 8, () => this.chaffinch());
    this.every(0.06, 0.5, () => this.mix.chalet > 0.05 && Math.random() > 0.5 + this.airy * 0.5 && this.burst({ frequency: 1300 + Math.random() * 2600, q: 3, duration: 0.018, level: 0.05 * Math.random() ** 2 * this.mix.chalet }));
    this.hiss(this.beds.ocean, 'lowpass', 170, 0.5, 0.11);
    this.hiss(this.beds.ocean, 'bandpass', 420, 0.03, 0.17);
    this.hum(this.beds.ocean, 36, 0.09, 0.05);
    this.hiss(this.beds.treehouse, 'bandpass', 5200, 0.05, 0.07);
    this.hiss(this.beds.treehouse, 'bandpass', 1300, 0.09, 0.11);
    this.hiss(this.beds.treehouse, 'lowpass', 320, 0.16, 0.05);
    this.rose = context.createGain();
    this.rose.gain.value = 0;
    this.rose.connect(this.master);
    this.hiss(this.rose, 'bandpass', 2400, 0.16, 0.9), this.hiss(this.rose, 'highpass', 5200, 0.05, 1.3), this.hiss(this.rose, 'bandpass', 620, 0.10, 0.6);
    this.every(0.8, 3.5, () => this.bathing > 0.1 && this.tone({ from: 900 + 500 * Math.random(), to: 1700 + 500 * Math.random(), duration: 0.05, level: 0.02 * this.bathing * this.mix.treehouse, wet: this.hall }));
    this.hiss(this.beds.mouse, 'lowpass', 240, 0.07, 0.06);
    this.hiss(this.beds.mouse, 'bandpass', 2600, 0.004, 0.09);
    this.hum(this.beds.mouse, 100, 0.004);
    this.waves = context.createGain();
    this.waves.gain.value = 0;
    this.waves.connect(this.beds.villa);
    this.hiss(this.waves, 'lowpass', 420, 0.55);
    this.hiss(this.waves, 'bandpass', 1500, 0.16);
    this.foam = context.createGain();
    this.foam.gain.value = 0;
    this.foam.connect(this.beds.villa);
    this.hiss(this.foam, 'highpass', 3600, 0.055);
    this.hiss(this.beds.villa, 'bandpass', 3100, 0.016, 0.13);
    this.hiss(this.beds.villa, 'lowpass', 210, 0.1, 0.07);
    this.hiss(this.beds.cabin, 'lowpass', 160, 0.08, 0.31);
    this.hiss(this.beds.hideout, 'lowpass', 150, 0.42, 0.07);
    this.hiss(this.beds.hideout, 'bandpass', 480, 0.022, 0.13);
    this.hum(this.beds.hideout, 38, 0.05, 0.06), this.hum(this.beds.hideout, 40.7, 0.04, 0.09);
    this.hiss(this.beds.hideout, 'bandpass', 2700, 0.0035, 0.9);
    this.hiss(this.beds.train, 'lowpass', 130, 0.62, 0.23), this.hiss(this.beds.train, 'lowpass', 420, 0.1, 0.37), this.hiss(this.beds.train, 'bandpass', 1500, 0.006, 0.17);
    this.hum(this.beds.train, 47, 0.035, 0.11);
    this.hiss(this.beds.wizard, 'lowpass', 170, 0.16, 0.09), this.hiss(this.beds.wizard, 'bandpass', 640, 0.012, 0.13), this.hum(this.beds.wizard, 55, 0.012, 0.07);
    this.hiss(this.beds.ryokan, 'bandpass', 1150, 0.02, 0.21), this.hiss(this.beds.ryokan, 'bandpass', 2900, 0.006, 0.09), this.hiss(this.beds.ryokan, 'lowpass', 240, 0.07, 0.05);
    this.hiss(this.beds.saloon, 'lowpass', 260, 0.09, 0.07), this.hiss(this.beds.saloon, 'bandpass', 720, 0.012, 0.11), this.hiss(this.beds.saloon, 'bandpass', 1450, 0.0045, 0.17);
    this.hiss(this.beds.hanok, 'lowpass', 220, 0.10, 0.06), this.hiss(this.beds.hanok, 'bandpass', 1700, 0.006, 0.12), this.hiss(this.beds.hanok, 'bandpass', 4300, 0.0018, 0.3);
    this.openGale();
    this.every(0.7, 2.4, () => this.autumnCricket());
    this.every(0.06, 0.5, () => this.hearthCrackle());
    this.every(5, 13, () => this.signCreak());
    this.every(6, 17, () => this.bushWarbler());
    this.every(1.5, 6, () => this.gardenBird());
    this.every(0.04, 0.2, () => this.trickle());
    this.every(0.05, 0.28, () => this.simmer());
    this.every(3, 9, () => this.chime());
    this.roar = context.createGain();
    this.roar.gain.value = 0;
    this.roar.connect(this.beds.train);
    this.hiss(this.roar, 'bandpass', 340, 0.34, 0.9), this.hiss(this.roar, 'lowpass', 170, 0.6, 0.6);
    this.every(0.4, 2.6, () => this.radio());
    this.every(5, 15, () => this.settle());
    this.every(18, 45, () => this.farCry());
    this.every(0.05, 0.4, () => this.crackle());
    this.playCarols();
    this.every(5, 14, () => this.gull());
    this.every(0.5, 1.5, () => this.nightInsects());
    this.throat = this.purrMotor();
    this.every(2.2, 7, () => this.songbird());
    this.every(0.05, 0.22, () => this.drip());
    this.every(1.2, 4.5, () => this.frog());
    this.every(2.5, 7, () => this.cricket());
    this.every(9, 24, () => this.squawk());
    this.every(1.6, 5, () => this.bubbles());
    this.every(6, 15, () => this.creak());
    this.every(4, 11, () => this.beep());
    return undefined;
  }

  noiseBuffer(seconds) {
    const { context } = this;
    const buffer = context.createBuffer(1, context.sampleRate * seconds, context.sampleRate);
    const data = buffer.getChannelData(0);
    for (let k = 0; k < data.length; k++) data[k] = Math.random() * 2 - 1;
    return buffer;
  }

  reverb(seconds, cutoff, output = this.master) {
    const { context } = this;
    const impulse = context.createBuffer(2, context.sampleRate * seconds, context.sampleRate);
    for (const channel of [0, 1]) {
      const data = impulse.getChannelData(channel);
      for (let k = 0; k < data.length; k++) data[k] = (Math.random() * 2 - 1) * (1 - k / data.length) ** 3;
    }
    const convolver = context.createConvolver();
    convolver.buffer = impulse;
    const filter = context.createBiquadFilter();
    filter.frequency.value = cutoff;
    convolver.connect(filter).connect(output);
    return convolver;
  }

  hiss(output, type, frequency, level, breathe = 0) {
    const { context } = this;
    const source = context.createBufferSource();
    source.buffer = this.noise;
    source.loop = true;
    const filter = context.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = frequency;
    const gain = context.createGain();
    gain.gain.value = level;
    if (breathe) this.wobble(gain.gain, breathe, level * 0.45);
    source.connect(filter).connect(gain).connect(output);
    source.start(0, Math.random() * 5);
  }

  hum(output, frequency, level, breathe = 0) {
    const { context } = this;
    const oscillator = context.createOscillator();
    oscillator.frequency.value = frequency;
    const gain = context.createGain();
    gain.gain.value = level;
    if (breathe) this.wobble(gain.gain, breathe, level * 0.6);
    oscillator.connect(gain).connect(output);
    oscillator.start();
  }

  wobble(parameter, rate, depth) {
    const oscillator = this.context.createOscillator();
    oscillator.frequency.value = rate;
    const gain = this.context.createGain();
    gain.gain.value = depth;
    oscillator.connect(gain).connect(parameter);
    oscillator.start();
  }

  every(low, high, action) {
    const again = () => setTimeout(() => (action(), again()), (low + Math.random() * (high - low)) * 1000);
    again();
  }

  tone({ from, to = from, duration, level, type = 'sine', delay = 0, output = this.master, wet = null, attack = 0.005 }) {
    const { context } = this;
    const now = context.currentTime + delay;
    const oscillator = context.createOscillator();
    oscillator.type = type;
    oscillator.frequency.setValueAtTime(from, now);
    oscillator.frequency.exponentialRampToValueAtTime(to, now + duration);
    const gain = context.createGain();
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(level, now + attack);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    oscillator.connect(gain);
    if (output) gain.connect(output);
    if (wet) gain.connect(wet);
    oscillator.start(now);
    oscillator.stop(now + duration + 0.05);
  }

  burst({ frequency, q = 1, duration, level, type = 'bandpass', delay = 0, wet = null }) {
    const { context } = this;
    const now = context.currentTime + delay;
    const source = context.createBufferSource();
    source.buffer = this.noise;
    const filter = context.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = frequency;
    filter.Q.value = q;
    const gain = context.createGain();
    gain.gain.setValueAtTime(level, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    source.connect(filter).connect(gain).connect(this.master);
    if (wet) gain.connect(wet);
    source.start(now, Math.random() * 5, duration + 0.05);
  }

  /** A bubble closing in shallow running water. */
  seep() {
    const from = 420 + 900 * Math.random();
    this.tone({ from, to: from * (1.25 + 0.5 * Math.random()), duration: 0.04 + 0.05 * Math.random(), level: 0.012 * Math.random() ** 2 * this.mix.escher, wet: this.hall });
  }

  /** The falling run of a chaffinch, with its flourish. */
  chaffinch() {
    if (this.mix.chalet < 0.05) return;
    const level = (0.002 + 0.007 * Math.random()) * this.mix.chalet * (0.25 + 0.75 * this.airy), top = 4300 + 700 * Math.random();
    const count = 7 + Math.floor(Math.random() * 4);
    for (let k = 0; k < count; k++) this.tone({ from: top * (1 - 0.045 * k) * 1.12, to: top * (1 - 0.05 * k) * 0.86, duration: 0.07, level, delay: k * (0.115 - 0.004 * k), wet: this.deep, attack: 0.012 });
    this.tone({ from: top * 0.55, to: top * 0.98, duration: 0.09, level, delay: count * 0.098, wet: this.deep, attack: 0.02 }), this.tone({ from: top * 0.95, to: top * 0.5, duration: 0.13, level, delay: count * 0.098 + 0.09, wet: this.deep, attack: 0.02 });
  }

  /** A cast bell knocked by a grazing cow. Each has its own `pitch`. */
  cowbell(pitch, near) {
    if (!this.context || this.mix.chalet < 0.03) return;
    const level = 0.05 * near * this.mix.chalet * (0.5 + 0.5 * Math.random());
    for (const [ratio, loud, long] of [[1, 1, 0.85], [1.52, 0.62, 0.55], [2.41, 0.42, 0.34], [3.76, 0.24, 0.18], [5.3, 0.12, 0.08]]) this.tone({ from: pitch * ratio, to: pitch * ratio * 0.997, duration: long, level: level * loud, wet: this.deep, attack: 0.0015 });
    this.burst({ frequency: pitch * 4.4, q: 3, duration: 0.02, level: level * 1.6 });
  }

  /** The low call of a cow, `near` or across the slope. */
  moo(near) {
    if (!this.context || this.mix.chalet < 0.05) return;
    const level = 0.05 * near * this.mix.chalet, pitch = 118 + 26 * Math.random();
    for (const [ratio, loud] of [[1, 1], [2.01, 0.55], [3.02, 0.3], [4.03, 0.12]]) this.tone({ from: pitch * ratio * 0.86, to: pitch * ratio * 1.12, duration: 1.5, level: level * loud, type: 'triangle', wet: this.deep, attack: 0.35 });
  }

  /** Two bellows, a third apart, and the strike of the gong under them. */
  cuckoo(near, delay = 0) {
    if (!this.context) return;
    const level = 0.07 * near;
    for (const [pitch, at, long] of [[659, 0, 0.26], [523, 0.36, 0.40]]) {
      this.tone({ from: pitch, to: pitch * 0.994, duration: long, level, delay: delay + at, wet: this.hall, attack: 0.03 });
      this.tone({ from: pitch * 2, duration: long * 0.8, level: level * 0.16, delay: delay + at, attack: 0.03 });
      this.burst({ frequency: pitch * 1.6, q: 1.2, duration: long * 0.7, level: level * 0.55, delay: delay + at });
    }
    for (const [ratio, loud] of [[1, 0.5], [2.7, 0.3], [5.2, 0.14]]) this.tone({ from: 392 * ratio, duration: 1.3 / ratio + 0.2, level: level * loud, delay: delay + 0.85, wet: this.hall, attack: 0.002 });
  }

  /** The natural notes of a tube of spruce, answered by the wall across the valley. Returns how long it takes. */
  alphorn(near) {
    if (!this.context) return 0;
    const tune = [[3, 1.1], [4, 0.55], [5, 0.55], [6, 1.6], [5, 0.5], [6, 0.5], [8, 2.0], [7, 0.5], [6, 0.5], [5, 0.9], [6, 0.5], [4, 0.5], [5, 0.5], [3, 0.8], [4, 2.8]];
    const { context } = this, start = context.currentTime + 0.05;
    let at = start;
    for (const [far, loud, dull] of [[0, 1, 1500], [1.55, 0.16, 700], [2.9, 0.07, 480]]) {
      const body = context.createBiquadFilter(), voice = context.createGain();
      body.type = 'lowpass', body.frequency.value = dull, body.Q.value = 0.8;
      voice.gain.value = 0;
      body.connect(voice);
      voice.connect(this.beds.chalet), voice.connect(this.deep);
      const horn = context.createOscillator();
      horn.type = 'sawtooth';
      horn.connect(body);
      at = start + far;
      for (const [harmonic, long] of tune) {
        const pitch = 46.25 * harmonic, level = 0.085 * near * loud * (0.75 + 0.05 * harmonic);
        horn.frequency.setTargetAtTime(pitch, at, 0.022);
        voice.gain.setTargetAtTime(level, at, 0.07), voice.gain.setTargetAtTime(level * 0.45, at + long - 0.13, 0.05);
        body.frequency.setTargetAtTime(dull * (0.6 + 0.09 * harmonic), at, 0.09);
        at += long;
      }
      voice.gain.setTargetAtTime(0, at - 0.1, 0.16);
      horn.start(start), horn.stop(at + 1.5);
    }
    return at - start;
  }

  /** Stone wings, `far` away, louder as they leave the floor. */
  wingbeat(far, leaving) {
    if (!this.context || this.mix.escher < 0.1 || far > 9) return;
    const level = ((leaving ? 0.10 : 0.05) * this.mix.escher) / (1 + far * far * 0.35);
    this.burst({ frequency: 380 + 160 * Math.random(), q: 0.7, duration: 0.10, level, wet: this.hall }), this.burst({ frequency: 1900 + 700 * Math.random(), q: 1, duration: 0.05, level: level * 0.35, delay: 0.03 });
  }

  step(place, underfoot) {
    if (!this.context) return;
    const vary = 0.85 + Math.random() * 0.3;
    if (place === 'saloon') return this.boot(underfoot);
    if (underfoot === 'concrete') {
      this.burst({ frequency: 1050 * vary, q: 1.1, duration: 0.045, level: 0.13, wet: this.deep });
      return this.tone({ from: 118 * vary, to: 76, duration: 0.08, level: 0.13, wet: this.deep });
    }
    if (underfoot === 'water') {
      this.burst({ frequency: 760 * vary, q: 0.6, duration: 0.22, level: 0.13, wet: this.hall });
      for (let k = 0; k < 4; k++) this.burst({ frequency: (1400 + 1600 * Math.random()) * vary, q: 1.6, duration: 0.06, level: 0.05 * Math.random(), delay: 0.03 + 0.05 * k });
      return;
    }
    if (underfoot === 'rock') {
      this.burst({ frequency: 1700 * vary, q: 0.8, duration: 0.10, level: 0.10 });
      return this.burst({ frequency: 480 * vary, q: 0.8, duration: 0.07, level: 0.16 });
    }
    if (underfoot === 'stone') {
      this.burst({ frequency: 1250 * vary, q: 1.2, duration: 0.05, level: 0.15, wet: this.hall });
      return this.tone({ from: 130 * vary, to: 82, duration: 0.07, level: 0.12, wet: this.hall });
    }
    if (underfoot === 'pebbles') {
      for (let k = 0; k < 6; k++) this.burst({ frequency: (1500 + 1700 * Math.random()) * vary, q: 2.2, duration: 0.035, level: 0.10 * Math.random() + 0.03, delay: k * 0.018 + 0.012 * Math.random() });
      return this.burst({ frequency: 620 * vary, q: 0.6, duration: 0.14, level: 0.12 });
    }
    if (underfoot === 'bridge') {
      for (let k = 0; k < 2; k++) this.tone({ from: (150 + 90 * Math.random()) * vary, to: 120 * vary, duration: 0.13, level: 0.007, type: 'sawtooth', delay: 0.05 + 0.1 * k, attack: 0.03 });
      this.burst({ frequency: 760 * vary, q: 2.2, duration: 0.05, level: 0.14 });
      return this.tone({ from: 165 * vary, to: 105, duration: 0.09, level: 0.13 });
    }
    if (underfoot === 'grating') {
      this.tone({ from: 410 * vary, to: 330 * vary, duration: 0.16, level: 0.035, type: 'triangle', wet: this.deep });
      this.tone({ from: 1130 * vary, to: 1080 * vary, duration: 0.11, level: 0.014, wet: this.deep });
      return this.burst({ frequency: 1500 * vary, q: 1.6, duration: 0.05, level: 0.14, wet: this.deep });
    }
    if (underfoot === 'puddle') {
      this.burst({ frequency: 900 * vary, q: 0.8, duration: 0.24, level: 0.13, wet: this.hall });
      for (let k = 0; k < 3; k++) this.tone({ from: 420 + 500 * Math.random(), to: 1100 + 500 * Math.random(), duration: 0.06, level: 0.03, delay: 0.05 + 0.06 * k, wet: this.hall });
      return undefined;
    }
    if (underfoot === 'carpet') return this.burst({ frequency: 170 * vary, duration: 0.10, level: 0.26, type: 'lowpass' });
    if (underfoot === 'glass') {
      this.burst({ frequency: 2100 * vary, q: 2.4, duration: 0.03, level: 0.06 });
      return this.tone({ from: 210 * vary, to: 150, duration: 0.08, level: 0.10 });
    }
    if (underfoot === 'ash') {
      this.burst({ frequency: 2600 * vary, q: 0.5, duration: 0.20, level: 0.032 });
      return this.burst({ frequency: 390 * vary, q: 0.5, duration: 0.16, level: 0.17 });
    }
    if (underfoot === 'dirt') return this.burst({ frequency: 980 * vary, q: 0.5, duration: 0.13, level: 0.13 });
    if (place === 'corridor') return this.burst({ frequency: 190 * vary, duration: 0.11, level: 0.34, type: 'lowpass' });
    if (place === 'villa' && underfoot === 'sand') {
      this.burst({ frequency: 2300 * vary, q: 0.6, duration: 0.16, level: 0.07 });
      return this.burst({ frequency: 480 * vary, q: 0.7, duration: 0.13, level: 0.2 });
    }
    if (underfoot === 'tatami') return this.burst({ frequency: 340 * vary, q: 0.6, duration: 0.12, level: 0.15 });
    if (underfoot === 'grass') {
      this.burst({ frequency: 3100 * vary, q: 0.5, duration: 0.17, level: 0.028 });
      return this.burst({ frequency: 520 * vary, q: 0.5, duration: 0.12, level: 0.10 });
    }
    if (underfoot === 'moss') return this.burst({ frequency: 620 * vary, q: 0.5, duration: 0.14, level: 0.12 });
    if (place === 'space') {
      this.burst({ frequency: 900 * vary, q: 3, duration: 0.05, level: 0.12, wet: this.hall });
      return this.tone({ from: 150 * vary, to: 80, duration: 0.09, level: 0.16, wet: this.hall });
    }
    this.burst({ frequency: 520 * vary, q: 1.6, duration: 0.07, level: 0.26, wet: this.hall });
    return this.tone({ from: 112 * vary, to: 70, duration: 0.1, level: 0.18 });
  }

  /** A shoulder against a padded hull. */
  bump(force) {
    if (!this.context) return;
    const vary = 0.9 + Math.random() * 0.2;
    this.burst({ frequency: 260 * vary, duration: 0.12, level: 0.22 * force, type: 'lowpass', wet: this.hall });
    this.tone({ from: 96 * vary, to: 58, duration: 0.16, level: 0.2 * force, wet: this.hall });
  }

  /** Boots with spurs on, over boards or out in the dust. */
  boot(underfoot) {
    const vary = 0.85 + Math.random() * 0.3;
    for (const pitch of [3950, 5480]) this.tone({ from: pitch * vary, duration: 0.09, level: 0.0035 * Math.random(), delay: 0.03 + 0.03 * Math.random(), attack: 0.001 });
    if (underfoot === 'dirt') {
      this.burst({ frequency: 1700 * vary, q: 0.5, duration: 0.11, level: 0.055 });
      return this.burst({ frequency: 260 * vary, q: 0.6, duration: 0.12, level: 0.3, type: 'lowpass' });
    }
    this.burst({ frequency: 620 * vary, q: 1.6, duration: 0.06, level: 0.24, wet: this.hall });
    this.burst({ frequency: 430 * vary, q: 1.4, duration: 0.06, level: 0.12, delay: 0.07, wet: this.hall });
    return this.tone({ from: 104 * vary, to: 64, duration: 0.12, level: 0.2 });
  }

  /** One string group of a bar-room upright: its strings no longer agree. */
  hammer(note, held, loud, delay) {
    if (!this.context || this.mix.saloon < 0.03) return;
    const pitch = 440 * 2 ** ((note - 69) / 12), level = 0.05 * loud * this.mix.saloon * (0.9 + 0.2 * Math.random()), duration = Math.min(held + 0.35, 1.8);
    this.tone({ from: pitch * 0.9955, duration, level, type: 'triangle', delay, wet: this.hall, attack: 0.002 });
    this.tone({ from: pitch * 1.0045, duration: duration * 0.9, level: level * 0.8, type: 'triangle', delay, attack: 0.002 });
    this.tone({ from: pitch * 2.004, duration: duration * 0.5, level: level * 0.42, delay, attack: 0.001 });
    this.tone({ from: pitch * 4.03, duration: duration * 0.22, level: level * 0.2, delay, attack: 0.001 });
    this.burst({ frequency: 2400, q: 1.2, duration: 0.018, level: level * 0.9, delay });
  }

  /** A silk string plucked with a bare finger, leaning into its note. */
  pluck(note, loud, delay) {
    if (!this.context || this.mix.hanok < 0.03) return;
    const pitch = 261.63 * 2 ** (note / 12), level = 0.085 * loud * this.mix.hanok * (0.9 + 0.2 * Math.random());
    this.tone({ from: pitch * 1.012, to: pitch, duration: 2.1, level, type: 'triangle', delay, wet: this.hall, attack: 0.003 });
    this.tone({ from: pitch * 2.01, to: pitch * 2, duration: 1.1, level: level * 0.34, delay, wet: this.deep, attack: 0.002 });
    this.tone({ from: pitch * 3.02, to: pitch * 3, duration: 0.55, level: level * 0.2, delay, attack: 0.002 });
    this.burst({ frequency: 1300, q: 1.4, duration: 0.022, level: level * 1.1, delay });
  }

  autumnCricket() {
    if (this.mix.hanok < 0.05) return;
    const pitch = 4150 + Math.random() * 500, level = 0.0028 * Math.random() * this.mix.hanok;
    for (let k = 0; k < 9; k++) this.tone({ from: pitch, duration: 0.032, level, delay: k * 0.052, output: null, wet: this.deep });
  }

  hearthCrackle() {
    if (this.mix.hanok < 0.05) return;
    this.burst({ frequency: 1500 + Math.random() * 3200, q: 2, duration: 0.014, level: 0.055 * Math.random() ** 3 * this.mix.hanok });
  }

  batwing() {
    if (!this.context || this.mix.saloon < 0.05) return;
    for (let k = 0; k < 9; k++) this.tone({ from: 520 + 34 * k + 30 * Math.random(), to: 560 + 34 * k, duration: 0.035, level: 0.009, type: 'sawtooth', delay: 0.028 * k, output: null, wet: this.hall });
    [0.55, 0.95, 1.4].forEach((delay, k) => this.burst({ frequency: 300 + 60 * k, q: 1.2, duration: 0.08, level: 0.16 / (k + 1), delay, wet: this.hall }));
  }

  signCreak() {
    if (this.mix.saloon < 0.05) return;
    const pitch = 640 + Math.random() * 160;
    for (let k = 0; k < 6; k++) this.tone({ from: pitch * (1 + 0.04 * k), to: pitch * (1.03 + 0.04 * k), duration: 0.05, level: 0.0035 * this.mix.saloon, type: 'sawtooth', delay: k * 0.045, output: null, wet: this.deep });
  }

  /** Air through a horse's loose lips. */
  snort(near) {
    if (!this.context || this.mix.saloon < 0.05) return;
    const level = near * this.mix.saloon;
    for (let k = 0; k < 11; k++) this.burst({ frequency: 520 + 40 * Math.random(), q: 0.7, duration: 0.05, level: 0.24 * level * Math.sin((Math.PI * (k + 1)) / 12), delay: 0.042 * k });
    this.burst({ frequency: 1500, q: 0.6, duration: 0.5, level: 0.05 * level });
  }

  /** Two axles over a gap in the rails, then the two at the other end of the wagon. */
  joint(dark) {
    if (!this.context || this.mix.train < 0.05) return;
    const loud = this.mix.train * (1 + 0.7 * dark);
    for (const [delay, level] of [[0, 1], [0.105, 0.8], [0.34, 0.45], [0.445, 0.36]]) {
      this.tone({ from: 84, to: 46, duration: 0.09, level: 0.12 * level * loud, delay });
      this.burst({ frequency: 520 + Math.random() * 160, q: 1.4, duration: 0.05, level: 0.16 * level * loud, delay, wet: dark > 0.5 ? this.deep : this.hall });
    }
  }

  horn() {
    if (!this.context || this.mix.train < 0.05) return;
    for (const [delay, duration] of [[0, 1.7], [2.3, 1.7], [4.6, 0.5], [5.6, 2.6]]) {
      for (const pitch of [277, 330, 415, 494]) this.tone({ from: pitch * 0.985, to: pitch, duration, level: 0.013 * this.mix.train, type: 'triangle', delay, output: null, wet: this.deep, attack: 0.12 });
      this.burst({ frequency: 1900, q: 0.8, duration: duration * 0.9, level: 0.006 * this.mix.train, delay, wet: this.deep });
    }
  }

  unlock() {
    if (!this.context) return;
    this.tone({ from: 1760, duration: 0.09, level: 0.05 });
    this.tone({ from: 2350, duration: 0.12, level: 0.05, delay: 0.1 });
    this.burst({ frequency: 2100, q: 4, duration: 0.04, level: 0.5, delay: 0.2, wet: this.hall });
    this.burst({ frequency: 380, q: 1.5, duration: 0.5, level: 0.1, delay: 0.25 });
  }

  locked() {
    if (!this.context) return;
    this.tone({ from: 320, duration: 0.12, level: 0.05, type: 'square' });
    this.tone({ from: 320, duration: 0.12, level: 0.05, type: 'square', delay: 0.18 });
    for (const delay of [0.05, 0.13, 0.2]) this.burst({ frequency: 1300, q: 5, duration: 0.035, level: 0.4, delay, wet: this.hall });
  }

  /** A push bar going in, and the latch letting go. */
  crashBar() {
    if (!this.context) return;
    this.burst({ frequency: 900, q: 1.4, duration: 0.05, level: 0.4, wet: this.hall });
    this.burst({ frequency: 2300, q: 3, duration: 0.03, level: 0.22, delay: 0.06, wet: this.hall });
    this.tone({ from: 160, to: 95, duration: 0.12, level: 0.12, delay: 0.02 });
  }

  /** A heavy door meeting its frame at the foot of a concrete shaft. */
  slam() {
    if (!this.context) return;
    this.tone({ from: 92, to: 46, duration: 0.28, level: 0.3, wet: this.deep });
    this.burst({ frequency: 420, q: 0.8, duration: 0.12, level: 0.34, wet: this.deep });
    this.burst({ frequency: 1900, q: 3, duration: 0.03, level: 0.2, delay: 0.02, wet: this.hall });
  }

  button() {
    if (!this.context) return;
    this.burst({ frequency: 2600, q: 3, duration: 0.025, level: 0.22 });
    this.tone({ from: 1180, duration: 0.07, level: 0.03 });
  }

  ding() {
    if (!this.context) return;
    for (const [pitch, delay] of [[1318, 0], [1046, 0.32]]) for (const [partial, share] of [[1, 1], [2.76, 0.18]]) this.tone({ from: pitch * partial, duration: 1.1 / partial, level: 0.075 * share, delay, wet: this.hall });
  }

  liftDoors() {
    if (!this.context) return;
    for (let k = 0; k < 9; k++) this.burst({ frequency: 420 + 70 * Math.random(), q: 0.8, duration: 0.24, level: 0.07 * Math.sin((Math.PI * (k + 1)) / 10), delay: k * 0.12 });
  }

  liftShut() {
    if (!this.context) return;
    this.tone({ from: 96, to: 58, duration: 0.14, level: 0.2 });
    this.burst({ frequency: 700, q: 1.4, duration: 0.06, level: 0.16, wet: this.hall });
  }

  liftStart() {
    if (!this.context) return;
    this.tone({ from: 52, to: 74, duration: 0.7, level: 0.06, attack: 0.2 });
  }

  /** Waxed wood running in a wooden groove. */
  screenSlide() {
    if (!this.context) return;
    for (let k = 0; k < 7; k++) this.burst({ frequency: 520 + 60 * Math.random(), q: 1.1, duration: 0.2, level: 0.10 * (1 - k * 0.1), delay: k * 0.11 });
  }

  screenShut() {
    if (!this.context) return;
    this.tone({ from: 210, to: 130, duration: 0.09, level: 0.2 });
    this.burst({ frequency: 900, q: 2, duration: 0.04, level: 0.3 });
  }

  /** A light paper door turning on its iron pins. */
  porchDoor() {
    if (!this.context) return;
    this.burst({ frequency: 1700, q: 5, duration: 0.03, level: 0.22 });
    for (let k = 0; k < 4; k++) this.tone({ from: 240 + 40 * Math.random(), to: 190, duration: 0.09, level: 0.012, type: 'sawtooth', delay: 0.12 + k * (0.13 + 0.05 * Math.random()) });
    this.burst({ frequency: 420, q: 0.9, duration: 0.5, level: 0.05, delay: 0.1 });
  }

  latch() {
    if (!this.context) return;
    this.tone({ from: 95, to: 48, duration: 0.22, level: 0.5 });
    this.burst({ frequency: 1500, q: 3, duration: 0.05, level: 0.55, wet: this.hall });
  }

  bubbles() {
    if (this.mix.ocean < 0.05) return;
    const count = 3 + Math.floor(Math.random() * 7);
    for (let k = 0; k < count; k++) {
      const pitch = 260 + Math.random() * 620;
      this.tone({ from: pitch, to: pitch * 1.9, duration: 0.07 + Math.random() * 0.07, level: 0.026 * this.mix.ocean, delay: k * (0.06 + Math.random() * 0.09), wet: this.deep });
    }
  }

  creak() {
    if (this.mix.ocean < 0.05) return;
    this.tone({ from: 74 + Math.random() * 40, to: 52, duration: 1.3, level: 0.02 * this.mix.ocean, type: 'sawtooth', output: null, wet: this.deep, attack: 0.4 });
  }

  beep() {
    if (this.mix.space < 0.05) return;
    const pitch = [880, 1175, 1320, 1760][Math.floor(Math.random() * 4)];
    for (let k = 0; k < 1 + Math.floor(Math.random() * 3); k++) this.tone({ from: pitch, duration: 0.07, level: 0.011 * this.mix.space, delay: k * 0.13, wet: this.hall });
  }

  drip() {
    if (this.mix.treehouse < 0.05) return;
    const pitch = 700 + Math.random() * 1900;
    this.tone({ from: pitch, to: pitch * 1.5, duration: 0.035, level: (0.004 + 0.012 * Math.random() ** 3) * this.mix.treehouse });
    if (Math.random() < 0.3) this.burst({ frequency: 1800 + Math.random() * 2500, q: 3, duration: 0.03, level: 0.05 * this.mix.treehouse });
  }

  songbird() {
    if (this.mix.mouse < 0.05) return;
    const pitch = 2500 + Math.random() * 1500;
    for (let k = 0; k < 2 + Math.floor(Math.random() * 5); k++) {
      const from = pitch * (0.85 + Math.random() * 0.4);
      this.tone({ from, to: from * (Math.random() < 0.5 ? 1.25 : 0.8), duration: 0.09 + Math.random() * 0.1, level: 0.006 * this.mix.mouse, delay: k * 0.15, output: null, wet: this.hall, attack: 0.02 });
    }
  }

  gull() {
    if (this.mix.villa < 0.05 || Math.random() < this.evening) return;
    const pitch = 1050 + Math.random() * 350;
    for (let k = 0; k < 2 + Math.floor(Math.random() * 4); k++) {
      this.tone({ from: pitch * 1.35, to: pitch * 0.8, duration: 0.34, level: 0.007 * this.mix.villa, type: 'sawtooth', delay: k * 0.4, output: null, wet: this.deep, attack: 0.05 });
      this.tone({ from: pitch * 1.3, to: pitch * 0.85, duration: 0.3, level: 0.004 * this.mix.villa, type: 'triangle', delay: k * 0.4, attack: 0.05 });
    }
  }

  nightInsects() {
    if (this.mix.villa < 0.05 || this.evening < 0.7) return;
    const pitch = 4300 + Math.random() * 500;
    for (let k = 0; k < 6; k++) this.tone({ from: pitch, duration: 0.03, level: 0.0022 * this.mix.villa * this.evening, delay: k * 0.045, attack: 0.008 });
  }

  crackle() {
    if (this.mix.cabin < 0.05) return;
    const loud = Math.random() ** 5;
    this.burst({ frequency: 900 + Math.random() * 3200, q: 1.5 + Math.random() * 4, duration: 0.012 + 0.05 * loud, level: (0.05 + 0.6 * loud) * this.mix.cabin, wet: loud > 0.3 ? this.hall : null });
    if (loud > 0.45) this.tone({ from: 240, to: 90, duration: 0.06, level: 0.05 * this.mix.cabin });
  }

  /** A music box somewhere in the room, one carol after another. */
  playCarols() {
    const { beat, notes } = CAROLS[this.carol++ % CAROLS.length];
    let k = 0;
    const pluck = () => {
      if (k === notes.length) return setTimeout(() => this.playCarols(), 9000);
      const [note, beats] = notes[k++];
      if (this.mix.cabin > 0.02) {
        const pitch = 1046.5 * 2 ** (note / 12), level = 0.013 * this.mix.cabin * (0.85 + 0.3 * Math.random());
        this.tone({ from: pitch, duration: 1.7, level, wet: this.hall, attack: 0.002 });
        this.tone({ from: pitch * 3.01, duration: 0.45, level: level * 0.22, attack: 0.001 });
        if (beats >= 1.5) this.tone({ from: pitch / 2, duration: 2, level: level * 0.5, wet: this.hall, attack: 0.003, delay: 0.015 });
      }
      return setTimeout(pluck, beats * beat * 1000 * (0.985 + 0.03 * Math.random()));
    };
    setTimeout(pluck, 1500);
  }

  sleighBells() {
    if (!this.context || this.mix.cabin < 0.05) return;
    for (let k = 0; k < 38; k++) {
      const swell = Math.sin((Math.PI * (k + 0.5)) / 38);
      for (const pitch of [4100, 5230, 6350]) this.tone({ from: pitch * (0.98 + 0.04 * Math.random()), duration: 0.16, level: 0.0035 * swell * this.mix.cabin * (k % 2 ? 0.6 : 1), delay: k * 0.27 + Math.random() * 0.015, wet: this.deep, attack: 0.002 });
    }
  }

  /** A breath pushed through a ruined throat: buzzing cords, two vowel bands and air. */
  groan(near, body = 1) {
    if (!this.context || this.mix.hideout < 0.05) return;
    const { context } = this;
    const now = context.currentTime, length = 1.1 + Math.random() * 1.7, pitch = (58 + Math.random() * 34) * body;
    const level = near * this.mix.hideout;
    const out = context.createGain();
    out.gain.setValueAtTime(0.0001, now);
    out.gain.linearRampToValueAtTime(level, now + length * 0.3);
    out.gain.linearRampToValueAtTime(level * 0.55, now + length * 0.6);
    out.gain.exponentialRampToValueAtTime(0.0001, now + length);
    const muffle = context.createBiquadFilter();
    muffle.type = 'lowpass';
    muffle.frequency.value = 420 + 1500 * near;
    out.connect(muffle).connect(this.master);
    muffle.connect(this.hall);
    const cords = context.createOscillator();
    cords.type = 'sawtooth';
    cords.frequency.setValueAtTime(pitch * 0.85, now);
    cords.frequency.linearRampToValueAtTime(pitch * (1.1 + Math.random() * 0.35), now + length * 0.35);
    cords.frequency.linearRampToValueAtTime(pitch * 0.68, now + length);
    const flutter = context.createGain();
    flutter.gain.value = 0.6;
    this.shiver(flutter.gain, 17 + Math.random() * 13, 0.4, now + length);
    cords.connect(flutter);
    const air = context.createBufferSource();
    air.buffer = this.noise;
    air.loop = true;
    for (const [from, to, q, voiced, breath] of [[520, 380, 5, 0.34, 0.12], [980, 760, 7, 0.16, 0.1], [2350, 2100, 6, 0.025, 0.05]]) {
      const band = context.createBiquadFilter();
      band.type = 'bandpass';
      band.Q.value = q;
      band.frequency.setValueAtTime(from * body, now);
      band.frequency.linearRampToValueAtTime(to * body, now + length);
      const a = context.createGain(), b = context.createGain();
      a.gain.value = voiced;
      b.gain.value = breath;
      flutter.connect(a).connect(band);
      air.connect(b).connect(band);
      band.connect(out);
    }
    cords.start(now), air.start(now, Math.random() * 4);
    cords.stop(now + length + 0.05), air.stop(now + length + 0.05);
  }

  shiver(parameter, rate, depth, until) {
    const oscillator = this.context.createOscillator();
    oscillator.frequency.value = rate;
    const gain = this.context.createGain();
    gain.gain.value = depth;
    oscillator.connect(gain).connect(parameter);
    oscillator.start();
    oscillator.stop(until);
  }

  /** A fist on the boards, and the nails answering. */
  bang(near) {
    if (!this.context || this.mix.hideout < 0.05) return;
    const level = near * this.mix.hideout;
    this.tone({ from: 92 + Math.random() * 20, to: 42, duration: 0.2, level: 0.75 * level, wet: this.hall });
    this.burst({ frequency: 330, q: 0.9, duration: 0.12, level: 0.8 * level, wet: this.hall });
    for (const delay of [0.03, 0.07, 0.12]) this.burst({ frequency: 1100 + Math.random() * 900, q: 4, duration: 0.04, level: 0.16 * level * Math.random(), delay });
  }

  /** Nails down the outside of a plank. */
  scratch(near) {
    if (!this.context || this.mix.hideout < 0.05) return;
    const level = near * this.mix.hideout * (0.5 + 0.5 * Math.random());
    this.burst({ frequency: 240, q: 1, duration: 0.07, level: 0.2 * level });
    for (let k = 0; k < 5; k++) this.burst({ frequency: 1500 + Math.random() * 1400, q: 5, duration: 0.05 + Math.random() * 0.07, level: 0.05 * level * Math.random(), delay: 0.08 + k * (0.07 + Math.random() * 0.05), wet: this.hall });
  }

  /** Someone was still listening on channel nine. */
  radio() {
    if (this.mix.hideout < 0.05) return;
    const level = this.mix.hideout;
    for (let k = 0; k < 1 + Math.floor(Math.random() * 5); k++) this.burst({ frequency: 1500 + Math.random() * 2200, q: 2.5, duration: 0.02 + Math.random() * 0.12, level: 0.02 * level * Math.random(), delay: Math.random() * 0.7 });
    if (Math.random() < 0.06) for (let k = 0; k < 4; k++) this.tone({ from: [523, 440, 349, 392][k] * (0.99 + Math.random() * 0.02), duration: 0.5, level: 0.0035 * level, type: 'triangle', delay: k * 0.46, attack: 0.05 });
  }

  settle() {
    if (this.mix.hideout < 0.05) return;
    const pitch = 130 + Math.random() * 130;
    for (let k = 0; k < 4 + Math.floor(Math.random() * 5); k++) this.tone({ from: pitch * (1 + k * 0.05), to: pitch * (1.1 + k * 0.05), duration: 0.05, level: 0.02 * this.mix.hideout, type: 'sawtooth', delay: k * (0.045 + Math.random() * 0.03), output: null, wet: this.hall });
    if (Math.random() < 0.5) this.burst({ frequency: 2600, q: 0.8, duration: 0.5, level: 0.012 * this.mix.hideout, delay: 0.3 });
  }

  farCry() {
    if (this.mix.hideout < 0.05) return;
    const pitch = 420 + Math.random() * 160;
    this.tone({ from: pitch * 0.8, to: pitch * 1.25, duration: 0.9, level: 0.011 * this.mix.hideout, type: 'sawtooth', output: null, wet: this.deep, attack: 0.35 });
    this.tone({ from: pitch * 1.25, to: pitch * 0.55, duration: 1.5, level: 0.012 * this.mix.hideout, type: 'sawtooth', output: null, wet: this.deep, delay: 0.75, attack: 0.1 });
  }

  /** `near` runs from 0 to 1 with distance from the clock. */
  tick(near, tock, room = 'mouse') {
    if (!this.context || this.mix[room] < 0.05) return;
    const level = this.mix[room] * near;
    this.burst({ frequency: tock ? 2300 : 2900, q: 7, duration: 0.03, level: 0.5 * level, wet: this.hall });
    this.tone({ from: tock ? 640 : 820, duration: 0.035, level: 0.035 * level });
  }

  /** The cauldron at a slow boil over its fire. */
  simmer() {
    if (this.mix.wizard < 0.05) return;
    const pitch = 90 + Math.random() * 190;
    this.tone({ from: pitch, to: pitch * 2.1, duration: 0.05 + Math.random() * 0.06, level: (0.012 + 0.03 * Math.random() ** 3) * this.mix.wizard, wet: this.hall, attack: 0.01 });
    if (Math.random() < 0.3) this.burst({ frequency: 1400 + Math.random() * 2600, q: 3, duration: 0.02, level: 0.09 * Math.random() * this.mix.wizard });
  }

  /** The long clear note and quick turn of a Japanese bush warbler. */
  bushWarbler() {
    if (this.mix.ryokan < 0.05) return;
    const level = (0.006 + 0.008 * Math.random()) * this.mix.ryokan, pitch = 1750 + Math.random() * 250;
    const note = (from, to, delay, duration, loud = 1) => this.tone({ from, to, delay, duration, level: level * loud, wet: this.deep, attack: duration * 0.45 });
    note(pitch, pitch * 1.01, 0, 1.25);
    note(pitch * 1.9, pitch * 1.45, 1.12, 0.16, 1.1), note(pitch * 1.3, pitch * 2.1, 1.27, 0.14, 1.1), note(pitch * 2.0, pitch * 1.35, 1.42, 0.24);
  }

  gardenBird() {
    if (this.mix.ryokan < 0.05) return;
    const pitch = 3400 + Math.random() * 1700;
    for (let k = 0; k < 1 + Math.floor(Math.random() * 4); k++) this.tone({ from: pitch, to: pitch * (0.75 + 0.5 * Math.random()), duration: 0.08, level: 0.0035 * this.mix.ryokan, delay: k * 0.17, output: null, wet: this.deep, attack: 0.02 });
  }

  trickle() {
    if (this.mix.ryokan < 0.05) return;
    const pitch = 500 + Math.random() * 1300;
    this.tone({ from: pitch, to: pitch * 1.6, duration: 0.05, level: 0.006 * Math.random() ** 2 * this.mix.ryokan });
  }

  /** Bamboo knocking on stone. */
  tock(near) {
    if (!this.context || this.mix.ryokan < 0.05) return;
    const level = near * this.mix.ryokan;
    this.tone({ from: 415, to: 372, duration: 0.17, level: 0.13 * level, wet: this.hall, attack: 0.002 });
    this.tone({ from: 1130, to: 990, duration: 0.05, level: 0.05 * level, attack: 0.001 });
    this.burst({ frequency: 1500, q: 2.5, duration: 0.03, level: 0.4 * level, wet: this.hall });
  }

  windBell(near) {
    if (!this.context || this.mix.ryokan < 0.05) return;
    const pitch = 2640 * (0.995 + 0.01 * Math.random()), level = near * this.mix.ryokan;
    for (const [ratio, loud, long] of [[1, 0.011, 2.6], [2.73, 0.005, 1.3], [5.1, 0.002, 0.5]]) this.tone({ from: pitch * ratio, duration: long, level: loud * level, wet: this.deep, attack: 0.002 });
  }

  chime() {
    if (this.mix.wizard < 0.05) return;
    const scale = [587, 659, 880, 988, 1175, 1319];
    let note = Math.floor(Math.random() * 3);
    for (let k = 0; k < 2 + Math.floor(Math.random() * 4); k++) {
      this.tone({ from: scale[note], duration: 2.6, level: 0.0055 * this.mix.wizard, delay: k * 0.24, wet: this.deep, attack: 0.004 });
      this.tone({ from: scale[note] * 2.76, duration: 0.7, level: 0.0014 * this.mix.wizard, delay: k * 0.24, wet: this.deep });
      note = Math.min(note + 1 + Math.floor(Math.random() * 2), scale.length - 1);
    }
  }

  flutter(near) {
    if (!this.context || this.mix.wizard < 0.05) return;
    this.burst({ frequency: 900 + Math.random() * 500, q: 0.7, duration: 0.09, level: 0.05 * near * this.mix.wizard, wet: this.hall });
  }

  wingbeat(near) {
    if (!this.context || this.mix.wizard < 0.05) return;
    this.burst({ frequency: 130, q: 0.6, type: 'lowpass', duration: 0.5, level: (0.05 + 0.75 * near) * this.mix.wizard, wet: this.deep });
  }

  dragonRoar() {
    if (!this.context || this.mix.wizard < 0.05) return;
    for (const [from, to, level] of [[74, 41, 0.05], [111, 58, 0.032], [163, 92, 0.018]]) this.tone({ from, to, duration: 2.6, level: level * this.mix.wizard, type: 'sawtooth', output: null, wet: this.deep, attack: 0.35 });
    this.burst({ frequency: 420, q: 0.7, duration: 2.8, level: 0.09 * this.mix.wizard, delay: 0.5, wet: this.deep });
  }

  /** Low noise chopped about twenty-five times a second. */
  purrMotor() {
    const { context } = this;
    const throat = context.createGain();
    throat.gain.value = 0;
    throat.connect(this.master);
    const chop = context.createGain();
    chop.gain.value = 0.5;
    chop.connect(throat);
    this.wobble(chop.gain, 24.5, 0.5);
    const breath = context.createGain();
    breath.gain.value = 0.75;
    breath.connect(chop);
    this.wobble(breath.gain, 0.42, 0.25);
    this.hiss(breath, 'lowpass', 210, 1.5);
    this.hiss(breath, 'bandpass', 620, 0.16);
    return throat;
  }

  sniff() {
    if (!this.context || this.mix.mouse < 0.05) return;
    for (const delay of [0.9, 1.2, 1.46, 3.1, 3.38]) this.burst({ frequency: 1500 + Math.random() * 500, q: 0.9, duration: 0.15, level: 0.13 * this.mix.mouse, delay });
  }

  /** The knife switch by the hideaway's door. */
  knifeSwitch(on) {
    if (!this.context) return;
    this.burst({ frequency: on ? 2600 : 2100, q: 4, duration: 0.025, level: 0.4 });
    this.burst({ frequency: 900, q: 3, duration: 0.05, level: 0.3, delay: 0.035 });
    this.tone({ from: 210, to: 130, duration: 0.06, level: 0.16, delay: 0.03 });
  }

  /** Cane blinds running up or down on their cords. */
  rattle(duration) {
    if (!this.context) return;
    for (let t = 0; t < duration; t += 0.028 + 0.02 * Math.random()) this.burst({ frequency: 1700 + 1500 * Math.random(), q: 3.5, duration: 0.02, level: (0.02 + 0.05 * Math.random()) * Math.sin((Math.PI * (t + 0.1)) / (duration + 0.2)), delay: t });
    this.burst({ frequency: 520, q: 1.2, duration: 0.09, level: 0.14, delay: duration });
  }

  /** The shower tap in the treehouse bathroom, stiff in its thread. */
  squeak() {
    if (!this.context) return;
    this.tone({ from: 760, to: 1180, duration: 0.09, level: 0.022, type: 'triangle', attack: 0.02 });
    this.tone({ from: 900, to: 1420, duration: 0.10, level: 0.020, type: 'triangle', delay: 0.13, attack: 0.02 });
    this.burst({ frequency: 700, q: 2, duration: 0.05, level: 0.10, delay: 0.24 });
  }

  /** A chain pulled, and a cistern emptying down a tall pipe and slowly filling again. */
  flush() {
    if (!this.context) return;
    for (const [delay, level] of [[0, 0.16], [0.07, 0.10], [0.42, 0.12]]) this.burst({ frequency: 1900, q: 5, duration: 0.03, level, delay });
    this.tone({ from: 190, to: 95, duration: 0.10, level: 0.16, delay: 0.08 });
    this.surge({ from: 900, to: 240, rise: 0.35, length: 3.4, level: 0.55, delay: 0.14 });
    this.surge({ from: 2600, to: 800, rise: 0.5, length: 3.0, level: 0.16, delay: 0.2, type: 'bandpass' });
    for (let k = 0; k < 9; k++) this.tone({ from: 150 + 90 * Math.random(), to: 320 + 160 * Math.random(), duration: 0.09, level: 0.05 * (1 - k / 10), delay: 2.7 + 0.13 * k + 0.05 * Math.random() });
    this.surge({ from: 3400, to: 2900, rise: 1.2, length: 9, level: 0.025, delay: 3.2, type: 'bandpass' });
  }

  frog() {
    if (this.mix.treehouse < 0.05) return;
    const pitch = [520, 690, 1150, 1480][Math.floor(Math.random() * 4)];
    const level = (0.006 + Math.random() * 0.012) * this.mix.treehouse;
    for (let k = 0; k < 2 + Math.floor(Math.random() * 5); k++) this.tone({ from: pitch, to: pitch * 1.22, duration: 0.085, level, delay: k * 0.17, wet: this.hall, attack: 0.02 });
  }

  cricket() {
    if (this.mix.treehouse < 0.05) return;
    const pitch = 3900 + Math.random() * 900;
    for (let k = 0; k < 14; k++) this.tone({ from: pitch, duration: 0.028, level: 0.0035 * this.mix.treehouse, delay: k * 0.052, attack: 0.008 });
  }

  squawk() {
    if (this.mix.treehouse < 0.05) return;
    for (let k = 0; k < 2 + Math.floor(Math.random() * 3); k++) {
      const pitch = 620 + Math.random() * 260;
      this.tone({ from: pitch * 1.25, to: pitch * 0.72, duration: 0.3, level: 0.014 * this.mix.treehouse, type: 'sawtooth', delay: k * 0.42, output: null, wet: this.deep, attack: 0.03 });
      this.burst({ frequency: pitch * 3.1, q: 2, duration: 0.26, level: 0.02 * this.mix.treehouse, delay: k * 0.42, wet: this.hall });
    }
  }

  /** `near` runs from 0 (a rumble well after the flash) to 1 (a crack almost on top of it). */
  thunder(near, room = 'treehouse', open = 1) {
    if (!this.context || this.mix[room] < 0.03) return;
    if (room === 'lighthouse' && this.tapes['thunder-1']) return this.roll(`thunder-${1 + Math.floor(Math.random() * 4)}`, { level: (0.35 + 0.75 * near) * this.mix[room] * (0.45 + 0.55 * open), delay: 0.5 + (1 - near) * 3.2, cutoff: (500 + 9000 * near * near) * (0.12 + 0.88 * open), rate: 0.9 + 0.15 * Math.random(), wet: this.deep });
    const { context } = this;
    const now = context.currentTime + 0.5 + (1 - near) * 3.2;
    const length = 5 + (1 - near) * 3;
    const source = context.createBufferSource();
    source.buffer = this.noise;
    source.loop = true;
    const filter = context.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(130 + near * 900 * open, now);
    filter.frequency.exponentialRampToValueAtTime(58, now + length);
    const gain = context.createGain();
    gain.gain.setValueAtTime(0.0001, now);
    const loudness = (0.5 + near * 1.1) * this.mix[room] * (0.45 + 0.55 * open);
    for (let k = 0; k < 9; k++) gain.gain.linearRampToValueAtTime(loudness * (0.35 + 0.65 * Math.random()) * (1 - k / 10), now + 0.04 + (k * length) / 11);
    gain.gain.linearRampToValueAtTime(0.0001, now + length);
    source.connect(filter).connect(gain).connect(this.master);
    gain.connect(this.deep);
    source.start(now, Math.random() * 5);
    source.stop(now + length + 0.1);
    if (near > 0.6) this.burst({ frequency: 1700, q: 0.6, duration: 0.45, level: 0.5 * near * open * this.mix[room], delay: now - context.currentTime, wet: this.deep });
  }

  /** Takes in recordings, ready for `roll` and `loop`. */
  async thread(files) {
    const decoder = new OfflineAudioContext(2, 1, 48000);
    await Promise.all(Object.entries(files).map(async ([name, file]) => (this.tapes[name] = await decoder.decodeAudioData(file))));
  }

  /** Plays a recording once, dulled by whatever stands between. */
  roll(name, { level, rate = 1, delay = 0, cutoff = 18000, wet = null }) {
    if (!this.context || !this.tapes[name]) return;
    const { context } = this, source = context.createBufferSource(), wall = context.createBiquadFilter(), gain = context.createGain(), aside = context.createStereoPanner();
    source.buffer = this.tapes[name];
    source.playbackRate.value = rate;
    wall.type = 'lowpass';
    wall.frequency.value = cutoff;
    gain.gain.value = level;
    aside.pan.value = 0.7 * Math.random() - 0.35;
    source.connect(wall).connect(gain).connect(aside).connect(this.master);
    if (wet) gain.connect(wet);
    source.start(context.currentTime + delay);
  }

  /** Keeps a recording going round for good, faded across its join. */
  loop(name, into, level, cutoff = 18000) {
    const { context } = this, tape = this.tapes[name], blend = Math.round(1.5 * tape.sampleRate), length = tape.length - blend, joined = context.createBuffer(tape.numberOfChannels, length, tape.sampleRate);
    for (let channel = 0; channel < tape.numberOfChannels; channel++) {
      const from = tape.getChannelData(channel), to = joined.getChannelData(channel);
      for (let k = 0; k < length; k++) to[k] = k < blend ? from[k] * Math.sqrt(k / blend) + from[length + k] * Math.sqrt(1 - k / blend) : from[k];
    }
    const source = Object.assign(context.createBufferSource(), { buffer: joined, loop: true }), wall = context.createBiquadFilter(), gain = context.createGain();
    wall.type = 'lowpass';
    wall.frequency.value = cutoff;
    gain.gain.value = level;
    source.connect(wall).connect(gain).connect(into);
    source.start(0, Math.random() * 10);
  }

  /** The storm as it was recorded, once there is both a recording and somewhere to play it. */
  rollGale() {
    if (this.rolling || !this.gale || !this.tapes.sea || !this.tapes.wind) return;
    this.rolling = true;
    const { indoors, outdoors } = this.gale;
    this.loop('sea', outdoors, 0.85), this.loop('wind', outdoors, 0.55), this.loop('sea', indoors, 0.20, 380), this.loop('wind', indoors, 0.16, 700);
  }

  /** One wind heard two ways: through a yard of stone, and full in the face. */
  openGale() {
    const { context } = this, channel = (level) => { const gain = context.createGain(); gain.gain.value = level; gain.connect(this.beds.lighthouse); return gain; };
    this.gale = { indoors: channel(1), outdoors: channel(0) };
    const { indoors, outdoors } = this.gale;
    this.hiss(indoors, 'lowpass', 150, 0.62, 0.13), this.hiss(indoors, 'lowpass', 90, 0.8, 0.31), this.hiss(indoors, 'bandpass', 420, 0.026, 0.19), this.hiss(indoors, 'bandpass', 3600, 0.0035, 0.23);
    this.hiss(outdoors, 'lowpass', 260, 1.1, 0.17), this.hiss(outdoors, 'bandpass', 720, 0.34, 0.29), this.hiss(outdoors, 'bandpass', 1450, 0.12, 0.41), this.hiss(outdoors, 'highpass', 3200, 0.13, 0.11);
    for (const [pitch, level, rate] of [[540, 0.05, 0.23], [815, 0.028, 0.37], [310, 0.06, 0.16]]) {
      const source = context.createBufferSource(), throat = context.createBiquadFilter(), breath = context.createGain();
      Object.assign(source, { buffer: this.noise, loop: true });
      Object.assign(throat, { type: 'bandpass' });
      throat.frequency.value = pitch;
      throat.Q.value = 24;
      breath.gain.value = level;
      this.wobble(throat.frequency, rate, pitch * 0.22), this.wobble(throat.frequency, rate * 2.7, pitch * 0.07), this.wobble(breath.gain, rate * 1.3, level * 0.8);
      source.connect(throat).connect(breath);
      breath.connect(indoors), breath.connect(outdoors);
      source.start(0, Math.random() * 5);
    }
    this.every(0.05, 0.42, () => this.mix.lighthouse > 0.05 && Math.random() > this.exposed && this.burst({ frequency: 1200 + 2600 * Math.random(), q: 3, duration: 0.02, level: 0.11 * Math.random() * this.mix.lighthouse }));
  }

  /** Under the ground: a fan, a transformer and a drip. Over it: a wind with nothing to blow through. */
  openBunker() {
    const { context } = this, channel = () => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(this.beds.bunker); return gain; };
    this.bunker = { below: channel(), above: channel() };
    const { below, above } = this.bunker;
    this.hum(below, 50, 0.022), this.hum(below, 100, 0.012, 0.09), this.hum(below, 31, 0.045, 0.05);
    this.hiss(below, 'lowpass', 240, 0.11, 0.06), this.hiss(below, 'bandpass', 760, 0.016, 0.09);
    this.hiss(above, 'lowpass', 210, 0.55, 0.07), this.hiss(above, 'bandpass', 480, 0.10, 0.11), this.hiss(above, 'highpass', 4200, 0.010, 0.17);
    for (const [pitch, level, rate] of [[390, 0.05, 0.09], [585, 0.022, 0.13]]) {
      const source = context.createBufferSource(), throat = context.createBiquadFilter(), breath = context.createGain();
      Object.assign(source, { buffer: this.noise, loop: true });
      throat.type = 'bandpass';
      throat.frequency.value = pitch;
      throat.Q.value = 22;
      breath.gain.value = level;
      this.wobble(throat.frequency, rate, pitch * 0.16), this.wobble(breath.gain, rate * 1.4, level * 0.85);
      source.connect(throat).connect(breath).connect(above);
      source.start(0, Math.random() * 5);
    }
    this.every(3, 11, () => this.mix.bunker * this.buried > 0.05 && this.tone({ from: 900 + 500 * Math.random(), to: 1700, duration: 0.05, level: 0.022 * this.mix.bunker, wet: this.deep }));
    this.every(18, 60, () => this.mix.bunker * this.buried > 0.05 && this.tone({ from: 92 + 30 * Math.random(), to: 60, duration: 1.6, level: 0.05 * this.mix.bunker, type: 'triangle', wet: this.deep, attack: 0.02 }));
    this.every(24, 70, () => this.mix.bunker * this.bleak > 0.4 && this.crow());
  }

  /** A cabin on a rope: a wind that never quite stops, a fire, joints that work as it swings, and rollers overhead when it travels. */
  openCableCar() {
    const { context } = this, channel = () => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(this.beds.cablecar); return gain; };
    this.ropeway = { within: channel(), without: channel(), rollers: channel() };
    const { within, without, rollers } = this.ropeway;
    this.hiss(within, 'lowpass', 190, 0.20, 0.09), this.hiss(within, 'bandpass', 420, 0.022, 0.13);
    this.hiss(without, 'lowpass', 340, 0.42, 0.11), this.hiss(without, 'bandpass', 760, 0.09, 0.17), this.hiss(without, 'highpass', 3800, 0.010, 0.07), this.hiss(without, 'bandpass', 1500, 0.020, 0.05);
    this.hum(rollers, 47, 0.05, 0.4), this.hum(rollers, 94, 0.022), this.hum(rollers, 188, 0.006, 0.7), this.hiss(rollers, 'bandpass', 260, 0.16, 1.3), this.hiss(rollers, 'bandpass', 1100, 0.010, 0.9);
    this.every(0.06, 0.55, () => this.mix.cablecar > 0.05 && Math.random() > this.aloft && this.burst({ frequency: 1200 + 2600 * Math.random(), q: 3, duration: 0.018, level: 0.05 * Math.random() ** 2 * this.mix.cablecar }));
    this.every(2.2, 6.5, () => this.mix.cablecar > 0.05 && this.groanOfSteel());
    this.every(0.62, 0.70, () => this.mix.cablecar > 0.05 && this.hauling > 0.3 && this.burst({ frequency: 520, q: 4, duration: 0.05, level: 0.05 * this.hauling * this.mix.cablecar, wet: this.hall }));
    this.every(14, 45, () => this.mix.cablecar > 0.3 && this.eagle());
  }

  groanOfSteel() {
    const pitch = 130 + 190 * Math.random(), level = 0.007 * this.mix.cablecar * (0.4 + 0.6 * this.gusting + 0.5 * this.hauling);
    for (let k = 0; k < 2 + 3 * Math.random(); k++) this.tone({ from: pitch * (1 + 0.05 * k), to: pitch * (0.93 + 0.12 * Math.random()), duration: 0.20 + 0.25 * Math.random(), level, type: 'sawtooth', delay: 0.17 * k, wet: this.hall, attack: 0.07 });
  }

  /** The thin, falling chatter of a bald eagle, a long way off. */
  eagle() {
    const level = 0.010 * this.mix.cablecar * (0.35 + 0.65 * this.aloft), top = 2700 + 500 * Math.random();
    for (let k = 0; k < 6; k++) this.tone({ from: top * (1.08 - 0.03 * k), to: top * (0.84 - 0.03 * k), duration: 0.12, level: level * (1 - 0.1 * k), delay: 0.30 + 0.155 * k, wet: this.deep, attack: 0.02 });
    this.tone({ from: top * 0.95, to: top * 1.15, duration: 0.24, level: level * 0.7, wet: this.deep, attack: 0.05 });
  }

  lever() {
    if (!this.context) return;
    this.burst({ frequency: 1900, q: 4, duration: 0.03, level: 0.16, wet: this.hall });
    this.tone({ from: 240, to: 120, duration: 0.09, level: 0.10, type: 'triangle', delay: 0.05, wet: this.hall });
    this.burst({ frequency: 700, q: 2, duration: 0.10, level: 0.13, delay: 0.30, wet: this.deep });
  }

  /** A lake of lava on the other side of thick glass. */
  openLair() {
    const { context } = this;
    this.magma = context.createGain();
    this.magma.gain.value = 1;
    this.magma.connect(this.beds.lair);
    this.vault = this.reverb(2.6, 3200);
    this.hiss(this.magma, 'lowpass', 95, 0.95, 0.07), this.hiss(this.magma, 'lowpass', 240, 0.16, 0.13), this.hiss(this.magma, 'bandpass', 620, 0.012, 0.3);
    this.hum(this.beds.lair, 41, 0.030, 0.05), this.hum(this.beds.lair, 61.5, 0.012, 0.08);
    this.every(0.25, 1.5, () => { const level = this.mix.lair * this.seething; if (level > 0.05) this.tone({ from: 60 + 50 * Math.random(), to: 130 + 90 * Math.random(), duration: 0.14 + 0.16 * Math.random(), level: 0.05 * level * Math.random(), wet: this.vault, attack: 0.03 }); });
  }

  fatefulButton() {
    if (!this.context) return;
    this.burst({ frequency: 3200, q: 3, duration: 0.03, level: 0.10 });
    this.burst({ frequency: 1100, q: 2, duration: 0.05, level: 0.16, delay: 0.24 });
    this.tone({ from: 120, to: 62, duration: 0.5, level: 0.22, delay: 0.24, wet: this.vault });
  }

  countdown(second, left) {
    if (!this.context) return;
    const level = 0.4 + 0.6 * this.mix.lair;
    this.tone({ from: left <= 3 ? 1320 : 880, duration: 0.14, level: 0.045 * level, type: 'triangle', wet: this.vault });
    if (second % 2 === 0) for (const [pitch, share] of [[196, 1], [247, 0.8], [392, 0.25]]) this.tone({ from: pitch * 0.8, to: pitch, duration: 1.1, level: 0.034 * share * level, type: 'sawtooth', wet: this.vault, attack: 0.12 });
  }

  liftOff() {
    if (!this.context) return;
    this.burst({ frequency: 90, q: 0.3, duration: 13, level: 1.1, type: 'lowpass', wet: this.vault });
    this.burst({ frequency: 420, q: 0.4, duration: 9, level: 0.24, wet: this.vault });
    for (let k = 0; k < 46; k++) this.burst({ frequency: 700 + 1500 * Math.random(), q: 0.8, duration: 0.07, level: 0.14 * Math.random() * Math.exp(-k / 26), delay: 0.5 + k * 0.16 + 0.1 * Math.random() });
    this.tone({ from: 34, to: 27, duration: 11, level: 0.34, attack: 0.7 });
  }

  stoneSlide() {
    if (!this.context) return;
    this.burst({ frequency: 260, q: 1.2, duration: 1.7, level: 0.17, wet: this.vault });
    this.tone({ from: 74, to: 58, duration: 1.6, level: 0.09, type: 'triangle', attack: 0.15, wet: this.vault });
    this.burst({ frequency: 2100, q: 5, duration: 0.03, level: 0.13 });
  }

  bookcaseShut() {
    if (!this.context) return;
    this.burst({ frequency: 1500, q: 3, duration: 0.04, level: 0.14, wet: this.vault });
    this.tone({ from: 110, to: 70, duration: 0.14, level: 0.14 });
  }

  /** Voices with no words, a long way up, over a light wind. */
  openHeaven() {
    const { context } = this, bed = this.beds.heaven, channel = () => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(bed); return gain; };
    this.nave = this.reverb(7.5, 6500);
    this.heaven = { choir: channel(), wind: channel(), water: channel() };
    const { choir, wind, water } = this.heaven, echo = this.reverb(6.5, 5200, choir);
    this.voices = [330, 760, 1180, 2750].map((frequency, k) => {
      const mouth = context.createBiquadFilter(), gain = context.createGain();
      Object.assign(mouth, { type: 'bandpass' });
      mouth.frequency.value = frequency, mouth.Q.value = [1.2, 5, 6, 7][k], gain.gain.value = [0.35, 0.9, 0.5, 0.12][k];
      mouth.connect(gain), gain.connect(echo), gain.connect(choir);
      return mouth;
    });
    this.sing(0);
    this.hiss(bed, 'lowpass', 260, 0.10, 0.06), this.hiss(bed, 'bandpass', 900, 0.008, 0.11);
    this.hiss(wind, 'lowpass', 520, 0.5, 0.3), this.hiss(wind, 'bandpass', 1300, 0.10, 0.5);
    this.hiss(water, 'bandpass', 1900, 0.05, 1.1), this.hiss(water, 'highpass', 4200, 0.012, 0.7);
    this.every(0.05, 0.2, () => this.mix.heaven * this.plashing > 0.04 && this.tone({ from: 600 + 1200 * Math.random(), to: 1700 + 900 * Math.random(), duration: 0.05, level: 0.028 * Math.random() ** 2 * this.plashing * this.mix.heaven }));
    this.every(6, 16, () => this.mix.heaven > 0.05 && this.coo());
  }

  /** One slow chord after another, each voice a small crowd that is never quite together. */
  sing(turn) {
    const { context } = this, chords = [[38, 57, 62, 66, 69, 76], [43, 55, 62, 67, 71, 74], [35, 54, 62, 66, 69, 73], [45, 57, 61, 64, 69, 76]], now = context.currentTime, long = 11, fade = 4;
    for (const note of chords[turn % chords.length]) for (let k = 0; k < 3; k++) {
      const voice = context.createOscillator(), gain = context.createGain(), sway = context.createOscillator(), depth = context.createGain(), late = 0.8 * Math.random();
      voice.type = 'sawtooth';
      voice.frequency.value = 440 * 2 ** ((note - 69) / 12), voice.detune.value = (k - 1) * 9 + 4 * Math.random();
      sway.frequency.value = 4.2 + 1.2 * Math.random(), depth.gain.value = 7;
      sway.connect(depth).connect(voice.detune);
      gain.gain.setValueAtTime(0, now + late), gain.gain.linearRampToValueAtTime(0.013, now + late + fade), gain.gain.setValueAtTime(0.013, now + long), gain.gain.linearRampToValueAtTime(0, now + long + fade);
      voice.connect(gain);
      for (const mouth of this.voices) gain.connect(mouth);
      for (const part of [voice, sway]) part.start(now + late), part.stop(now + long + fade + 0.1);
    }
    setTimeout(() => this.sing(turn + 1), long * 1000);
  }

  coo() {
    const pitch = 430 + 90 * Math.random(), level = 0.016 * this.mix.heaven;
    for (const [delay, lift, duration] of [[0, 1, 0.22], [0.3, 1.16, 0.5], [0.95, 0.98, 0.3]]) this.tone({ from: pitch * lift, to: pitch * lift * 0.93, duration, level, delay, wet: this.nave, attack: 0.08 });
  }

  harpString(semitone, loud, delay = 0) {
    if (!this.context) return;
    const pitch = 65.4 * 2 ** (semitone / 12), long = 3.6 - 0.035 * semitone;
    for (const [times, share] of [[1, 1], [2.001, 0.42], [3.003, 0.16], [4.01, 0.07]]) this.tone({ from: pitch * times, duration: long / times ** 0.6, level: 0.085 * loud * share, type: times === 1 ? 'triangle' : 'sine', delay, wet: this.nave, attack: 0.003 });
    this.burst({ frequency: Math.min(pitch * 5, 6000), q: 2, duration: 0.018, level: 0.03 * loud, delay });
  }

  /** A chord run up on bells. */
  bless(level = 1) {
    if (!this.context) return;
    [74, 78, 81, 86, 90, 93].forEach((note, k) => {
      const pitch = 440 * 2 ** ((note - 69) / 12);
      this.tone({ from: pitch, duration: 3.2, level: 0.030 * level, delay: 0.11 * k, wet: this.nave });
      this.tone({ from: pitch * 2.76, duration: 1.1, level: 0.008 * level, delay: 0.11 * k, wet: this.nave });
    });
  }

  pearlyGates() {
    this.bless(0.9);
    if (this.context) this.tone({ from: 196, to: 220, duration: 1.6, level: 0.016, type: 'triangle', wet: this.nave, attack: 0.5 });
  }

  gatesShut() {
    if (!this.context) return;
    for (const pitch of [293.7, 440, 587.3]) this.tone({ from: pitch, duration: 2.4, level: 0.016, delay: 1.2, wet: this.nave });
  }

  rustle() {
    if (!this.context) return;
    for (let k = 0; k < 7; k++) this.burst({ frequency: 1800 + 2600 * Math.random(), q: 0.7, duration: 0.09 + 0.08 * Math.random(), level: 0.035 + 0.03 * Math.random(), delay: 0.07 * k });
    this.bless(0.6);
  }

  beatOfWings(effort) {
    if (!this.context) return;
    this.burst({ frequency: 240, q: 0.6, duration: 0.34, level: 0.26 * effort, type: 'lowpass' });
    this.burst({ frequency: 900, q: 0.6, duration: 0.24, level: 0.055 * effort });
  }

  sink() {
    if (!this.context) return;
    this.burst({ frequency: 480, q: 0.4, duration: 3.2, level: 0.12, wet: this.nave });
    for (const pitch of [587.3, 440, 293.7]) this.tone({ from: pitch, to: pitch * 0.5, duration: 3.2, level: 0.018, wet: this.nave, attack: 0.6 });
  }

  alight() {
    if (!this.context) return;
    this.tone({ from: 130, to: 80, duration: 0.12, level: 0.16 });
    this.burst({ frequency: 1500, q: 0.6, duration: 0.18, level: 0.05, wet: this.hall });
  }

  /** Two loudspeakers as tall as a person. */
  openDisco() {
    this.deck.plug(this.context, this.beds.disco);
    this.hiss(this.deck.wall, 'highpass', 5200, 0.0016), this.hum(this.deck.wall, 60, 0.004);
    this.every(0.05, 0.6, () => this.mix.disco > 0.05 && this.deck.playing && this.burst({ frequency: 2500 + 3000 * Math.random(), q: 2, duration: 0.006, level: 0.05 * Math.random() ** 2 * this.mix.disco }));
  }

  openDiner() {
    const { context } = this, channel = (value) => { const gain = context.createGain(); gain.gain.value = value; gain.connect(this.beds.diner); return gain; };
    this.diner = { inside: channel(1), outside: channel(0), grill: channel(0) };
    const { inside, outside, grill } = this.diner;
    this.jukebox.plug(context, this.beds.diner);
    this.hum(inside, 60, 0.006), this.hum(inside, 120, 0.0035, 0.07), this.hiss(inside, 'lowpass', 210, 0.05, 0.05), this.hiss(inside, 'bandpass', 720, 0.004, 0.11);
    this.hiss(outside, 'lowpass', 240, 0.16, 0.06), this.hiss(outside, 'bandpass', 1300, 0.010, 0.09), this.hum(outside, 120, 0.004), this.hum(outside, 240, 0.0016);
    this.hiss(grill, 'bandpass', 5200, 0.020, 0.9), this.hiss(grill, 'bandpass', 2600, 0.012, 1.7);
    const indoors = () => this.mix.diner * (1 - this.strolling);
    this.every(0.03, 0.22, () => this.atGrill > 0.05 && this.burst({ frequency: 3000 + 4000 * Math.random(), q: 2, duration: 0.012, level: 0.05 * Math.random() ** 2 * this.atGrill * this.mix.diner }));
    this.every(3, 11, () => { const level = indoors(); if (level > 0.1) for (let k = 0; k < 2 + 3 * Math.random(); k++) this.tone({ from: 2300 + 1900 * Math.random(), duration: 0.16, level: 0.008 * level * Math.random(), delay: k * 0.09 * Math.random() + 0.05 * k, wet: this.hall }); });
    this.every(0.3, 1.9, () => { const level = this.mix.diner * this.strolling; if (level > 0.1) this.tone({ from: 700 + 900 * Math.random(), to: 1500 + 600 * Math.random(), duration: 0.045, level: 0.012 * level * Math.random() }); });
    this.every(0.9, 1.5, () => { const level = this.mix.diner * this.strolling; if (level > 0.1) for (let k = 0; k < 3; k++) this.tone({ from: 4250, duration: 0.035, level: 0.0035 * level, delay: k * 0.055 }); });
  }

  /** Stone, a fire, and a gorge full of wind and wolves. */
  openCastle() {
    const { context } = this, bed = this.beds.castle, channel = (out = bed) => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(out); return gain; };
    this.crypt = this.reverb(4.2, 3400);
    this.valley = this.reverb(6.5, 1900);
    this.castle = { hall: channel(), gorge: channel(), hearth: channel(), leather: channel(), organ: channel(this.master) };
    const { hall, gorge, hearth, leather } = this.castle, indoors = () => this.mix.castle * (1 - 0.6 * this.abroad), afield = () => this.mix.castle * (0.3 + 0.7 * this.abroad);
    this.hiss(hall, 'lowpass', 150, 0.20, 0.06), this.hiss(hall, 'bandpass', 420, 0.012, 0.09), this.hum(hall, 49, 0.010, 0.05);
    this.hiss(gorge, 'lowpass', 300, 0.30, 0.13), this.hiss(gorge, 'bandpass', 640, 0.055, 0.21), this.hiss(gorge, 'bandpass', 1250, 0.012, 0.34);
    this.hiss(hearth, 'lowpass', 210, 0.30, 0.9), this.hiss(hearth, 'bandpass', 900, 0.018, 1.3);
    this.hiss(leather, 'bandpass', 520, 0.55, 8.3), this.hiss(leather, 'bandpass', 1500, 0.10, 11.7);
    this.every(0.05, 0.5, () => { const level = this.mix.castle * (0.2 + 0.8 * this.atHearth); if (level > 0.05) this.burst({ frequency: 1400 + 3400 * Math.random(), q: 2, duration: 0.014, level: 0.10 * Math.random() ** 3 * level, wet: this.crypt }); });
    this.every(0.06, 0.22, () => { const level = this.mix.castle * this.wings; if (level > 0.03) this.tone({ from: 5200 + 2600 * Math.random(), to: 4200 + 1200 * Math.random(), duration: 0.045, level: 0.010 * level * Math.random(), wet: this.crypt }); });
    this.every(17, 41, () => { const level = afield(); if (level > 0.08) this.howl(level, 0), Math.random() < 0.6 && this.howl(0.55 * level, 1.6 + Math.random()); });
    this.every(9, 27, () => { const level = indoors(); if (level > 0.1) this.tone({ from: 72 + 30 * Math.random(), to: 58, duration: 0.7, level: 0.03 * level, type: 'triangle', attack: 0.12, wet: this.crypt }); });
  }

  /** One wolf, a long way down the valley. */
  howl(level, delay) {
    const { context } = this, now = context.currentTime + delay, pitch = 330 + 110 * Math.random(), long = 2.7 + 1.4 * Math.random(), voice = context.createOscillator(), throat = context.createBiquadFilter(), gain = context.createGain();
    voice.type = 'sawtooth';
    voice.frequency.setValueAtTime(pitch * 0.62, now);
    voice.frequency.exponentialRampToValueAtTime(pitch * 1.22, now + 0.55);
    voice.frequency.exponentialRampToValueAtTime(pitch * 1.12, now + long * 0.68);
    voice.frequency.exponentialRampToValueAtTime(pitch * 0.72, now + long);
    this.wobbleUntil(voice.frequency, 5.2, 4, now + long + 0.2);
    Object.assign(throat, { type: 'bandpass' });
    throat.frequency.value = pitch * 1.35, throat.Q.value = 3.2;
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.030 * level, now + 0.7);
    gain.gain.setValueAtTime(0.030 * level, now + long * 0.62);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + long);
    voice.connect(throat).connect(gain).connect(this.valley);
    voice.start(now), voice.stop(now + long + 0.1);
  }

  wobbleUntil(parameter, rate, depth, until) {
    const oscillator = this.context.createOscillator(), gain = this.context.createGain();
    oscillator.frequency.value = rate, gain.gain.value = depth;
    oscillator.connect(gain).connect(parameter);
    oscillator.start(), oscillator.stop(until);
  }

  /** Something that breathes in as it goes by, and a board that knows its weight. */
  presence() {
    if (!this.context || this.mix.castle < 0.05) return;
    const level = this.mix.castle;
    for (const [frequency, delay, share] of [[340, 0, 0.5], [520, 1.7, 1], [300, 4.2, 0.6]]) this.swell(frequency, delay, 2.6, 0.075 * share * level);
    this.tone({ from: 46, to: 38, duration: 8, level: 0.11 * level, attack: 3, wet: this.crypt });
    for (const delay of [1.2, 2.5, 3.8, 5.1, 10.4, 11.6, 12.8]) this.tone({ from: 78, to: 52, duration: 0.16, level: 0.045 * level, type: 'triangle', delay, wet: this.crypt });
  }

  swell(frequency, delay, long, level) {
    const { context } = this, now = context.currentTime + delay, source = context.createBufferSource(), filter = context.createBiquadFilter(), gain = context.createGain();
    source.buffer = this.noise, source.loop = true;
    Object.assign(filter, { type: 'bandpass' });
    filter.frequency.setValueAtTime(frequency, now), filter.frequency.linearRampToValueAtTime(frequency * 1.7, now + long * 0.6), filter.Q.value = 2.4;
    gain.gain.setValueAtTime(0.0001, now), gain.gain.linearRampToValueAtTime(level, now + long * 0.55), gain.gain.linearRampToValueAtTime(0.0001, now + long);
    source.connect(filter).connect(gain), gain.connect(this.master), gain.connect(this.crypt);
    source.start(now), source.stop(now + long + 0.05);
  }

  gust(lighting) {
    if (!this.context) return;
    if (!lighting) return this.swell(620, 0, 1.3, 0.20), this.swell(260, 0.1, 1.9, 0.16);
    for (let k = 0; k < 9; k++) this.burst({ frequency: 2100 + 900 * Math.random(), q: 1.1, duration: 0.12, level: 0.05, delay: 0.2 * k + 0.1 * Math.random(), wet: this.crypt });
  }

  /** Iron and old oak. */
  castleDoor() {
    if (!this.context) return;
    this.burst({ frequency: 1700, q: 4, duration: 0.05, level: 0.16, wet: this.crypt }), this.tone({ from: 150, to: 95, duration: 0.12, level: 0.13, delay: 0.05 });
    this.groanOfOak(0.15, 1.5, 0.020);
  }

  groanOfOak(delay, long, level) {
    const start = 210 + 90 * Math.random(), count = Math.round(long * 24);
    for (let k = 0; k < count; k++) {
      const s = k / count, pitch = start * (1 + 0.55 * Math.sin(s * 3.6) + 0.12 * Math.random());
      this.tone({ from: pitch, to: pitch * 0.94, duration: 0.05, level: level * Math.sin(Math.PI * Math.min(1, s + 0.08)) * (0.6 + 0.4 * Math.random()), type: 'sawtooth', delay: delay + s * long, wet: this.crypt });
    }
  }

  castleDoorShut() {
    if (!this.context) return;
    this.tone({ from: 96, to: 48, duration: 0.5, level: 0.24, wet: this.crypt }), this.burst({ frequency: 420, q: 0.7, duration: 0.16, level: 0.22, wet: this.crypt }), this.burst({ frequency: 2300, q: 4, duration: 0.04, level: 0.09, delay: 0.09 });
  }

  lid(open) {
    if (!this.context) return;
    this.groanOfOak(0, open ? 1.9 : 1.4, 0.026);
    if (open) this.swell(240, 0.2, 2.8, 0.12), this.tone({ from: 41, to: 34, duration: 4, level: 0.14, attack: 0.8, wet: this.crypt });
  }

  lidShut() {
    if (!this.context) return;
    this.tone({ from: 120, to: 60, duration: 0.35, level: 0.26, wet: this.crypt }), this.burst({ frequency: 300, q: 0.8, duration: 0.14, level: 0.24, wet: this.crypt });
  }

  /** The organ plays by itself, and leaves off when it is told to. */
  toccata() {
    if (!this.context || !this.tapes.toccata) return;
    const { context } = this, now = context.currentTime;
    if (this.pipes) {
      this.pipes.gain.gain.setTargetAtTime(0, now, 0.35), this.pipes.source.stop(now + 2);
      this.pipes = null;
      return;
    }
    const source = Object.assign(context.createBufferSource(), { buffer: this.tapes.toccata }), gain = context.createGain(), ear = Object.assign(context.createAnalyser(), { fftSize: 512, smoothingTimeConstant: 0.6 });
    gain.gain.value = 0.85;
    source.connect(gain).connect(this.castle.organ), gain.connect(ear);
    source.start(now + 0.5);
    const pipes = (this.pipes = { source, gain, ear, heard: new Uint8Array(512) });
    source.onended = () => { if (this.pipes === pipes) this.pipes = null; };
  }

  /** How loud the organ is just now. */
  pealing() {
    if (!this.pipes) return 0;
    const { ear, heard } = this.pipes;
    ear.getByteTimeDomainData(heard);
    return Math.min(1, 3.2 * Math.sqrt(heard.reduce((sum, value) => sum + ((value - 128) / 128) ** 2, 0) / heard.length));
  }

  /** An oven, a fountain that glugs, and a garden with birds in it. */
  /** A fire indoors; a wet street, a bell and an accordion six floors down. */
  openFrance() {
    const { context } = this, bed = this.beds.france, channel = (out = bed) => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(out); return gain; };
    this.salon = this.reverb(1.3, 4200), this.rooftops = this.reverb(3.6, 2100, bed);
    const muffle = context.createBiquadFilter(), street = channel(muffle), brass = context.createBiquadFilter(), horn = channel(this.master);
    muffle.connect(bed), (muffle.frequency.value = 500);
    brass.type = 'bandpass', (brass.frequency.value = 1050), (brass.Q.value = 0.55), brass.connect(horn);
    this.paris = { muffle, street, brass, horn, engine: channel(street), grate: channel(), needle: context.createGain() };
    const { engine, grate, needle } = this.paris, afar = () => this.mix.france * this.above;
    needle.gain.value = 0, needle.connect(brass);
    this.hiss(needle, 'highpass', 3600, 0.035), this.hiss(needle, 'bandpass', 900, 0.020, 1.3);
    this.hiss(street, 'lowpass', 240, 0.26, 0.06), this.hiss(street, 'bandpass', 900, 0.020, 0.11), this.hiss(street, 'bandpass', 2600, 0.006, 0.17);
    this.hum(engine, 52, 0.05, 6), this.hum(engine, 104, 0.03, 7), this.hiss(engine, 'bandpass', 1700, 0.10, 0.7), this.hiss(engine, 'lowpass', 300, 0.22, 0.5);
    this.hiss(grate, 'lowpass', 210, 0.24, 0.9), this.hiss(grate, 'bandpass', 900, 0.014, 1.3);
    this.every(0.05, 0.5, () => { const level = this.mix.france * (0.2 + 0.8 * this.atGrate); if (level > 0.05) this.burst({ frequency: 1400 + 3400 * Math.random(), q: 2, duration: 0.014, level: 0.08 * Math.random() ** 3 * level, wet: this.salon }); });
    this.every(0.05, 0.6, () => { if (this.disc.playing) this.tone({ from: 1800 + 2500 * Math.random(), duration: 0.006, level: 0.10 * Math.random() ** 2, type: 'square', output: brass }); });
    this.every(38, 70, () => { if (afar() > 0.05) for (let k = 0; k < 7; k++) for (const [ratio, share] of [[0.5, 0.5], [1, 1], [1.19, 0.6], [1.5, 0.4], [2, 0.5], [2.67, 0.2]]) this.tone({ from: 311 * ratio, duration: 3.4 / ratio ** 0.6, level: 0.020 * share, delay: 2.1 * k, output: street, wet: null, attack: 0.004 }); });
    this.every(1.5, 6, () => { const level = afar(); if (level > 0.3) for (let k = 0; k < 3 + 3 * Math.random(); k++) this.tone({ from: 330 + 50 * Math.random(), to: 270, duration: 0.16, level: 0.012 * level, type: 'triangle', delay: 0.19 * k, attack: 0.05 }); });
    this.disc = new Waltz('gymnopedie', (note, held, loud, delay) => {
      const pitch = 440 * 2 ** ((note - 69) / 12) * (1 + 0.0035 * Math.sin(context.currentTime * 7.9)), level = 0.42 * loud;
      this.tone({ from: pitch, duration: held + 1.2, level, type: 'triangle', delay, output: brass, attack: 0.006 }), this.tone({ from: pitch * 2.003, duration: held * 0.7 + 0.4, level: level * 0.4, delay, output: brass, attack: 0.004 }), this.tone({ from: pitch * 3.01, duration: 0.4, level: level * 0.16, delay, output: brass });
    });
    this.busker = new Waltz('sousLesToits', (note, held, loud, delay) => {
      const pitch = 440 * 2 ** ((note - 69) / 12), level = 0.020 * loud;
      for (const bend of [0.9945, 1, 1.0055]) this.reed({ pitch: pitch * bend, held, level, delay });
    });
    this.busker.play(context.currentTime + 2);
  }

  /** One reed of an accordion: it speaks slowly and stops at once. */
  reed({ pitch, held, level, delay }) {
    const { context } = this, now = context.currentTime + delay, voice = context.createOscillator(), gain = context.createGain();
    voice.type = 'sawtooth', (voice.frequency.value = pitch);
    gain.gain.setValueAtTime(0.0001, now), gain.gain.linearRampToValueAtTime(level, now + 0.035), gain.gain.setValueAtTime(level, now + Math.max(held - 0.03, 0.04)), gain.gain.linearRampToValueAtTime(0.0001, now + held + 0.03);
    voice.connect(gain).connect(this.paris.street);
    voice.start(now), voice.stop(now + held + 0.06);
  }

  /** The needle goes down, or is lifted off. */
  gramophone() {
    if (!this.context) return;
    const now = this.context.currentTime, { disc, paris: { needle } } = this;
    this.burst({ frequency: 700, q: 1.4, duration: 0.06, level: 0.12, wet: this.salon }), this.tone({ from: 190, to: 120, duration: 0.09, level: 0.08, wet: this.salon });
    if (disc.playing) disc.playing = false;
    else disc.play(now + 1.1);
    needle.gain.setTargetAtTime(disc.playing ? 1 : 0, now + 0.1, 0.08);
  }

  cork() {
    if (!this.context) return;
    this.tone({ from: 620, to: 190, duration: 0.11, level: 0.55, attack: 0.001, wet: this.salon }), this.burst({ frequency: 1500, q: 0.7, duration: 0.05, level: 0.5, wet: this.salon });
    this.burst({ frequency: 5200, q: 0.5, duration: 1.7, level: 0.09, delay: 0.05 });
    for (let k = 0; k < 40; k++) this.tone({ from: 2600 + 3800 * Math.random(), duration: 0.015, level: 0.012 * Math.random(), delay: 0.3 + 3 * Math.random() ** 1.6 });
  }

  /** A cork on the floor. */
  tap(loud) {
    if (this.context) this.tone({ from: 880, to: 610, duration: 0.03, level: 0.09 * loud, type: 'triangle', wet: this.salon }), this.burst({ frequency: 1900, q: 2, duration: 0.02, level: 0.08 * loud });
  }

  /** A heavy lever going over, and the deck plates waking up or falling silent under it. */
  gravity(on) {
    if (!this.context) return;
    this.burst({ frequency: 420, q: 1.5, duration: 0.05, level: 0.30 });
    this.burst({ frequency: 1700, q: 3, duration: 0.03, level: 0.14, delay: 0.09 });
    this.tone({ from: on ? 38 : 92, to: on ? 92 : 34, duration: 1.5, level: 0.22, type: 'triangle', attack: on ? 0.5 : 0.02, delay: 0.08 });
    this.tone({ from: on ? 150 : 420, to: on ? 420 : 120, duration: 1.2, level: 0.03, attack: on ? 0.4 : 0.02, delay: 0.08 });
  }

  lustre() {
    if (!this.context) return;
    this.burst({ frequency: 2600, q: 3, duration: 0.02, level: 0.10 });
    for (let k = 0; k < 7; k++) this.tone({ from: 3100 + 2900 * Math.random(), duration: 0.35, level: 0.010 * Math.random(), delay: 0.04 + 0.5 * Math.random(), wet: this.salon });
  }

  /** The long bolt of a French window, and old joinery. */
  casement() {
    if (!this.context) return;
    this.burst({ frequency: 1500, q: 4, duration: 0.04, level: 0.14, wet: this.salon }), this.tone({ from: 240, to: 150, duration: 0.09, level: 0.10, delay: 0.09, wet: this.salon }), this.burst({ frequency: 2400, q: 5, duration: 0.03, level: 0.08, delay: 0.14 });
    for (let k = 0; k < 9; k++) this.tone({ from: 330 + 90 * Math.random(), to: 300, duration: 0.05, level: 0.006, type: 'sawtooth', delay: 0.35 + 0.08 * k, wet: this.salon });
  }

  casementShut() {
    if (this.context) this.tone({ from: 150, to: 84, duration: 0.16, level: 0.18, wet: this.salon }), this.burst({ frequency: 1300, q: 3, duration: 0.05, level: 0.13, delay: 0.07, wet: this.salon });
  }

  openGingerbread() {
    const { context } = this, bed = this.beds.gingerbread, channel = () => { const gain = context.createGain(); gain.gain.value = 0; gain.connect(bed); return gain; };
    this.parlour = this.reverb(1.1, 4200);
    this.kitchen = { airy: channel(), oven: channel(), fountain: channel(), river: channel() };
    const { airy, oven, fountain, river } = this.kitchen, level = (name) => this.mix.gingerbread * this.sweet[name];
    this.hiss(airy, 'lowpass', 420, 0.07, 0.11), this.hiss(airy, 'bandpass', 1900, 0.010, 0.23);
    this.hiss(oven, 'lowpass', 190, 0.42, 0.8), this.hiss(oven, 'bandpass', 700, 0.022, 1.4);
    this.hiss(fountain, 'lowpass', 520, 0.30, 0.5), this.hiss(fountain, 'bandpass', 950, 0.035, 0.9);
    this.hiss(river, 'lowpass', 340, 0.40, 0.27), this.hiss(river, 'bandpass', 640, 0.05, 0.6);
    this.every(0.05, 0.4, () => level('oven') > 0.04 && this.burst({ frequency: 1200 + 3200 * Math.random(), q: 2.4, duration: 0.014, level: 0.14 * Math.random() ** 3 * level('oven'), wet: this.parlour }));
    this.every(0.07, 0.28, () => { const near = Math.max(level('fountain'), 0.8 * level('river')), pitch = 170 + 190 * Math.random(); if (near > 0.06) this.tone({ from: pitch, to: pitch * 1.7, duration: 0.07, level: 0.035 * near * Math.random(), wet: this.parlour }); });
    this.every(2.2, 7, () => {
      const near = level('airy'), top = 2300 + 1500 * Math.random(), count = 2 + Math.floor(4 * Math.random());
      if (near > 0.08) for (let k = 0; k < count; k++) this.tone({ from: top * (1 + 0.12 * (k % 2)), to: top * (0.86 + 0.3 * Math.random()), duration: 0.08 + 0.05 * Math.random(), level: 0.010 * near, delay: 0.13 * k, attack: 0.015, wet: this.parlour });
    });
  }

  /** Biscuit has no hinges to speak of: a scrape, and crumbs. */
  biscuitDoor() {
    if (!this.context) return;
    for (let k = 0; k < 9; k++) this.burst({ frequency: 900 + 1500 * Math.random(), q: 1.6, duration: 0.05, level: 0.05 + 0.05 * Math.random(), delay: 0.045 * k + 0.03 * Math.random(), wet: this.parlour });
    this.tone({ from: 160, to: 110, duration: 0.12, level: 0.08, wet: this.parlour });
  }

  biscuitShut() {
    if (!this.context) return;
    this.tone({ from: 140, to: 74, duration: 0.14, level: 0.16, wet: this.parlour }), this.burst({ frequency: 1500, q: 1, duration: 0.07, level: 0.12, wet: this.parlour });
  }

  ovenDoor(open) {
    if (!this.context) return;
    this.burst({ frequency: 2700, q: 5, duration: 0.04, level: 0.12, wet: this.parlour });
    for (let k = 0; k < 14; k++) this.tone({ from: 520 + 170 * Math.sin(k * 0.5) + 30 * Math.random(), duration: 0.05, level: 0.010, type: 'sawtooth', delay: 0.05 + 0.045 * k, wet: this.parlour });
    if (open) this.swell(260, 0.2, 1.6, 0.16);
  }

  ovenShut() {
    if (!this.context) return;
    this.tone({ from: 330, to: 170, duration: 0.25, level: 0.14, type: 'triangle', wet: this.parlour }), this.burst({ frequency: 1900, q: 3, duration: 0.06, level: 0.18, wet: this.parlour });
  }

  /** Teeth, near the ear. `crisp` runs from fruit to biscuit. */
  munch(crisp) {
    if (!this.context) return;
    for (const [bite, loud] of [[0, 1], [0.30, 0.6], [0.56, 0.45], [0.82, 0.3]]) {
      for (let k = 0; k < 7; k++) this.burst({ frequency: 500 + (900 + 4200 * crisp) * Math.random(), q: 1.4, duration: 0.02 + 0.03 * Math.random(), level: loud * (0.07 + 0.10 * Math.random()), delay: bite + 0.012 * k + 0.012 * Math.random() });
      this.tone({ from: 190, to: 95, duration: 0.07, level: 0.07 * loud, delay: bite });
    }
  }

  /** Feet of biscuit, no longer than a thumb. */
  patter(near = 0.5, hard = false) {
    if (!this.context || near < 0.03) return;
    this.burst({ frequency: 2300 + 900 * Math.random(), q: 2.6, duration: 0.018, level: (hard ? 0.30 : 0.11) * near, wet: this.parlour });
    this.tone({ from: 620 + 160 * Math.random(), to: 380, duration: 0.025, level: (hard ? 0.10 : 0.028) * near, wet: this.parlour });
  }

  squeal(voice, near = 0.5) {
    if (!this.context) return;
    this.tone({ from: 1250 * voice, to: 2150 * voice, duration: 0.16, level: 0.075 * near, type: 'triangle', attack: 0.02, wet: this.parlour });
    this.tone({ from: 2150 * voice, to: 1500 * voice, duration: 0.20, level: 0.060 * near, type: 'triangle', delay: 0.16, attack: 0.01, wet: this.parlour });
  }

  giggle(voice, near = 0.5) {
    if (!this.context) return;
    const count = 4 + Math.floor(3 * Math.random());
    for (let k = 0; k < count; k++) this.tone({ from: (1500 + 260 * Math.sin(k * 1.9)) * voice, to: (1180 + 90 * k) * voice, duration: 0.07, level: 0.050 * near * (1 - 0.1 * k), type: 'triangle', delay: 0.105 * k, attack: 0.012, wet: this.parlour });
  }

  /** Little Hans went out alone. Returns how long it takes him. */
  musicBox() {
    if (!this.context) return 1;
    const scale = { D: 0, R: 2, M: 4, F: 5, S: 7 }, beat = 0.27;
    let late = 0.1;
    for (const [note, long] of 'S1 M1 M2 F1 R1 R2 D1 R1 M1 F1 S1 S1 S2 S1 M1 M2 F1 R1 R2 D1 M1 S1 S1 D4 R1 R1 R1 R1 R1 M1 F2 M1 M1 M1 M1 M1 F1 S2 S1 M1 M2 F1 R1 R2 D1 M1 S1 S1 D4'.split(' ')) {
      const pitch = 1046.5 * 2 ** (scale[note] / 12);
      for (const [over, level, ring] of [[1, 0.050, 1.1], [2.76, 0.014, 0.4], [5.4, 0.006, 0.15]]) this.tone({ from: pitch * over, duration: ring, level, delay: late, attack: 0.002, wet: this.parlour });
      if (late > 0.1 && Number(long) > 1) this.tone({ from: pitch / 2, duration: 0.8, level: 0.020, delay: late, attack: 0.002, wet: this.parlour });
      late += beat * Number(long);
    }
    return late;
  }

  shopDoor(open) {
    if (!this.context) return;
    this.burst({ frequency: 420, q: 0.8, duration: 0.3, level: 0.08 }), this.tone({ from: 180, to: 120, duration: 0.08, level: 0.10 });
    if (open) for (const [pitch, delay, level] of [[2093, 0.16, 0.05], [2637, 0.19, 0.035], [2093, 0.42, 0.03], [2637, 0.47, 0.02], [2093, 0.70, 0.012]]) this.tone({ from: pitch, duration: 1.1, level, delay, wet: this.hall });
  }

  shopDoorShut() {
    if (!this.context) return;
    this.tone({ from: 130, to: 78, duration: 0.11, level: 0.15 }), this.burst({ frequency: 1500, q: 2, duration: 0.04, level: 0.10 });
    this.tone({ from: 2093, duration: 0.7, level: 0.014, delay: 0.03, wet: this.hall });
  }

  selector() {
    if (!this.context) return;
    for (const [frequency, delay] of [[1900, 0], [1300, 0.09], [700, 0.24], [480, 0.38]]) this.burst({ frequency, q: 2.5, duration: 0.05, level: 0.12, delay });
    this.tone({ from: 88, to: 110, duration: 0.34, level: 0.05, type: 'triangle', delay: 0.10 });
  }

  /** A car on a wet road, `far` seconds away and coming. */
  carPasses(far) {
    if (!this.context || this.mix.diner < 0.05) return;
    const { context } = this, now = context.currentTime, source = context.createBufferSource(), road = context.createBiquadFilter(), gain = context.createGain(), level = (0.05 + 0.22 * Math.max(this.strolling, 0.4 * this.doorAjar)) * this.mix.diner;
    Object.assign(source, { buffer: this.noise, loop: true });
    road.type = 'lowpass';
    road.frequency.setValueAtTime(350, now), road.frequency.exponentialRampToValueAtTime(this.strolling > 0.5 ? 3400 : 900, now + far), road.frequency.exponentialRampToValueAtTime(300, now + far * 2.4);
    gain.gain.setValueAtTime(0.0001, now), gain.gain.exponentialRampToValueAtTime(level, now + far), gain.gain.exponentialRampToValueAtTime(0.0001, now + far * 2.6);
    source.connect(road).connect(gain).connect(this.beds.diner);
    source.start(now), source.stop(now + far * 2.7);
  }

  blip(from, to, duration, level, delay = 0) {
    if (this.context) this.tone({ from, to, duration, level: level * 0.55, type: 'square', delay });
  }

  coin() { this.blip(988, 988, 0.08, 0.06), this.blip(1319, 1319, 0.34, 0.06, 0.08); }

  zap() { this.blip(1500, 260, 0.13, 0.045); }

  pickUp() { this.blip(1175, 1175, 0.05, 0.035), this.blip(1568, 1568, 0.09, 0.035, 0.05); }

  boom() { if (this.context) this.burst({ frequency: 900, q: 0.5, duration: 0.22, level: 0.12, type: 'lowpass' }), this.blip(220, 60, 0.18, 0.05); }

  smash() { if (this.context) this.burst({ frequency: 1500, q: 0.4, duration: 0.55, level: 0.17, type: 'lowpass' }), this.blip(330, 40, 0.5, 0.07); }

  gameOver(record) { (record ? [523, 659, 784, 1047, 784, 1047] : [523, 494, 466, 392, 311]).forEach((pitch, k) => this.blip(pitch, pitch, record ? 0.12 : 0.2, 0.055, k * (record ? 0.11 : 0.19))); }

  needle() {
    if (!this.context) return;
    this.burst({ frequency: 950, q: 1, duration: 0.05, level: 0.14 }), this.burst({ frequency: 3200, q: 0.7, duration: 0.22, level: 0.05, delay: 0.08 });
    this.tone({ from: 95, to: 60, duration: 0.09, level: 0.12 });
  }

  klaxon() {
    if (!this.context) return;
    for (let k = 0; k < 3; k++) for (const [pitch, level] of [[311, 0.05], [370, 0.042], [622, 0.012]]) {
      this.tone({ from: pitch * 0.86, to: pitch, duration: 0.62, level: level * this.mix.bunker, type: 'sawtooth', delay: k * 0.95, wet: this.deep, attack: 0.05 });
    }
  }

  crankWheel(duration) {
    if (!this.context) return;
    for (let k = 0; k < duration * 9; k++) this.burst({ frequency: 1900 + 500 * Math.random(), q: 6, duration: 0.03, level: 0.13, delay: k / 9 + 0.02 * Math.random(), wet: this.deep });
    for (let k = 0; k < 5; k++) this.tone({ from: 210 + 60 * Math.random(), to: 170, duration: duration / 6, level: 0.02, type: 'sawtooth', delay: (k * duration) / 5, wet: this.deep, attack: 0.08 });
  }

  /** Dry hinges and a hand wheel. */
  swingHatch() {
    if (!this.context) return;
    this.crankWheel(0.7);
    this.surge({ from: 210, to: 95, rise: 0.7, length: 2.1, level: 0.26 });
    for (let k = 0; k < 6; k++) {
      const pitch = 240 + 260 * Math.random();
      this.tone({ from: pitch, to: pitch * (0.75 + 0.6 * Math.random()), duration: 0.25 + 0.5 * Math.random(), level: 0.014, type: 'sawtooth', delay: 0.35 + 1.3 * Math.random(), wet: this.deep, attack: 0.09 });
    }
  }

  drawBolts(count, duration) {
    if (!this.context) return;
    for (let k = 0; k < count; k++) {
      const delay = (k / count) * duration * 0.8;
      this.tone({ from: 150 + 40 * Math.random(), to: 58, duration: 0.24, level: 0.16, delay, wet: this.deep });
      this.burst({ frequency: 780, q: 2.2, duration: 0.09, level: 0.30, delay, wet: this.deep });
    }
  }

  breakSeal() {
    if (!this.context) return;
    this.surge({ from: 7800, to: 1100, rise: 0.05, length: 2.6, level: 0.20, type: 'bandpass' });
    this.surge({ from: 420, to: 90, rise: 0.12, length: 2.2, level: 0.42 });
  }

  grindOpen(duration) {
    if (!this.context) return;
    this.surge({ from: 130, to: 70, rise: duration * 0.4, length: duration + 1.2, level: 0.75 });
    for (let k = 0; k < 13; k++) {
      const pitch = 95 + 130 * Math.random();
      this.tone({ from: pitch, to: pitch * (0.7 + 0.6 * Math.random()), duration: 0.5 + 0.9 * Math.random(), level: 0.022, type: 'sawtooth', delay: Math.random() * duration * 0.92, output: null, wet: this.deep, attack: 0.14 });
    }
  }

  ironBoom(loud) {
    if (!this.context) return;
    this.tone({ from: 74, to: 31, duration: 1.7, level: 0.50 * loud, wet: this.deep });
    this.tone({ from: 233, to: 228, duration: 2.4, level: 0.05 * loud, type: 'triangle', wet: this.deep });
    this.burst({ frequency: 300, q: 0.7, duration: 0.24, level: 0.8 * loud, wet: this.deep });
  }

  geiger(near) {
    if (this.context && this.mix.bunker > 0.3) this.burst({ frequency: 3600, q: 1.2, duration: 0.007, level: 0.16 * near * this.mix.bunker });
  }

  tubeTick(near) {
    if (this.context && this.mix.bunker > 0.1) this.burst({ frequency: 5200, q: 4, duration: 0.02, level: 0.03 * near * this.mix.bunker });
  }

  /** Three, slowly, on half a metre of steel. */
  someoneKnocks(near) {
    if (!this.context || this.mix.bunker < 0.5) return;
    for (let k = 0; k < 3; k++) {
      this.tone({ from: 96, to: 52, duration: 0.5, level: 0.30 * near, delay: k * 0.85, wet: this.deep });
      this.burst({ frequency: 330, q: 1.4, duration: 0.08, level: 0.26 * near, delay: k * 0.85, wet: this.deep });
    }
  }

  crow() {
    const pitch = 520 + 60 * Math.random(), count = 2 + Math.floor(2 * Math.random());
    for (let k = 0; k < count; k++) {
      this.tone({ from: pitch * 1.12, to: pitch * 0.82, duration: 0.30, level: 0.018, type: 'sawtooth', delay: k * 0.46, output: null, wet: this.deep, attack: 0.03 });
      this.burst({ frequency: pitch * 2.7, q: 1.6, duration: 0.24, level: 0.012, delay: k * 0.46, wet: this.deep });
    }
  }

  /** Static, a carrier, and somebody still counting. Touching the set again turns it off. */
  numbersStation(playing) {
    if (!this.context) return false;
    const { context } = this, now = context.currentTime;
    if (this.receiver) this.receiver.gain.setTargetAtTime(0, now, 0.04), (this.receiver = null);
    this.burst({ frequency: 1500, q: 3, duration: 0.03, level: 0.18 });
    if (playing) return false;
    const set = (this.receiver = context.createGain()), speaker = context.createBiquadFilter();
    Object.assign(speaker, { type: 'bandpass' });
    speaker.frequency.value = 1500;
    speaker.Q.value = 0.8;
    set.gain.setValueAtTime(0, now);
    set.gain.linearRampToValueAtTime(1, now + 0.4);
    set.gain.setValueAtTime(1, now + 24);
    set.gain.linearRampToValueAtTime(0, now + 26);
    set.connect(speaker).connect(this.beds.bunker);
    const hiss = context.createBufferSource(), fade = context.createGain();
    Object.assign(hiss, { buffer: this.noise, loop: true });
    fade.gain.value = 0.11;
    this.wobble(fade.gain, 0.31, 0.06);
    hiss.connect(fade).connect(set);
    hiss.start(now, Math.random() * 5), hiss.stop(now + 26.5);
    for (const [k, note] of [784, 988, 1175, 988, 784].entries()) this.tone({ from: note, duration: 0.55, level: 0.09, type: 'triangle', delay: 1.6 + k * 0.42, output: set });
    const vowels = [[660, 1700], [320, 800], [300, 2300], [620, 900], [560, 1900], [420, 2000]];
    for (let k = 0; k < 20; k++) {
      const start = now + 4.6 + k * 0.72 + Math.floor(k / 5) * 1.3, [one, two] = vowels[Math.floor(Math.random() * vowels.length)];
      const cords = context.createOscillator(), breath = context.createGain();
      Object.assign(cords, { type: 'sawtooth' });
      cords.frequency.setValueAtTime(196, start), cords.frequency.linearRampToValueAtTime(k % 5 === 4 ? 160 : 188, start + 0.42);
      breath.gain.setValueAtTime(0, start), breath.gain.linearRampToValueAtTime(0.5, start + 0.06), breath.gain.setValueAtTime(0.45, start + 0.26), breath.gain.linearRampToValueAtTime(0, start + 0.44);
      for (const [pitch, level] of [[one, 1], [two, 0.7]]) {
        const mouth = context.createBiquadFilter(), part = context.createGain();
        Object.assign(mouth, { type: 'bandpass' });
        mouth.frequency.setValueAtTime(pitch * 0.85, start), mouth.frequency.linearRampToValueAtTime(pitch, start + 0.14);
        mouth.Q.value = 9;
        part.gain.value = level;
        cords.connect(mouth).connect(part).connect(breath);
      }
      breath.connect(set);
      cords.start(start), cords.stop(start + 0.5);
    }
    return true;
  }

  /** Noise that swells and dies while its pitch falls, as water does. */
  surge({ from, to, rise, length, level, delay = 0, type = 'lowpass' }) {
    const { context } = this, now = context.currentTime + delay, source = context.createBufferSource(), filter = context.createBiquadFilter(), gain = context.createGain();
    Object.assign(source, { buffer: this.noise, loop: true });
    filter.type = type;
    filter.frequency.setValueAtTime(from, now);
    filter.frequency.exponentialRampToValueAtTime(to, now + length);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(level, now + rise);
    gain.gain.exponentialRampToValueAtTime(0.0004, now + length);
    source.connect(filter).connect(gain).connect(this.master);
    source.start(now, Math.random() * 5);
    source.stop(now + length + 0.05);
  }

  /** A sea bursting on the rock. */
  breaker(size, exposed) {
    const near = this.mix.lighthouse * size ** 1.3;
    if (!this.context || near < 0.03) return;
    this.surge({ from: 260 + 900 * exposed, to: 60, rise: 0.18, length: 3.4, level: near * (0.5 + 0.7 * exposed) });
    this.surge({ from: 3600, to: 700, rise: 0.35, length: 3.8, level: near * (0.008 + 0.16 * exposed), delay: 0.12, type: 'bandpass' });
    this.roll(Math.random() < 0.5 ? 'splash-1' : 'splash-2', { level: near * (0.12 + 0.75 * exposed), rate: 0.62 + 0.16 * Math.random(), delay: 0.1, cutoff: 420 + 14000 * exposed * exposed });
    this.tone({ from: 58, to: 27, duration: 1.1, level: near * 0.5 });
  }

  /** Water breaking over your legs and pulling at them. */
  drench(hold) {
    if (!this.context) return;
    this.surge({ from: 2400, to: 260, rise: 0.05, length: 1.5, level: 0.75 * hold });
    this.surge({ from: 500, to: 1500, rise: 0.9, length: 3.2, level: 0.3 * hold, delay: 1.1, type: 'bandpass' });
  }

  /** A great sea striking the tower itself. */
  pound(exposed) {
    if (!this.context || this.mix.lighthouse < 0.05) return;
    this.tone({ from: 66, to: 24, duration: 1.5, level: 0.75, wet: this.deep });
    this.surge({ from: 520 + 1500 * exposed, to: 70, rise: 0.05, length: 2.8, level: 0.55 + 0.5 * exposed });
    this.surge({ from: 2600, to: 900, rise: 0.3, length: 3.6, level: 0.02 + 0.10 * exposed, delay: 0.4, type: 'bandpass' });
    this.roll('splash-2', { level: 0.30 + 1.0 * exposed, rate: 0.55, cutoff: 520 + 15000 * exposed * exposed });
    this.roll('splash-1', { level: 0.10 + 0.8 * exposed, rate: 0.5, delay: 1.5, cutoff: 520 + 15000 * exposed * exposed });
    for (let k = 0; k < 5; k++) this.burst({ frequency: 2100 + 1600 * Math.random(), q: 9, duration: 0.05, level: 0.05, delay: 0.05 + 0.4 * Math.random(), wet: this.hall });
  }

  /** The sea coming in at the door. */
  inrush(level) {
    if (!this.context) return;
    this.surge({ from: 5200, to: 240, rise: 0.25, length: 5.5, level: 1.15 * level });
    this.surge({ from: 900, to: 90, rise: 0.5, length: 6.5, level: 0.95 * level, delay: 0.3 });
    this.surge({ from: 1900, to: 600, rise: 1.6, length: 9, level: 0.32 * level, delay: 1.2, type: 'bandpass' });
    this.roll('splash-2', { level: 1.1 * level, rate: 0.62 }), this.roll('splash-1', { level: 0.95 * level, rate: 0.55, delay: 0.5 }), this.roll('splash-2', { level: 0.8 * level, rate: 0.48, delay: 1.5 }), this.roll('splash-1', { level: 0.45 * level, rate: 0.42, delay: 3.1, cutoff: 5200 });
    this.tone({ from: 74, to: 30, duration: 1.8, level: 0.6 * level, wet: this.deep });
    for (let k = 0; k < 26; k++) this.tone({ from: 150 + 260 * Math.random(), to: 380 + 420 * Math.random(), duration: 0.10, level: 0.035 * level * Math.random(), delay: 4 + 13 * Math.random() ** 1.4 });
  }

  /** One thing carried against another. */
  knock(weight, hard, made) {
    const here = Math.max(this.mix.lighthouse, this.mix.space);
    if (!this.context || here < 0.05) return;
    const level = (0.15 + 0.85 * hard) * here;
    if (made === 'soft') return this.burst({ frequency: 240, q: 0.7, duration: 0.09, level: 0.16 * level });
    if (made !== 'wood') {
      const pitch = made === 'metal' ? 1500 + 900 * Math.random() : 640 + 200 * Math.random();
      for (const [partial, share] of [[1, 1], [2.71, 0.5], [4.9, 0.25]]) this.tone({ from: pitch * partial, duration: (made === 'metal' ? 0.5 : 0.12) / partial, level: 0.07 * share * level, wet: this.hall });
      return this.burst({ frequency: 3100, q: 2, duration: 0.02, level: 0.14 * level });
    }
    const pitch = 230 - 150 * weight + 40 * Math.random();
    this.tone({ from: pitch, to: pitch * 0.72, duration: 0.10 + 0.12 * weight, level: (0.16 + 0.4 * weight) * level, wet: this.hall });
    this.burst({ frequency: pitch * 4.5, q: 1.6, duration: 0.05, level: 0.3 * level, wet: this.hall });
    if (weight > 0.5 && hard > 0.4) this.burst({ frequency: 1500, q: 3, duration: 0.04, level: 0.16 * level, delay: 0.03 });
  }

  /** A hot stove drowned. */
  quench() {
    if (!this.context) return;
    this.surge({ from: 2600, to: 6800, rise: 0.12, length: 5.5, level: 0.5, type: 'bandpass' });
    this.surge({ from: 7000, to: 2400, rise: 0.05, length: 2.4, level: 0.45, type: 'highpass' });
    for (let k = 0; k < 9; k++) this.burst({ frequency: 2200 + 2600 * Math.random(), q: 7, duration: 0.02, level: 0.14 * Math.random(), delay: 1 + 7 * Math.random(), wet: this.hall });
  }

  plink() {
    if (!this.context || this.mix.lighthouse < 0.05) return;
    const pitch = 800 + 1700 * Math.random();
    this.tone({ from: pitch, to: pitch * 1.6, duration: 0.04, level: (0.008 + 0.02 * Math.random() ** 3) * this.mix.lighthouse, wet: this.hall });
  }

  unbar() {
    if (!this.context) return;
    this.tone({ from: 150, to: 70, duration: 0.16, level: 0.3 });
    this.burst({ frequency: 800, q: 2, duration: 0.07, level: 0.4, wet: this.hall });
    this.surge({ from: 500, to: 1900, rise: 0.7, length: 1.6, level: 0.4, delay: 0.1, type: 'bandpass' });
  }

  /** The sea closing over your head. */
  swallow() {
    if (!this.context) return;
    this.surge({ from: 1900, to: 120, rise: 0.05, length: 2.2, level: 1.3 });
    const { context } = this, now = context.currentTime;
    this.master.gain.cancelScheduledValues(now);
    this.master.gain.setValueAtTime(this.master.gain.value, now);
    this.master.gain.linearRampToValueAtTime(0.3, now + 1.6);
    this.master.gain.linearRampToValueAtTime(0.0001, now + 5);
    for (let k = 0; k < 26; k++) this.tone({ from: 180 + 300 * Math.random(), to: 500 + 500 * Math.random(), duration: 0.09, level: 0.09, delay: 0.7 + 3.4 * Math.random() });
  }

  wake() {
    if (!this.context) return;
    const now = this.context.currentTime;
    this.master.gain.cancelScheduledValues(now);
    this.master.gain.setValueAtTime(0.0001, now + 1.2);
    this.master.gain.linearRampToValueAtTime(0.75, now + 4.5);
  }

  update(levels) {
    Object.assign(this.mix, levels);
    if (!this.context) return;
    for (const [name, bed] of Object.entries(this.beds)) bed.gain.setTargetAtTime(levels[name] * (name === 'treehouse' ? 1 - this.muffled : 1), this.context.currentTime, 0.25);
    this.rollGale();
    this.deck.turn(this.dancing ? 19000 : 520);
    this.jukebox.turn(this.mix.diner > 0.9 ? 15000 * (1 - this.strolling) + (700 + 3500 * this.doorAjar) * this.strolling + 200 : 520);
    for (const [name, level] of Object.entries(this.sweet)) this.kitchen[name].gain.setTargetAtTime(level, this.context.currentTime, 0.25);
    this.paris.street.gain.setTargetAtTime(this.above, this.context.currentTime, 0.2);
    this.paris.engine.gain.setTargetAtTime(this.passing * 0.8, this.context.currentTime, 0.25);
    this.paris.grate.gain.setTargetAtTime(0.15 + 0.85 * this.atGrate, this.context.currentTime, 0.3);
    this.paris.horn.gain.setTargetAtTime(this.mix.france * (0.25 + 0.75 * this.atHorn), this.context.currentTime, 0.2);
    this.paris.muffle.frequency.setTargetAtTime(500 + 3800 * this.above, this.context.currentTime, 0.2);
    this.disc.update(this.context.currentTime);
    if (this.mix.france > 0.05) this.busker.update(this.context.currentTime);
    this.castle.hall.gain.setTargetAtTime(1 - 0.6 * this.abroad, this.context.currentTime, 0.3);
    this.castle.gorge.gain.setTargetAtTime(0.16 + 0.84 * this.abroad, this.context.currentTime, 0.3);
    this.castle.hearth.gain.setTargetAtTime(0.25 + 0.75 * this.atHearth, this.context.currentTime, 0.3);
    this.castle.leather.gain.setTargetAtTime(this.wings, this.context.currentTime, 0.12);
    this.castle.organ.gain.setTargetAtTime(this.mix.castle, this.context.currentTime, 0.2);
    this.diner.inside.gain.setTargetAtTime(1 - this.strolling, this.context.currentTime, 0.3);
    this.diner.outside.gain.setTargetAtTime(Math.max(this.strolling, 0.35 * this.doorAjar), this.context.currentTime, 0.3);
    this.diner.grill.gain.setTargetAtTime(this.atGrill, this.context.currentTime, 0.3);
    this.gale.indoors.gain.setTargetAtTime(1 - 0.75 * this.exposed, this.context.currentTime, 0.12);
    this.gale.outdoors.gain.setTargetAtTime(this.exposed ** 1.4, this.context.currentTime, 0.12);
    this.bunker.below.gain.setTargetAtTime(this.buried, this.context.currentTime, 0.2);
    this.bunker.above.gain.setTargetAtTime(this.bleak, this.context.currentTime, 0.3);
    this.ropeway.within.gain.setTargetAtTime(1 - 0.7 * this.aloft, this.context.currentTime, 0.2);
    this.ropeway.without.gain.setTargetAtTime(this.aloft * (0.65 + 0.35 * this.gusting + 0.3 * this.hauling), this.context.currentTime, 0.3);
    this.ropeway.rollers.gain.setTargetAtTime(this.hauling, this.context.currentTime, 0.3);
    this.magma.gain.setTargetAtTime(this.seething, this.context.currentTime, 0.4);
    this.heaven.choir.gain.setTargetAtTime(this.grace, this.context.currentTime, 0.8);
    this.heaven.wind.gain.setTargetAtTime(this.rushing, this.context.currentTime, 0.25);
    this.heaven.water.gain.setTargetAtTime(this.plashing, this.context.currentTime, 0.2);
    this.motor.gain.setTargetAtTime(this.humming, this.context.currentTime, 0.35);
    this.roar.gain.setTargetAtTime(this.tunnel, this.context.currentTime, 0.18);
    this.meadow.gain.setTargetAtTime(this.airy, this.context.currentTime, 0.2);
    this.rose.gain.setTargetAtTime(this.showering * levels.treehouse, this.context.currentTime, 0.25);
    this.brook.gain.setTargetAtTime(this.splashing, this.context.currentTime, 0.2);
    this.climb.gain.setTargetAtTime(this.climbing, this.context.currentTime, 0.3);
    this.plunge.gain.setTargetAtTime(this.plunging, this.context.currentTime, 0.15);
    this.waves.gain.setTargetAtTime(this.surf, this.context.currentTime, 0.12);
    this.foam.gain.setTargetAtTime(this.surf ** 2 * 1.6, this.context.currentTime, 0.2);
    this.throat.gain.setTargetAtTime(0.5 * this.purring * levels.mouse, this.context.currentTime, 0.4);
  }
}
