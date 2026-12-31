import * as THREE from 'three';
import { FACE, at, place } from './ashfall.js';
import { hangFrom, meshesOf } from './geometry.js';

const { clamp, smoothstep, degToRad } = THREE.MathUtils;
const BOLTS = 10, SWING = degToRad(112), CLEAR = 0.62, REACH = 4.3, RADIUS = 1.27, LONG = 2.85;
/** Seconds into the opening at which each part of the machine has its turn. */
const TURN = { alarm: 0, wheel: [0.7, 3.4], bolts: [2.6, 4.0], seal: 4.1, out: [4.3, 6.2], swing: [5.7, 11.2], end: 11.6 };
const LAST_WAY_THROUGH = 0.8;
const box = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z), disabled: true }; };

/** The round door: a wheel, ten bolts, half a metre of steel, and a motor older than anyone who has used it. */
export class BlastDoor {
  constructor(house, facts, sounds) {
    const spot = (name) => new THREE.Vector3(...facts[name]);
    this.hinge = spot('vault');
    this.hub = spot('hub');
    this.sounds = sounds;
    this.pivot = hangFrom(house.getObjectByName('vault_door'), this.hinge);
    this.wheel = hangFrom(house.getObjectByName('vault_wheel'), this.hub);
    this.bolts = Array.from({ length: BOLTS }, (_, k) => {
      const angle = (2 * Math.PI * (k + 0.5)) / BOLTS, bolt = hangFrom(house.getObjectByName(`vault_bolt_${k}`), this.hub);
      bolt.way = new THREE.Vector3(0, Math.sin(angle), Math.cos(angle));
      this.pivot.attach(bolt);
      bolt.home = bolt.position.clone();
      return bolt;
    });
    this.pivot.attach(this.wheel);
    this.home = this.pivot.position.clone();
    const [hingeOut, hingeAcross] = place(this.hinge.x, this.hinge.z), way = [Math.sin(SWING), -Math.cos(SWING)], inner = [Math.cos(SWING), -Math.sin(SWING)];
    this.hung = [hingeOut, hingeAcross];
    this.shut = [box(FACE - 0.75, -1.3, FACE + 0.5, 1.3)];
    this.ajar = [0.5, 1.0, 1.5, 2.0, 2.5].map((s) => {
      const u = hingeOut + way[0] * s - inner[0] * 0.18, v = hingeAcross + way[1] * s + inner[1] * 0.18;
      return box(u - 0.34, v - 0.34, u + 0.34, v + 0.34);
    });
    this.colliders = [...this.shut, ...this.ajar];
    Object.assign(this, { age: 0, wanted: 0, last: null, ray: new THREE.Raycaster(), middle: new THREE.Vector3(), alarm: 0 });
    for (const mesh of [this.pivot, this.wheel, ...this.bolts].flatMap(meshesOf)) mesh.frustumCulled = false;
    this.pose();
  }

  get openness() {
    return smoothstep(this.age, ...TURN.swing);
  }

  /** From the first crack of light to standing wide. */
  get gap() {
    return clamp((this.age - TURN.out[0]) / (TURN.swing[1] - 1.5 - TURN.out[0]), 0, 1);
  }

  get moving() {
    return this.age !== (this.wanted ? TURN.end : 0);
  }

  close() {
    Object.assign(this, { age: 0, wanted: 0 });
    this.pose();
  }

  use() {
    this.wanted = this.wanted ? 0 : 1;
    this.sounds.klaxon();
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    const { ray } = this.ray, along = this.middle.clone().sub(ray.origin).dot(ray.direction);
    return along > 0 && along < REACH && ray.distanceSqToPoint(this.middle) < RADIUS * RADIUS ? this : null;
  }

  block(present) {
    const passable = this.openness > LAST_WAY_THROUGH;
    for (const shape of this.shut) shape.disabled = !present || passable;
    for (const shape of this.ajar) shape.disabled = !present || !passable;
  }

  /** The leaf shoves whoever stands in its way outwards, no faster than it moves itself. */
  shove(u, v) {
    const angle = SWING * this.openness;
    if (this.age === 0 || this.openness > LAST_WAY_THROUGH || u < FACE + 0.3) return u;
    const [hu, hv] = this.hung, reach = (hv - v) / Math.max(Math.cos(angle), 1e-3);
    return reach > 0 && reach < LONG + 0.3 ? Math.max(u, hu + 0.5 + CLEAR * smoothstep(this.age, ...TURN.out) * Math.cos(angle) + reach * Math.sin(angle) + 0.42) : u;
  }

  pose() {
    const { age } = this, angle = SWING * this.openness, freed = CLEAR * smoothstep(age, ...TURN.out) * (1 - smoothstep(angle, 0.75, 1.6));
    this.pivot.position.copy(this.home);
    this.pivot.position.x -= freed * Math.cos(angle);
    this.pivot.position.z += freed * Math.sin(angle);
    this.pivot.rotation.y = angle;
    this.wheel.rotation.x = -Math.PI * 4.4 * smoothstep(age, ...TURN.wheel);
    const drawn = 0.17 * smoothstep(age, ...TURN.bolts);
    for (const bolt of this.bolts) bolt.position.copy(bolt.home).addScaledVector(bolt.way, -drawn);
    this.pivot.updateWorldMatrix(true, false);
    this.middle.set(-0.1, 0, this.hub.z - this.hinge.z).applyMatrix4(this.pivot.matrixWorld);
  }

  /** Nobody is shut in the doorway, nor behind the leaf. */
  obstructed(eye) {
    const [u, v] = place(eye.x, eye.z);
    return u > FACE - 1.0 && u < FACE + 3.4 && v > -1.7 && v < 3.3;
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05);
    this.last = time;
    this.alarm += ((this.moving ? 1 : 0) - this.alarm) * (1 - Math.exp(-delta * 3));
    if (!this.moving || (!this.wanted && this.age > TURN.swing[1] - 0.3 && this.obstructed(eye))) return;
    const before = this.age;
    this.age = clamp(before + (this.wanted ? delta : -delta), 0, TURN.end);
    const passed = (moment) => (before - moment) * (this.age - moment) <= 0 && before !== this.age, { sounds } = this;
    if (this.wanted) {
      if (passed(TURN.wheel[0])) sounds.crankWheel(TURN.wheel[1] - TURN.wheel[0]);
      if (passed(TURN.bolts[0])) sounds.drawBolts(BOLTS, TURN.bolts[1] - TURN.bolts[0]);
      if (passed(TURN.seal)) sounds.breakSeal();
      if (passed(TURN.out[0])) sounds.grindOpen(TURN.swing[1] - TURN.out[0]);
      if (passed(TURN.swing[1])) sounds.ironBoom(0.55);
    } else {
      if (passed(TURN.swing[1])) sounds.grindOpen(TURN.swing[1] - TURN.out[0]);
      if (passed(TURN.out[0])) sounds.ironBoom(1);
      if (passed(TURN.bolts[1])) sounds.drawBolts(BOLTS, TURN.bolts[1] - TURN.bolts[0]);
      if (passed(TURN.wheel[1])) sounds.crankWheel(TURN.wheel[1] - TURN.wheel[0]);
    }
    this.pose();
  }
}
