import { ROOMS, WALL_BACK } from './layout.js';

const SIDE = 0.1, COLUMNS = 88, ROWS = 70, STEP = 1 / 120, GRAVITY = 9.81, FASTEST = 9, WALL = 9;
const { doorZ } = ROOMS.lighthouse;
/** The corner of the grid out beyond the seaward door. World x runs in from there, world z across. */
export const POOL = { side: SIDE, columns: COLUMNS, rows: ROWS, x: -WALL_BACK - 8.7, z: doorZ - 3.5 };
/** Finds a place on the pictures of the room's water. */
export const POOL_AT = /* glsl */ `vec2 poolUv(vec2 xz) { return (xz - vec2(${POOL.x.toFixed(4)}, ${POOL.z.toFixed(4)})) / vec2(${(COLUMNS * SIDE).toFixed(3)}, ${(ROWS * SIDE).toFixed(3)}); }`;
const CENTRE = 4, INNER = 3.29, WELL = 2.36, FOOT = -62, CUPBOARDS = 101, TREAD = 126.4 / 16, RISER = 3.2 / 17;
export const BED = { from: 2.9, to: 5.1, front: 1.78, top: 0.735 }, STOVE = { u: 4 + 2.52 * Math.cos(27 * Math.PI / 180), v: 2.52 * Math.sin(27 * Math.PI / 180), reach: 0.27 };
/** How steeply water running out over dry boards may stand. */
const TONGUE = 0.55;
const MOUTH = 0.5, OUTSIDE = 8.4, LEAF = 8.2;

/** Degrees turned round the wall from the foot of the stair. */
export const turnedAt = (u, v) => ((FOOT - Math.atan2(v, u - CENTRE) * 180 / Math.PI) % 360 + 360) % 360;

/** What water stands on at a place in the keeper's room, `WALL` where it cannot go. */
export function groundAt(u, v) {
  const r = Math.hypot(u - CENTRE, v), passage = Math.abs(v) < MOUTH;
  if (passage && u > CENTRE + 3) return 0;
  if (passage && u < CENTRE - 3) return u > 0.02 ? 0 : WALL;
  if (r > INNER) return WALL;
  if (u > BED.from && u < BED.to && v > BED.front) return BED.top;
  if (Math.hypot(u - STOVE.u, v - STOVE.v) < STOVE.reach) return WALL;
  const turned = turnedAt(u, v);
  return r > WELL && turned < CUPBOARDS ? RISER * (Math.floor(turned / TREAD) + 1) : 0;
}

/** Shallow water in the keeper's room, worked out on the processor so that whatever floats in it can feel it. */
export class Pool {
  /** `rock` tells of the water outside the door and of the ground it lies on. */
  constructor(rock) {
    const size = COLUMNS * ROWS, field = () => new Float32Array(size);
    this.ground = Float32Array.from({ length: size }, (_, k) => groundAt(...this.spot(k)));
    Object.assign(this, { depth: field(), foam: field(), east: field(), south: field(), tide: field(), scum: field(), level: field(), shown: field(), spare: [field(), field(), field(), field()] });
    this.island = Array.from({ length: size }, (_, k) => k).filter((k) => { const [u, v] = this.spot(k); return Math.hypot(u - STOVE.u, v - STOVE.v) < STOVE.reach; });
    this.rock = rock;
    this.porch = [];
    for (let j = 0; j < ROWS; j++) if (Math.abs(this.spot(j * COLUMNS)[1]) < MOUTH) this.porch.push(j);
    this.leaf = Math.round((-WALL_BACK - LEAF - POOL.x) / SIDE);
    this.clear();
  }

  spot(k) {
    const x = POOL.x + (k % COLUMNS + 0.5) * SIDE, z = POOL.z + (Math.floor(k / COLUMNS) + 0.5) * SIDE;
    return [-WALL_BACK - x, z - doorZ];
  }

