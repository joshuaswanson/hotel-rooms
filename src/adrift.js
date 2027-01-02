import * as THREE from 'three';
import { weave } from './flood.js';
import { hangFrom, meshesOf } from './geometry.js';
import { SHADES } from './interior.js';
import { ROOMS } from './layout.js';
import { HULL } from './weightless.js';
import { Cloth, FULL_WEIGHT, Solid, STEP, physics } from './wreckage.js';

const MOST_STEPS = 3, FIXED = 0x0001, THING = 0x0002, GUEST = 0x0004, JAR = 0x0008, groups = (member, meets) => (member << 16) | meets;
/** Seconds before things that lay on one another can meet, so that they part without a jolt. */
const PARTING = 2.6;
/** With the room left to itself this long, somebody has been in to put it straight. */
const HOUSEKEEPING = 90;
/** Pens are so thin that they would slip between one moment and the next through whatever they fall on. */
const STOUT = 2.2;
const SOFT = /pillow|cushion|bolster|ration|logbook/;
const { clamp, smoothstep } = THREE.MathUtils, { doorZ, min } = ROOMS.space;
const at = ([u, v, up]) => new THREE.Vector3(min[0] + u, up, doorZ - v), turned = ([u, v, up]) => [u, up, -v];
const MIDDLE = at([4.3, 0, 1.4]);

/** What things come to rest on: [metres in, across, up] from one corner to the other. The doorway keeps its weight, so nothing drifts through it. */
const BLOCKS = [
  [-0.6, -3.6, 0, 0.1, -0.49, 3], [-0.6, 0.49, 0, 0.1, 3.6, 3], [-0.6, -0.6, 0, 0.95, 0.6, 3],
  [0, 0.78, 0, 0.34, 2.56, 0.9], [0.05, 2.14, 0.9, 0.36, 2.46, 1.5], [0.27, 2.9, 0, 0.89, 3.5, 1.2],
  [1.28, 2.84, 0, 2.53, 3.5, 0.96], [1.7, 2.93, 0.9, 2.1, 3.32, 1.01], [1.28, 2.84, 2, 2.53, 3.5, 2.95], [1.28, 2.84, 0.9, 1.41, 3.5, 2.1], [2.39, 2.84, 0.9, 2.53, 3.5, 2.1], [1.4, 3.41, 0.9, 2.4, 3.6, 2.1],
  [1.16, -3.5, 0, 2.56, -2.85, 2.13],
  [3.04, 1.24, 0, 5.36, 3.5, 0.3], [3.22, 1.38, 0, 5.18, 3.36, 0.5], [2.95, 3.3, 0, 5.45, 3.6, 1.72], [5.44, 2.75, 0, 5.86, 3.5, 0.62],
  [2.95, -3.5, 0, 5.45, -2.44, 0.79], [2.95, -3.5, 0, 5.45, -2.9, 0.89], [2.95, -3.5, 0, 5.45, -3.06, 0.97], [2.95, -3.5, 0, 5.45, -3.22, 1.74], [4.1, -3.04, 0.8, 4.3, -2.82, 1.08],
  [4.04, -1.92, 0, 4.48, -1.48, 0.4], [3.96, -2.02, 0.34, 4.56, -1.4, 0.49], [3.87, -1.56, 0.45, 4.4, -1.22, 1.4],
  [6.25, -3.15, 0, 6.65, -2.75, 0.94],
  [7.4, -3.1, 0, 8.2, 3.1, 0.46],
];

/** Air that is always stirring, and turns back from the walls. */
function breeze({ x, y, z }, time, out) {
  return out.set(
    0.055 * Math.sin(y * 1.7 + z * 0.8 + time * 0.21) + 0.035 * Math.sin(z * 1.9 - time * 0.33) + 0.016 * (MIDDLE.x - x),
    0.050 * Math.sin(x * 1.3 + time * 0.17) + 0.030 * Math.sin(z * 2.1 + time * 0.29) + 0.05 * (MIDDLE.y - y),
    0.055 * Math.sin(x * 1.1 - time * 0.19) + 0.035 * Math.sin(y * 2.3 + time * 0.27) + 0.016 * (MIDDLE.z - z),
  );
}

const _air = new THREE.Vector3(), _spot = new THREE.Vector3(), _near = new THREE.Vector3(), any = (reach) => (Math.random() * 2 - 1) * reach;

/** Something stiff. Soft things sink a little into whatever they lie on. */
class Floater extends Solid {
  constructor(world, thing, pivot) {
    const give = SOFT.test(thing.name) ? 0.84 : 0.95;
    super(world, { ...thing, at: at(thing.at).toArray(), hulls: thing.hulls.map((hull) => hull.map((corner) => turned(corner).map((c, k) => c * (k < 2 && /pen/.test(thing.name) ? STOUT : give)))) }, pivot);
    this.soft = give < 0.9;
    this.jarred = /moonrock/.test(thing.name);
    for (const collider of this.colliders) collider.setRestitution(this.soft ? 0.1 : 0.38);
    if (this.reach < 0.1) for (const collider of this.colliders) collider.setContactSkin(0.004);
    this.mingle(false);
  }

