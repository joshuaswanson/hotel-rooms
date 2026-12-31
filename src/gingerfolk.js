import * as THREE from 'three';
import { at } from './discolight.js';
import { meshesOf, plainGeometry } from './geometry.js';

const { clamp, lerp, smoothstep, euclideanModulo } = THREE.MathUtils;
const CELL = 0.12, GRID = { u: 0.1, v: -7.8, wide: 194, tall: 130 };
const TALL = 0.25, PACE = { run: 1.55, dash: 2.75 }, REACH = 2.4;
const HOUSE = 7.6, DOORSTEP = { half: 0.44 };

/** Which cells of the floor somebody with small feet can stand on, and the shortest way between two of them. */
class Floor {
  constructor(boxes, clearing) {
    const { wide, tall } = GRID;
    this.blocked = new Uint8Array(wide * tall);
    this.from = new Int32Array(wide * tall);
    for (let j = 0; j < tall; j++) for (let i = 0; i < wide; i++) {
      const [u, v] = this.centre(j * wide + i), { x, z } = at(u, v, 0), grown = 0.09;
      const inWall = u < HOUSE + 0.3 && Math.abs(v) > (u > HOUSE - 0.1 ? DOORSTEP.half : 3.98);
      this.blocked[j * wide + i] = inWall || clearing.barred(u, v) || (clearing.onBridge(u, v) && Math.abs(v) > 0.5) || boxes.some((b) => x > b.minX - grown && x < b.maxX + grown && z > b.minZ - grown && z < b.maxZ + grown) ? 1 : 0;
    }
  }

  centre(cell) {
    return [GRID.u + ((cell % GRID.wide) + 0.5) * CELL, GRID.v + (Math.floor(cell / GRID.wide) + 0.5) * CELL];
  }

  cell(u, v) {
    const i = Math.floor((u - GRID.u) / CELL), j = Math.floor((v - GRID.v) / CELL);
    return i < 0 || j < 0 || i >= GRID.wide || j >= GRID.tall ? -1 : j * GRID.wide + i;
  }

  free(u, v, open) {
    const cell = this.cell(u, v);
    return cell >= 0 && !this.blocked[cell] && (open || u < HOUSE - 0.12 || u > HOUSE + 0.32);
  }

  clear([u0, v0], [u1, v1], open) {
    const steps = Math.ceil(Math.hypot(u1 - u0, v1 - v0) / 0.03);
    for (let k = 1; k <= steps; k++) if (!this.free(lerp(u0, u1, k / steps), lerp(v0, v1, k / steps), open)) return false;
    return true;
  }

  way([u0, v0], [u1, v1], open) {
    const { wide } = GRID, start = this.cell(u0, v0), goal = this.cell(u1, v1);
    if (start < 0 || goal < 0) return null;
    const queue = [goal], { from } = this;
    from.fill(-1);
    from[goal] = goal;
    for (let k = 0; k < queue.length && from[start] < 0; k++) {
      const here = queue[k];
      for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]]) {
        const next = here + i + j * wide;
        if (next < 0 || next >= from.length || from[next] >= 0 || Math.abs((next % wide) - (here % wide)) > 1) continue;
        if (next !== start && !this.free(...this.centre(next), open)) continue;
        if (i && j && (this.blocked[here + i] || this.blocked[here + j * wide])) continue;
        from[next] = here;
        queue.push(next);
      }
    }
    if (from[start] < 0) return null;
    const line = [];
    for (let here = start; here !== goal; here = from[here]) line.push(this.centre(from[here]));
    return line;
  }
}

