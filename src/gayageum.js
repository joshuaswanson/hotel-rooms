/** Tunes as [note, beats] with C5 as 0. */
const ARIRANG = [
  ...[[0, 1.5], [2, 0.5], [0, 0.5], [2, 0.5], [5, 1.5], [7, 0.5], [5, 0.5], [7, 0.5], [9, 1], [7, 0.5], [9, 0.25], [7, 0.25], [5, 0.5], [2, 0.5], [0, 1.5], [2, 0.5], [0, 0.5], [2, 0.5]],
  ...[[5, 1.5], [7, 0.5], [5, 0.5], [7, 0.5], [9, 0.5], [7, 0.5], [5, 0.5], [2, 0.5], [0, 0.5], [2, 0.5], [5, 1.5], [7, 0.5], [5, 1], [5, 3]],
  ...[[12, 2], [12, 1], [12, 1], [9, 1], [7, 1], [9, 1], [7, 0.5], [9, 0.25], [7, 0.25], [5, 0.5], [2, 0.5], [0, 1.5], [2, 0.5], [0, 0.5], [2, 0.5]],
  ...[[5, 1.5], [7, 0.5], [5, 0.5], [7, 0.5], [9, 0.5], [7, 0.5], [5, 0.5], [2, 0.5], [0, 0.5], [2, 0.5], [5, 1.5], [7, 0.5], [5, 1], [5, 3]],
];
const MUSING = [
  ...[[-7, 2], [0, 1], [-3, 0.5], [0, 0.5], [2, 2], [5, 1.5], [2, 0.5], [0, 1], [-3, 3], [0, 0.5], [2, 0.5], [5, 1], [7, 1], [9, 2], [7, 0.5], [5, 0.5], [2, 1], [0, 2]],
  ...[[12, 1.5], [9, 0.5], [7, 1], [9, 0.5], [7, 0.5], [5, 1], [2, 1], [5, 2], [0, 1], [2, 0.5], [0, 0.5], [-3, 1], [-7, 1], [-7, 3]],
];
const TUNES = [{ beat: 0.66, notes: ARIRANG }, { beat: 0.8, notes: MUSING }];
const STRINGS = [-12, -10, -7, -5, -3, 0, 2, 5, 7, 9, 12, 14];
const AHEAD = 0.15, REST = 9, BAR = 3;

/** Every pluck of a tune as [seconds, note, loudness], with a low string now and then under the melody. */
function arrange({ beat, notes }) {
  const plucks = [];
  let at = 0;
  for (const [note, beats] of notes) {
    plucks.push([at * beat, note, beats < 0.5 ? 0.6 : 1]);
    if (at % BAR === 0) plucks.push([at * beat - 0.05, note > 4 ? -7 : -12, 0.5]);
    if (beats >= 2) plucks.push([(at + 1) * beat, note - 12 >= -12 ? note - 12 : note, 0.34], [(at + 1.5) * beat, note, 0.3]);
    at += beats;
  }
  return plucks.sort((a, b) => a[0] - b[0]);
}

/** A zither that plays to itself. `shake` says how hard each of its twelve strings is trembling. */
export class Gayageum {
  constructor(onPluck) {
    Object.assign(this, { onPluck, shake: new Float32Array(STRINGS.length), due: [], tune: 0, next: 0, start: null, plucks: arrange(TUNES[0]), last: null });
  }

  update(time) {
    const delta = this.last === null ? 0 : time - this.last;
    if (this.last === null || Math.abs(delta) > 1) this.start = time + 1.5, this.next = 0, this.due.length = 0, this.shake.fill(0);
    this.last = time;
    while (this.next < this.plucks.length && this.start + this.plucks[this.next][0] < time + AHEAD) {
      const [when, note, loud] = this.plucks[this.next++], at = this.start + when;
      this.due.push([at, STRINGS.indexOf(note), loud]);
      this.onPluck(note, loud, Math.max(at - time, 0));
    }
    if (this.next === this.plucks.length && time > this.start + this.plucks.at(-1)[0] + REST) {
      this.plucks = arrange(TUNES[++this.tune % TUNES.length]);
      this.start = time;
      this.next = 0;
    }
    const fade = Math.exp(-Math.max(delta, 0) * 2.4);
    for (let k = 0; k < STRINGS.length; k++) this.shake[k] *= fade;
    this.due = this.due.filter(([at, string, loud]) => {
      if (at > time) return true;
      if (string >= 0) this.shake[string] = loud;
      return false;
    });
  }
}
