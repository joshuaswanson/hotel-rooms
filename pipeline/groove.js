/** Three records, pressed on the spot: every instrument is synthesised once into a loop, so playing one costs nothing. `press_records.mjs` runs this in a browser. */

import { RECORDS as TITLES } from '../src/records.js';

const RATE = 44100, TAIL = 2.5;
export const pitch = (note) => 440 * 2 ** ((note - 69) / 12);

/** Chords are midi notes; a bass part is [sixteenth, steps from the root, length in sixteenths]; tunes are [beat, note, beats]. */
const PARTS = [
  {
    chords: [[50, 65, 69, 72, 76], [50, 65, 69, 72, 76], [46, 65, 70, 74, 77], [48, 64, 67, 72, 76], [50, 65, 69, 72, 77], [53, 65, 69, 72, 76], [43, 65, 70, 74, 79], [45, 64, 67, 73, 79]],
    bass: [[0, 0, 1.6], [2, 12, 1.4], [4, 0, 1.6], [6, 12, 1.4], [8, 0, 1.6], [10, 12, 1.4], [12, 0, 1.4], [14, 12, 0.9], [15, 7, 0.8]],
    drive: 'four', guitar: [2, 3, 6, 10, 11, 14], strings: true,
    tune: [[0, 81, 0.5], [0.5, 84, 0.5], [1, 86, 1.5], [3, 84, 0.5], [3.5, 81, 0.5], [4, 79, 0.75], [5, 77, 0.5], [5.5, 79, 0.5], [6, 81, 1.75], [8, 82, 0.5], [8.5, 81, 0.5], [9, 77, 1.5], [11, 74, 0.5], [11.5, 77, 0.5], [12, 79, 1.5], [14, 76, 0.5], [14.5, 79, 0.5], [15, 84, 0.9], [16, 86, 1], [17.5, 84, 0.5], [18, 81, 1.5], [20, 77, 0.5], [20.5, 81, 0.5], [21, 84, 1.5], [23, 81, 0.75], [24, 82, 1], [25.5, 79, 0.5], [26, 74, 1.75], [28, 73, 0.75], [29, 76, 0.75], [30, 79, 0.75], [31, 81, 0.9]],
    stabs: [[4, 6], [12, 6], [14, 0], [14, 6], [15, 10]],
  },
  {
    chords: [[40, 62, 67, 71, 74], [40, 62, 67, 71, 74], [45, 61, 67, 71, 76], [45, 61, 67, 71, 76], [40, 62, 67, 71, 74], [40, 62, 67, 71, 76], [48, 64, 67, 71, 74], [47, 63, 69, 73, 78]],
    bass: [[0, 0, 1.8], [3, 0, 0.7], [4, 12, 0.6], [6, 10, 0.9], [7, 12, 0.6], [8, 0, 0.8], [10, 3, 0.9], [11, 5, 0.9], [12, 7, 0.8], [14, 10, 0.7], [15, 12, 0.5]],
    drive: 'funk', guitar: [1, 2, 5, 7, 9, 10, 13, 15], clav: true, cowbell: true,
    tune: [[16, 76, 0.4], [16.75, 79, 0.4], [17.5, 81, 0.9], [19, 79, 0.4], [19.5, 76, 0.4], [20, 74, 1.2], [24, 76, 0.4], [24.75, 79, 0.4], [25.5, 83, 0.9], [27, 81, 0.4], [27.5, 79, 0.4], [28, 78, 0.6], [29, 81, 0.6], [30, 83, 1.4]],
    stabs: [[1, 14], [3, 8], [3, 11], [5, 14], [7, 0], [7, 3], [7, 6], [9, 14], [11, 8], [11, 11], [13, 14], [15, 0], [15, 3], [15, 6], [15, 10]],
  },
  {
    chords: [[41, 64, 67, 69, 72], [40, 62, 67, 71, 74], [38, 60, 65, 69, 76], [43, 60, 65, 69, 74], [36, 62, 64, 67, 71], [45, 60, 64, 67, 71], [38, 60, 65, 69, 76], [43, 59, 65, 69, 76]],
    bass: [[0, 0, 5], [6, 0, 1.6], [8, 7, 3.5], [12, 12, 1.8], [14, 7, 1.6]],
    drive: 'slow', piano: true, pad: true,
    tune: [[1, 76, 0.7], [1.75, 79, 0.25], [2, 81, 1.8], [4.5, 79, 0.5], [5, 74, 1.6], [7, 71, 0.5], [7.5, 74, 0.5], [8, 77, 1.4], [9.5, 76, 0.5], [10, 72, 1.7], [13, 72, 0.5], [13.5, 74, 0.5], [14, 76, 1.7], [16.5, 79, 0.5], [17, 83, 1.6], [19, 81, 0.5], [19.5, 79, 0.5], [20, 76, 2.4], [24.5, 77, 0.5], [25, 81, 1.4], [26.5, 79, 0.5], [27, 76, 0.8], [28, 74, 2.6]],
    stabs: [],
  },
];

