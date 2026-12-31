/** What is in the diner's jukebox: three songs of 1986 that nobody ever released. Played by groove.js's band with its instruments traded for synthesisers. */

import { DISCS as TITLES } from '../src/records.js';
import { Band, pitch } from './groove.js';

/** Chords are a bass note and four above it; a tune is [beat, note, beats]; an arpeggio picks notes of the chord, sixteenth by sixteenth. */
const PARTS = [
  {
    chords: [[45, 60, 64, 69, 72], [41, 60, 65, 69, 72], [48, 60, 64, 67, 72], [43, 59, 62, 67, 71], [45, 60, 64, 69, 72], [41, 60, 65, 69, 72], [50, 57, 62, 65, 69], [40, 56, 59, 64, 68]],
    drive: 'highway', bass: 'eighths', arpeggio: [0, 2, 1, 3, 2, 1, 3, 2, 0, 2, 1, 3, 2, 3, 1, 2], pad: 0.9,
    tune: [[0, 76, 1.5], [1.5, 74, 0.5], [2, 72, 1], [3, 69, 1], [4, 72, 1.5], [5.5, 74, 0.5], [6, 72, 2], [8, 79, 1.5], [9.5, 76, 0.5], [10, 72, 1], [11, 76, 1], [12, 74, 2.5], [15, 71, 0.5], [15.5, 74, 0.5], [16, 76, 1.5], [17.5, 74, 0.5], [18, 72, 1], [19, 76, 1], [20, 81, 2], [22, 79, 1], [23, 77, 1], [24, 77, 1.5], [25.5, 76, 0.5], [26, 74, 2], [28, 76, 1.5], [29.5, 80, 0.5], [30, 83, 1.9]],
  },
  {
    chords: [[50, 62, 66, 69, 74], [45, 61, 64, 69, 73], [47, 62, 66, 71, 74], [43, 62, 67, 71, 74], [50, 62, 66, 69, 74], [45, 61, 64, 69, 73], [43, 62, 67, 71, 74], [45, 62, 64, 69, 73]],
    drive: 'dance', bass: 'octaves', stabs: [0, 3, 6, 10, 12], pad: 0.4, bells: true,
    tune: [[0, 78, 0.5], [0.5, 78, 0.5], [1, 81, 0.75], [1.75, 78, 0.75], [2.5, 76, 0.5], [3, 74, 0.9], [4, 76, 0.5], [4.5, 76, 0.5], [5, 78, 0.75], [5.75, 76, 0.75], [6.5, 73, 1.4], [8, 74, 0.5], [8.5, 74, 0.5], [9, 78, 0.75], [9.75, 81, 0.75], [10.5, 83, 1.2], [12, 83, 0.75], [12.75, 81, 0.75], [13.5, 79, 0.5], [14, 78, 1.8], [16, 78, 0.5], [16.5, 78, 0.5], [17, 81, 0.75], [17.75, 78, 0.75], [18.5, 86, 1.4], [20, 85, 0.75], [20.75, 81, 0.75], [21.5, 76, 2], [24, 79, 0.75], [24.75, 83, 0.75], [25.5, 86, 1.4], [27, 83, 0.9], [28, 81, 1.5], [29.5, 79, 0.5], [30, 76, 0.75], [30.75, 73, 1.1]],
  },
  {
    chords: [[48, 60, 64, 67, 74], [45, 60, 64, 67, 71], [41, 60, 64, 67, 69], [43, 59, 62, 67, 72], [40, 59, 62, 67, 71], [45, 60, 64, 67, 72], [38, 60, 65, 69, 72], [43, 60, 65, 67, 71]],
    drive: 'slowdance', bass: 'long', keys: true, pad: 1, horn: true,
    tune: [[0.5, 76, 0.5], [1, 79, 0.5], [1.5, 84, 2], [4, 83, 0.5], [4.5, 79, 0.5], [5, 76, 2.4], [8.5, 72, 0.5], [9, 76, 0.5], [9.5, 81, 1.4], [11, 79, 0.9], [12, 79, 1.4], [13.5, 77, 0.5], [14, 74, 1.7], [16.5, 74, 0.5], [17, 79, 0.5], [17.5, 83, 1.9], [20, 84, 0.75], [20.75, 83, 0.5], [21.25, 79, 0.5], [21.75, 76, 1.9], [24.5, 77, 0.5], [25, 81, 0.5], [25.5, 84, 1.5], [27, 86, 0.9], [28, 83, 2.6]],
  },
];

export const DISCS = TITLES.map((title, k) => ({ ...title, ...PARTS[k] }));

export class Synths extends Band {
  constructor(context, out) {
    super(context, out);
    this.late = context.createDelay(1);
    this.repeats = this.gain(0.34);
    this.late.connect(this.repeats).connect(this.late);
    this.repeats.connect(this.pumped), this.repeats.connect(this.room);
  }