  mingle(free) {
    for (const collider of this.colliders) collider.setCollisionGroups(this.jarred ? groups(THING, JAR) : groups(THING, FIXED | GUEST | (free ? THING : 0)));
  }

  lift() {
    const { body, mass } = this, spin = this.jarred ? 0.5 : 0.42 / (1 + mass * 0.4);
    body.setLinvel({ x: any(0.05), y: (0.11 + 0.11 * Math.random()) / (1 + mass * 0.12), z: any(0.05) }, true);
    body.setAngvel({ x: any(spin), y: any(spin), z: any(spin) }, true);
  }

  blow(time, pull) {
    const { body } = this, going = body.linvel();
    body.setGravityScale(pull, pull > 0 && pull < 1);
    body.setAngularDamping(pull ? 0.5 : 0.03);
    if (pull) return;
    breeze(body.translation(), time, _air).sub(going).multiplyScalar(0.26 * STEP);
    body.setLinvel({ x: going.x + _air.x, y: going.y + _air.y, z: going.z + _air.z }, true);
    const turn = body.angvel();
    if (Math.hypot(turn.x, turn.y, turn.z) < 0.08) body.setAngvel({ x: turn.x + any(0.02), y: turn.y + any(0.02), z: turn.z + any(0.02) }, true);
  }

  /** Put back a little way inside the hull, should something have squeezed it through. */
  keepIn() {
    const { body, thick } = this;
    if (!enclose(_spot.copy(body.translation()), -0.03, [])) return;
    const going = body.linvel();
    enclose(_spot, thick, []);
    body.setTranslation(_spot, true), body.setLinvel({ x: going.x * 0.3, y: going.y * 0.3, z: going.z * 0.3 }, true);
  }
}

const planes = HULL.map(({ inward, offset }) => ({ inward: new THREE.Vector3(...turned(inward.toArray())), offset }));
const boxes = BLOCKS.map(([u0, v0, a, u1, v1, b]) => new THREE.Box3().setFromPoints([at([u0, v0, a || -1]), at([u1, v1, b])]));

/** Bedding lies over the whole of the mattress, which stiffer things sink into. */
const bedded = boxes.with(14, new THREE.Box3().setFromPoints([at([3.17, 1.31, -1]), at([5.23, 3.38, 0.54])]));

/** Moves `spot` out of the hull and out of `solid` boxes to `gap` from them. Answers whether it had to. */
function enclose(spot, gap, solid) {
  let held = false;
  const { x, y, z } = spot;
  spot.set(x - min[0], y, z - doorZ);
  for (const { inward, offset } of planes) {
    const deep = gap - (spot.dot(inward) - offset);
    if (deep > 0) spot.addScaledVector(inward, deep), held = true;
  }
  spot.x += min[0], spot.z += doorZ;
  for (const box of solid) {
    if (spot.x <= box.min.x - gap || spot.x >= box.max.x + gap || spot.y <= box.min.y - gap || spot.y >= box.max.y + gap || spot.z <= box.min.z - gap || spot.z >= box.max.z + gap) continue;
    const up = box.max.y + gap - spot.y;
    let least = up, axis = 'y', to = box.max.y + gap;
    for (const [side, edge, deep] of [['y', box.min.y - gap, spot.y - box.min.y + gap], ['x', box.max.x + gap, box.max.x + gap - spot.x], ['x', box.min.x - gap, spot.x - box.min.x + gap], ['z', box.max.z + gap, box.max.z + gap - spot.z], ['z', box.min.z - gap, spot.z - box.min.z + gap]]) if (deep < least && edge > (side === 'y' ? 0.02 : -Infinity)) least = deep, axis = side, to = edge;
    spot[axis] = to, held = true;
  }
  return held;
}

/** Bedding with no weight to hold it down. */
class Sheet extends Cloth {
  constructor(thing, pivot) {
    super({ ...thing, at: at(thing.at).toArray(), knots: thing.knots.map((knot) => at(knot).toArray()) }, pivot);
    const { columns } = this, [wide, deep] = thing.flat;
    this.weave = thing.flat;
    this.made = thing.name === 'loose_throw' ? 1 : -1;
    this.bunched = this.holds.slice();
    this.flat = this.threads.map(([p, q]) => Math.hypot((q % columns - p % columns) * wide, (Math.floor(q / columns) - Math.floor(p / columns)) * deep));
    this.smooth();
  }