export const RECORDS = TITLES.map((title, k) => ({ ...title, ...PARTS[k] }));

/** The players, all in one room, each with a place between the loudspeakers. */
export class Band {
  constructor(context, out) {
    this.context = context;
    this.out = out;
    this.noise = context.createBuffer(1, RATE * 2, RATE);
    const grain = this.noise.getChannelData(0);
    for (let k = 0; k < grain.length; k++) grain[k] = Math.random() * 2 - 1;
    this.room = context.createConvolver();
    const echo = context.createBuffer(2, RATE * 1.9, RATE);
    for (let side = 0; side < 2; side++) {
      const wave = echo.getChannelData(side);
      for (let k = 0; k < wave.length; k++) wave[k] = (Math.random() * 2 - 1) * Math.exp((-4.6 * k) / wave.length) * Math.min(1, k / 400);
    }
    this.room.buffer = echo;
    const wet = this.gain(0.30), bright = this.filter('lowpass', 5200);
    this.room.connect(bright).connect(wet).connect(out);
    /** Everything but the drums ducks a little under each kick. */
    this.pumped = this.gain(1);
    this.pumped.connect(out);
  }

  gain(value) {
    const node = this.context.createGain();
    node.gain.value = value;
    return node;
  }

  filter(type, frequency, q = 0.7) {
    const node = this.context.createBiquadFilter();
    Object.assign(node, { type });
    node.frequency.value = frequency;
    node.Q.value = q;
    return node;
  }

  /** A gain that swells to `level` and dies away, heard from `pan`. */
  voice(at, { level, attack = 0.003, hold = 0, fade, pan = 0, wet = 0, out = this.pumped }) {
    const amp = this.gain(0), side = this.context.createStereoPanner(), { gain } = amp;
    gain.setValueAtTime(0, at);
    gain.linearRampToValueAtTime(level, at + attack);
    gain.setValueAtTime(level, at + attack + hold);
    gain.exponentialRampToValueAtTime(level * 0.001, at + attack + hold + fade);
    side.pan.value = pan;
    amp.connect(side).connect(out);
    if (wet) {
      const send = this.gain(wet);
      side.connect(send).connect(this.room);
    }
    return amp;
  }

  wave(type, frequency, at, until, into, detune = 0) {
    const node = this.context.createOscillator();
    node.type = type;
    node.frequency.setValueAtTime(frequency, at);
    node.detune.value = detune;
    node.connect(into);
    node.start(at);
    node.stop(until);
    return node;
  }

  hiss(at, seconds, into) {
    const node = this.context.createBufferSource();
    node.buffer = this.noise;
    node.connect(into);
    node.start(at, Math.random() * (2 - seconds), seconds);
  }

  kick(at, level = 1) {
    const body = this.voice(at, { level: 0.74 * level, attack: 0.001, hold: 0.03, fade: 0.26, out: this.out });
    const drum = this.wave('sine', 150, at, at + 0.32, body);
    drum.frequency.exponentialRampToValueAtTime(48, at + 0.075);
    const beater = this.voice(at, { level: 0.22 * level, attack: 0.0005, fade: 0.018, out: this.out });
    this.hiss(at, 0.03, this.through(beater, 'bandpass', 3200));
    const { gain } = this.pumped;
    gain.setValueAtTime(1 - 0.34 * level, at);
    gain.linearRampToValueAtTime(1, at + 0.17);
  }

  through(into, type, frequency, q) {
    const node = this.filter(type, frequency, q);
    node.connect(into);
    return node;
  }

