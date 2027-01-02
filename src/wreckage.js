import * as THREE from 'three';
import { DOORWAY } from './gale.js';
import { hangFrom, meshesOf } from './geometry.js';
import { WALL_BACK, ROOMS } from './layout.js';
import { BED, STOVE, turnedAt } from './pool.js';

export const STEP = 1 / 60, FULL_WEIGHT = 9.81;
const MOST_STEPS = 3, WALL = 3.22, WELL = 2.36, FOOT = -62, CENTRE = 4, CEILING = 2.99, GRAVITY = FULL_WEIGHT;
const FIXED = 0x0001, HEAVY = 0x0002, LIGHT = 0x0004, FEET = 0x0008, groups = (member, meets) => (member << 16) | meets;
/** Water no deeper than this moves nothing. */
const SHALLOWS = 0.03;
/** The outside of the tower, and how far out the sea has a thing for good. */
const OUTER = 4.4, LOST = { out: 19.5, aside: 5.7, below: -3.5 };
const HIGH = /hat|lifebuoy/;
const { doorZ } = ROOMS.lighthouse, { clamp, degToRad } = THREE.MathUtils;
const across = (u, v) => [-WALL_BACK - u, doorZ + v];
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), water = {};

/** The corners of a convex lot, without those so close together that the faces between them would be slivers. */
function shapeOf(points) {
  const box = new THREE.Box3().setFromPoints(points.map((p) => new THREE.Vector3(...p))), size = box.getSize(new THREE.Vector3()), near = Math.min(0.04 * size.length(), 0.45 * Math.min(size.x, size.y, size.z)), kept = [];
  for (const p of points) if (!kept.some((q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) < near)) kept.push(p);
  return RAPIER.ColliderDesc.convexHull(new Float32Array(kept.flat()));
}

let RAPIER = null, ready = null;
/** The engine that works out how things knock against each other. It is large, so it only comes with the room that needs it. */
export const engine = () => (ready ??= import('@dimforge/rapier3d-compat').then(async (module) => {
  await module.init();
  RAPIER = module;
}));
export const physics = () => RAPIER;

/** Walls, floor and everything built in, as the furniture meets them. */
function building(world, wedged, rock) {
  const put = (shape, x, y, z, yaw = 0) => world.createCollider(shape.setTranslation(x, y, z).setRotation(_q.setFromAxisAngle(_v.set(0, 1, 0), yaw)).setFriction(0.55).setRestitution(0.08).setCollisionGroups(groups(FIXED, HEAVY | LIGHT)));
  const block = (u0, v0, y0, u1, v1, y1) => { const [x, z] = across((u0 + u1) / 2, (v0 + v1) / 2); put(RAPIER.ColliderDesc.cuboid(Math.abs(u1 - u0) / 2, (y1 - y0) / 2, Math.abs(v1 - v0) / 2), x, (y0 + y1) / 2, z); };
  /** A piece of a ring round the middle of the room, centred on so many degrees. */
  const arc = (angle, r0, r1, y0, y1, wide) => {
    const a = degToRad(angle), r = (r0 + r1) / 2, [x, z] = across(CENTRE + r * Math.cos(a), r * Math.sin(a));
    put(RAPIER.ColliderDesc.cuboid((r1 - r0) / 2, (y1 - y0) / 2, wide / 2), x, (y0 + y1) / 2, z, Math.PI + a);
  };
  block(-1, -4, -1, DOORWAY.sill, 4, 0), block(-1, -4, CEILING, 9, 4, CEILING + 1);
  for (let k = 2; k < 59; k++) arc(k * 6, WALL, OUTER, 0, CEILING, 0.46);
  for (const v of [-1, 1]) block(CENTRE + WALL - 0.1, v * DOORWAY.half, 0, DOORWAY.mouth, v * (DOORWAY.half + 0.5), CEILING);
  block(CENTRE + WALL, -DOORWAY.half, DOORWAY.tall, DOORWAY.mouth, DOORWAY.half, CEILING);
  put(shore(rock), 0, 0, 0);
  block(0, -0.62, 0, 1.2, 0.62, CEILING);
  arc(FOOT + 1.5, WELL, WALL + 0.2, 0, CEILING, 0.08);
  const pitch = 126.4 / 16, open = [56, 84];
  for (let k = 0; k < 16; k++) {
    const from = pitch * k, middle = FOOT - from - pitch / 2, top = 3.2 * (k + 1) / 17, bay = from + pitch > open[0] && from < open[1];
    if (from < 101) arc(middle, bay ? 2.975 : WELL, WALL + 0.2, 0, top, 0.42);
    if (bay) arc(middle, WELL, 3, top - 0.24, top, 0.42);
    arc(middle, WELL + 0.02, WELL + 0.06, bay ? top - 0.24 : 0, CEILING, 0.34);
  }
  for (const turned of [56, 70, 84]) arc(FOOT - turned, WELL + 0.05, 3, 0, 1.5, 0.05);
  for (const z of [0.09, 0.62, 1.12]) for (const turned of [59.5, 66.5, 73.5, 80.5]) arc(FOOT - turned, WELL + 0.05, 3, z - 0.025, z, 0.36);
  const { from, to, front, top } = BED;
  block(from, front - 0.03, 0, to, 3.4, top - 0.02);
  for (const u of [from - 0.02, to + 0.02]) block(u - 0.03, front - 0.04, 0, u + 0.03, 3.4, 2.5);
  block(from, front, 2.3, to, 3.4, 2.5);
  for (const [a, b] of [[from + 0.05, from + 0.36], [to - 0.32, to - 0.05]]) block(a, front - 0.02, top, b, front + 0.08, 2.3);
  for (const a of [102, 79]) arc(a, 2.86, WALL + 0.2, 1.16, 1.185, 0.5);
  const [sx, sz] = across(STOVE.u, STOVE.v);
  put(RAPIER.ColliderDesc.cylinder(0.3675, 0.262), sx, 0.3675, sz), put(RAPIER.ColliderDesc.cylinder(1.2, 0.07), ...at3(STOVE.u + 0.09, STOVE.v + 0.045, 1.9));
  for (const a of [18, 27, 36]) arc(a, 1.94, WALL, 0, 0.045, 0.45);
  arc(45, 2.56, 2.96, 0, 0.045, 0.38);
  for (const hull of wedged) { const shape = shapeOf(hull); if (shape) put(shape, 0, 0, 0); }
}
/** The rock in front of the door, down to where the sea takes over. */
function shore(rock) {
  const pitch = 0.25, wide = 60, tall = 48, points = [], faces = [];
  for (let j = 0; j <= tall; j++) for (let i = 0; i <= wide; i++) {
    const u = DOORWAY.sill - 0.05 + i * pitch, v = (j - tall / 2) * pitch, [x, z] = across(u, v);
    points.push(x, rock.at(u, v), z);
    if (i < wide && j < tall) { const a = j * (wide + 1) + i, b = a + wide + 1; faces.push(a, a + 1, b, a + 1, b + 1, b); }
  }
  return RAPIER.ColliderDesc.trimesh(new Float32Array(points), new Uint32Array(faces));
}
const at3 = (u, v, y) => { const [x, z] = across(u, v); return [x, y, z]; };