  /** A drum in a big room whose echo is cut dead. */
  gated(at, level = 1) {
    this.hiss(at, 0.24, this.through(this.voice(at, { level: 0.46 * level, attack: 0.001, hold: 0.15, fade: 0.05, out: this.out }), 'lowpass', 5200, 0.5));
    this.hiss(at, 0.05, this.through(this.voice(at, { level: 0.40 * level, attack: 0.0005, fade: 0.04, out: this.out }), 'bandpass', 2100, 0.7));
    const skin = this.wave('triangle', 260, at, at + 0.2, this.voice(at, { level: 0.42 * level, attack: 0.001, fade: 0.15, out: this.out }));
    skin.frequency.exponentialRampToValueAtTime(150, at + 0.09);
  }

  clap(at, level = 1) {
    for (const [late, loud] of [[0, 0.7], [0.012, 0.7], [0.024, 1]]) this.hiss(at + late, 0.16, this.through(this.voice(at + late, { level: 0.36 * level * loud, attack: 0.0005, fade: loud === 1 ? 0.14 : 0.012, wet: 0.5, out: this.out }), 'bandpass', 1250, 1.3));
  }

  /** The falling tom that gives away the year. */
  tom(at, note, level) {
    const skin = this.wave('sine', pitch(note) * 1.9, at, at + 0.45, this.voice(at, { level: 0.44 * level, attack: 0.001, hold: 0.05, fade: 0.32, pan: (62 - note) / 26, wet: 0.35, out: this.out }));
    skin.frequency.exponentialRampToValueAtTime(pitch(note) * 0.8, at + 0.3);
    this.hiss(at, 0.03, this.through(this.voice(at, { level: 0.10 * level, attack: 0.0005, fade: 0.03, out: this.out }), 'bandpass', 1800));
  }

  low(at, note, length, bite) {
    const tone = this.filter('lowpass', 200, 7), amp = this.voice(at, { level: 0.22, attack: 0.003, hold: length * 0.6, fade: 0.09 });
    tone.frequency.setValueAtTime(bite, at);
    tone.frequency.exponentialRampToValueAtTime(230, at + 0.06 + length * 0.7);
    tone.connect(amp);
    for (const detune of [-6, 7]) this.wave('sawtooth', pitch(note), at, at + length + 0.15, tone, detune);
    this.wave('square', pitch(note - 12), at, at + length + 0.15, this.through(amp, 'lowpass', 260));
  }

  pluck(at, note, length, level, pan) {
    const amp = this.voice(at, { level: 0.085 * level, attack: 0.002, hold: length * 0.3, fade: 0.16, pan, wet: 0.25 }), tone = this.filter('lowpass', 900, 5);
    tone.frequency.setValueAtTime(3600, at);
    tone.frequency.exponentialRampToValueAtTime(700, at + 0.16);
    tone.connect(amp), amp.connect(this.gain(0.5)).connect(this.late);
    for (const detune of [-8, 8]) this.wave('sawtooth', pitch(note), at, at + length + 0.25, tone, detune);
  }

  /** Six out-of-tune saws a note, opening slowly. */
  wash(at, notes, length, level) {
    for (const [k, note] of notes.entries()) for (const [detune, pan] of [[-13, -0.8], [0, 0.1], [12, 0.8]]) {
      const amp = this.voice(at, { level: 0.030 * level, attack: 0.18, hold: Math.max(length - 0.3, 0.05), fade: 0.5, pan, wet: 0.5 }), tone = this.filter('lowpass', 700, 0.8);
      tone.frequency.setValueAtTime(700, at);
      tone.frequency.linearRampToValueAtTime(2300, at + length);
      tone.connect(amp);
      this.wave('sawtooth', pitch(note), at, at + length + 0.6, tone, detune + 2 * k);
    }
  }

  stab(at, notes, length) {
    const tone = this.filter('lowpass', 5200, 1);
    tone.frequency.setValueAtTime(5200, at);
    tone.frequency.exponentialRampToValueAtTime(1500, at + 0.18);
    tone.connect(this.voice(at, { level: 0.070, attack: 0.004, hold: length, fade: 0.07, pan: -0.2, wet: 0.35 }));
    for (const note of notes) for (const detune of [-9, 8]) this.wave('sawtooth', pitch(note), at, at + length + 0.15, tone, detune);
  }

  /** The bright glassy keys of a machine with six sine waves. */
  glass(at, note, length, level, pan = 0) {
    const f = pitch(note), amp = this.voice(at, { level: 0.115 * level, attack: 0.002, hold: 0.05, fade: 0.9 + length, pan, wet: 0.45 });
    for (const [ratio, depth, fade, share] of [[1, 0.9, 0.7, 1], [14, 1.6, 0.11, 0.7], [3, 0.5, 0.4, 0.5]]) {
      const body = this.gain(share), carrier = this.wave('sine', f * (ratio === 3 ? 2 : 1), at, at + length + 1, body), bend = this.gain(0);
      body.connect(amp);
      bend.gain.setValueAtTime(f * depth * level, at), bend.gain.exponentialRampToValueAtTime(f * 0.004, at + fade);
      this.wave('sine', f * ratio, at, at + length + 1, bend);
      bend.connect(carrier.frequency);
    }
  }

