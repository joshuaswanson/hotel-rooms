import { LEAD, seconds } from './records.js';

/** Something that plays one looped record at a time out of a loudspeaker, and an ear on it for the lights. */
export class Turntable {
  constructor(level) { Object.assign(this, { level, tapes: {}, wanted: null, playing: undefined, turning: null }); }

  /** Decodes recordings ahead of time, whether or not there is anything to play them on yet. */
  async collect(files) {
    const decoder = new OfflineAudioContext(2, 1, 48000);
    await Promise.all(Object.entries(files).map(async ([name, file]) => (this.tapes[name] = await decoder.decodeAudioData(file))));
  }

  plug(context, out) {
    const wall = context.createBiquadFilter(), ear = context.createAnalyser();
    wall.type = 'lowpass';
    wall.frequency.value = 520;
    wall.connect(out);
    Object.assign(ear, { fftSize: 2048, smoothingTimeConstant: 0.55 });
    Object.assign(this, { context, wall, ear, heard: new Uint8Array(ear.frequencyBinCount) });
  }

  /** Chooses what to play; nothing stops the music. `turn` sees to it as soon as there is something to play it on. */
  put(record) { this.wanted = record; }

  turn(cutoff) {
    const { context, wanted: record } = this, now = context.currentTime;
    this.wall.frequency.setTargetAtTime(cutoff, now, 0.12);
    if (this.playing === record || (record && !this.tapes[record.name])) return;
    if (this.turning) {
      const { source, gain } = this.turning;
      source.playbackRate.setTargetAtTime(0.35, now, 0.22);
      gain.gain.setTargetAtTime(0, now, 0.12);
      source.stop(now + 1.2);
    }
    this.turning = null;
    this.playing = record;
    if (!record) return;
    const source = Object.assign(context.createBufferSource(), { buffer: this.tapes[record.name], loop: true, loopStart: LEAD, loopEnd: LEAD + seconds(record) }), gain = context.createGain(), start = now + 0.35;
    gain.gain.value = this.level;
    source.connect(gain);
    gain.connect(this.wall), gain.connect(this.ear);
    source.start(start, LEAD);
    this.turning = { source, gain, start };
  }

  /** How many seconds into its loop a record is, if it can be heard at all. */
  groove(record) {
    if (this.context?.state !== 'running' || this.playing !== record) return null;
    return Math.max(0, this.context.currentTime - this.turning.start) % seconds(record);
  }

  /** Fills `bands` with how loud the music is from low to high. */
  listen(bands) {
    if (this.context?.state !== 'running') return false;
    const { ear, heard } = this, wide = this.context.sampleRate / ear.fftSize;
    ear.getByteFrequencyData(heard);
    for (let k = 0; k < bands.length; k++) {
      const from = Math.floor((45 * 2.05 ** k) / wide), to = Math.max(from + 1, Math.floor((45 * 2.05 ** (k + 1)) / wide));
      let loud = 0;
      for (let n = from; n < to; n++) loud = Math.max(loud, heard[n]);
      bands[k] = Math.max(0, Math.min(1, (loud / 255 - 0.52 + 0.04 * k) * 1.75));
    }
    return true;
  }
}