  /** Where every corner of the mesh goes once the folds too fine for the knots have fallen out of it. */
  smooth() {
    for (const { geometry } of meshesOf(this.pivot)) {
      const { aRest, aWay } = geometry.attributes, flat = new Float32Array(aRest.count * 4), over = [], under = [];
      for (let q = 0; q < aRest.count; q++) if (Math.abs(aWay.getZ(q)) > 0.7) (aWay.getZ(q) > 0 ? over : under).push(aRest.getZ(q));
      const [top, bottom] = [over, under].map((face) => face.sort((a, b) => a - b)[face.length >> 1] ?? 0);
      const single = under.length < over.length * 0.2;
      for (let q = 0; q < aRest.count; q++) { const up = single || aWay.getZ(q) > 0; flat.set([...this.woven(geometry, q), up ? top : bottom, up ? 1 : -1], q * 4); }
      geometry.setAttribute('aFlat', new THREE.BufferAttribute(flat, 4));
    }
  }

  /** Where in the net of knots a corner of the mesh was woven. */
  woven(geometry, q) {
    const { uv } = geometry.attributes, { columns, rows } = this;
    if (!uv.reach) { const box = new THREE.Box2(), spot = new THREE.Vector2(); for (let k = 0; k < uv.count; k++) box.expandByPoint(spot.fromBufferAttribute(uv, k)); uv.reach = box; }
    const { min: low, max: high } = uv.reach, s = (uv.getX(q) - low.x) / (high.x - low.x), t = 1 - (uv.getY(q) - low.y) / (high.y - low.y);
    return [s * (columns - 1), t * (rows - 1)];
  }

  /** Knots and corners are matched by where they are in the weave, which bunched cloth does not upset. */
  nearest(p, geometry, q) {
    const [i, j] = this.woven(geometry, q);
    return Math.round(j) * this.columns + Math.round(i);
  }

  restore() {
    super.restore();
    if (this.bunched) this.holds.set(this.bunched);
    this.uniforms.uSmooth.value = 0;
    this.sides?.fill(this.made), this.beside?.fill(-1);
  }

  /** Moves a knot with hardly any speed for it to carry on with. */
  nudge(a, x, y, z) {
    const { now, before } = this;
    now[a] += x, now[a + 1] += y, now[a + 2] += z, before[a] += x * 0.93, before[a + 1] += y * 0.93, before[a + 2] += z * 0.93;
  }

  /** Where in the list a knot and those beside it are. */
  round(k) {
    const { columns, rows } = this, i = k % columns, j = Math.floor(k / columns);
    return [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].filter(([a, b]) => i + a >= 0 && i + a < columns && j + b >= 0 && j + b < rows).map(([a, b]) => 3 * (k + a + b * columns));
  }

  /** Bunched cloth smooths itself out once nothing pulls on it. */
  relax() {
    const { holds, flat, uniforms: { uSmooth } } = this, share = STEP * 0.7;
    uSmooth.value += (0.82 - uSmooth.value) * share;
    for (let t = 0; t < flat.length; t++) holds[3 * t] += (flat[t] - holds[3 * t]) * share;
  }

  lift() {
    const { before, columns, rows } = this, lean = any(1), phase = Math.random() * 6;
    for (let k = 0; k < columns * rows; k++) {
      const s = (k % columns) / (columns - 1), t = Math.floor(k / columns) / (rows - 1);
      before[k * 3 + 1] -= STEP * (this.brisk + 0.07 * Math.sin(s * 5 + phase) + 0.05 * lean * (t - 0.5));
    }
  }

  drift(time, pull) {
    const { now, before, ends, holds, columns, rows } = this, count = columns * rows, slack = Math.exp(-STEP * (pull ? 0.5 : 0.25));
    let moved = 0;
    this.relax();
    for (let k = 0; k < count; k++) {
      const a = k * 3, x = now[a], y = now[a + 1], z = now[a + 2];
      let vx = (x - before[a]) / STEP, vy = (y - before[a + 1]) / STEP, vz = (z - before[a + 2]) / STEP;
      moved += Math.abs(vx) + Math.abs(vy) + Math.abs(vz);
      breeze(_spot.set(x * 1.5 - MIDDLE.x * 0.5, y, z * 1.5 - MIDDLE.z * 0.5), time * 1.3, _air);
      const grip = (pull ? 0.9 : 0.55) * STEP;
      if (!pull) vx += (_air.x - vx) * grip, vz += (_air.z - vz) * grip;
      vy += ((pull ? -0.2 : _air.y) - vy) * grip - FULL_WEIGHT * pull * STEP;
      vx = clamp(vx * slack, -5, 5), vy = clamp(vy * slack, -5, 5), vz = clamp(vz * slack, -5, 5);
      before[a] = x, before[a + 1] = y, before[a + 2] = z;
      now[a] = x + vx * STEP, now[a + 1] = y + vy * STEP, now[a + 2] = z + vz * STEP;
    }
    for (let round = 0; round < 4; round++) {
      for (let t = 0; t < ends.length / 2; t++) {
        const a = ends[2 * t], b = ends[2 * t + 1], long = holds[3 * t], dx = now[b] - now[a], dy = now[b + 1] - now[a + 1], dz = now[b + 2] - now[a + 2], far = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
        const tug = (far - long) / far * 0.5 * holds[3 * t + (far > long ? 2 : 1)];
        now[a] += dx * tug, now[a + 1] += dy * tug, now[a + 2] += dz * tug, now[b] -= dx * tug, now[b + 1] -= dy * tug, now[b + 2] -= dz * tug;
      }
    }
    this.still = pull && moved / count < 0.03 ? this.still + STEP : 0;
  }