  snare(at, level = 1) {
    for (const [late, loud] of [[0, 0.5], [0.011, 0.55], [0.024, 1]]) this.hiss(at + late, 0.2, this.through(this.voice(at + late, { level: 0.52 * level * loud, attack: 0.001, fade: loud === 1 ? 0.17 : 0.016, wet: 0.35, out: this.out }), 'bandpass', 1750, 0.8));
    const skin = this.wave('triangle', 230, at, at + 0.12, this.voice(at, { level: 0.24 * level, attack: 0.001, fade: 0.09, out: this.out }));
    skin.frequency.exponentialRampToValueAtTime(165, at + 0.06);
  }

  rim(at) {
    this.wave('triangle', 1650, at, at + 0.05, this.voice(at, { level: 0.10, attack: 0.0005, fade: 0.035, pan: 0.2, wet: 0.5, out: this.out }));
  }

  hat(at, level, open = false) {
    this.hiss(at, open ? 0.3 : 0.06, this.through(this.voice(at, { level: level * 0.42, attack: 0.001, hold: open ? 0.05 : 0, fade: open ? 0.16 : 0.035, pan: 0.22, out: this.out }), 'highpass', open ? 6800 : 8600));
  }

  shaker(at, level) {
    this.hiss(at, 0.07, this.through(this.voice(at, { level: level * 0.20, attack: 0.014, fade: 0.04, pan: -0.45, out: this.out }), 'bandpass', 6200, 1.2));
  }

  cowbell(at, level) {
    const amp = this.through(this.voice(at, { level: 0.055 * level, attack: 0.001, fade: 0.16, pan: 0.4, wet: 0.2, out: this.out }), 'bandpass', 900, 1.5);
    this.wave('square', 562, at, at + 0.2, amp), this.wave('square', 845, at, at + 0.2, amp);
  }

  bass(at, note, length, bite) {
    const tone = this.filter('lowpass', 240, 5), amp = this.voice(at, { level: 0.21, attack: 0.004, hold: length * 0.7, fade: length * 0.35 + 0.03 });
    tone.frequency.setValueAtTime(bite, at);
    tone.frequency.exponentialRampToValueAtTime(260, at + 0.05 + length * 0.7);
    tone.connect(amp);
    this.wave('sawtooth', pitch(note), at, at + length + 0.1, tone), this.wave('square', pitch(note), at, at + length + 0.1, tone, 6);
    this.wave('sine', pitch(note), at, at + length + 0.1, this.voice(at, { level: 0.17, attack: 0.004, hold: length * 0.7, fade: length * 0.3 + 0.03 }));
  }

  /** Two strings and a wrist. */
  guitar(at, notes, length, level) {
    const amp = this.through(this.voice(at, { level: 0.34 * level, attack: 0.001, hold: length * 0.3, fade: length, pan: -0.55, wet: 0.12 }), 'highpass', 600), tone = this.through(amp, 'bandpass', 1500 + 900 * level, 0.9);
    notes.forEach((note, k) => this.wave('sawtooth', pitch(note), at + 0.004 * k, at + length * 2 + 0.05, tone, 5 * (k - 1)));
    this.hiss(at, 0.02, this.through(this.voice(at, { level: 0.05 * level, attack: 0.0005, fade: 0.016, pan: -0.55 }), 'bandpass', 2600));
  }

  clav(at, note, length) {
    const tone = this.filter('bandpass', 700, 3.2);
    tone.frequency.setValueAtTime(600, at);
    tone.frequency.linearRampToValueAtTime(2300, at + 0.07);
    tone.frequency.linearRampToValueAtTime(800, at + 0.2);
    tone.connect(this.voice(at, { level: 0.24, attack: 0.001, hold: length * 0.5, fade: 0.07, pan: 0.5, wet: 0.1 }));
    this.wave('square', pitch(note), at, at + length + 0.15, tone), this.wave('sawtooth', pitch(note) * 2, at, at + length + 0.15, tone);
  }

  /** Bows, three to a part. */
  strings(at, note, length, level, attack = 0.05) {
    [[-9, -0.6], [2, 0], [10, 0.6]].forEach(([detune, pan]) => {
      const amp = this.voice(at, { level: 0.085 * level, attack, hold: Math.max(length - attack, 0.02), fade: 0.24, pan, wet: 0.7 });
      const bow = this.wave('sawtooth', pitch(note), at, at + length + 0.45, this.through(amp, 'lowpass', 5600), detune);
      const sway = this.context.createOscillator(), depth = this.gain(pitch(note) * 0.005);
      sway.frequency.value = 5.4 + 0.02 * detune;
      sway.connect(depth).connect(bow.frequency);
      sway.start(at), sway.stop(at + length + 0.45);
    });
  }

