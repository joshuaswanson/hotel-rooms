import * as THREE from 'three';
import { Caldera, PLAN, fury, river } from './caldera.js';
import { at, place } from './discolight.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Partition } from './partition.js';
import { SharkTank } from './sharktank.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;
const REACH = 2.4, STEP = 0.36, SWING = 1.75;
const AMBER = '#ff9a3c', RED = '#ff2a1a';
const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };

/** Something to press. */
class Control {
  constructor(where, use) {
    Object.assign(this, { where, use, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}
}

/** The bookcase, which swings back into the room it hides. */
function secretDoor(suite, facts, sounds) {
  const hinge = new THREE.Vector3(...facts.bookdoor), pivot = hangFrom(suite.getObjectByName('bookdoor'), hinge), [u0, u1, wall] = facts.passage;
  const along = (s) => [u1 - s * Math.cos(SWING), wall + 0.29 + s * Math.sin(SWING)];
  return new Partition({
    half: 0.62, doorway: 0.62, pace: 0.5, leaf: pivot,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [v - wall - 0.15, u - (u0 + u1) / 2]; },
    move: (open) => { pivot.rotation.y = -SWING * open; },
    hides: (eye, spot) => { const v0 = place(eye.x, eye.z)[1], [u, v] = place(spot.x, spot.z); return v0 < wall && v > wall + 0.35 && (u < u0 || u > u1); },
    shut: [footprint(u0, wall - 0.03, u1, wall + 0.30)],
    ajar: [0.35, 0.7, 1.0].map((s) => { const [u, v] = along(s); return footprint(u - 0.1, v - 0.1, u + 0.1, v + 0.1); }),
    onMove: () => sounds.stoneSlide(),
    onShut: () => sounds.bookcaseShut(),
  });
}

/** A bronze casing round the back of the opening, and the brass hinge down the whole side of it that the bookcase turns on. */
function casing(facts, interior) {
  const [u0, u1, wall] = facts.passage, back = wall + 0.30, high = 2.35, group = new THREE.Group();
  const bronze = new THREE.MeshStandardMaterial({ color: '#a98455', metalness: 1, roughness: 0.38 }), brass = new THREE.MeshStandardMaterial({ color: '#b8873f', metalness: 1, roughness: 0.3 });
  interior.probeMaterials.add(bronze).add(brass);
  const add = (geometry, material, where) => { const mesh = new THREE.Mesh(geometry, material); mesh.position.copy(where), group.add(mesh); };
  const board = (a, b, c, d, low, top) => add(new THREE.BoxGeometry(b - a, top - low, d - c), bronze, at((a + b) / 2, (c + d) / 2, (low + top) / 2));
  board(u1 - 0.004, u1 + 0.045, wall + 0.004, back + 0.004, 0, high + 0.04);
  board(u0 - 0.075, u0 - 0.030, wall + 0.116, back + 0.004, 0, high + 0.04);
  board(u0 - 0.075, u1 + 0.045, wall + 0.116, back + 0.004, high, high + 0.04);
  const pin = [facts.bookdoor[0] - 1.35 + 0.004, wall + 0.303], knuckles = 18, tall = (high - 0.02) / knuckles;
  for (let k = 0; k < knuckles; k++) add(new THREE.CylinderGeometry(k % 2 ? 0.0135 : 0.0125, k % 2 ? 0.0135 : 0.0125, tall - 0.002, 20), brass, at(...pin, 0.01 + tall * (k + 0.5)));
  add(new THREE.BoxGeometry(0.044, high - 0.02, 0.003), brass, at(u1 + 0.024, back + 0.0055, high / 2));
  return group;
}

/** Three sets on the wall of the hidden room: the rocket, the clock and the shark. */
class Readout {
  constructor(where, wide = 0.76, tall = 0.6) {
    this.canvas = Object.assign(document.createElement('canvas'), { width: 608, height: 480 });
    this.pen = this.canvas.getContext('2d');
    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.ShaderMaterial({
      uniforms: { uPicture: { value: this.texture }, uFuryTime: fury.uFuryTime },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 vUv; uniform sampler2D uPicture; uniform float uFuryTime; void main() { vec2 off = vUv - 0.5; vec3 seen = texture2D(uPicture, vUv).rgb; float line = 0.88 + 0.12 * sin(vUv.y * 900.0) * smoothstep(0.012, 0.003, fwidth(vUv.y)); gl_FragColor = vec4((seen * 1.5 + 0.006) * line * smoothstep(0.80, 0.30, length(off)) * (0.97 + 0.03 * sin(uFuryTime * 50.0)), 1.0); }',
    }));
    this.mesh.position.set(...where);
    this.mesh.position.z += 0.004;
  }

