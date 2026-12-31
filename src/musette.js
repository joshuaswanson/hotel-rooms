/** Three quarter time: `[midi note, beats]`, with null for a rest, and a `[bass, ...chord]` for every bar. */
const WALTZES = {
  gymnopedie: {
    beat: 0.80, held: 2,
    notes: [
      [null, 12], [null, 1], [78, 1], [81, 1], [79, 1], [78, 1], [73, 1], [71, 1], [73, 1], [74, 1], [69, 3], [66, 12],
      [null, 1], [78, 1], [81, 1], [79, 1], [78, 1], [73, 1], [71, 1], [73, 1], [74, 1], [69, 3], [73, 3], [78, 3], [64, 9],
      [69, 1], [71, 1], [72, 1], [76, 1], [74, 1], [71, 1], [74, 1], [72, 1], [71, 1], [74, 6],
      [76, 1], [78, 1], [79, 1], [81, 1], [72, 1], [74, 1], [76, 1], [74, 1], [71, 1], [74, 6], [null, 6],
    ],
    chords: [
      ...Array.from({ length: 8 }, () => [[43, 59, 62, 66], [38, 57, 61, 66]]).flat(),
      [43, 59, 62, 66], [38, 57, 61, 66], [43, 59, 62, 66], [38, 57, 61, 66], [42, 57, 61, 66], [47, 59, 62, 66], [40, 55, 59, 64], [40, 55, 59, 64], [38, 57, 62, 66],
      [45, 57, 60, 64], [38, 57, 62, 66], [38, 57, 60, 66], [38, 57, 62, 66], [38, 57, 60, 66],
      [40, 55, 59, 64], [38, 57, 60, 66], [38, 57, 60, 66], [40, 55, 59, 62], [38, 57, 62, 66], [38, 57, 62, 66], [38, 57, 62, 66],
    ],
  },
  sousLesToits: {
    beat: 0.30, held: 0.45,
    notes: [
      [76, 0.5], [75, 0.5], [76, 0.5], [72, 0.5], [69, 1], [72, 0.5], [71, 0.5], [72, 0.5], [69, 0.5], [64, 1], [68, 0.5], [71, 0.5], [76, 0.5], [74, 0.5], [72, 0.5], [71, 0.5], [74, 2], [71, 1],
      [76, 0.5], [75, 0.5], [76, 0.5], [74, 0.5], [71, 1], [74, 0.5], [72, 0.5], [71, 0.5], [68, 0.5], [64, 1], [71, 0.5], [72, 0.5], [71, 0.5], [70, 0.5], [71, 0.5], [74, 0.5], [72, 3],
      [77, 0.5], [76, 0.5], [77, 0.5], [74, 0.5], [69, 1], [74, 1], [77, 1], [81, 1], [81, 0.5], [80, 0.5], [81, 0.5], [76, 0.5], [72, 1], [76, 2], [72, 1],
      [74, 0.5], [73, 0.5], [74, 0.5], [71, 0.5], [68, 1], [71, 0.5], [70, 0.5], [71, 0.5], [68, 0.5], [64, 1], [69, 0.5], [72, 0.5], [76, 0.5], [81, 0.5], [80, 0.5], [76, 0.5], [81, 2], [null, 1],
    ],
    chords: [[45, 57, 60, 64], [40, 57, 60, 64], [40, 56, 59, 62], [44, 56, 59, 62], [40, 56, 59, 62], [44, 56, 59, 62], [40, 56, 59, 62], [45, 57, 60, 64], [38, 57, 62, 65], [45, 57, 62, 65], [45, 57, 60, 64], [40, 57, 60, 64], [40, 56, 59, 62], [44, 56, 59, 62], [45, 57, 60, 64], [45, 57, 60, 64]],
  },
};
const AHEAD = 0.5;

/** A waltz that goes round and round while it is `playing`. `onNote` gets a midi note, seconds to hold it, how loud it is, and how long from now. */
export class Waltz {
  constructor(name, onNote) {
    const { beat, held, notes, chords } = WALTZES[name], blows = [];
    let along = 0;
    for (const [note, beats] of notes) {
      if (note !== null) blows.push([along * beat, note, beats * beat, 1]);
      along += beats;
    }
    this.long = along * beat;
    for (let bar = 0; bar * 3 < along; bar++) {
      const [bass, ...chord] = chords[bar % chords.length];
      blows.push([bar * 3 * beat, bass, beat * Math.max(held, 0.8), 0.62]);
      for (const at of held > 1 ? [1] : [1, 2]) for (const note of chord) blows.push([(bar * 3 + at) * beat, note, beat * held, 0.32]);
    }
    Object.assign(this, { onNote, blows: blows.sort((a, b) => a[0] - b[0]), playing: false, next: 0, start: 0 });
  }

  play(now) {
    Object.assign(this, { playing: true, next: 0, start: now });
  }

  update(now) {
    if (!this.playing) return;
    for (;;) {
      const [when, note, held, loud] = this.blows[this.next], delay = this.start + when - now;
      if (delay > AHEAD) return;
      if (delay > -0.2) this.onNote(note, held, loud, Math.max(delay, 0));
      if (++this.next === this.blows.length) this.next = 0, (this.start += this.long);
    }
  }
}