  clear() {
    for (const field of [this.depth, this.foam, this.east, this.south, this.tide, this.scum]) field.fill(0);
    this.level.fill(-1), this.shown.fill(0);
    Object.assign(this, { owed: 0, volume: 0, wettest: 0 });
  }

  /** `sea` is how deep the water on the rock stands above the sill, `open` whether the door lets it by. */
  advance(delta, sea, open) {
    this.sill = Object.fromEntries(this.porch.flatMap((j) => [0, 1, 2].map((i) => [j * COLUMNS + i, this.rock.feel(POOL.x + (i + 0.5) * SIDE, POOL.z + (j + 0.5) * SIDE, {})])));
    for (const water of Object.values(this.sill)) water.depth = Math.max(water.depth + Math.min(water.ground, 0), 0);
    this.owed = Math.min(this.owed + delta, 6 * STEP);
    for (; this.owed >= STEP; this.owed -= STEP) this.step(sea, open);
    this.finish(delta, sea > 0.5 ? 1 : Math.exp(-delta / (open ? 13 : 24)));
  }

  get idle() {
    return this.volume < 0.03;
  }

  step(sea, open) {
    const { ground, depth, foam, east, south, leaf, porch } = this, [eastward, southward, deeper, whiter] = this.spare;
    for (const j of porch) for (let i = 0; i < 3; i++) {
      const k = j * COLUMNS + i;
      if (!open) { depth[k] = 0; continue; }
      const { depth: deep, white, x, z } = this.sill[k];
      depth[k] = deep, foam[k] = deep * white;
      if (deep > 0.02) east[k] = x, south[k] = z;
    }
    const carried = STEP / SIDE;
    for (let j = 1; j < ROWS - 1; j++) for (let i = 1; i < COLUMNS - 1; i++) {
      const k = j * COLUMNS + i;
      const e = east[k], s = south[k];
      if (e) {
        const across = 0.25 * (s + south[k + 1] + south[k - COLUMNS] + south[k - COLUMNS + 1]);
        eastward[k] = sample(east, i - e * carried, j - across * carried);
      } else eastward[k] = depth[k] + depth[k + 1] > 1e-3 ? 0.96 * reaching(east[k - 1], east[k + 1]) : 0;
      if (s) {
        const along = 0.25 * (e + east[k - 1] + east[k + COLUMNS] + east[k + COLUMNS - 1]);
        southward[k] = sample(south, i - along * carried, j - s * carried);
      } else southward[k] = depth[k] + depth[k + COLUMNS] > 1e-3 ? 0.96 * reaching(south[k - COLUMNS], south[k + COLUMNS]) : 0;
    }
    deeper.set(depth), whiter.set(foam);
    const pour = (k, beyond, speed) => {
      const from = speed > 0 ? k : beyond, to = speed > 0 ? beyond : k, lying = depth[from];
      if (lying < 1e-5) return 0;
      const over = Math.min(lying, ground[from] + lying - Math.max(ground[k], ground[beyond]));
      if (over <= 0) return 0;
      const moved = Math.min(over * Math.abs(speed) * carried, deeper[from] * 0.8), white = moved * foam[from] / lying;
      deeper[from] -= moved, deeper[to] += moved, whiter[from] -= white, whiter[to] += white;
      return speed;
    };
    for (let j = 1; j < ROWS - 1; j++) for (let i = 0; i < COLUMNS - 1; i++) {
      const k = j * COLUMNS + i;
      if (ground[k] >= WALL) continue;
      if (!open && i === leaf) east[k] = 0;
      if (east[k]) pour(k, k + 1, east[k]);
      if (south[k]) pour(k, k + COLUMNS, south[k]);
    }
    let volume = 0;
    for (let k = 0; k < depth.length; k++) {
      const lying = depth[k] = Math.max(deeper[k], 0);
      foam[k] = Math.min(Math.max(whiter[k], 0), lying);
      if (k % COLUMNS > 3) volume += lying;
    }
    this.volume = volume * SIDE * SIDE;
    const push = STEP * GRAVITY / SIDE;
    const driven = (k, beyond, speed) => {
      if (ground[beyond] >= WALL || ground[k] >= WALL) return 0;
      const here = depth[k], there = depth[beyond], top = ground[k] + here, other = ground[beyond] + there, deep = Math.max(top, other) - Math.max(ground[k], ground[beyond]);
      if (deep < 1e-4 || top >= other && here < 1e-4 || top < other && there < 1e-4) return 0;
      const next = speed + push * (top - other);
      return Math.min(Math.max(next / (1 + STEP * (0.35 + 0.005 * Math.abs(next) / Math.max(deep, 0.012))), -FASTEST), FASTEST);
    };
    for (let j = 1; j < ROWS - 1; j++) for (let i = 0; i < COLUMNS - 1; i++) {
      const k = j * COLUMNS + i;
      if (ground[k] >= WALL) { east[k] = south[k] = 0; continue; }
      east[k] = !open && i === leaf ? 0 : driven(k, k + 1, eastward[k]);
      south[k] = driven(k, k + COLUMNS, southward[k]);
    }
  }