  draw(key, paint) {
    if (key === this.key) return;
    this.key = key;
    const { pen, canvas } = this;
    pen.fillStyle = '#060403', pen.fillRect(0, 0, canvas.width, canvas.height);
    paint(pen, canvas.width, canvas.height);
    this.texture.needsUpdate = true;
  }
}

function grid(pen, w, h, colour) {
  pen.strokeStyle = colour, pen.globalAlpha = 0.16, pen.lineWidth = 1;
  for (let x = 0; x <= w; x += 38) pen.beginPath(), pen.moveTo(x, 0), pen.lineTo(x, h), pen.stroke();
  for (let y = 0; y <= h; y += 40) pen.beginPath(), pen.moveTo(0, y), pen.lineTo(w, y), pen.stroke();
  pen.globalAlpha = 1;
}

function drawRocket(pen, w, h, colour, away) {
  grid(pen, w, h, colour);
  pen.strokeStyle = pen.fillStyle = colour, pen.lineWidth = 3;
  const x = w * 0.34, top = 46;
  if (!away) {
    pen.beginPath(), pen.moveTo(x - 34, 390), pen.lineTo(x - 34, 150), pen.quadraticCurveTo(x - 30, 80, x, top), pen.quadraticCurveTo(x + 30, 80, x + 34, 150), pen.lineTo(x + 34, 390), pen.closePath(), pen.stroke();
    for (const y of [150, 215, 285]) pen.beginPath(), pen.moveTo(x - 34, y), pen.lineTo(x + 34, y), pen.stroke();
    for (const s of [-1, 1]) pen.beginPath(), pen.moveTo(x + 34 * s, 320), pen.lineTo(x + 84 * s, 410), pen.lineTo(x + 34 * s, 390), pen.stroke();
  }
  pen.beginPath(), pen.moveTo(x - 110, 424), pen.lineTo(x + 110, 424), pen.stroke();
  pen.lineWidth = 12;
  [0.96, 0.88, 1, 0.72].forEach((full, k) => {
    const y = 120 + k * 70;
    pen.globalAlpha = 0.25, pen.beginPath(), pen.moveTo(w * 0.60, y), pen.lineTo(w * 0.93, y), pen.stroke();
    pen.globalAlpha = 1, pen.beginPath(), pen.moveTo(w * 0.60, y), pen.lineTo(w * (0.60 + 0.33 * (away ? 0.02 : full)), y), pen.stroke();
  });
}

function drawClock(pen, w, h, colour, text) {
  pen.fillStyle = colour, pen.textAlign = 'center', pen.textBaseline = 'middle';
  pen.font = '700 176px Menlo, monospace', pen.fillText(text, w / 2, h / 2 + 8);
}

function drawShark(pen, w, h, colour, share) {
  grid(pen, w, h, colour);
  pen.strokeStyle = pen.fillStyle = colour, pen.lineWidth = 3;
  pen.strokeRect(96, 60, w - 192, h - 120);
  const a = share * Math.PI * 2, x = w / 2 + 120 * Math.cos(a), y = h / 2 + 110 * Math.sin(a);
  pen.globalAlpha = 0.35;
  for (const r of [30, 52, 76]) pen.beginPath(), pen.arc(x, y, r, 0, 7), pen.stroke();
  pen.globalAlpha = 1, pen.beginPath(), pen.arc(x, y, 11, 0, 7), pen.fill();
}

