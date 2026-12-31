import * as THREE from 'three';
import { Tube, arcade, type } from './arcade.js';
import { at, place } from './discolight.js';
import { Evening, evening } from './forecourt.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Partition } from './partition.js';
import { DISCS, seconds } from './records.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;
const REACH = 2.4, SWING = 1.62, BANDS = 6;
const rgb = (...c) => new THREE.Vector3(...c);
const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };

/** What each song does to the tubes: the rose ones, the teal ones, the amber ones, and how much they move with it. */
const MOODS = {
  still: { rose: rgb(1, 0.10, 0.42), teal: rgb(0.04, 0.85, 0.80), amber: rgb(1, 0.52, 0.20), move: 0 },
  'tail-lights': { rose: rgb(1, 0.05, 0.30), teal: rgb(0.10, 0.30, 1), amber: rgb(0.80, 0.20, 1), move: 0.55 },
  'seventy-six-years': { rose: rgb(1, 0.16, 0.55), teal: rgb(0.04, 0.95, 0.70), amber: rgb(1, 0.62, 0.16), move: 0.75 },
  'last-booth': { rose: rgb(0.95, 0.10, 0.22), teal: rgb(0.36, 0.24, 0.95), amber: rgb(1, 0.40, 0.14), move: 0.25 },
};

/** The way out to the car park, with a bell on it. */
function frontDoor(suite, { door: [u, hinge, half], hinge: spot }, sounds) {
  const pivot = hangFrom(suite.getObjectByName('frontdoor'), new THREE.Vector3(...spot)), along = (s) => [u + s * Math.sin(SWING), hinge - s * Math.cos(SWING)];
  return new Partition({
    half: half + 0.1, doorway: 0.62, pace: 0.8, leaf: pivot,
    plane: (eye) => { const [a, b] = place(eye.x, eye.z); return [a - u, b]; },
    move: (open) => { pivot.rotation.y = SWING * open; },
    shut: [footprint(u - 0.05, -half, u + 0.05, half)],
    ajar: [0.3, 0.6, 0.95].map((s) => { const [a, b] = along(s); return footprint(a - 0.05, b - 0.05, a + 0.05, b + 0.05); }),
    onMove: (open) => sounds.shopDoor(open),
    onShut: () => sounds.shopDoorShut(),
  });
}

/** Three songs, and then a rest. */
class Jukebox {
  constructor(where, sounds) {
    Object.assign(this, { sounds, where: new THREE.Box3().setFromCenterAndSize(where, new THREE.Vector3(0.95, 1.6, 1.0)), colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3(), index: 0, since: 0, now: 0 });
    sounds.jukebox.put(DISCS[0]);
  }

  get record() { return DISCS[this.index] ?? null; }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}

  use() {
    this.index = (this.index + 1) % (DISCS.length + 1);
    this.since = this.now;
    this.sounds.jukebox.put(this.record);
    this.sounds.selector();
  }

  /** Where in its bars the song is. Without sound the lights still keep its time. */
  beat(time) {
    this.now = time;
    const { record } = this;
    return record ? ((this.sounds.jukebox.groove(record) ?? (time - this.since) % seconds(record)) * record.bpm) / 60 : 0;
  }
}

/** Colour goes round behind the jukebox's plastic; the wood and brass stay as they are. */
function bubbling(material, uniforms) {
  const { onBeforeCompile } = material, key = material.customProgramCacheKey.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    onBeforeCompile.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', 'uniform float uHue, uBeatLight;\nvoid main() {')
      .replace('#include <emissivemap_fragment>', `{
        vec3 paint = diffuseColor.rgb; float plastic = smoothstep(0.05, 0.22, paint.b - min(paint.r, paint.g)) * smoothstep(-0.02, 0.06, paint.b - paint.r) * smoothstep(0.12, 0.3, paint.b);
        float rise = vWorld.y * 0.55 + abs(vWorld.z - (${at(0, 1.38, 0).z.toFixed(3)})) * 0.5;
        vec3 wheel = 0.5 + 0.5 * cos(6.2831853 * (vec3(0.02, 0.36, 0.64) + rise - uHue));
        float bubble = 0.75 + 0.25 * sin(vWorld.y * 46.0 - uHue * 55.0);
        totalEmissiveRadiance += plastic * mix(wheel * wheel, vec3(1.0, 0.45, 0.16), 0.22) * bubble * (1.15 + 0.85 * uBeatLight);
      }`);
  };
  material.customProgramCacheKey = () => `${key()}-jukebox`;
  material.emissive.setScalar(0);
  material.needsUpdate = true;
}