/** The water about a point: under the stair that is the water standing in front of the shelves, which pulls things out as it goes. */
function beside(pool, x, y, z) {
  const u = -WALL_BACK - x, v = z - doorZ, r = Math.hypot(u - CENTRE, v), turned = turnedAt(u, v);
  if (r < WELL || turned > 101 || y > 3.2 * (turned / 7.9 + 1) / 17 - 0.1) return pool.feel(x, z, water);
  const share = (WELL - 0.12) / r, [fx, fz] = across(CENTRE + (u - CENTRE) * share, v * share);
  pool.feel(fx, fz, water);
  const pull = 1.3 * Math.min(water.depth, 1), inward = Math.sin(pool.volume * 2.1 + turned) > -0.2 ? 1 : -0.6;
  water.x = water.x * 0.5 + (fx - x) / (r - WELL + 0.12) * pull * inward, water.z = water.z * 0.5 + (fz - z) / (r - WELL + 0.12) * pull * inward;
  return water;
}

/** A stiff thing: its parts are convex, and it is pushed about at a few points spread through it. */
export class Solid {
  constructor(world, { name, at, hulls, mass, floats }, pivot) {
    Object.assign(this, { name, mass, floats, pivot, home: new THREE.Vector3(...at), quiet: true, last: new THREE.Vector3() });
    const body = this.body = world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(...at).setAngularDamping(0.6).setLinearDamping(0.05).setCcdEnabled(mass < 3));
    const heavy = mass > 2, box = new THREE.Box3(), size = new THREE.Vector3();
    this.heavy = heavy;
    this.colliders = hulls.map((hull) => {
      const lot = new THREE.Box3().setFromPoints(hull.map((p) => new THREE.Vector3(...p)));
      box.union(lot);
      const spread = lot.getSize(size).x * size.z;
      const collider = world.createCollider(shapeOf(hull).setFriction(0.6).setRestitution(0.12).setCollisionGroups(groups(heavy ? HEAVY : LIGHT, FIXED | HEAVY | LIGHT | (heavy ? 0 : FEET))), body);
      collider.share = spread;
      return collider;
    });
    const total = this.colliders.reduce((sum, { share }) => sum + share, 0);
    for (const collider of this.colliders) collider.setMass(mass * collider.share / total);
    box.getSize(size);
    this.reach = size.length() / 2;
    this.thick = clamp(Math.min(size.x, size.y, size.z) * 0.5, 0.03, 0.2);
    this.points = [new THREE.Vector3()];
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) this.points.push(new THREE.Vector3(x * size.x, y * size.y, z * size.z).multiplyScalar(0.33));
  }

  reached(pool) {
    const { x, y, z } = this.home;
    return !HIGH.test(this.name) && beside(pool, x, y, z).depth > 0.02;
  }

  free() {
    this.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
    this.loose = true;
  }

  restore() {
    const { body, home } = this;
    body.setBodyType(RAPIER.RigidBodyType.Fixed, false);
    body.setTranslation(home, false), body.setRotation({ x: 0, y: 0, z: 0, w: 1 }, false);
    body.setLinvel({ x: 0, y: 0, z: 0 }, false), body.setAngvel({ x: 0, y: 0, z: 0 }, false);
    this.loose = this.struck = this.gone = false;
    body.setEnabled(true), this.pivot.visible = true;
    this.follow();
  }

  /** Lifted by the water it pushes aside and dragged along by the water it stands in. */
  float(pool, time) {
    const { body, points, mass, floats, thick } = this, centre = body.translation(), turn = body.rotation(), share = mass / points.length;
    beside(pool, centre.x, centre.y, centre.z);
    if (water.depth < SHALLOWS || centre.y - this.reach > water.surface + 0.2) return 0;
    let under = 0;
    _q.set(turn.x, turn.y, turn.z, turn.w);
    for (const [k, point] of points.entries()) {
      _p.copy(point).applyQuaternion(_q).add(centre);
      beside(pool, _p.x, _p.y, _p.z);
      const sunk = clamp((water.surface - _p.y) / (2 * thick) + 0.5, 0, 1) * clamp(water.depth / (thick * 1.2), 0, 1);
      if (!sunk) continue;
      under += sunk / points.length;
      const going = body.velocityAtPoint(_p), dx = water.x - going.x, dz = water.z - going.z, grip = Math.min((2.6 + 1.4 * Math.hypot(dx, dz)) / Math.max(floats, 0.4) ** 0.3 * STEP, 0.5) * sunk * share;
      const heave = 0.7 * Math.sin(time * 3.1 + _p.x * 4 + k) * Math.min(water.white * 2, 1);
      body.applyImpulseAtPoint({ x: dx * grip, y: sunk * share * (floats * GRAVITY * STEP * clamp(water.depth / 0.12, 0, 1)) + (heave - going.y) * Math.min(3.2 * STEP, 0.5) * sunk * share, z: dz * grip }, _p, true);
    }
    if (!this.struck && this.heavy && under > 0.12 && Math.hypot(water.x, water.z) > 1.2) this.strike();
    return under;
  }

  /** The first of the wave takes a standing thing off its feet. */
  strike() {
    const { body, mass, reach } = this, { x, y, z } = body.translation(), hard = 3.4 * mass / Math.hypot(water.x, water.z);
    this.struck = true;
    body.applyImpulseAtPoint({ x: water.x * hard, y: 0.9 * mass, z: water.z * hard }, { x, y: y + 0.9 * reach, z }, true);
  }

  /** Slight things can be squeezed through a wall by heavy ones: they are put back inside it. */
  keepIn() {
    const { body } = this, spot = body.translation(), u = -WALL_BACK - spot.x, v = spot.z - doorZ, r = Math.hypot(u - CENTRE, v), over = r > WALL + 0.02;
    if (u > CENTRE + WALL - 0.3 && Math.abs(v) < DOORWAY.half + 0.1 || u > DOORWAY.mouth) {
      if (u > LOST.out || Math.abs(v) > LOST.aside || spot.y < LOST.below) this.gone = true, this.loose = false, body.setEnabled(false), this.pivot.visible = false;
      return;
    }
    if (!over && spot.y > -0.06 && spot.y < CEILING) return;
    const share = over ? (WALL - 0.1) / r : 1, [x, z] = across(CENTRE + (u - CENTRE) * share, v * share);
    body.setTranslation({ x, y: clamp(spot.y, 0.06, CEILING - 0.1), z }, true), body.setLinvel({ x: 0, y: 0, z: 0 }, true), body.setAngvel({ x: 0, y: 0, z: 0 }, true);
  }

  follow() {
    this.pivot.position.copy(this.body.translation()), this.pivot.quaternion.copy(this.body.rotation());
  }

  /** The nearest point of it to somewhere, if that is closer than `near`. */
  touch(spot, near) {
    const centre = this.body.translation();
    if (Math.hypot(centre.x - spot.x, centre.y - spot.y, centre.z - spot.z) > this.reach + near) return null;
    let best = null, least = near;
    for (const collider of this.colliders) {
      const found = collider.projectPoint(spot, false);
      if (!found) continue;
      const gap = Math.hypot(found.point.x - spot.x, found.point.y - spot.y, found.point.z - spot.z) * (found.isInside ? -1 : 1);
      if (gap < least) least = gap, best = found.point;
    }
    return best && { point: best, gap: least };
  }
}