  /** Keeps the knots out of the furniture, the guest and whatever floats among them. */
  settle(solids, guest, pull) {
    const { now, before, present, thick } = this, one = new THREE.Vector3(), two = new THREE.Vector3(), out = new THREE.Vector3(), near = solids.filter(({ body, jarred }) => !jarred && this.about(body.translation(), 0.5));
    const cling = (a, hold) => { for (const c of [a, a + 1, a + 2]) before[c] += (now[c] - before[c]) * hold; };
    for (let k = 0; k < present.length; k++) {
      const a = k * 3;
      _spot.set(now[a], now[a + 1], now[a + 2]);
      this.frame(k, one, two, out);
      const gap = thick * (0.5 + 0.6 * Math.max(0, -out.y)) + 0.004;
      let met = enclose(_spot, gap, bedded) ? (pull ? 0.5 : 0.12) : 0;
      if (guest) {
        _near.set(guest.x, clamp(_spot.y, guest.low, guest.high), guest.z);
        const far = _near.distanceTo(_spot);
        if (far < guest.reach && far > 1e-4) _spot.sub(_near).multiplyScalar(guest.reach / far).add(_near), met = Math.max(met, 0.2);
      }
      for (const solid of near) {
        const found = solid.touch(_spot, gap);
        if (!found) continue;
        const { point, gap: far } = found, long = Math.max(Math.abs(far), 1e-4), push = (gap - far) / long * Math.sign(far || 1);
        _spot.set(_spot.x + clamp((_spot.x - point.x) * push, -0.03, 0.03), _spot.y + clamp((_spot.y - point.y) * push, -0.03, 0.03), _spot.z + clamp((_spot.z - point.z) * push, -0.03, 0.03));
        met = Math.max(met, 0.3);
      }
      if (!met) continue;
      this.nudge(a, _spot.x - now[a], _spot.y - now[a + 1], _spot.z - now[a + 2]);
      cling(a, met);
    }
  }
}

/** Folds lie on one another instead of in one another, as near as they lay when the bed was made. */
function apart(sheet, wanted) {
  const size = 0.1, least = Math.min(wanted, 0.72 * Math.min(...sheet.weave)), cells = new Map(), key = (i, j, k) => (i * 73856093) ^ (j * 19349663) ^ (k * 83492791);
  for (let k = 0; k < sheet.present.length; k++) {
    const a = k * 3, { now, home } = sheet, i = Math.floor(now[a] / size), j = Math.floor(now[a + 1] / size), l = Math.floor(now[a + 2] / size);
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) for (let dl = -1; dl <= 1; dl++) for (const b of cells.get(key(i + di, j + dj, l + dl)) ?? []) {
      const dx = now[a] - now[b], dy = now[a + 1] - now[b + 1], dz = now[a + 2] - now[b + 2], far = Math.hypot(dx, dy, dz);
      if (far > size || far < 1e-5) continue;
      const room = Math.max(least, Math.min(size, Math.hypot(home[a] - home[b], home[a + 1] - home[b + 1], home[a + 2] - home[b + 2])));
      if (far > room) continue;
      const push = (room - far) / far * 0.2;
      sheet.nudge(a, dx * push, dy * push, dz * push), sheet.nudge(b, -dx * push, -dy * push, -dz * push);
    }
    const cell = key(i, j, l);
    if (cells.has(cell)) cells.get(cell).push(a);
    else cells.set(cell, [a]);
  }
}

const CLEAR = 0.012, SPAN = 0.16, near_ = { off: 0, x: 0, y: 0, z: 0, corners: [0, 0, 0], shares: [0, 0, 0] };