const TELETYPE = ['HALLEY 1986', 'CLOSEST TONIGHT', 'LOOK SOUTH-WEST', 'AFTER SUNSET'];

/** Channel nine, all night: the comet, the weather, and the thing they put on when there is nothing left to show. */
class Television {
  constructor([x, y, z]) {
    this.tube = new Tube(0.365, 0.283, [256, 192], 1.25);
    this.tube.mesh.position.set(x, y, z);
    this.tube.mesh.rotation.y = -0.75 * Math.PI;
    this.shown = -1;
  }

  update(time) {
    this.tube.mesh.material.uniforms.uTick.value = time;
    const frame = Math.floor(time * 15);
    if (frame === this.shown) return;
    this.shown = frame;
    const { pen } = this.tube, part = time % 34;
    if (part < 16) this.comet(pen, part);
    else if (part < 28) this.weather(pen, part - 16);
    else this.card(pen);
    this.tube.show();
  }

  comet(pen, t) {
    const sky = pen.createLinearGradient(0, 0, 0, 192);
    sky.addColorStop(0, '#050824'), sky.addColorStop(1, '#2a1450');
    pen.fillStyle = sky, pen.fillRect(0, 0, 256, 192);
    for (let k = 0; k < 60; k++) pen.fillStyle = k % 5 ? '#7f8ad8' : '#ffffff', pen.fillRect((k * 71.3) % 256, (k * 37.7) % 150, 1, 1);
    const x = 74 + t * 3.2, y = 104 - t * 1.6;
    pen.globalCompositeOperation = 'lighter';
    for (let k = 0; k < 44; k++) pen.fillStyle = `rgba(150, 190, 255, ${0.10 * (1 - k / 44)})`, pen.beginPath(), pen.arc(x + k * 3.1, y - k * 1.5, 4 + k * 0.42, 0, 7), pen.fill();
    pen.fillStyle = '#ffffff', pen.beginPath(), pen.arc(x, y, 4.5, 0, 7), pen.fill();
    pen.globalCompositeOperation = 'source-over';
    pen.fillStyle = '#c2123e', pen.fillRect(0, 146, 256, 20), pen.fillStyle = '#0e1450', pen.fillRect(0, 166, 256, 26);
    type(pen, 'COMET WATCH', 10, 151, '#ffffff', 2), type(pen, TELETYPE[Math.floor(t / 4) % 4], 10, 174, '#ffe27a', 2), type(pen, '9', 232, 150, '#ffffff', 2);
  }

  weather(pen, t) {
    pen.fillStyle = '#123a7a', pen.fillRect(0, 0, 256, 192);
    pen.fillStyle = '#0c2856', pen.fillRect(0, 0, 256, 28), type(pen, 'TONIGHT', 10, 8, '#ffe27a', 3);
    [['RAIN', 'CLEARING', '51'], ['WIND', 'SW 6', ''], ['SKIES', 'CLEAR BY 9', ''], ['TOMORROW', 'SUN', '68']].forEach(([a, b, c], k) => t > k * 1.2 && (type(pen, a, 12, 44 + k * 34, '#9fd0ff', 3), type(pen, b, 118, 44 + k * 34, '#ffffff', 3), type(pen, c, 222, 44 + k * 34, '#ffb14a', 3)));
  }

