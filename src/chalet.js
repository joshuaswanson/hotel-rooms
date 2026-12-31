import * as THREE from 'three';
import { Alp } from './alp.js';
import { JUNE, at, june, place, surface } from './alpine.js';
import { hangFrom, meshesOf } from './geometry.js';
import { steam } from './kitchen.js';
import { Partition } from './partition.js';

const FRONT = 7, DECK = 8.62, SOIL = -1.3;
const DOOR = { half: 0.62, tall: 2.08, swing: 1.78 };
const STAIR = { from: 7.24, to: 8.44, side: 4.35, tread: 0.29, steps: 7 };
const LIMIT = { out: 24.55, side: 12.25, back: 7.35 };
const REACH = 2.6;
const VAPOUR = new THREE.Color(0.95, 0.9, 0.8);
const CALL = { beat: 1.55, opening: 0.28, out: 0.088 };
const { clamp, smoothstep, lerp } = THREE.MathUtils;

const box = (u0, v0, z0, u1, v1, z1) => new THREE.Box3().setFromPoints([at(u0, v0, z0), at(u1, v1, z1)]);
const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });

function wayOut(leaf, sounds) {
  const hinge = DOOR.half;
  return new Partition({
    half: hinge,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - FRONT, v]; },
    move: (open) => (leaf.rotation.y = -DOOR.swing * open),
    targets: (open) => open > 0.3 ? [box(FRONT - 1.25, hinge - 0.08, 0, FRONT, hinge + 0.34, DOOR.tall)] : [box(FRONT - 0.05, -hinge, 0, FRONT + 0.06, hinge, DOOR.tall)],
    shut: [footprint(box(FRONT - 0.04, -hinge, 0, FRONT + 0.08, hinge, 1))],
    ajar: [footprint(box(FRONT - 1.22, hinge + 0.06, 0, FRONT, hinge + 0.24, 1))],
    onMove: () => sounds.porchDoor(),
    onShut: () => sounds.screenShut(),
  });
}

/** Something that answers when it is touched. */
class Touched {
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

const PERCH = new THREE.Color(0.24, 0.12, 0.05);
/** The bird lives shut in the dark, so it has light of its own for when it comes out. */
const feathers = ({ color, map }) => surface({
  uniforms: { uTint: { value: map ? PERCH : color } },
  vertexShader: 'varying vec3 vNormal; void main() { vNormal = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'varying vec3 vNormal; uniform vec3 uTint; void main() { vec3 n = normalize(vNormal); gl_FragColor = vec4(uTint * mix(vec3(0.30, 0.22, 0.15), vec3(1.0, 0.86, 0.66), 0.5 + 0.35 * n.y - 0.3 * n.z), 1.0); }',
});

/** Beech logs burnt down to coals behind the stove's grate, and the little flame under the fondue. */
const coals = surface({
  vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
  fragmentShader: /* glsl */ `
    varying vec3 vWorld; ${JUNE}
    void main() {
      if (vWorld.y > 0.79) { gl_FragColor = vec4(mix(vec3(0.5, 0.7, 2.2), vec3(3.0, 1.3, 0.3), smoothstep(0.815, 0.835, vWorld.y)), 1.0); return; }
      float up = clamp((vWorld.y - 0.43) / 0.33, 0.0, 1.0);
      float lump = noise3(vWorld * 26.0), crack = noise3(vWorld * 61.0 + 3.0);
      float breath = 0.75 + 0.25 * sin(uTime * 1.1 + 6.0 * lump) * sin(uTime * 0.63 + 9.0 * crack);
      float bed = smoothstep(0.50, 0.12, up + 0.35 * (lump - 0.5)) * mix(0.18, 1.0, smoothstep(0.38, 0.7, 0.5 * lump + 0.5 * crack)) * breath;
      float lick = smoothstep(0.52, 0.80, fbm(vec3(vWorld.xz * 11.0, vWorld.y * 7.0 - uTime * 1.5), 4) + 0.34 - 0.62 * up);
      gl_FragColor = vec4(vec3(0.012, 0.006, 0.004) + vec3(1.9, 0.34, 0.035) * bed + vec3(2.6, 1.05, 0.22) * lick * 0.8, 1.0);
    }`,
});

/** It keeps the right time, and the bird comes out on the hour, on the half and whenever it is asked. */
class CuckooClock {
  constructor(house, facts, sounds) {
    const hung = (name) => hangFrom(house.getObjectByName(name), new THREE.Vector3(...facts[name]));
    Object.assign(this, { sounds, bird: hung('cuckoo'), shutter: hung('cuckoo_shutter'), pendulum: hung('clock_pendulum'), hour: hung('hand_hour'), minute: hung('hand_minute') });
    this.where = new THREE.Vector3(...facts.cuckoo);
    for (const part of meshesOf(this.bird)) part.material = feathers(part.material);
    this.perch = this.bird.position.clone();
    this.touch = new Touched(new THREE.Box3().setFromCenterAndSize(this.where, new THREE.Vector3(0.36, 0.6, 0.4)), () => this.call(1));
    Object.assign(this, { began: -Infinity, calls: 0, asked: 0, half: null, swung: 0 });
  }

  call(count) {
    this.asked ||= count;
  }