/** Two men came off the tray in one piece. Gives each, stood up with their feet at nought. */
function cutters(tray) {
  const mesh = meshesOf(tray)[0], whole = plainGeometry(mesh), { position, normal, uv } = whole.attributes;
  whole.computeBoundingBox();
  const { min, max } = whole.boundingBox, middle = (min.x + max.x) / 2, across = (min.y + max.y) / 2, scale = TALL / (max.z - min.z);
  return [-1, 1].map((side) => {
    const points = [], normals = [], uvs = [], index = whole.index.array;
    let low = Infinity, high = -Infinity;
    for (let k = 0; k < index.length; k += 3) {
      const corners = [index[k], index[k + 1], index[k + 2]];
      if (Math.sign(corners.reduce((sum, c) => sum + position.getX(c) - middle, 0)) !== side) continue;
      for (const c of corners) {
        low = Math.min(low, position.getX(c)), high = Math.max(high, position.getX(c));
        points.push(position.getX(c), position.getZ(c), position.getY(c)), normals.push(normal.getX(c), normal.getZ(c), normal.getY(c)), uvs.push(uv.getX(c), uv.getY(c));
      }
    }
    const geometry = new THREE.BufferGeometry(), centre = (low + high) / 2;
    for (let k = 0; k < points.length; k += 3) {
      points[k] = (points[k] - centre) * scale;
      points[k + 1] = (max.z - points[k + 1]) * scale;
      points[k + 2] = (points[k + 2] - across) * scale;
      normals[k + 1] *= -1;
    }
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)).setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3)).setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    return { geometry, half: ((high - low) / 2) * scale, rest: new THREE.Vector3(centre, across, (min.z + max.z) / 2), source: mesh.material };
  });
}