/** Where on the cloth about knot `b` a spot is straight out from, or nothing if it is out past the edge. */
function over(cloth, b, x, y, z) {
  const { now, columns, rows } = cloth, i = b % columns, j = Math.floor(b / columns);
  let least = SPAN, found = null;
  for (let dj = -1; dj < 1; dj++) for (let di = -1; di < 1; di++) {
    const u = i + di, v = j + dj;
    if (u < 0 || v < 0 || u + 1 >= columns || v + 1 >= rows) continue;
    const k = v * columns + u;
    for (let half = 0; half < 2; half++) {
      const p = k * 3, q = (half ? k + columns + 1 : k + 1) * 3, r = (half ? k + columns : k + columns + 1) * 3;
      const ax = now[q] - now[p], ay = now[q + 1] - now[p + 1], az = now[q + 2] - now[p + 2], bx = now[r] - now[p], by = now[r + 1] - now[p + 1], bz = now[r + 2] - now[p + 2], sx = x - now[p], sy = y - now[p + 1], sz = z - now[p + 2];
      let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
      const long = Math.hypot(nx, ny, nz);
      if (long < 1e-8) continue;
      nx /= long, ny /= long, nz /= long;
      const off = sx * nx + sy * ny + sz * nz;
      if (Math.abs(off) >= least) continue;
      const s = ((sy * bz - sz * by) * nx + (sz * bx - sx * bz) * ny + (sx * by - sy * bx) * nz) / long, t = ((ay * sz - az * sy) * nx + (az * sx - ax * sz) * ny + (ax * sy - ay * sx) * nz) / long;
      if (s < -0.04 || t < -0.04 || s + t > 1.04) continue;
      least = Math.abs(off), found = near_;
      Object.assign(near_, { off, x: nx, y: ny, z: nz });
      near_.corners[0] = p, near_.corners[1] = q, near_.corners[2] = r, near_.shares[0] = 1 - s - t, near_.shares[1] = s, near_.shares[2] = t;
    }
  }
  return found;
}

const corner = (cloth, k, into) => into.fromArray(cloth.now, k * 3);
const [_p, _q, _a, _b, _c, _e, _u, _v, _n, _m, _r, _g, _in] = Array.from({ length: 13 }, () => new THREE.Vector3());

/** How far along the thread from `_p` by `_e` it goes through the triangle `_a`, `_b`, `_c`, if it does; leaves the way the triangle faces in `_n`. */
function pierced() {
  _n.crossVectors(_u.subVectors(_b, _a), _v.subVectors(_c, _a));
  const along = _n.dot(_e);
  if (Math.abs(along) < 1e-10) return null;
  const t = _n.dot(_in.subVectors(_a, _p)) / along;
  if (t < 0 || t > 1) return null;
  _in.copy(_p).addScaledVector(_e, t).sub(_a);
  const whole = _n.lengthSq(), s = _m.crossVectors(_in, _v).dot(_n) / whole, r = _m.crossVectors(_u, _in).dot(_n) / whole;
  if (s < 0 || r < 0 || s + r > 1) return null;
  _n.normalize();
  return [t, s, r];
}

/** Draws two cloths that cut through each other apart, by the way that shortens the cut: Volino and Magnenat-Thalmann, "Resolving surface collisions through intersection contour minimization", 2006. */
function untangle(cloth, other, act) {
  const { now, columns, rows, beside } = cloth, wide = other.columns, quads = [];
  let cuts = 0;
  if (!beside.some((b) => b >= 0)) return cuts;
  for (let j = 0; j + 1 < other.rows; j++) for (let i = 0; i + 1 < wide; i++) {
    const k = j * wide + i;
    if (other.beside[k] < 0 && other.beside[k + 1] < 0 && other.beside[k + wide] < 0 && other.beside[k + wide + 1] < 0) continue;
    const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity, k];
    for (const c of [k, k + 1, k + wide, k + wide + 1]) for (let axis = 0; axis < 3; axis++) { const at = other.now[c * 3 + axis]; if (at < box[axis]) box[axis] = at; if (at > box[axis + 3]) box[axis + 3] = at; }
    quads.push(box);
  }
  for (let k = 0; k < beside.length; k++) for (let down = 0; down < 2; down++) {
    const i = k % columns, j = (k - i) / columns;
    if (down ? j + 1 >= rows : i + 1 >= columns) continue;
    const to = down ? k + columns : k + 1, p = k * 3, q = to * 3;
    if (beside[k] < 0 && beside[to] < 0) continue;
    for (const box of quads) {
      if (Math.max(now[p], now[q]) < box[0] || Math.min(now[p], now[q]) > box[3] || Math.max(now[p + 1], now[q + 1]) < box[1] || Math.min(now[p + 1], now[q + 1]) > box[4] || Math.max(now[p + 2], now[q + 2]) < box[2] || Math.min(now[p + 2], now[q + 2]) > box[5]) continue;
      for (const [b, c] of [[1, wide + 1], [wide + 1, wide]]) {
        corner(cloth, k, _p), corner(cloth, to, _q), _e.subVectors(_q, _p);
        const face = [box[6], box[6] + b, box[6] + c];
        corner(other, face[0], _a), corner(other, face[1], _b), corner(other, face[2], _c);
        const cut = pierced();
        if (!cut) continue;
        cuts++;
        if (!act) continue;
        cloth.caught[k] = cloth.caught[to] = 1;
        for (const f of face) other.caught[f] = 1;
        const long = _e.length(), steep = _e.divideScalar(long).dot(_n), [t, s, r] = cut;
        _g.set(0, 0, 0);
        for (const third of down ? [i > 0 && k - 1, i + 1 < columns && k + 1] : [j > 0 && k - columns, j + 1 < rows && k + columns]) {
          if (third === false) continue;
          corner(cloth, third, _in).sub(_p), _in.addScaledVector(_e, -_in.dot(_e));
          _r.crossVectors(_n, _m.crossVectors(_e, _in)).normalize();
          if (_r.dot(_in) < 0) _r.negate();
          _g.add(_r).addScaledVector(_n, (-2 * _e.dot(_r)) / (Math.abs(steep) < 0.1 ? 0.1 * Math.sign(steep || 1) : steep));
        }
        _g.multiplyScalar(0.006 / Math.sqrt(_g.lengthSq() + 0.05));
        cloth.nudge(p, _g.x * (1 - t), _g.y * (1 - t), _g.z * (1 - t)), cloth.nudge(q, _g.x * t, _g.y * t, _g.z * t);
        [1 - s - r, s, r].forEach((share, at) => other.nudge(face[at] * 3, -_g.x * share, -_g.y * share, -_g.z * share));
      }
    }
  }
  return cuts;
}