  brass(at, notes, length) {
    const tone = this.filter('lowpass', 700, 1.4);
    tone.frequency.setValueAtTime(700, at);
    tone.frequency.exponentialRampToValueAtTime(4200, at + 0.05);
    tone.frequency.exponentialRampToValueAtTime(1300, at + 0.09 + length);
    tone.connect(this.voice(at, { level: 0.085, attack: 0.012, hold: length, fade: 0.10, pan: 0.18, wet: 0.45 }));
    for (const note of notes) for (const detune of [-7, 7]) this.wave('sawtooth', pitch(note), at, at + length + 0.2, tone, detune);
  }

  /** Tines struck by hammers: one wave bends another. */
  piano(at, note, length, level) {
    const amp = this.voice(at, { level: 0.13 * level, attack: 0.002, hold: 0.04, fade: 0.5 + length, pan: 0.35 * Math.sin(note), wet: 0.35 }), f = pitch(note);
    const tine = this.wave('sine', f, at, at + length + 0.6, amp), bend = this.gain(0), bell = this.context.createOscillator();
    bell.frequency.value = f * 14.02;
    bend.gain.setValueAtTime(f * 1.3 * level, at);
    bend.gain.exponentialRampToValueAtTime(f * 0.01, at + 0.25);
    bell.connect(bend).connect(tine.frequency);
    bell.start(at), bell.stop(at + 0.4);
    this.wave('sine', f * 2, at, at + length + 0.6, this.voice(at, { level: 0.034 * level, attack: 0.002, fade: 0.4, wet: 0.3 }));
  }

  /** A breathy horn for the end of the night. */
  horn(at, note, length) {
    const amp = this.voice(at, { level: 0.13, attack: 0.07, hold: Math.max(length - 0.12, 0.02), fade: 0.22, pan: -0.12, wet: 0.8 }), tone = this.through(amp, 'lowpass', 2300, 1.0);
    const reed = this.wave('sawtooth', pitch(note) * 0.972, at, at + length + 0.3, tone), sway = this.context.createOscillator(), depth = this.gain(0);
    reed.frequency.linearRampToValueAtTime(pitch(note), at + 0.09);
    depth.gain.setValueAtTime(0, at + 0.2);
    depth.gain.linearRampToValueAtTime(pitch(note) * 0.011, at + 0.6);
    sway.frequency.value = 5.1;
    sway.connect(depth).connect(reed.frequency);
    sway.start(at), sway.stop(at + length + 0.3);
    this.hiss(at, Math.min(length, 1.5), this.through(this.voice(at, { level: 0.012, attack: 0.05, hold: length * 0.5, fade: 0.2 }), 'bandpass', 2400));
  }
}

function drums(band, { drive }, at, sixteenth, bar, last) {
  for (let k = 0; k < 16; k++) {
    const now = at + k * sixteenth + (k % 2 && drive !== 'four' ? sixteenth * 0.12 : 0), beat = k % 4 === 0;
    if (drive === 'four') {
      if (beat) band.kick(now);
      if (k % 8 === 4) band.snare(now);
      band.hat(now, k % 4 === 2 ? 1 : beat ? 0.55 : 0.32, k % 4 === 2), band.shaker(now, k % 2 ? 0.6 : 1);
    } else if (drive === 'funk') {
      if ([0, 7, 10].includes(k) || (k === 4 || k === 12) && bar % 4 > 1) band.kick(now, k === 0 ? 1 : 0.8);
      if (k % 8 === 4) band.snare(now, 1.05);
      if ([7, 9, 15].includes(k)) band.snare(now, 0.16);
      band.hat(now, [1, 0.35, 0.7, 0.45][k % 4], k === 14 || k === 6 && bar % 2);
    } else {
      if ([0, 7, 8].includes(k)) band.kick(now, k === 7 ? 0.4 : 0.68);
      if (k % 8 === 4) band.rim(now), band.snare(now, 0.22);
      if (k % 2 === 0) band.hat(now, 0.38);
      band.shaker(now, k % 2 ? 0.5 : 0.9);
    }
  }
  if (last && drive !== 'slow') for (const [k, level] of [[10, 0.4], [11, 0.5], [13, 0.7], [14, 0.8], [15, 1]]) band.snare(at + k * sixteenth, level);
}