/** Limbs of biscuit do not bend much, so the whole of him helps. */
function limber(source, half) {
  const own = { uStride: { value: 0 }, uEffort: { value: 0 }, uWave: { value: 0 } };
  const material = new THREE.MeshStandardMaterial({ map: source.map, normalMap: source.normalMap, roughness: 0.78, metalness: 0, side: THREE.DoubleSide, envMapIntensity: 1 });
  material.name = 'gingerman';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, own);
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nuniform float uStride, uEffort, uWave;').replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
      float side = sign(position.x), up = position.y / ${TALL.toFixed(3)}, out_ = abs(position.x) / ${half.toFixed(4)};
      float leg = smoothstep(0.40, 0.05, up), arm = smoothstep(0.42, 0.95, out_) * smoothstep(0.36, 0.48, up) * smoothstep(0.80, 0.66, up);
      float swing = sin(uStride) * side * uEffort;
      transformed.z += swing * (leg * 0.062 - arm * 0.055);
      transformed.y += leg * max(-cos(uStride) * side, 0.0) * 0.030 * uEffort + arm * (0.020 * abs(sin(uStride)) * uEffort + uWave * step(0.0, side) * (0.045 + 0.02 * sin(uStride * 1.0)));
      transformed.z += (up - 0.5) * 0.05 * uEffort;
      transformed.x += sin(uStride) * 0.010 * uEffort * up;`);
  };
  return { material, own };
}

const shadowOf = () => {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.30, 0.20).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, uniforms: { uDark: { value: 0.6 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec2 vUv; uniform float uDark; void main() { gl_FragColor = vec4(0.02, 0.008, 0.004, uDark * pow(max(1.0 - dot(vUv, vUv), 0.0), 1.4)); }',
  }));
  mesh.renderOrder = 2;
  return mesh;
};

/** One of them, who would rather not be eaten. */
class Runaway {
  constructor(folk, { geometry, half, rest, source }, number) {
    const { material, own } = limber(source, half);
    Object.assign(this, { folk, own, material, rest, number, colliders: [], state: 'raw', spot: [0, 0], high: 0, heading: 0, way: [], effort: 0, since: 0, voice: 0.9 + 0.09 * number, ray: new THREE.Raycaster(), box: new THREE.Box3(), hit: new THREE.Vector3() });
    this.body = new THREE.Mesh(geometry, material);
    this.body.rotation.order = 'YXZ';
    this.shadow = shadowOf();
    this.group = new THREE.Group();
    this.group.add(this.body, this.shadow);
    this.group.visible = false;
  }

  aimed(camera) {
    if (this.state !== 'loose') return null;
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    this.box.setFromCenterAndSize(this.body.position, new THREE.Vector3(0.34, 0.42, 0.34)).translate(new THREE.Vector3(0, TALL / 2, 0));
    return this.ray.ray.intersectBox(this.box, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}

  /** Nobody has caught one yet. */
  use() {
    this.leapt = this.folk.time;
    this.folk.sounds.squeal(this.voice, this.near);
    this.flee(true);
  }

  /** Lies back down on the tray. */
  bake() {
    Object.assign(this, { state: 'baked', way: [], effort: 0 });
    this.group.visible = true;
    this.body.position.copy(this.rest);
    this.body.rotation.set(-Math.PI / 2, 0, 0);
    this.body.position.z -= TALL / 2;
    this.shadow.visible = false;
  }

  wake(time, delay) {
    Object.assign(this, { state: 'waking', since: time + delay });
  }

  flee(far) {
    const { floor, open, eye } = this.folk, [u, v] = this.spot;
    let best = null, most = -Infinity;
    for (let k = 0; k < 26; k++) {
      const outside = open && Math.random() < 0.45, goal = outside ? [lerp(8.2, 22.5, Math.random()), lerp(-7, 7, Math.random())] : [lerp(0.4, 7.3, Math.random()), lerp(-3.9, 3.9, Math.random())];
      if (!floor.free(...goal, open)) continue;
      const worth = Math.min(Math.hypot(goal[0] - eye[0], goal[1] - eye[1]), 5) * (far ? 1 : 0.45) - 0.35 * Math.hypot(goal[0] - u, goal[1] - v) + 1.6 * Math.random();
      if (worth > most) [best, most] = [goal, worth];
    }
    if (best) this.way = floor.way(this.spot, best, open) ?? this.way;
  }

  update(time, delta) {
    const { folk } = this, { eye, sounds } = folk;
    if (this.state === 'raw' || this.state === 'baked') return;
    if (this.state === 'waking') {
      const t = time - this.since;
      if (t < 0) return;
      const rise = smoothstep(t, 0, 0.45), leap = clamp((t - 0.7) / 0.62, 0, 1), land = folk.landing(this.number);
      const from = at(...folk.brink, 0), to = at(...land, 0);
      this.body.rotation.set(-Math.PI / 2 * (1 - rise), leap > 0 ? Math.PI : Math.PI * smoothstep(t, 0.25, 0.65), 0);
      this.body.position.copy(this.rest).setZ(this.rest.z - (TALL / 2) * (1 - rise));
      if (leap > 0) {
        this.body.position.lerpVectors(new THREE.Vector3(this.rest.x, this.rest.y, from.z), to, leap);
        this.body.position.y = lerp(this.rest.y, 0, leap * leap) + 0.32 * 4 * leap * (1 - leap) * 0.6;
        this.own.uStride.value += delta * 34, this.own.uEffort.value = 1;
      }
      if (leap > 0 && !this.jumped) this.jumped = true, sounds.squeal(this.voice, this.near);
      if (leap === 1) Object.assign(this, { state: 'loose', spot: [...land], jumped: false, heading: Math.PI, startled: time + 1.5 }), this.flee(true), sounds.patter(this.near, true);
      return;
    }
    const [u, v] = this.spot, off = Math.hypot(u - eye[0], v - eye[1]), scared = off < 1.7 || time < (this.startled ?? 0);
    this.near = 1 / (1 + 0.5 * off * off * 0.4);
    if (off < 1.5 && time > (this.alarm ?? 0)) (this.alarm = time + 0.9 + Math.random()), this.flee(true), Math.random() < 0.5 && sounds.giggle(this.voice, this.near);
    if (!this.way.length && time > (this.rested ?? 0)) (this.rested = time + 2 + 6 * Math.random()), this.flee(false);
    if (this.way.length && !folk.floor.free(...this.way[0], folk.open)) this.way = [], this.flee(false);
    let pace = 0;
    if (this.way.length) {
      const ahead = [3, 2, 1].find((k) => k < this.way.length && folk.floor.clear(this.spot, this.way[k], folk.open)) ?? 0;
      this.way.splice(0, ahead);
      const [a, b] = this.way[0], du = a - u, dv = b - v, far = Math.hypot(du, dv) || 1;
      pace = scared ? PACE.dash : PACE.run;
      const step = Math.min(pace * delta, far);
      this.spot = [u + (du / far) * step, v + (dv / far) * step];
      const toward = Math.atan2(du, -dv), turn = euclideanModulo(toward - this.heading + Math.PI, 2 * Math.PI) - Math.PI;
      this.heading += turn * (1 - Math.exp(-delta * 13));
      if (far - step < CELL * 0.3) this.way.shift();
    } else {
      const toward = Math.atan2(eye[0] - u, -(eye[1] - v)), turn = euclideanModulo(toward - this.heading + Math.PI, 2 * Math.PI) - Math.PI;
      this.heading += turn * (1 - Math.exp(-delta * 5));
    }
    this.effort += ((pace ? 1 : 0) - this.effort) * (1 - Math.exp(-delta * 10));
    const before = Math.sin(this.own.uStride.value);
    this.own.uStride.value += delta * (pace ? pace * 14 : 6);
    if (pace && before * Math.sin(this.own.uStride.value) < 0) sounds.patter(this.near);
    this.own.uEffort.value = this.effort;
    this.own.uWave.value += ((!pace && off < 4 ? 1 : 0) - this.own.uWave.value) * (1 - Math.exp(-delta * 6));
    const ground = folk.clearing.floor(...this.spot);
    this.high += (ground - this.high) * (1 - Math.exp(-delta * 18));
    const leap = clamp((time - (this.leapt ?? -9)) / 0.5, 0, 1), hop = 0.24 * 4 * leap * (1 - leap) + 0.022 * Math.abs(Math.sin(this.own.uStride.value)) * this.effort;
    this.body.position.copy(at(...this.spot, this.high + hop));
    this.body.rotation.set(0.16 * this.effort, this.heading + (leap < 1 ? leap * 2 * Math.PI : 0), 0.11 * Math.sin(this.own.uStride.value) * this.effort);
    this.shadow.visible = true;
    this.shadow.position.copy(at(...this.spot, this.high + 0.012 + (Math.abs(this.spot[1]) < 0.55 && this.spot[0] < 7.1 ? 0.012 : 0)));
    this.shadow.rotation.y = this.heading;
    this.shadow.material.uniforms.uDark.value = 0.62 * (1 - 1.8 * hop);
    const outside = smoothstep(this.spot[0], 7.3, 8.3);
    this.material.color.setRGB(1, 1, 1).multiplyScalar(lerp(folk.shade.indoors, folk.shade.outdoors, outside));
  }
}

/** Run, run, as fast as you can. */
export class Gingerfolk {
  constructor({ tray, boxes, clearing, sounds, brink, probe, count = 6 }) {
    const kinds = cutters(tray);
    tray.visible = false;
    Object.assign(this, { clearing, sounds, brink, open: false, eye: [0, 0], time: 0, last: null, group: new THREE.Group(), shade: { indoors: 2.6, outdoors: 3.4 } });
    this.floor = new Floor(boxes, clearing);
    this.members = Array.from({ length: count }, (_, k) => new Runaway(this, kinds[k % 2], k));
    for (const { group, material } of this.members) this.group.add(group), probe.add(material);
    this.fill();
  }

  /** Puts the next two on the tray, as long as there are any left. */
  fill() {
    if (this.members.some(({ state }) => state === 'baked')) return;
    this.members.filter(({ state }) => state === 'raw').slice(0, 2).forEach((man) => man.bake());
  }

  release(time) {
    this.members.filter(({ state }) => state === 'baked').forEach((man, k) => man.wake(time, 0.7 + 0.75 * k));
  }

  landing(number) {
    return [this.brink[0] + (number % 2 ? 0.26 : -0.26), this.brink[1] + 0.52];
  }

  update(time, eye, open) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05);
    Object.assign(this, { time, last: time, eye, open });
    for (const man of this.members) man.update(time, delta);
  }
}