/** Finds the knot of each of two cloths that is nearest to each knot of the other, and forgets which side a knot was on once it has moved elsewhere. */
function meet(one, two) {
  for (const cloth of [one, two]) {
    const count = cloth.present.length;
    cloth.sides ??= new Int8Array(count).fill(cloth.made), cloth.caught ??= new Uint8Array(count), cloth.beside ??= new Int16Array(count).fill(-1), cloth.was ??= new Int16Array(count), cloth.least ??= new Float32Array(count);
    cloth.was.set(cloth.beside), cloth.beside.fill(-1), cloth.least.fill(SPAN * SPAN), cloth.caught.fill(0);
  }
  const a = one.now, b = two.now;
  for (let k = 0, p = 0; p < a.length; k++, p += 3) {
    const x = a[p], y = a[p + 1], z = a[p + 2];
    for (let l = 0, q = 0; q < b.length; l++, q += 3) {
      const dx = b[q] - x, dz = b[q + 2] - z;
      if (dx > SPAN || dx < -SPAN || dz > SPAN || dz < -SPAN) continue;
      const far = dx * dx + (b[q + 1] - y) ** 2 + dz * dz;
      if (far < one.least[k]) one.least[k] = far, one.beside[k] = l;
      if (far < two.least[l]) two.least[l] = far, two.beside[l] = k;
    }
  }
  for (const [cloth, { columns }] of [[one, two], [two, one]]) for (let k = 0; k < cloth.beside.length; k++) {
    const b = cloth.beside[k], a = cloth.was[k];
    if (b < 0 || (a >= 0 && Math.abs(a % columns - b % columns) + Math.abs(Math.floor(a / columns) - Math.floor(b / columns)) > 4)) cloth.sides[k] = 0;
  }
}

/** Keeps the knots of one cloth on the side they are on of the surface of another, folded or not. */
function layer(cloth, other, rounds) {
  const { now, sides, beside: nearest, caught } = cloth, count = nearest.length, one = new THREE.Vector3(), two = new THREE.Vector3(), out = new THREE.Vector3();
  for (let k = 0; k < count; k++) if (caught[k]) sides[k] = 0;
  for (let round = 0; round < rounds; round++) for (let k = 0; k < count; k++) {
    if (nearest[k] < 0 || caught[k]) continue;
    const a = k * 3, met = over(other, nearest[k], now[a], now[a + 1], now[a + 2]);
    if (!met) { sides[k] = 0; continue; }
    const side = (sides[k] ||= met.off > 0 ? 1 : -1);
    cloth.frame(k, one, two, out);
    const faces = out.x * met.x + out.y * met.y + out.z * met.z, deep = (side > 0 ? other.thick : 0) + (faces * side < 0 ? cloth.thick : 0) + CLEAR - met.off * side;
    if (deep <= 0) continue;
    const push = Math.min(deep, 0.03) * 0.45 * side, { x, y, z, corners, shares } = met;
    cloth.nudge(a, x * push, y * push, z * push);
    for (let c = 0; c < 3; c++) other.nudge(corners[c], -x * push * shares[c] * 1.5, -y * push * shares[c] * 1.5, -z * push * shares[c] * 1.5);
  }
}