/** A walking bass keeps out of the way of the chord's own third and seventh. */
function suited(step, root, upper) {
  const has = (interval) => upper.some((note) => (note - root + 120) % 12 === interval);
  return (step === 3 && has(4)) || (step === 10 && has(11)) ? step + 1 : step;
}

function score(band, record) {
  const beat = 60 / record.bpm, sixteenth = beat / 4, bar = beat * 4, { chords, bars } = record;
  for (let n = 0; n < bars; n++) {
    const at = n * bar, [root, ...upper] = chords[n % chords.length], low = root > 45 ? root - 12 : root, second = n >= bars / 2;
    drums(band, record, at, sixteenth, n, n % 8 === 7);
    for (const [k, step, length] of record.bass) band.bass(at + k * sixteenth, low + suited(step, root, upper), length * sixteenth, record.drive === 'slow' ? 420 : 1500);
    for (const k of record.guitar ?? []) band.guitar(at + k * sixteenth, upper.slice(1).map((note) => note + (k % 4 === 3 ? 12 : 0)), k % 3 ? 0.035 : 0.09, k % 4 === 2 ? 1 : 0.6);
    if (record.clav) for (const [k, step] of [[0, 0], [2, 12], [3, 10], [5, 12], [8, 7], [10, 10], [11, 12], [13, 7]]) band.clav(at + k * sixteenth, root + 12 + step, sixteenth * 0.8);
    if (record.cowbell && second) for (const k of [0, 4, 8, 12]) band.cowbell(at + k * sixteenth, k ? 0.7 : 1);
    if (record.strings) upper.slice(0, 3).forEach((note) => band.strings(at, note + (second ? 12 : 0), bar * 0.93, 0.42, 0.12));
    if (record.pad) upper.forEach((note) => band.strings(at, note, bar * 0.98, 0.30, 0.5));
    if (record.piano) for (const [k, level] of [[0, 1], [3, 0.5], [6, 0.75], [10, 0.6], [14, 0.45]]) upper.forEach((note, i) => (k % 4 !== 3 || i % 2) && band.piano(at + k * sixteenth + 0.012 * i, note, 0.6, level));
  }
  for (const [n, k] of record.stabs) band.brass(n * bar + k * sixteenth, chords[n % chords.length].slice(1).map((note) => note + 0), 0.07);
  const rounds = record.drive === 'four' ? [0, 1] : [0];
  for (const round of rounds) for (const [when, note, length] of record.tune) {
    const at = (when + round * 32) * beat;
    if (record.drive === 'slow') band.horn(at, note, length * beat);
    else if (record.drive === 'four') band.strings(at, note, length * beat * 0.9, 1.25, 0.03), round && band.strings(at, note - 12, length * beat * 0.9, 0.7, 0.03);
    else for (const round_ of [0, 32]) band.brass(at + round_ * beat, [note, note - 12], length * beat * 0.7);
  }
  if (record.strings) for (let k = 0; k < 8; k++) band.strings((bars - 1) * bar + (2 + k / 4) * beat, [69, 71, 73, 74, 76, 77, 79, 81][k] + 12, beat / 5, 0.9, 0.015);
}

/** Plays a record through once out of hearing and folds its last echoes back over the start, so it runs round without a seam. */
export async function press(record, { players = Band, play = score } = {}) {
  const seconds = (record.bars * 240) / record.bpm, length = Math.round(seconds * RATE);
  const context = new OfflineAudioContext(2, length + TAIL * RATE, RATE), glue = context.createDynamicsCompressor(), mix = context.createGain();
  Object.assign(glue.threshold, { value: -14 }), Object.assign(glue.ratio, { value: 3 }), Object.assign(glue.attack, { value: 0.006 }), Object.assign(glue.release, { value: 0.14 });
  mix.gain.value = 0.72;
  mix.connect(glue).connect(context.destination);
  play(new players(context, mix), record);
  const taken = await context.startRendering(), loop = new AudioBuffer({ numberOfChannels: 2, length, sampleRate: RATE });
  for (let side = 0; side < 2; side++) {
    const from = taken.getChannelData(side), to = loop.getChannelData(side);
    to.set(from.subarray(0, length));
    for (let k = length; k < from.length; k++) to[k - length] += from[k];
  }
  return loop;
}