  /** Foam comes and goes, a share of the water finds its way out between the boards, and the walls remember how high it has stood. */
  finish(delta, kept) {
    const { ground, depth, foam, east, south, tide, scum } = this, fades = Math.exp(-delta / 2.4), dries = Math.exp(-delta / 0.5), dissolves = Math.exp(-delta / 240);
    let deepest = 0;
    for (let j = 1; j < ROWS - 1; j++) for (let i = 1; i < COLUMNS - 1; i++) {
      const k = j * COLUMNS + i;
      if (ground[k] >= WALL) continue;
      const lying = depth[k] *= kept;
      foam[k] *= kept;
      if (lying > 0.004) {
        const slope = Math.abs(depth[k + 1] + ground[k + 1] - depth[k - 1] - ground[k - 1]) * (ground[k + 1] < WALL && ground[k - 1] < WALL) + Math.abs(depth[k + COLUMNS] + ground[k + COLUMNS] - depth[k - COLUMNS] - ground[k - COLUMNS]) * (ground[k + COLUMNS] < WALL && ground[k - COLUMNS] < WALL);
        const spread = Math.abs(east[k] - east[k - 1] + south[k] - south[k - COLUMNS]), quick = Math.hypot(east[k], south[k]);
        const churn = Math.max(slope - 0.10, 0) * 5 + Math.max(spread - 0.9, 0) * 0.8 + Math.max(quick - 2.6, 0) * 0.35;
        foam[k] = Math.min((foam[k] + (lying - foam[k]) * (1 - Math.exp(-churn * delta))) * fades, lying);
        tide[k] = Math.max(tide[k], ground[k] + lying);
        scum[k] = Math.max(scum[k] * dissolves, Math.min(foam[k] / lying, 1) * Math.min(lying * 12, 1));
      } else {
        depth[k] *= dries, foam[k] *= dries;
        scum[k] *= dissolves;
      }
      if (lying > deepest) deepest = lying;
    }
    for (const k of this.island) tide[k] = Math.max(tide[k], tide[k - 1], tide[k + 1], tide[k - COLUMNS], tide[k + COLUMNS]);
    this.wettest = deepest;
    this.smooth();
  }