/** Something woven: knots held apart by threads, which the finished cloth is hung on by the graphics card. */
export class Cloth {
  constructor({ name, at, knots, columns, thick, stiff }, pivot) {
    const rows = knots.length / columns, home = new Float32Array(knots.length * 3);
    Object.assign(this, { name, columns, rows, thick, pivot, home, now: null, before: null, threads: [], present: knots.map(Boolean), loose: false, still: 0 });
    knots.forEach((knot, k) => home.set(knot ?? [0, -9, 0], k * 3));
    const tie = (i, j, a, b, hold) => {
      if (a < 0 || b < 0 || a >= columns || b >= rows || !knots[j * columns + i] || !knots[b * columns + a]) return;
      const [p, q] = [knots[j * columns + i], knots[b * columns + a]];
      this.threads.push([j * columns + i, b * columns + a, Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), hold]);
    };
    for (let j = 0; j < rows; j++) for (let i = 0; i < columns; i++) tie(i, j, i + 1, j, 1), tie(i, j, i, j + 1, 1), tie(i, j, i + 1, j + 1, 0.35), tie(i, j, i - 1, j + 1, 0.35), tie(i, j, i + 2, j, stiff), tie(i, j, i, j + 2, stiff);
    this.ends = Uint16Array.from(this.threads.flatMap(([p, q]) => [p * 3, q * 3])), this.holds = Float32Array.from(this.threads.flatMap(([, , long, hold]) => [long, hold, Math.max(hold, 0.6)]));
    this.spacing = this.threads[0][2];
    this.picture = new THREE.DataTexture(new Float32Array(columns * rows * 3 * 4), columns, rows * 3, THREE.RGBAFormat, THREE.FloatType);
    this.uniforms = { uKnots: { value: this.picture }, uRows: { value: rows }, uSmooth: { value: 0 } };
    pivot.position.set(...at);
    this.restore();
    this.hang();
  }

  restore() {
    this.now = this.home.slice(), this.before = this.home.slice(), this.loose = false, this.still = 0, this.soaked = 0;
    this.show();
  }

  reached(pool) {
    const { home, present } = this;
    return present.some((there, k) => there && k % 3 === 0 && pool.feel(home[k * 3], home[k * 3 + 2], water).depth > 0.02 && water.surface > home[k * 3 + 1] - 0.04);
  }

  free() {
    this.loose = true, this.still = 0;
  }

  /** Two directions along the cloth and the one out of it at each knot. */
  frame(k, one, two, out) {
    const { now, columns, rows, present } = this, i = k % columns, j = Math.floor(k / columns);
    const step = (a, b) => (a >= 0 && b >= 0 && a < columns && b < rows && present[b * columns + a] ? b * columns + a : k);
    const [a, b, c, d] = [step(i - 1, j), step(i + 1, j), step(i, j - 1), step(i, j + 1)];
    one.set(now[b * 3] - now[a * 3], now[b * 3 + 1] - now[a * 3 + 1], now[b * 3 + 2] - now[a * 3 + 2]).normalize();
    two.set(now[d * 3] - now[c * 3], now[d * 3 + 1] - now[c * 3 + 1], now[d * 3 + 2] - now[c * 3 + 2]).normalize();
    out.crossVectors(one, two).normalize();
    two.crossVectors(out, one);
  }

  show() {
    const { data } = this.picture.image, count = this.columns * this.rows, one = new THREE.Vector3(), two = new THREE.Vector3(), out = new THREE.Vector3();
    for (let k = 0; k < count; k++) {
      this.frame(k, one, two, out);
      data.set([this.now[k * 3], this.now[k * 3 + 1], this.now[k * 3 + 2], this.present[k] ? 1 : 0], k * 4);
      data.set([one.x, one.y, one.z, 0], (count + k) * 4), data.set([out.x, out.y, out.z, 0], (2 * count + k) * 4);
    }
    this.picture.needsUpdate = true;
  }

  /** Ties every corner of the mesh to the knots round it. */
  hang() {
    const { columns, rows, home, present } = this, count = columns * rows, frames = Array.from({ length: count }, (_, k) => { const set = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]; this.frame(k, ...set); return set; });
    const p = new THREE.Vector3(), n = new THREE.Vector3(), knot = (k) => _w.set(home[k * 3], home[k * 3 + 1], home[k * 3 + 2]);
    for (const mesh of meshesOf(this.pivot)) {
      mesh.updateWorldMatrix(true, false);
      const { position, normal } = mesh.geometry.attributes, spots = position.count, cell = new Float32Array(spots * 4), rest = new Float32Array(spots * 3), way = new Float32Array(spots * 3), turn = new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld);
      for (let q = 0; q < spots; q++) {
        p.fromBufferAttribute(position, q).applyMatrix4(mesh.matrixWorld), n.fromBufferAttribute(normal, q).applyMatrix3(turn).normalize();
        const nearest = this.nearest(p, mesh.geometry, q);
        const [one, two, out] = frames[nearest];
        p.sub(knot(nearest));
        cell.set([nearest % columns, Math.floor(nearest / columns), 0, 0], q * 4), rest.set([p.dot(one), p.dot(two), p.dot(out)], q * 3), way.set([n.dot(one), n.dot(two), n.dot(out)], q * 3);
        const i = nearest % columns, j = Math.floor(nearest / columns), beside = (di, dj) => { const a = i + di, b = j + dj; return a >= 0 && b >= 0 && a < columns && b < rows && present[b * columns + a]; };
        const s = beside(Math.sign(p.dot(one)) || 1, 0) ? clamp(p.dot(one) / this.spacing, -0.5, 0.5) : 0, t = beside(0, Math.sign(p.dot(two)) || 1) ? clamp(p.dot(two) / this.spacing, -0.5, 0.5) : 0;
        cell[q * 4 + 2] = s, cell[q * 4 + 3] = t;
      }
      const { geometry } = mesh;
      geometry.setAttribute('aCell', new THREE.BufferAttribute(cell, 4)).setAttribute('aRest', new THREE.BufferAttribute(rest, 3)).setAttribute('aWay', new THREE.BufferAttribute(way, 3));
      mesh.frustumCulled = false;
      mesh.userData.cloth = this;
    }
    this.settleRests(frames);
  }

  /** The knot that a corner of the mesh at `p` hangs on. */
  nearest(p) {
    const { home, present } = this;
    let nearest = 0, least = Infinity;
    for (let k = 0; k < present.length; k++) if (present[k]) { const far = (home[k * 3] - p.x) ** 2 + (home[k * 3 + 1] - p.y) ** 2 + (home[k * 3 + 2] - p.z) ** 2; if (far < least) least = far, nearest = k; }
    return nearest;
  }

  /** What is left over once the knots have been blended, so that cloth at rest lies exactly as it was made. */
  settleRests(frames) {
    const { columns, home } = this, blend = (list, i, j, s, t, target) => {
      const a = i + Math.sign(s), b = j + Math.sign(t), S = Math.abs(s), T = Math.abs(t);
      return target.set(0, 0, 0).addScaledVector(list(j * columns + i), (1 - S) * (1 - T)).addScaledVector(list(j * columns + a), S * (1 - T)).addScaledVector(list(b * columns + i), (1 - S) * T).addScaledVector(list(this.present[b * columns + a] ? b * columns + a : j * columns + i), S * T);
    };
    const knot = (k) => new THREE.Vector3(home[k * 3], home[k * 3 + 1], home[k * 3 + 2]), one = new THREE.Vector3(), out = new THREE.Vector3(), two = new THREE.Vector3(), base = new THREE.Vector3(), p = new THREE.Vector3(), n = new THREE.Vector3();
    for (const mesh of meshesOf(this.pivot)) {
      const { position, normal, aCell, aRest, aWay } = mesh.geometry.attributes, turn = new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld);
      for (let q = 0; q < position.count; q++) {
        const [i, j, s, t] = [aCell.getX(q), aCell.getY(q), aCell.getZ(q), aCell.getW(q)];
        blend(knot, i, j, s, t, base), blend((k) => frames[k][0], i, j, s, t, one).normalize(), blend((k) => frames[k][2], i, j, s, t, out).normalize(), two.crossVectors(out, one).normalize();
        p.fromBufferAttribute(position, q).applyMatrix4(mesh.matrixWorld).sub(base), n.fromBufferAttribute(normal, q).applyMatrix3(turn).normalize();
        aRest.setXYZ(q, p.dot(one), p.dot(two), p.dot(out)), aWay.setXYZ(q, n.dot(one), n.dot(two), n.dot(out));
      }
    }
  }

  step(pool, solids, time) {
    const { now, before, ends, holds, present } = this, count = present.length;
    let moved = 0;
    this.soaked = Math.min(this.soaked + STEP / 9, 1);
    for (let k = 0; k < count; k++) {
      if (!present[k]) continue;
      const a = k * 3, x = now[a], y = now[a + 1], z = now[a + 2];
      let vx = (x - before[a]) / STEP, vy = (y - before[a + 1]) / STEP, vz = (z - before[a + 2]) / STEP;
      moved += Math.abs(vx) + Math.abs(vy) + Math.abs(vz);
      pool.feel(x, z, water);
      const under = water.depth > 0.01 ? clamp((water.surface - y) / 0.05 + 0.5, 0, 1) : 0, drag = 1 - Math.exp(-7 * STEP * under);
      const stir = under * Math.min(water.white * 3, 1);
      vx += (water.x + stir * 0.8 * Math.sin(z * 6 + time * 2.3) - vx) * drag, vz += (water.z + stir * 0.8 * Math.sin(x * 5 - time * 1.9) - vz) * drag;
      vy += (-GRAVITY + under * GRAVITY * (1.25 - 0.45 * this.soaked)) * STEP;
      vy += (stir * 0.9 * Math.sin(x * 4 + z * 5 + time * 2.7) - vy) * drag;
      const slack = Math.exp(-STEP * 0.6), most = 6;
      vx = clamp(vx * slack, -most, most), vy = clamp(vy * slack, -most, most), vz = clamp(vz * slack, -most, most);
      before[a] = x, before[a + 1] = y, before[a + 2] = z;
      now[a] = x + vx * STEP, now[a + 1] = y + vy * STEP, now[a + 2] = z + vz * STEP;
    }
    const near = solids.filter(({ body }) => this.about(body.translation(), 0.9));
    for (let round = 0; round < 4; round++) {
      for (let t = 0; t < ends.length / 2; t++) {
        const a = ends[2 * t], b = ends[2 * t + 1], long = holds[3 * t], dx = now[b] - now[a], dy = now[b + 1] - now[a + 1], dz = now[b + 2] - now[a + 2], far = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
        const pull = (far - long) / far * 0.5 * holds[3 * t + (far > long ? 2 : 1)];
        now[a] += dx * pull, now[a + 1] += dy * pull, now[a + 2] += dz * pull, now[b] -= dx * pull, now[b + 1] -= dy * pull, now[b + 2] -= dz * pull;
      }
      if (round % 2) for (let k = 0; k < count; k++) if (present[k]) this.rest(k, round === 3 ? near : []);
    }
    this.apart();
    this.still = moved / count < 0.035 ? this.still + STEP : 0;
  }

  about({ x, z }, margin) {
    const { now } = this, middle = (Math.floor(this.rows / 2) * this.columns + (this.columns >> 1)) * 3;
    return Math.hypot(now[middle] - x, now[middle + 2] - z) < margin + this.spacing * Math.max(this.columns, this.rows) / 1.6;
  }

  /** Folds lie on one another instead of in one another. */
  apart() {
    const { now, present, thick } = this, room = thick * 1.7, cells = new Map(), key = (x, y, z) => Math.floor(x / 0.06) * 73856093 ^ Math.floor(y / 0.06) * 19349663 ^ Math.floor(z / 0.06) * 83492791;
    for (let k = 0; k < present.length; k++) if (present[k]) {
      const a = k * 3, spot = key(now[a], now[a + 1], now[a + 2]), others = cells.get(spot);
      if (!others) { cells.set(spot, [k]); continue; }
      for (const other of others) {
        const b = other * 3, dx = now[a] - now[b], dy = now[a + 1] - now[b + 1], dz = now[a + 2] - now[b + 2], far = Math.hypot(dx, dy, dz);
        if (far > room || far < 1e-5) continue;
        const push = (room - far) / far * 0.25, up = Math.abs(dy) * push + 0.0006;
        if (dy > 0) now[a + 1] += up; else now[b + 1] += up;
        now[a] += dx * push, now[a + 2] += dz * push, now[b] -= dx * push, now[b + 2] -= dz * push;
      }
      others.push(k);
    }
  }

  /** Keeps a knot out of whatever is solid. */
  rest(k, solids) {
    const { now, before, thick } = this, a = k * 3, gap = thick / 2 + 0.006;
    let x = now[a], y = now[a + 1], z = now[a + 2], u = -WALL_BACK - x, v = z - doorZ;
    const cling = (hold) => (before[a] += (x - before[a]) * hold, before[a + 2] += (z - before[a + 2]) * hold);
    const { from, to, front, top } = BED;
    if (u > from && u < to && v > front - 0.02 && y < top) {
      const back = v - front + 0.02, side = Math.min(u - from, to - u);
      if (top - y < Math.min(back, side) + 0.12) y = top;
      else if (back < side) v = front - 0.02;
      else u = u - from < to - u ? from : to;
    }
    const r = Math.sqrt((u - CENTRE) ** 2 + v * v), edge = r > WELL - 0.015 && turnedAt(u, v) < 102 ? WELL - 0.015 : WALL;
    if (r > edge) u = CENTRE + (u - CENTRE) * edge / r, v *= edge / r;
    const off = Math.hypot(u - STOVE.u, v - STOVE.v), reach = 0.262 + gap;
    if (off < reach && y < 0.74) u = STOVE.u + (u - STOVE.u) * reach / Math.max(off, 1e-3), v = STOVE.v + (v - STOVE.v) * reach / Math.max(off, 1e-3);
    x = -WALL_BACK - u, z = doorZ + v;
    if (y < gap) y = gap;
    if (y < gap + 0.004 || y === top) cling(0.55), before[a + 1] += (y - before[a + 1]) * 0.6;
    for (const solid of solids) {
      const found = solid.touch(_p.set(x, y, z), gap);
      if (!found) continue;
      const { point, gap: far } = found, long = Math.max(Math.abs(far), 1e-4), push = (gap - far) / long * Math.sign(far || 1);
      x += clamp((x - point.x) * push, -0.05, 0.05), y = Math.max(y + clamp((y - point.y) * push, -0.05, 0.05), gap), z += clamp((z - point.z) * push, -0.05, 0.05);
      cling(0.5), before[a + 1] += (y - before[a + 1]) * 0.5;
    }
    now[a] = x, now[a + 1] = y, now[a + 2] = z;
  }
}