  card(pen) {
    ['#c8c8c8', '#c8c800', '#00c8c8', '#00c800', '#c800c8', '#c80000', '#0000c8'].forEach((colour, k) => { pen.fillStyle = colour, pen.fillRect((k * 256) / 7, 0, 37, 134); });
    ['#0000c8', '#101010', '#c800c8', '#101010', '#00c8c8', '#101010', '#c8c8c8'].forEach((colour, k) => { pen.fillStyle = colour, pen.fillRect((k * 256) / 7, 134, 37, 14); });
    pen.fillStyle = '#101010', pen.fillRect(0, 148, 256, 44), pen.fillStyle = '#f0f0f0', pen.fillRect(40, 148, 46, 44);
  }
}

/** Small things under lamps that the room's reflections know nothing of. */
const SERVED = /^(burger|fries|cherrypie|latticepie|meringue|pancakes|donut|shake|sauces|walkman)_/;

/** A room at an all-night diner in the spring of 1986, an hour after the rain. */
export class Diner {
  constructor({ suite, forecourt, files, sounds }) {
    const { facts } = files, spot = (p) => new THREE.Vector3(...p);
    Object.assign(this, { facts, sounds, group: new THREE.Group(), last: null, levels: { rose: 0, teal: 0, amber: 0 }, bands: new Float32Array(BANDS), wash: { ...Object.fromEntries(['rose', 'teal', 'amber'].map((key) => [key, MOODS.still[key].clone()])), move: 0 }, stutter: 12 });
    sounds.jukebox.collect(files.tapes);
    this.evening = new Evening(facts, { traffic: files.traffic, lamps: files.lot_lamps, neon: files.lot_neon, filling: { model: files.filling, lamps: files.filling_lamps, lot: files.filling_lot } });
    this.outdoors = new THREE.Group().add(this.evening.group, forecourt);
    this.pies = hangFrom(suite.getObjectByName('pies'), spot(facts.pies));
    this.machines = arcade(facts, sounds);
    this.jukebox = new Jukebox(spot(facts.jukebox), sounds);
    this.front = frontDoor(suite, facts, sounds);
    this.television = new Television(facts.tv);
    this.shimmer = { uHue: { value: 0 }, uBeatLight: { value: 0 } };
    this.tubes = { rose: new Set(), teal: new Set(), amber: new Set() };
    for (const mesh of [...meshesOf(suite), ...meshesOf(forecourt)]) {
      const { material } = mesh, lamp = material.name.match(/^(?:lot_)?neon(rose|teal|amber)/);
      if (lamp) this.tubes[lamp[1]].add(material);
      if (material.name.startsWith('dinerscreen')) mesh.visible = false;
      if (material.name === 'glass_diner') material.uniforms.uStrength.value = 0.10;
      if (SERVED.test(material.name)) material.color.setScalar(/^(meringue|latticepie)/.test(material.name) ? 1.25 : 2.3);
      if (material.name.startsWith('shake')) Object.assign(material, { transparent: true, alphaTest: 0, side: THREE.FrontSide, metalness: 0 });
      if (material.name.startsWith('latticepie')) Object.assign(material, { roughness: 1, roughnessMap: null, metalness: 0, metalnessMap: null });
      if (material.name.startsWith('jukebox') && !this.dressed) this.dressed = true, bubbling(material, this.shimmer);
    }
    this.partitions = [...this.machines, this.jukebox, this.front];
    this.group.add(this.outdoors, this.television.tube.mesh, ...this.machines.map(({ tube }) => tube.mesh));
  }

  get playing() { return this.machines.find(({ playing }) => playing); }

