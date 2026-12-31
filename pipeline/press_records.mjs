/** Plays the bands of groove.js and synths.js in a browser and writes public/disco/*.mp3 and public/diner/*.mp3. Needs ffmpeg and a dev server: node pipeline/press_records.mjs [http://localhost:5173] [disco|diner] */
import { execFileSync } from 'node:child_process';
import { mkdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright';
import { DISCS, LEAD, RECORDS } from '../src/records.js';

const server = process.argv[2] ?? 'http://localhost:5173', only = process.argv[3];
const jobs = [['disco', RECORDS], ['diner', DISCS]].filter(([room]) => !only || room === only).flatMap(([room, list]) => list.map(({ name }, index) => ({ room, name, index })));
const browser = await chromium.launch({ channel: 'chrome', headless: true });
await Promise.all(jobs.map(async ({ room, name, index }) => {
  const out = new URL(`../public/${room}/`, import.meta.url).pathname, page = await browser.newPage();
  mkdirSync(out, { recursive: true });
  await page.goto(`${server}/pipeline/groove.js`);
  const samples = await page.evaluate(async ([room, index, lead]) => {
    const { press, RECORDS } = await import('/pipeline/groove.js'), { DISCS, Synths, score } = await import('/pipeline/synths.js');
    const loop = room === 'disco' ? await press(RECORDS[index]) : await press(DISCS[index], { players: Synths, play: score });
    const ahead = Math.round(lead * loop.sampleRate), sides = [0, 1].map((side) => loop.getChannelData(side)), packed = new Int16Array(2 * (loop.length + 2 * ahead));
    for (let k = 0; k < packed.length / 2; k++) for (const side of [0, 1]) packed[2 * k + side] = 32767 * Math.max(-1, Math.min(1, sides[side][(k - ahead + loop.length) % loop.length]));
    const bytes = new Uint8Array(packed.buffer);
    let text = '';
    for (let k = 0; k < bytes.length; k += 32768) text += String.fromCharCode(...bytes.subarray(k, k + 32768));
    return btoa(text);
  }, [room, index, LEAD]);
  const raw = join(tmpdir(), `record-${name}.pcm`);
  writeFileSync(raw, Buffer.from(samples, 'base64'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', raw, '-b:a', '192k', join(out, `${name}.mp3`)]);
  unlinkSync(raw);
}));
await browser.close();
