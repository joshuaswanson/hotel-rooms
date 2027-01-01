import * as THREE from 'three';
import { STAND } from './gravity.js';
import { ROOMS } from './layout.js';

const REACH = 0.27;
const REBOUND = 0.28;
const LENGTH = 8, HALF = 3.5, HEIGHT = 2.83, SHOULDER = 1.95, SLOPE_START = 6.5;

/** A flat piece of the hull with its `normal` pointing indoors. Points are [metres in, metres across, metres up]. */
const facing = (normal, through) => {
  const inward = new THREE.Vector3(...normal).normalize();
  return { inward, offset: inward.dot(new THREE.Vector3(...through)) };
};
const HULL = [
  facing([0, 0, 1], [0, 0, 0]),
  facing([0, 0, -1], [0, 0, HEIGHT]),
  facing([-1, 0, 0], [LENGTH - 0.1, 0, 0]),
  facing([SHOULDER - 2.95, 0, SLOPE_START - LENGTH], [SLOPE_START - 0.08, 0, 2.87]),
  ...[-1, 1].flatMap((side) => [
    facing([0, -side, 0], [0, side * (HALF - 0.08), 0]),
    facing([0, -side, SHOULDER - 2.95 + 0.05], [0, side * (HALF - 0.08), SHOULDER]),
  ]),
];

/** What stands about in the cabin: [from, to] in metres in, across and up. */
const FURNITURE = [
  [[STAND.inside - STAND.half, STAND.across - STAND.half, 0], [STAND.inside + STAND.half, STAND.across + STAND.half, 1.28]],
  [[-0.4, -3.6, 0], [0.17, -0.49, 3]],
  [[-0.4, 0.49, 0], [0.17, 3.6, 3]],
  [[-0.4, -0.49, 2.13], [0.17, 0.49, 3]],
  [[0, 0.78, 0], [0.35, 2.56, 1.02]],
  [[0, 2.08, 0], [0.42, 2.52, 1.5]],
  [[0.2, 2.88, 0], [0.92, 3.5, 1.24]],
  [[1.27, 2.83, 0], [2.53, 3.5, 2.12]],
  [[1.16, -3.5, 0], [2.56, -2.84, 2.12]],
  [[3.03, 1.23, 0], [5.37, 3.5, 0.68]],
  [[3.1, 2.55, 0], [5.3, 3.5, 0.88]],
  [[2.94, 3.26, 0.4], [5.46, 3.5, 1.74]],
  [[5.44, 2.75, 0], [5.86, 3.5, 0.95]],
  [[2.93, -3.5, 0], [5.47, -2.44, 0.84]],
  [[2.93, -3.5, 0], [5.47, -3.0, 1.04]],
  [[2.93, -3.5, 1], [5.47, -3.2, 1.74]],
  [[3.92, -2.1, 0], [4.68, -1.35, 0.86]],
  [[6.24, -3.16, 0], [6.66, -2.74, 1.28]],
  [[7.38, -3.1, 0], [8.1, 3.1, 0.49]],
  [[7.62, 1.75, 0.4], [8.1, 2.85, 0.88]],
].map(([from, to]) => new THREE.Box3(new THREE.Vector3(...from), new THREE.Vector3(...to)));

const { doorZ } = ROOMS.space;
const DOOR_X = ROOMS.space.min[0];

/** Holds someone afloat inside the space room, clear of its hull and everything bolted to it. */
export class Weightless {
  constructor() {
    this.spot = new THREE.Vector3();
    this.going = new THREE.Vector3();
    this.near = new THREE.Vector3();
  }

  /** Gravity never leaves the doorway, so that everyone has their feet on the floor before they are through it. */
  atDoor({ x, z }) {
    return x - DOOR_X < 0.75 && Math.abs(z - doorZ) < 0.8;
  }

  /** Moves `eye` out of whatever it has run into and turns `velocity` away from it. Answers how hard it hit. */
  contain(eye, velocity) {
    const { spot, going } = this;
    spot.set(eye.x - DOOR_X, doorZ - eye.z, eye.y);
    going.set(velocity.x, -velocity.z, velocity.y);
    let blow = 0;
    if (spot.x > 0) for (const { inward, offset } of HULL) blow = Math.max(blow, this.push(inward, REACH - spot.dot(inward) + offset));
    for (const box of FURNITURE) blow = Math.max(blow, this.leave(box));
    eye.set(spot.x + DOOR_X, spot.z, doorZ - spot.y);
    velocity.set(going.x, going.z, -going.y);
    return blow;
  }

  push(normal, depth) {
    if (depth <= 0) return 0;
    this.spot.addScaledVector(normal, depth);
    const into = -this.going.dot(normal);
    if (into <= 0) return 0;
    this.going.addScaledVector(normal, into * (1 + REBOUND));
    return into;
  }

  leave(box) {
    const { spot, near } = this;
    box.clampPoint(spot, near).sub(spot).negate();
    const gap = near.length();
    if (gap >= REACH) return 0;
    if (gap > 1e-6) return this.push(near.divideScalar(gap), REACH - gap);
    const ways = ['x', 'y', 'z'].flatMap((axis) => [[axis, 1, box.max[axis] - spot[axis]], [axis, -1, spot[axis] - box.min[axis]]]);
    const [axis, sign, depth] = ways.reduce((best, way) => (way[2] < best[2] ? way : best));
    near.set(0, 0, 0)[axis] = sign;
    return this.push(near, depth + REACH);
  }

  /** The air is always stirring a little. By the doorway it draws gently inwards and towards the middle of the opening. */
  breeze(eye, time, out) {
    out.set(
      0.05 * Math.sin(time * 0.23) + 0.03 * Math.sin(time * 0.61 + 1),
      0.055 * Math.sin(time * 0.41 + 2) + 0.03 * Math.sin(time * 0.17),
      0.05 * Math.sin(time * 0.19 + 4) + 0.03 * Math.sin(time * 0.53),
    );
    const closeness = 1 - THREE.MathUtils.smoothstep(eye.x - DOOR_X, 0.5, 1.4);
    out.x += 0.16 * closeness;
    out.y += (1.5 - eye.y) * 0.5 * closeness;
    return out;
  }

  /** Steers whoever is making for the open doorway down under its top and in between its sides. */
  usher(eye, wanted) {
    const inside = eye.x - DOOR_X, across = eye.z - doorZ;
    if (wanted.x > -0.3 || inside > 2.4 || Math.abs(across) > 0.9) return;
    const closeness = 1 - THREE.MathUtils.smoothstep(inside, 0.6, 2.4);
    if (eye.y > 1.7) wanted.y = THREE.MathUtils.lerp(wanted.y, (1.6 - eye.y) * 2.5, closeness);
    wanted.z = THREE.MathUtils.lerp(wanted.z, -across * 1.5, closeness);
  }
}