  /** The car park ends at its rail and its fences, and the building is not to be walked round. */
  confine(position) {
    const { yard: [far, wide], room: [, front, right, left] } = this.facts, machine = this.playing;
    let [u, v] = place(position.x, position.z);
    if (machine) [u, v] = [machine.spot[0] + 0.80, machine.spot[1]];
    else if (u > front + 0.2) {
      u = Math.min(u, far), v = clamp(v, -wide, wide);
      if (v < right || v > left) u = Math.max(u, front + 0.45);
    } else return;
    const held = at(u, v, 0);
    position.x = held.x, position.z = held.z;
  }

  floor(x) { return place(x, 0)[0] > this.facts.kerb ? this.facts.lot : 0; }

  underfoot(x) { return place(x, 0)[0] > this.facts.room[1] + 0.1 ? 'concrete' : 'stone'; }

  drift(camera, player, time) {
    const delta = clamp(time - (this.drifted ?? time), 0, 0.1);
    this.drifted = time;
    for (const machine of this.machines) machine.hold(camera, player, delta);
  }

  /** One sign over the door has a loose wire. */
  buzz(time) {
    if (time > this.stutter + 0.7) this.stutter = time + 6 + 16 * Math.random();
    const into = time - this.stutter;
    return into > 0 && into < 0.7 ? (Math.sin(into * 91) * Math.sin(into * 37) > 0.1 ? 0.25 : 1) : 1;
  }

  update(time, eye) {
    const delta = this.last === null ? 0.05 : clamp(time - this.last, 0, 0.1), [u, v] = place(eye.x, eye.z), { sounds, bands, wash, jukebox } = this;
    this.last = time;
    const outside = smoothstep(u, 6.2, 7.6), beat = jukebox.beat(time), { record } = jukebox, mood = MOODS[record?.name ?? 'still'], ease = 1 - Math.exp(-delta * 1.8);
    const heard = record && sounds.jukebox.listen(bands), hit = record ? Math.exp(-3.6 * (beat % 1)) : 0;
    for (const key of ['rose', 'teal', 'amber']) wash[key].lerp(mood[key], ease);
    wash.move = lerp(wash.move, mood.move, ease);
    const hum = 0.975 + 0.025 * Math.sin(time * 47) * Math.sin(time * 7.3), off = Math.floor(beat) % 2, loud = heard ? 0.4 + 0.8 * bands[1] : 1;
    const goal = { rose: lerp(1, 0.52 + 0.75 * loud * (off ? 0.25 : hit), wash.move), teal: lerp(1, 0.52 + 0.75 * loud * (off ? hit : 0.25), wash.move), amber: lerp(1, 0.75 + 0.6 * hit, wash.move) };
    const loose = this.buzz(time);
    for (const [key, uniform] of [['rose', evening.uRose], ['teal', evening.uTeal], ['amber', evening.uAmber]]) {
      this.levels[key] += (goal[key] - this.levels[key]) * (1 - Math.exp(-delta * 26));
      const level = this.levels[key] * hum * (key === 'teal' ? loose : 1);
      uniform.value.copy(wash[key]).multiplyScalar(GAIN[key] * level);
      for (const material of this.tubes[key]) material.emissive.setRGB(...wash[key]), (material.emissiveIntensity = (key === 'amber' ? 2.6 : 4.2) * (0.35 + 0.65 * level));
    }
    this.shimmer.uHue.value = (time * 0.055) % 1;
    this.shimmer.uBeatLight.value = hit * wash.move;
    this.pies.rotation.y = time * 0.32;
    const near = u < 6.2 && v > -1.5;
    for (const machine of this.machines) machine.update(time, delta, near);
    if (u < 6.4) this.television.update(time);
    this.front.update(time, eye);
    this.evening.update(time, sounds);
    sounds.strolling = outside, sounds.doorAjar = this.front.openness;
    sounds.atGrill = clamp(1.2 - Math.hypot(u - 1.6, v + 6) / 5.5, 0, 1) * (1 - outside);
  }
}

/** How strongly each colour of tube lights what is round it. */
const GAIN = { rose: 1.0, teal: 1.0, amber: 1.0 };