/** Everything in the cabin that only its weight keeps in place. */
export class Adrift {
  constructor({ cabin, group, facts, interior, sounds }) {
    const RAPIER = physics();
    Object.assign(this, { interior, sounds, solids: [], sheets: [], pull: 1, heavy: true, loose: false, asleep: true, owed: 0, released: 0, last: null, knocked: 0, guest: null });
    const world = (this.world = new RAPIER.World({ x: 0, y: -FULL_WEIGHT, z: 0 }));
    world.timestep = STEP;
    const fix = (shape, kind = FIXED) => world.createCollider(shape.setFriction(0.55).setRestitution(0.3).setCollisionGroups(groups(kind, THING)));
    for (const box of boxes) { const half = box.getSize(new THREE.Vector3()).multiplyScalar(0.5), middle = box.getCenter(new THREE.Vector3()); fix(RAPIER.ColliderDesc.cuboid(half.x, half.y, half.z).setTranslation(middle.x, middle.y, middle.z)); }
    const facing = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    for (const { inward, offset } of planes) { const q = facing.setFromUnitVectors(up, inward), p = inward.clone().multiplyScalar(offset - 0.5 - inward.x * 4).setX(inward.x * (offset - 0.5 - inward.x * 4) + 4); fix(RAPIER.ColliderDesc.cuboid(7, 0.5, 7).setTranslation(p.x + min[0], p.y, p.z + doorZ).setRotation(q)); }
    this.jar(RAPIER, facts.jar, fix);
    for (const thing of facts.loose) {
      const pivot = hangFrom(cabin.getObjectByName(thing.name), at(thing.at));
      group.attach(pivot);
      pivot.updateWorldMatrix(true, true);
      if (thing.hulls) this.solids.push(new Floater(world, thing, pivot));
      else this.sheets.push(Object.assign(new Sheet(thing, pivot), { brisk: /throw/.test(thing.name) ? 0.24 : 0.13 }));
    }
    [this.quilt, this.blanket] = ['duvet', 'throw'].map((name) => this.sheets.find((sheet) => sheet.name.includes(name)));
    weave(this.sheets, interior);
    this.body = world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -20, 0));
    const feeler = (shape) => world.createCollider(shape.setCollisionGroups(groups(GUEST, THING)).setFriction(0.2), this.body);
    this.upright = feeler(RAPIER.ColliderDesc.capsule(0.52, 0.24).setTranslation(0, -0.78, 0)), this.afloat = feeler(RAPIER.ColliderDesc.ball(0.3));
    this.casters = [...this.solids.filter(({ jarred, reach }) => !jarred && reach > 0.05).sort((a, b) => b.reach - a.reach)];
  }

  /** The moon rock floats too, but under its glass. */
  jar(RAPIER, { at: spot, radius, tall }, fix) {
    const { x, y, z } = at(spot), turn = new THREE.Quaternion();
    for (const [from, to] of [[y - 0.2, y + 0.006], [y + tall, y + tall + 0.2]]) fix(RAPIER.ColliderDesc.cylinder((to - from) / 2, radius + 0.1).setTranslation(x, (from + to) / 2, z), JAR);
    for (let k = 0; k < 12; k++) {
      const a = (k / 12) * Math.PI * 2;
      turn.setFromAxisAngle(new THREE.Vector3(0, 1, 0), -a);
      fix(RAPIER.ColliderDesc.cuboid(0.05, tall / 2, 0.06).setTranslation(x + Math.cos(a) * (radius + 0.05), y + tall / 2, z + Math.sin(a) * (radius + 0.05)).setRotation(turn), JAR);
    }
    fix(RAPIER.ColliderDesc.cylinder(tall / 2, radius + 0.015).setTranslation(x, y + tall / 2, z));
  }

  /** The lever has been thrown. */
  weigh(on, time) {
    this.heavy = on;
    this.asleep = false;
    if (on) return;
    const early = { throw: 0, cushion: 0.25, pillow: 0.7 };
    for (const thing of [...this.solids, ...this.sheets]) {
      const kind = Object.keys(early).find((name) => thing.name.includes(name));
      if (!this.loose) thing.due = early[kind] !== undefined ? early[kind] + 0.15 * Math.random() : 1.1 * Math.random();
      else thing.due = 0.4 * Math.random();
    }
    this.quilt.due = this.blanket.due;
    if (!this.loose) this.released = time;
    this.loose = true;
  }

  restore() {
    this.parted = false;
    for (const thing of [...this.solids, ...this.sheets]) thing.restore();
    for (const solid of this.solids) solid.mingle(false);
    Object.assign(this, { loose: false, asleep: true, mingling: false, owed: 0 });
    this.interior.uniforms.uLift.value = 0;
  }

  update(delta, time, eye, floating) {
    if (this.last !== null && time - this.last > HOUSEKEEPING && this.heavy && this.loose) this.restore();
    this.last = time;
    if (!this.loose) return;
    const inside = eye.x > min[0] + 0.1, { uLift } = this.interior.uniforms;
    uLift.value = Math.min(1, uLift.value + delta / 1.6);
    this.pull = clamp(this.pull + (this.heavy ? delta / 0.7 : -delta / 0.25), 0, 1);
    this.follow(eye, floating, inside);
    if (this.asleep) return;
    if (!this.mingling && time - this.released > PARTING) { this.mingling = true; for (const solid of this.solids) solid.mingle(true); }
    this.owed = Math.min(this.owed + delta, MOST_STEPS * STEP);
    while (this.owed >= STEP) this.owed -= STEP, this.step(time - this.owed, eye);
    for (const solid of this.solids) solid.follow();
    for (const sheet of this.sheets) sheet.show();
    this.shade();
    this.asleep = this.heavy && this.pull === 1 && this.solids.every(({ body }) => body.isSleeping()) && this.sheets.every(({ still }) => still > 0.6);
  }

  /** Whoever is in the room shoves things aside. */
  follow(eye, floating, inside) {
    const former = this.body.translation(), next = inside ? eye : { x: 0, y: -20, z: 0 }, far = Math.hypot(former.x - next.x, former.y - next.y, former.z - next.z);
    this.upright.setEnabled(!floating), this.afloat.setEnabled(Boolean(floating));
    if (far > 0.6) this.body.setTranslation(next, false);
    else if (far > 0.002) this.body.setNextKinematicTranslation({ x: next.x, y: next.y, z: next.z }), this.asleep = false;
    this.guest = inside ? { x: eye.x, z: eye.z, low: floating ? eye.y - 0.1 : 0.1, high: eye.y, reach: 0.3 } : null;
  }

  step(time, eye) {
    for (const thing of [...this.solids, ...this.sheets]) if (thing.due !== undefined && (thing.due -= STEP) <= 0) {
      delete thing.due;
      if (!thing.loose) thing.free();
      if (!this.heavy) thing.lift();
    }
    for (const solid of this.solids) if (solid.loose) {
      const going = solid.body.linvel();
      solid.last.set(going.x, going.y, going.z);
      if (this.pull < 1 || !solid.body.isSleeping()) solid.blow(time, this.pull);
    }
    this.world.step();
    for (const solid of this.solids) if (solid.loose && !solid.body.isSleeping()) {
      if (!solid.jarred) solid.keepIn();
      const going = solid.body.linvel(), jerk = Math.hypot(going.x - solid.last.x, going.y - solid.last.y, going.z - solid.last.z);
      if (jerk > 0.3) this.knock(solid, jerk, time, eye);
    }
    const waking = this.sheets.filter(({ loose, still }) => loose && still < 0.7);
    for (const sheet of waking) sheet.drift(time, this.pull);
    if (!waking.length) return;
    for (const sheet of waking) apart(sheet, 0.085 * smoothstep(time - this.released, 1, 5));
    meet(this.blanket, this.quilt);
    const cuts = untangle(this.blanket, this.quilt, this.parted) + untangle(this.quilt, this.blanket, this.parted);
    this.parted ||= !cuts;
    layer(this.blanket, this.quilt, 2), layer(this.quilt, this.blanket, 2);
    for (const sheet of waking) sheet.settle(this.solids, this.guest, this.pull);
  }

  knock({ name, mass, soft, body }, jerk, time, eye) {
    if (time - this.knocked < 0.06) return;
    this.knocked = time;
    const near = 1 / (1 + 0.35 * eye.distanceTo(body.translation()));
    this.sounds.knock(Math.min(mass / 6, 1), clamp(jerk / 5, 0, 1) * near, soft ? 'soft' : /pen|helmet/.test(name) ? 'metal' : 'china');
  }

  /** Where things keep the light of the cabin off whatever is close to them. */
  shade() {
    const spots = this.interior.uniforms.uShades.value;
    let k = 0;
    for (const { columns, rows, now } of this.sheets) for (const s of [0.2, 0.5, 0.8]) for (const t of rows > 9 ? [0.27, 0.73] : [0.5]) {
      const a = (Math.round(t * (rows - 1)) * columns + Math.round(s * (columns - 1))) * 3;
      spots[k++].set(now[a], now[a + 1], now[a + 2], rows > 9 ? 0.3 : 0.24);
    }
    for (const { body, reach } of this.casters) {
      if (k >= SHADES) break;
      const { x, y, z } = body.translation();
      spots[k++].set(x, y, z, reach * 0.62);
    }
    while (k < SHADES) spots[k++].w = 0;
  }
}