/** Hangs from a peg: water lifts and swings it. */
class Hung {
  constructor({ out }, pivot) {
    Object.assign(this, { pivot, axis: new THREE.Vector3(...out), side: new THREE.Vector3(0, 1, 0).cross(new THREE.Vector3(...out)).normalize(), lift: 0, rising: 0, swing: 0, swinging: 0 });
  }

  step(pool, time) {
    const { x, z } = this.pivot.position;
    pool.feel(x + this.axis.x * 0.2, z + this.axis.z * 0.2, water);
    const under = clamp((water.surface - 0.6) / 0.7, 0, 1), along = water.x * this.side.x + water.z * this.side.z;
    this.rising += (under * (3.2 + 2.5 * water.white * Math.sin(time * 3.7 + x * 9)) - this.lift * 9 - this.rising * 2.2) * STEP;
    this.swinging += (under * along * 1.6 - this.swing * 9 - this.swinging * 1.3) * STEP;
    this.lift = clamp(this.lift + this.rising * STEP, 0, 0.6), this.swing = clamp(this.swing + this.swinging * STEP, -0.5, 0.5);
    this.show();
  }

  show() {
    this.pivot.quaternion.setFromAxisAngle(this.axis, this.swing).multiply(_q.setFromAxisAngle(this.side, -this.lift));
  }

