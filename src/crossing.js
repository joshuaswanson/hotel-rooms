import * as THREE from 'three';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.treehouse.doorZ;
const { clamp, smoothstep } = THREE.MathUtils;

/** Treehouse floor plan (out, across, up) to world space, and back. */
export const at = (out, across, up) => new THREE.Vector3(-WALL_BACK - out, up, DOOR_Z + across);
export const place = (x, z) => [-WALL_BACK - x, z - DOOR_Z];

/** Metres from the middle of a walkway that somebody's middle can be. */
const BESIDE = { bridge: 0.27, doorway: 0.33 };
const OPENING = 0.62, THRESHOLD = 4.36, GATE = 9.62, BARK = 1.26, INSIDE = 3.02;

/** The way over: a sagging rope bridge from the balcony gate to the hideaway's door, and the round floor behind it. */
export class Crossing {
  constructor({ start, end, sag, hub, facing }) {
    const [u0, v0] = start, [u1, v1] = end, turn = THREE.MathUtils.degToRad(facing);
    this.length = Math.hypot(u1 - u0, v1 - v0);
    Object.assign(this, { u0, v0, sag, hub, along: [(u1 - u0) / this.length, (v1 - v0) / this.length], cos: Math.cos(turn), sin: Math.sin(turn), rise: end[2] - start[2] });
  }

  /** How far along the bridge, and how far to its left. */
  onBridge(u, v) {
    const [a, b] = this.along, du = u - this.u0, dv = v - this.v0;
    return [du * a + dv * b, dv * a - du * b];
  }

  /** Towards the door from the tree, and to the left of that. */
  fromTree(u, v) {
    const du = u - this.hub[0], dv = v - this.hub[1];
    return [du * this.cos + dv * this.sin, dv * this.cos - du * this.sin];
  }

  height(u, v) {
    if (u < this.u0) return 0;
    if (this.fromTree(u, v)[0] < THRESHOLD) return this.hub[2];
    const t = clamp(this.onBridge(u, v)[0] / this.length, 0, 1);
    return this.rise * t - this.sag * 4 * t * (1 - t);
  }

  confine(u, v) {
    if (u < GATE) return [u, v];
    const [toDoor, left] = this.fromTree(u, v), away = Math.hypot(toDoor, left);
    if (toDoor > THRESHOLD) {
      const [s, beside] = this.onBridge(u, v), [a, b] = this.along, kept = clamp(beside, -BESIDE.bridge, BESIDE.bridge);
      return [this.u0 + s * a - kept * b, this.v0 + s * b + kept * a];
    }
    if (away <= INSIDE) return away >= BARK ? [u, v] : this.toPlan((toDoor / away) * BARK, (left / away) * BARK);
    if (toDoor > 0 && Math.abs(left) < OPENING) return this.toPlan(toDoor, clamp(left, -BESIDE.doorway, BESIDE.doorway));
    return this.toPlan((toDoor / away) * INSIDE, (left / away) * INSIDE);
  }

  toPlan(toDoor, left) {
    return [this.hub[0] + toDoor * this.cos - left * this.sin, this.hub[1] + toDoor * this.sin + left * this.cos];
  }

  /** 1 out over the drop, 0 at either end. */
  swing(u, v) {
    if (u < this.u0 || this.fromTree(u, v)[0] < THRESHOLD) return 0;
    return Math.sin(Math.PI * clamp(this.onBridge(u, v)[0] / this.length, 0, 1));
  }

  /** 1 under the hideaway's roof, 0 before its door. */
  indoors(u, v) {
    return 1 - smoothstep(Math.hypot(...this.fromTree(u, v)), 3, 3.7);
  }
}