/** The cat stands under a lamp that the room's reflections know nothing of. */
const LAMPLIT = new THREE.Color(2.7, 3.3, 4.1);

/** A suite inside a volcano for somebody with a rocket, a shark, a cat and a list of cities. */
export class Lair {
  constructor({ suite, files, interior, sounds }) {
    const { facts } = files, spot = (p) => new THREE.Vector3(...p);
    Object.assign(this, { facts, sounds, group: new THREE.Group(), last: null, pressed: null, count: null, shake: 0, lid: 0, push: 0, near: 1, told: null });
    this.caldera = new Caldera();
    this.tank = new SharkTank(files.creatures);
    this.outdoors = new THREE.Group().add(this.caldera.group, this.tank.group);
    this.cover = hangFrom(suite.getObjectByName('button_cover'), spot(facts.cover));
    this.button = hangFrom(suite.getObjectByName('button'), spot(facts.button));
    this.home = this.button.position.y;
    const named = (name) => [...new Set(meshesOf(suite).map(({ material }) => material).filter((material) => material.name === name))];
    this.redGlow = named('lairbutton');
    this.map = named('lairmap');
    for (const mesh of meshesOf(suite)) {
      if (mesh.material.name.startsWith('lairscreen')) mesh.visible = false;
      if (mesh.material.name === 'glass_lair') mesh.material.uniforms.uStrength.value = 0.05;
      if (mesh.material.name === 'whitecat') mesh.material.color.copy(LAMPLIT);
    }
    this.readouts = facts.screens.map((where) => new Readout(where));
    this.trigger = new Control(new THREE.Box3().setFromCenterAndSize(spot(facts.button), new THREE.Vector3(0.34, 0.26, 0.34)), () => this.press());
    this.bookcase = secretDoor(suite, facts, sounds);
    this.partitions = [this.bookcase, this.trigger];
    this.group.add(this.outdoors, casing(facts, interior), river(facts.river), ...this.readouts.map(({ mesh }) => mesh));
  }

  press() {
    if (this.pressed !== null) return;
    this.pressed = this.last;
    this.told = null;
    this.sounds.fatefulButton();
  }

  /** Down the middle of the lounge's step there is a way in; everywhere else round it there is a sofa. */
  confine(position) {
    const [u, v] = place(position.x, position.z), [pu, pv, r] = this.facts.pit, du = u - pu, dv = v - pv, far = Math.hypot(du, dv) || 1e-3, lane = du < 0 && Math.abs(dv) < 0.62;
    if (far > r + 0.24 || lane) { this.seated = far < r - 0.2; return; }
    const limit = this.seated ? Math.min(far, r - 0.98) : Math.max(far, r + 0.22), spot = at(pu + (du / far) * limit, pv + (dv / far) * limit, 0);
    position.x = spot.x, position.z = spot.z;
  }

  floor(x, z) {
    const [u, v] = place(x, z), { pit: [pu, pv, r, deep], dais: [bu, bv, wide, high] } = this.facts, far = Math.hypot(u - pu, v - pv);
    if (far < r) return -deep * (0.5 * smoothstep(r - far, 0, 0.10) + 0.5 * smoothstep(r - far, STEP - 0.05, STEP + 0.05));
    return high * smoothstep(wide - Math.hypot(u - bu, v - bv), -0.10, 0.02);
  }

  underfoot(x, z) {
    const [u, v] = place(x, z), { river: [near, beyond], pit: [pu, pv, r] } = this.facts;
    if (u > near && u < beyond && v < 6) return 'glass';
    return Math.hypot(u - pu, v - pv) < r - STEP ? 'carpet' : 'concrete';
  }

  /** The whole suite feels it when the rocket goes. */
  drift(camera, player, time) {
    if (this.shake < 0.001) return;
    camera.position.x += 0.011 * this.shake * Math.sin(time * 61);
    camera.position.y += 0.014 * this.shake * Math.sin(time * 73 + 1);
  }