  /** The surface as it is drawn: rounded off, and carried on a little way under whatever it laps against. */
  smooth() {
    const { ground, depth, level, shown } = this, [first, second, third, fourth] = this.spare;
    for (let k = 0; k < level.length; k++) fourth[k] = ground[k] < WALL && depth[k] < 0.01 ? 0 : 1e3;
    for (let k = COLUMNS + 1; k < level.length; k++) fourth[k] = Math.min(fourth[k], fourth[k - 1] + 1, fourth[k - COLUMNS] + 1, fourth[k - COLUMNS - 1] + 1.41, fourth[k - COLUMNS + 1] + 1.41);
    for (let k = level.length - COLUMNS - 2; k >= 0; k--) fourth[k] = Math.min(fourth[k], fourth[k + 1] + 1, fourth[k + COLUMNS] + 1, fourth[k + COLUMNS + 1] + 1.41, fourth[k + COLUMNS - 1] + 1.41);
    for (let k = 0; k < level.length; k++) third[k] = Math.min(depth[k], 0.02 + TONGUE * SIDE * fourth[k]), first[k] = ground[k] < WALL ? ground[k] + third[k] : -1;
    for (let round = 0; round < 2; round++) {
      const [from, to, deep, deeper] = round ? [second, first, fourth, third] : [first, second, third, fourth];
      to.set(from), deeper.set(deep);
      for (let j = 1; j < ROWS - 1; j++) for (let i = 1; i < COLUMNS - 1; i++) {
        const k = j * COLUMNS + i;
        if (ground[k] >= WALL) continue;
        let sum = 4 * from[k], lying = 4 * deep[k], count = 4;
        for (const near of [k - 1, k + 1, k - COLUMNS, k + COLUMNS]) if (Math.abs(ground[near] - ground[k]) < 0.3) sum += 2 * from[near], lying += 2 * deep[near], count += 2;
        to[k] = sum / count, deeper[k] = lying / count;
      }
    }
    for (let k = 0; k < level.length; k++) shown[k] = third[k], level[k] = third[k] > 0.003 ? first[k] : -1;
    for (let round = 0; round < 2; round++) {
      second.set(level);
      for (let j = 1; j < ROWS - 1; j++) for (let i = 1; i < COLUMNS - 1; i++) {
        const k = j * COLUMNS + i;
        if (level[k] > -0.5) continue;
        let sum = 0, count = 0;
        for (const near of [k - 1, k + 1, k - COLUMNS, k + COLUMNS]) if (second[near] > -0.5) sum += second[near], count++;
        if (count) level[k] = ground[k] < WALL ? Math.min(sum / count, ground[k] - 0.004) : sum / count;
      }
    }
  }

  /** The water at a point of the world: how high it stands, and is drawn, how deep it is and which way it runs. */
  feel(x, z, target) {
    if (x < POOL.x + 3 * SIDE) return this.rock.feel(x, z, target);
    const i = Math.min(Math.max(Math.floor((x - POOL.x) / SIDE), 1), COLUMNS - 2), j = Math.min(Math.max(Math.floor((z - POOL.z) / SIDE), 1), ROWS - 2);
    let k = j * COLUMNS + i;
    if (this.ground[k] >= WALL) k = [k - 1, k + 1, k - COLUMNS, k + COLUMNS, k - 2, k + 2, k - 2 * COLUMNS, k + 2 * COLUMNS].find((near) => this.ground[near] < WALL) ?? k;
    const { depth, east, south } = this;
    target.depth = depth[k] ?? 0;
    target.surface = (this.ground[k] ?? 0) + target.depth;
    target.ground = this.ground[k] ?? 0;
    target.drawn = this.level[k] > -0.5 ? this.level[k] : target.ground;
    target.white = target.depth > 0.01 ? this.foam[k] / target.depth : 0;
    target.x = 0.5 * (east[k] + (east[k - 1] ?? 0));
    target.z = 0.5 * (south[k] + (south[k - COLUMNS] ?? 0));
    return target;
  }
}

/** The speed at which water on either side is running into a place that was dry. */
const reaching = (before, after) => Math.max(before, 0) + Math.min(after, 0);

function sample(field, i, j) {
  i = i < 0 ? 0 : i > COLUMNS - 1.001 ? COLUMNS - 1.001 : i, j = j < 0 ? 0 : j > ROWS - 1.001 ? ROWS - 1.001 : j;
  const a = i | 0, b = j | 0, s = i - a, t = j - b, k = b * COLUMNS + a;
  return (field[k] * (1 - s) + field[k + 1] * s) * (1 - t) + (field[k + COLUMNS] * (1 - s) + field[k + COLUMNS + 1] * s) * t;
}