  restore() {
    Object.assign(this, { lift: 0, rising: 0, swing: 0, swinging: 0 }), this.show();
  }
}

/** Everything in the keeper's room that is not fixed down. */
export class Wreckage {
  constructor(house, { loose, wedged }, rock, { onKnock }) {
    this.world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
    this.world.timestep = STEP;
    this.world.numSolverIterations = 6;
    building(this.world, wedged, rock);
    const leaf = (u, v, wide, long) => { const [x, z] = across(u, v); return this.world.createCollider(RAPIER.ColliderDesc.cuboid(wide / 2, DOORWAY.tall / 2, long / 2).setTranslation(x, DOORWAY.tall / 2, z).setCollisionGroups(groups(FIXED, HEAVY | LIGHT))); };
    this.barred = leaf(8.24, 0, 0.12, 2 * DOORWAY.half);
    Object.assign(this, { solids: [], cloths: [], hung: [], owed: 0, loose: false, asleep: true, onKnock, since: 0 });
    for (const thing of loose) {
      const pivot = hangFrom(house.getObjectByName(thing.name), new THREE.Vector3(...thing.at));
      if (thing.hulls) this.solids.push(new Solid(this.world, thing, pivot));
      else if (thing.knots) this.cloths.push(new Cloth(thing, pivot));
      else this.hung.push(new Hung(thing, pivot));
    }
    this.named = Object.fromEntries(this.solids.map((solid) => [solid.name.replace('loose_', ''), solid]));
    this.feet = this.world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -20, 0));
    this.world.createCollider(RAPIER.ColliderDesc.cylinder(0.75, 0.2).setCollisionGroups(groups(FEET, LIGHT)).setFriction(0.3), this.feet);
    this.walker = null;
  }

  get pivots() {
    return [...this.solids, ...this.cloths, ...this.hung].map(({ pivot }) => pivot);
  }

  /** Things stay where they are until the water gets to them. What hangs high is knocked down by the slap of it against the wall. */
  reach(pool, slapped) {
    this.loose = true, this.asleep = false;
    for (const thing of [...this.solids, ...this.cloths]) if (!thing.loose && !thing.gone && (slapped && HIGH.test(thing.name) || thing.reached(pool))) {
      thing.free();
      if (thing.heavy) for (const other of this.solids) if (!other.loose && !other.gone && other.home.y > thing.home.y && Math.hypot(other.home.x - thing.home.x, other.home.z - thing.home.z) < 0.5) other.free();
    }
  }

  /** The keeper has been round: it is all back where it was. */
  restore() {
    for (const thing of [...this.solids, ...this.cloths, ...this.hung]) thing.restore();
    this.feet.setTranslation({ x: 0, y: -20, z: 0 }, false);
    Object.assign(this, { loose: false, asleep: true, owed: 0, walker: null });
  }

  /** Whether anything has been carried out onto the rock. */
  get abroad() {
    return this.solids.some(({ gone, loose, body }) => loose && !gone && -WALL_BACK - body.translation().x > DOORWAY.mouth && !body.isSleeping());
  }

  update(delta, time, pool, ajar) {
    if (!this.loose) return false;
    this.barred.setEnabled(!ajar);
    const wet = pool.wettest > SHALLOWS || this.abroad;
    if (!wet && this.asleep) return false;
    this.owed = Math.min(this.owed + delta, MOST_STEPS * STEP);
    while (this.owed >= STEP) this.owed -= STEP, this.step(time - this.owed, pool, wet);
    for (const solid of this.solids) solid.follow();
    for (const cloth of this.cloths) if (cloth.still < 0.6 || wet) cloth.show();
    this.asleep = !wet && this.solids.every(({ body, loose }) => !loose || body.isSleeping()) && this.cloths.every(({ still }) => still > 0.5) && this.hung.every(({ rising, swinging }) => Math.abs(rising) + Math.abs(swinging) < 0.004);
    return true;
  }

  step(time, pool, wet) {
    for (const solid of this.solids) if (solid.loose) {
      const going = solid.body.linvel();
      solid.last.set(going.x, going.y, going.z);
      if (wet) solid.float(pool, time);
    }
    this.world.step();
    for (const solid of this.solids) if (solid.loose && !solid.body.isSleeping()) {
      solid.keepIn();
      const going = solid.body.linvel(), jerk = Math.hypot(going.x - solid.last.x, going.y - solid.last.y, going.z - solid.last.z);
      if (jerk > 0.75) this.onKnock(solid.mass, jerk, solid.name);
    }
    for (const cloth of this.cloths) if (cloth.loose && (wet || cloth.still < 0.6)) cloth.step(pool, this.solids, time);
    for (const coat of this.hung) coat.step(pool, time);
  }

  /** The top of any cloth lying flat about a spot on the floor. */
  spread({ x, z }) {
    let top = 0;
    for (const { now, thick, present } of this.cloths) for (let k = 0; k < present.length; k++) {
      const a = k * 3, high = now[a + 1] + thick / 2;
      if (high > top && high < 0.12 && Math.abs(now[a] - x) < 0.16 && Math.abs(now[a + 2] - z) < 0.16) top = high;
    }
    return top;
  }

  /** Walking into things: they stop you, and give way as far as their weight lets them. Says whether anything was in the way. */
  meet(position) {
    const spot = { x: 0, y: 0, z: 0 };
    let met = false;
    for (const solid of this.solids) {
      if (!solid.heavy || solid.gone) continue;
      for (const high of [0.12, 0.5, 0.95]) {
        Object.assign(spot, { x: position.x, y: high, z: position.z });
        const found = solid.touch(spot, 0.24);
        if (!found) continue;
        let dx = spot.x - found.point.x, dz = spot.z - found.point.z;
        const flat = Math.hypot(dx, dz) || 1e-4, inside = found.gap < 0, overlap = inside ? 0.24 + flat : 0.24 - Math.hypot(flat, spot.y - found.point.y);
        if (overlap <= 0 || flat < 1e-3) continue;
        met = true;
        const way = inside ? -1 : 1, share = solid.loose ? solid.mass / (solid.mass + 9) : 1;
        dx *= way / flat, dz *= way / flat;
        position.x += dx * overlap * share, position.z += dz * overlap * share;
        if (solid.loose) solid.body.applyImpulseAtPoint({ x: -dx * Math.min(overlap * 40, 3), y: 0, z: -dz * Math.min(overlap * 40, 3) }, { x: found.point.x, y: Math.max(high, 0.2), z: found.point.z }, true), this.asleep = false;
      }
    }
    return met;
  }

  /** Feet kick aside whatever is too light to stop them. */
  tread(position, present) {
    if (!this.loose) return;
    if (!present) return void this.feet.setTranslation({ x: 0, y: -20, z: 0 }, false);
    const next = { x: position.x, y: 0.76, z: position.z }, former = this.feet.translation();
    if (Math.hypot(former.x - next.x, former.y - next.y, former.z - next.z) > 0.6) this.feet.setTranslation(next, false);
    else if (Math.hypot(former.x - next.x, former.z - next.z) > 0.002) this.feet.setNextKinematicTranslation(next), this.asleep = false;
  }
}