  update(time, eye) {
    const delta = this.last === null ? 0.05 : clamp(time - this.last, 0, 0.1), { sounds } = this, [u, v] = place(eye.x, eye.z);
    this.last = time;
    if (this.pressed !== null && time - this.pressed > PLAN.next) this.pressed = null;
    const count = this.pressed === null ? null : time - this.pressed;
    this.count = count;
    const loud = this.caldera.update(time, count), alert = count === null ? 0 : smoothstep(count, 0.2, 0.7) * (1 - smoothstep(count, PLAN.gone - 2, PLAN.gone + 1)), beat = 0.5 - 0.5 * Math.cos(time * 5.2);
    this.shake += (loud - this.shake) * (1 - Math.exp(-delta * 5));
    this.tank.update(time);
    this.bookcase.update(time, eye);
    const breathe = 1 + 0.10 * Math.sin(time * 0.9) * Math.sin(time * 0.37) + 0.05 * Math.sin(time * 3.1) * Math.sin(time * 1.7), flare = this.shake;
    fury.uHeat.value = breathe;
    fury.uLava.value.set(1, 0.24, 0.05).multiplyScalar(GAIN.lava * breathe).add(new THREE.Vector3(1, 0.68, 0.38).multiplyScalar(GAIN.flare * flare));
    fury.uRiver.value.set(1, 0.24, 0.05).multiplyScalar(GAIN.river * (2 - breathe));
    fury.uAlarm.value.set(1, 0.025, 0.012).multiplyScalar(GAIN.alarm * alert * beat * beat);

    this.lid += ((count !== null && count < PLAN.still ? 1 : 0) - this.lid) * (1 - Math.exp(-delta * 9));
    this.push += ((count !== null && count > 0.25 && count < PLAN.still ? 1 : 0) - this.push) * (1 - Math.exp(-delta * 16));
    this.cover.rotation.z = -1.9 * this.lid;
    this.button.position.y = this.home - 0.016 * this.push;
    for (const material of this.redGlow) material.emissive.setRGB(1, 0.03, 0.02), (material.emissiveIntensity = count === null ? 0.75 + 0.35 * Math.sin(time * 2) : 1.4 + 2.2 * beat * alert);
    for (const material of this.map) material.emissiveIntensity = 1.5 + 0.9 * alert * beat;

    const colour = count === null ? AMBER : RED, left = count === null ? null : PLAN.ignite - count, clock = left === null ? '--:--' : `${left > 0 ? '-' : '+'}00:${String(Math.min(99, Math.floor(Math.abs(left > 0 ? Math.ceil(left) : left)))).padStart(2, '0')}`;
    if (v > 5.4 || this.told === null) {
      const away = count !== null && count > PLAN.ignite + 2 && count < PLAN.next - 2;
      this.readouts[0].draw(`${colour}${away}`, (pen, w, h) => drawRocket(pen, w, h, colour, away));
      this.readouts[1].draw(`${colour}${clock}`, (pen, w, h) => drawClock(pen, w, h, colour, clock));
      const share = Math.round(((time * 0.62) / this.tank.long) * 90) / 90;
      this.readouts[2].draw(`${share}`, (pen, w, h) => drawShark(pen, w, h, AMBER, share));
    }
    const second = count === null ? null : Math.floor(count);
    if (second !== null && second !== this.told) {
      if (second < PLAN.ignite) sounds.countdown(second, PLAN.ignite - second);
      if (second === PLAN.ignite) sounds.liftOff();
    }
    this.told = second ?? -1;
    sounds.seething = lerp(0.55, 1, smoothstep(u, 3, 8.6)) * (v > 6 ? 0.35 : 1);
  }
}

/** How strongly each fire lights the suite. */
const GAIN = { lava: 1.0, flare: 1.5, river: 0.9, alarm: 0.9 };