  lead(at, note, length, level = 1) {
    const amp = this.voice(at, { level: 0.095 * level, attack: 0.012, hold: Math.max(length - 0.08, 0.02), fade: 0.16, wet: 0.45 }), tone = this.through(amp, 'lowpass', 3400, 1.6);
    amp.connect(this.gain(0.45)).connect(this.late);
    for (const [type, detune] of [['square', -5], ['sawtooth', 6]]) {
      const reed = this.wave(type, pitch(note) * 0.985, at, at + length + 0.25, tone, detune), sway = this.context.createOscillator(), depth = this.gain(0);
      reed.frequency.linearRampToValueAtTime(pitch(note), at + 0.035);
      depth.gain.setValueAtTime(0, at + 0.18), depth.gain.linearRampToValueAtTime(pitch(note) * 0.008, at + 0.5);
      sway.frequency.value = 5.6;
      sway.connect(depth).connect(reed.frequency);
      sway.start(at), sway.stop(at + length + 0.25);
    }
  }
}

const BASS = {
  eighths: (root) => Array.from({ length: 8 }, (_, k) => [k * 2, k === 7 ? root + 12 : root, 1.6]),
  octaves: (root) => [[0, 0], [2, 12], [3, 12], [4, 0], [6, 12], [8, 0], [10, 12], [11, 12], [12, 0], [14, 12], [15, 7]].map(([k, step]) => [k, root + step, 0.9]),
  long: (root) => [[0, root, 5.4], [6, root, 1.4], [8, root + 7, 3.2], [12, root + 12, 1.6], [14, root + 7, 1.6]],
};

function beats(band, drive, at, sixteenth, bar, last) {
  for (let k = 0; k < 16; k++) {
    const now = at + k * sixteenth;
    if (drive === 'highway') {
      if (k % 8 === 0 || (k === 10 && bar % 2)) band.kick(now, k === 10 ? 0.75 : 1);
      if (k % 8 === 4) band.gated(now);
      if (k % 2 === 0) band.hat(now, k % 4 ? 0.85 : 0.5, k === 14 && bar % 4 === 3);
    } else if (drive === 'dance') {
      if (k % 4 === 0) band.kick(now);
      if (k % 8 === 4) band.gated(now, 0.6), band.clap(now);
      band.hat(now, k % 4 === 2 ? 1 : 0.35, k % 4 === 2);
      if ([3, 11].includes(k)) band.shaker(now, 1);
    } else {
      if ([0, 7, 10].includes(k)) band.kick(now, k ? 0.6 : 0.95);
      if (k % 8 === 4) band.gated(now, 0.9);
      band.hat(now, k % 4 === 0 ? 0.55 : k % 2 ? 0.22 : 0.4);
    }
  }
  if (last) [[8, 64], [10, 64], [11, 60], [12, 57], [14, 52], [15, 48]].forEach(([k, note]) => band.tom(at + k * sixteenth, note, 0.9));
}

export function score(band, song) {
  const beat = 60 / song.bpm, sixteenth = beat / 4, bar = 4 * beat, { chords, bars } = song;
  band.late.delayTime.value = beat * 0.75;
  for (let n = 0; n < bars; n++) {
    const at = n * bar, [root, ...upper] = chords[n % 8], low = root > 43 ? root - 12 : root, second = n >= bars / 2;
    beats(band, song.drive, at, sixteenth, n, n % 8 === 7);
    for (const [k, note, length] of BASS[song.bass](low)) band.low(at + k * sixteenth, note, length * sixteenth, song.drive === 'slowdance' ? 520 : 1700);
    if (song.arpeggio) song.arpeggio.forEach((pick, k) => band.pluck(at + k * sixteenth, upper[pick] + (second && k % 4 === 3 ? 12 : 0), sixteenth, k % 4 ? 0.75 : 1, k % 2 ? 0.55 : -0.55));
    if (song.pad) band.wash(at, upper, bar * 0.97, song.pad);
    if (song.stabs) for (const k of song.stabs) band.stab(at + k * sixteenth, upper, sixteenth * 0.8);
    if (song.keys) for (const [k, level] of [[0, 1], [4, 0.45], [6, 0.6], [8, 0.8], [11, 0.4], [14, 0.5]]) upper.forEach((note, i) => (k % 8 === 0 || i % 2 === (k >> 1) % 2) && band.glass(at + k * sixteenth + 0.01 * i, note, 0.8, level, 0.3 * Math.sin(note)));
    if (song.bells && second) [0, 6, 12].forEach((k, i) => band.glass(at + k * sixteenth, upper[3 - i] + 12, 0.5, 0.7, 0.5));
  }
  const rounds = song.horn ? [0] : [0, 32];
  for (const later of rounds) for (const [when, note, length] of song.tune) {
    const at = (when + later) * beat;
    if (song.horn) band.horn(at, note - 12, length * beat);
    else band.lead(at, note, length * beat * 0.92, later ? 1 : 0.85), later && band.lead(at, note - (song.drive === 'dance' ? 12 : 0) + (song.drive === 'highway' ? 12 : 0), length * beat * 0.92, 0.35);
  }
}

