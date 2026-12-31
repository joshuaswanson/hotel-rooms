/** Tunes as [note, beats] with C5 as 0, and a chord for every `bar` beats of accompaniment. */
const TUNES = [
  {
    beat: 0.44, bar: 3, pickup: 1,
    notes: [[5, 0.75], [5, 0.25], [5, 1], [0, 1], [9, 0.75], [9, 0.25], [9, 1], [5, 1], [5, 0.75], [9, 0.25], [12, 1], [12, 1], [10, 0.75], [9, 0.25], [7, 2], [7, 0.75], [9, 0.25], [10, 1], [10, 1], [9, 0.75], [7, 0.25], [9, 1], [5, 1], [5, 0.75], [9, 0.25], [7, 1], [0, 1], [4, 0.75], [7, 0.25], [5, 2]],
    chords: ['F', 'F', 'F', 'C', 'C', 'F', 'C', 'F'],
  },
  {
    beat: 0.36, bar: 2, pickup: 0.5,
    notes: [
      ...[[0, 0.25], [2, 0.25], [4, 0.5], [7, 0.5], [7, 0.75], [9, 0.25], [7, 0.5], [4, 0.5], [0, 0.75], [2, 0.25], [4, 0.5], [4, 0.5], [2, 0.5], [0, 0.5], [2, 1.5]],
      ...[[0, 0.25], [2, 0.25], [4, 0.5], [7, 0.5], [7, 0.75], [9, 0.25], [7, 0.5], [4, 0.5], [0, 0.75], [2, 0.25], [4, 0.5], [4, 0.5], [2, 0.5], [2, 0.5], [0, 2]],
      ...[[5, 1], [5, 1], [9, 0.5], [9, 1], [9, 0.5], [7, 0.5], [7, 0.5], [4, 0.5], [0, 0.5], [2, 1.5]],
      ...[[0, 0.25], [2, 0.25], [4, 0.5], [7, 0.5], [7, 0.75], [9, 0.25], [7, 0.5], [4, 0.5], [0, 0.75], [2, 0.25], [4, 0.5], [4, 0.5], [2, 0.5], [2, 0.5], [0, 2]],
    ],
    chords: ['C', 'C', 'C', 'G', 'C', 'C', 'G', 'C', 'F', 'F', 'C', 'G', 'C', 'C', 'G', 'C'],
  },
  {
    beat: 0.38, bar: 2, pickup: 0,
    notes: [
      ...[[7, 0.5], [7, 0.5], [4, 0.5], [7, 0.5], [9, 0.5], [7, 0.5], [4, 1], [4, 0.5], [2, 1.5], [4, 0.5], [2, 1.5]],
      ...[[7, 0.5], [7, 0.5], [4, 0.5], [7, 0.5], [9, 0.5], [7, 0.5], [4, 1], [2, 0.75], [4, 0.25], [2, 1], [0, 2]],
      ...[[0, 0.75], [0, 0.25], [4, 0.5], [7, 0.5], [12, 2], [9, 0.75], [9, 0.25], [12, 0.5], [9, 0.5], [7, 2]],
      ...[[7, 0.5], [7, 0.5], [4, 0.5], [7, 0.5], [9, 0.5], [7, 0.5], [4, 1], [2, 0.5], [4, 0.25], [5, 0.5], [4, 0.25], [2, 0.5], [0, 2]],
    ],
    chords: ['C', 'C', 'G', 'G', 'C', 'C', 'G', 'C', 'C', 'C', 'F', 'C', 'C', 'C', 'G', 'C'],
  },
];
const CHORDS = { C: [36, 52, 55, 60], F: [41, 53, 57, 60], G: [43, 53, 55, 59] };
const LOW = 21, KEYS = 88;
const AHEAD = 0.15, REST = 16;

/** Every hammer blow of one tune played twice through: [seconds, midi note, seconds held, loudness]. */
function arrange({ beat, bar, pickup, notes, chords }) {
  const blows = [];
  const verse = pickup + chords.length * bar;
  for (const round of [0, 1]) {
    const start = round * (verse - pickup) * beat;
    let at = 0;
    for (const [note, beats] of notes) {
      const when = start + at * beat, held = beats * beat * 0.85;
      blows.push([when, 72 + note, held, 1], [when + 0.012, (round ? 84 : 60) + note, held, 0.55]);
      at += beats;
    }
    chords.forEach((name, k) => {
      const [bass, ...upper] = CHORDS[name], when = start + (pickup + k * bar) * beat;
      blows.push([when, k % 2 && bar === 2 ? bass + 7 : bass, beat * 0.9, 0.8]);
      for (let b = bar === 3 ? 1 : 0.5; b < bar; b += 1) {
        for (const note of upper) blows.push([when + b * beat, note, beat * 0.28, 0.36]);
        if (bar === 2 && b === 0.5) blows.push([when + beat, bass - 5 >= 31 ? bass - 5 : bass + 7, beat * 0.6, 0.6]);
      }
    });
  }
  return blows.sort((a, b) => a[0] - b[0]);
}

/** A piano that plays by itself, with a rest between tunes. `keys` says how far down each of its 88 keys is. */
export class Pianola {
  constructor(onNote) {
    Object.assign(this, { onNote, keys: new Float32Array(KEYS), held: new Float32Array(KEYS), tune: 0, next: 0, start: null, blows: arrange(TUNES[0]), last: null });
  }

  update(time) {
    const delta = this.last === null ? 0 : time - this.last;
    if (this.last === null || Math.abs(delta) > 1) this.start = time + 2, this.next = 0, this.held.fill(0);
    this.last = time;
    while (this.next < this.blows.length && this.start + this.blows[this.next][0] < time + AHEAD) {
      const [when, note, held, loud] = this.blows[this.next++], at = this.start + when;
      this.held[note - LOW] = at + held;
      this.keys[note - LOW] = 0;
      this.onNote(note, held, loud, Math.max(at - time, 0));
    }
    if (this.next === this.blows.length && time > this.start + this.blows.at(-1)[0] + REST) {
      this.blows = arrange(TUNES[++this.tune % TUNES.length]);
      this.start = time;
      this.next = 0;
    }
    for (let k = 0; k < KEYS; k++) {
      const down = this.held[k] > time ? 1 : 0;
      this.keys[k] += (down - this.keys[k]) * (1 - Math.exp(-Math.max(delta, 0) * (down ? 60 : 24)));
    }
  }
}