  update(time, eye) {
    const now = new Date(), minutes = now.getMinutes() + now.getSeconds() / 60, near = 1 / (1 + 0.18 * eye.distanceTo(this.where));
    this.minute.rotation.z = (minutes / 60) * 2 * Math.PI;
    this.hour.rotation.z = (((now.getHours() % 12) + minutes / 60) / 12) * 2 * Math.PI;
    const half = Math.floor(minutes / 30);
    if (this.half !== null && half !== this.half) this.call(half ? 1 : now.getHours() % 12 || 12);
    this.half = half;
    this.pendulum.rotation.z = 0.16 * Math.sin(time * Math.PI * 1.5);
    const swung = Math.sign(Math.cos(time * Math.PI * 1.5));
    if (swung !== this.swung) this.sounds.tick(near, swung > 0, 'chalet');
    this.swung = swung;
    let age = time - this.began;
    if (this.asked && age > this.calls * CALL.beat + 1) {
      Object.assign(this, { began: time, calls: this.asked, asked: 0 });
      for (let k = 0; k < this.calls; k++) this.sounds.cuckoo(near, 0.35 + k * CALL.beat);
      age = 0;
    }
    const over = this.calls * CALL.beat + 0.35, open = smoothstep(age, 0, CALL.opening) * (1 - smoothstep(age, over, over + 0.35));
    this.shutter.rotation.y = -1.95 * open;
    this.bird.position.copy(this.perch);
    this.bird.position.z -= CALL.out * smoothstep(open, 0.35, 1);
    const beat = (age - 0.35) % CALL.beat, bowing = open > 0.9 ? Math.exp(-(((beat - 0.12) / 0.10) ** 2)) + Math.exp(-(((beat - 0.50) / 0.12) ** 2)) : 0;
    this.bird.rotation.x = -0.38 * bowing;
  }
}

/** Fills the wall around the doorway, so that no sky shows past the edges of the closed door. */
function doorLining() {
  const lining = new THREE.Group(), dark = new THREE.MeshBasicMaterial({ color: 0x0b0604 });
  for (const [v, z, wide, tall] of [[-0.51, 1.1, 0.099, 2.2], [0.51, 1.1, 0.099, 2.2], [0, 2.15, 1.1, 0.099]]) {
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.045, tall, wide), dark);
    strip.position.copy(at(-0.0235, v, z));
    lining.add(strip);
  }
  return lining;
}

/** A chalet on an alp above Lauterbrunnen, one afternoon in June. */
export class Chalet {
  constructor({ house, yard, files, interiors, sounds }) {
    this.group = new THREE.Group();
    this.sounds = sounds;
    const { facts } = files, spot = (p) => new THREE.Vector3(...p);
    this.alp = new Alp(files, { onBell: (pitch, near) => sounds.cowbell(pitch, near * this.open) });
    this.steam = steam(spot(facts.caquelon), 0.10, VAPOUR);
    this.group.add(yard, this.alp.group, this.steam, doorLining());
    this.door = wayOut(hangFrom(house.getObjectByName('door_alp'), spot(facts.door_alp)), sounds);
    this.clock = new CuckooClock(house, facts, sounds);
    for (const part of meshesOf(house)) if (part.material.name === 'embers') part.material = coals;
    const [mouthpiece, bell] = facts.horn.map(spot);
    this.hornAt = mouthpiece;
    this.horn = new Touched(new THREE.Box3().setFromPoints([mouthpiece, bell]).expandByVector(new THREE.Vector3(0.16, 0.12, 0.35)), () => this.play());
    this.partitions = [this.door, this.clock.touch, this.horn];
    Object.assign(this, { open: 0, playing: 0, time: 0, lowing: 40, lamps: interiors.chalet.uniforms.uLamps, bright: interiors.chalet.uniforms.uLamps.value });
  }

  play() {
    if (this.time < this.playing) return;
    this.playing = this.time + this.sounds.alphorn(1);
    this.lowing = Math.min(this.lowing, this.playing + 1.5);
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (u < DECK && (Math.abs(v) < STAIR.side || this.onStair(u, v))) return 'boards';
    return this.alp.turf.trodden(u, v) > 0.45 ? 'dirt' : 'grass';
  }

  onStair(u, v) {
    return u > STAIR.from - 0.05 && u < STAIR.to + 0.05 && v >= STAIR.side && v < STAIR.side + STAIR.tread * STAIR.steps;
  }

  floor(x, z) {
    const [u, v] = place(x, z);
    if (u < DECK && Math.abs(v) < STAIR.side) return 0;
    if (this.onStair(u, v)) return Math.max((SOIL / STAIR.steps) * (1 + Math.floor((v - STAIR.side) / STAIR.tread)), this.alp.turf.height(u, v));
    return this.alp.turf.height(u, v);
  }

  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (u < DECK + 0.05 && Math.abs(v) < STAIR.side + 0.05) return;
    u = clamp(u, LIMIT.back, LIMIT.out);
    v = clamp(v, -LIMIT.side, LIMIT.side);
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  update(time, eye) {
    this.time = time;
    const spot = place(eye.x, eye.z);
    june.uHotelInView.value = Boolean(this.hotelOpen) && spot[0] < FRONT;
    this.alp.update(time, eye, spot);
    this.door.update(time, eye);
    this.clock.update(time, eye);
    this.steam.material.uniforms.uTime.value = time;
    const outside = smoothstep(spot[0], FRONT - 0.3, FRONT + 0.3), { sounds } = this;
    this.open = lerp(0.22 + 0.5 * this.door.openness * smoothstep(spot[0], 0, FRONT), 1, outside);
    Object.assign(sounds, { airy: this.open, splashing: this.alp.splash * this.open, climbing: this.alp.near * this.open });
    if (time > this.lowing) {
      this.lowing = time + 35 + 60 * Math.random();
      sounds.moo((0.3 + 0.4 * Math.random()) * this.open);
    }
    this.lamps.value = this.bright * (1 + 0.012 * Math.sin(time * 7.3) * Math.sin(time * 2.9));
  }
}
