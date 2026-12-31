import * as THREE from 'three';
import { blaze, sparks } from './blaze.js';
import { candleFlames } from './candles.js';
import { Carpathia, night } from './carpathia.js';
import { at, place } from './discolight.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Partition } from './partition.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;
const REACH = 2.6, SWING = 1.5, LID = 1.85;
const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };
const crate = (a, b) => new THREE.Box3().setFromPoints([a, b]);

/** How far out from the wall with the fire the Count walks, how tall he is, and how long he takes. */
const WALK = { v: -1.0, tall: 1.98, from: 0.4, to: 9.4, long: 15 };

/** Every flame in the hall at this moment, and whoever is standing before the fire. */
export const gloom = {
  uFire: { value: new THREE.Vector3() }, uNear: { value: new THREE.Vector3() }, uFar: { value: new THREE.Vector3() }, uRings: { value: new THREE.Vector3() },
  uMoonbeam: { value: new THREE.Vector3() }, uRed: { value: new THREE.Vector3() },
  uHearth: { value: new THREE.Vector3() }, uCount: { value: new THREE.Vector4(-99, 0, 1, 0) }, uShape: { value: null }, uGloomTime: { value: 0 },
};

/** Puts the colours back into light maps that keep a flame to a channel, and lets a shadow fall across them. */
export const candlelight = {
  uniforms: gloom,
  code: /* glsl */ `
    uniform vec3 uFire, uNear, uFar, uRings, uMoonbeam, uRed, uHearth; uniform vec4 uCount; uniform sampler2D uShape; uniform float uGloomTime;
    /** The light of the fire that is kept from a spot by a figure in a cape, seen from the grate. */
    float eclipsed(vec3 spot) {
      const float PLANE = ${(-2 - WALK.v).toFixed(3)};
      if (uCount.y < 0.002 || spot.z > PLANE - 0.02) return 0.0;
      float t = (PLANE - uHearth.z) / (spot.z - uHearth.z);
      vec3 hit = uHearth + (spot - uHearth) * t;
      float up = hit.y / ${WALK.tall.toFixed(3)};
      vec2 p = vec2((hit.x - uCount.x) * uCount.z / ${(WALK.tall * 1.2).toFixed(3)} + 0.5 + 0.012 * sin(up * 7.0 - uGloomTime * 1.9) * (1.0 - up), up / 1.2);
      if (p.x < 0.0 || p.x > 1.0 || p.y > 1.0) return 0.0;
      vec2 shape = texture2D(uShape, p).rg; float soft = 0.05 + 0.13 * (1.0 - t);
      return smoothstep(0.5 - soft, 0.5 + soft, mix(shape.r, shape.g, uCount.w)) * uCount.y;
    }`,
  light: /* glsl */ `
    lampLight = max(lampLight, 0.0), windowLight = max(windowLight, 0.0);
    float gone = eclipsed(vWorld);
    lampLight = (lampLight.r * uFire * (1.0 - 0.94 * gone) + (lampLight.g * uNear + lampLight.b * uFar + windowLight.g * uRings) * (1.0 - 0.62 * gone));
    windowLight = windowLight.r * uMoonbeam * (1.0 - 0.3 * gone) + windowLight.b * uRed;`,
};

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

/** The Count from the side, wrapped in his cape, and the Count with a hand out. Blurred, so that one can melt into the other. */
function figures() {
  const size = 512, draw = (reaching) => {
    const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size }), pen = canvas.getContext('2d'), s = size / 1.2;
    const X = (x) => size / 2 + x * s, Y = (y) => size - y * s, line = (...points) => { pen.beginPath(); points.forEach(([x, y, a, b], k) => (k === 0 ? pen.moveTo(X(x), Y(y)) : a === undefined ? pen.lineTo(X(x), Y(y)) : pen.quadraticCurveTo(X(x), Y(y), X(a), Y(b)))); pen.closePath(), pen.fill(); };
    pen.fillStyle = '#000', pen.fillRect(0, 0, size, size), pen.fillStyle = '#fff';
    pen.filter = 'blur(5px)';
    line([-0.20, -0.05], [-0.16, 0.30, -0.115, 0.62], [-0.10, 0.76, -0.075, 0.80], [-0.12, 0.90, -0.105, 0.955], [-0.05, 0.86, 0.0, 0.835], [0.05, 0.815, 0.062, 0.80], [0.10, 0.72, 0.095, 0.55], [0.10, 0.30, 0.17, -0.05]);
    line([-0.045, 0.80], [-0.075, 0.90, -0.055, 0.955], [-0.03, 1.005, 0.018, 0.995], [0.045, 0.985, 0.046, 0.955], [0.050, 0.94], [0.082, 0.905, 0.066, 0.902], [0.052, 0.902], [0.060, 0.885], [0.050, 0.872], [0.052, 0.845, 0.022, 0.845], [0.03, 0.80]);
    if (reaching) {
      line([0.02, 0.80], [0.13, 0.82, 0.215, 0.885], [0.30, 0.925], [0.302, 0.895], [0.24, 0.84], [0.20, 0.70, 0.13, 0.50], [0.05, 0.40]);
      pen.strokeStyle = '#fff', pen.lineCap = 'round';
      for (const [x, y, a, b, c, d] of [[0.30, 0.925, 0.345, 0.965, 0.385, 0.930], [0.30, 0.915, 0.36, 0.940, 0.400, 0.890], [0.30, 0.905, 0.355, 0.910, 0.392, 0.850], [0.295, 0.900, 0.335, 0.885, 0.362, 0.825], [0.285, 0.915, 0.30, 0.965, 0.335, 0.985]]) pen.lineWidth = 7, pen.beginPath(), pen.moveTo(X(x), Y(y)), pen.quadraticCurveTo(X(a), Y(b), X(c), Y(d)), pen.stroke();
    }
    return pen.getImageData(0, 0, size, size).data;
  };
  const [wrapped, reaching] = [draw(false), draw(true)], data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const from = (y * size + x) * 4, to = ((size - 1 - y) * size + x) * 4;
    data[to] = wrapped[from], data[to + 1] = reaching[from], data[to + 3] = 255;
  }
  const texture = new THREE.DataTexture(data, size, size);
  Object.assign(texture, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
  return texture;
}

/** He looks at whoever is looking at him. */
function watchful(material) {
  const gaze = { value: new THREE.Vector2() }, { onBeforeCompile } = material, key = material.customProgramCacheKey.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    onBeforeCompile.call(material, shader, renderer);
    shader.uniforms.uGaze = gaze;
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'uniform vec2 uGaze;\nvoid main() {').replace('#include <map_fragment>', /* glsl */ `
      vec2 canvasUv = vMapUv;
      for (int k = 0; k < 2; k++) {
        vec2 off = (vMapUv - (k == 0 ? vec2(0.3055, 0.3822) : vec2(0.4315, 0.3905))) / vec2(0.030, 0.0125);
        canvasUv -= uGaze * smoothstep(1.0, 0.35, length(off));
      }
      diffuseColor *= texture2D(map, canvasUv);`);
  };
  material.customProgramCacheKey = () => `${key()}-watchful`;
  material.needsUpdate = true;
  return gaze;
}

/** Wax lets light through where it is thin and faces you, and keeps it at its edges. */
function translucent(material) {
  const { onBeforeCompile } = material, key = material.customProgramCacheKey.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    onBeforeCompile.call(material, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', 'outgoingLight *= mix(0.22, 1.25, pow(saturate(dot(normal, normalize(vViewPosition))), 0.8));\n#include <opaque_fragment>');
  };
  material.customProgramCacheKey = () => `${key()}-translucent`;
  material.needsUpdate = true;
}

/** Dust that can only be seen where the moon comes in. */
function motes(count, openings) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: night.uNightTime, uMoonWay: night.uMoonWay, uMoonbeam: gloom.uMoonbeam },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime; uniform vec3 uMoonWay; varying float vLit;
      void main() {
        float far = aSeed.x * 7.5, side = floor(aSeed.w * 2.999);
        vec3 wall = vec3(${(1.35 + openings.u).toFixed(2)}, 0.0, -2.0 - (side < 0.5 ? 0.0 : side < 1.5 ? 4.0 : -4.0));
        vec3 spot = wall + vec3(0.0, 0.9 + 2.6 * aSeed.y, (aSeed.z - 0.5) * 1.5) - uMoonWay * far;
        spot += 0.16 * vec3(sin(uTime * 0.21 + aSeed.y * 40.0), sin(uTime * 0.17 + aSeed.z * 40.0) - 0.5, cos(uTime * 0.19 + aSeed.x * 40.0));
        vLit = smoothstep(0.02, 0.2, spot.y) * (0.35 + 0.65 * abs(sin(uTime * 0.8 + aSeed.w * 60.0)));
        vec4 view = viewMatrix * vec4(spot, 1.0);
        gl_PointSize = clamp(5.0 / -view.z, 1.0, 5.0);
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: 'varying float vLit; uniform vec3 uMoonbeam; void main() { gl_FragColor = vec4(uMoonbeam * 0.12 * vLit * smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5)), 1.0); }',
  }));
  points.frustumCulled = false;
  points.renderOrder = 6;
  return points;
}

/** Moonlight in the smoke of the candles: upright sheets along each beam, too faint to be seen for what they are. */
function shafts() {
  const verts = [], uvs = [], index = [], strip = new THREE.Vector3();
  const add = (z, high, low, half) => {
    for (let k = -3; k <= 3; k++) {
      const off = (k / 3.2) * half, base = verts.length / 3, top = high - 1.1 * (Math.abs(k) / 3.2) ** 2;
      for (const [along, up, s, t] of [[0, low, 0, 0], [0, top, 0, 1], [1, low, 1, 0], [1, top, 1, 1]]) {
        strip.set(10.62, up, z + off).addScaledVector(night.uMoonWay.value, -9.6 * along);
        verts.push(strip.x, strip.y, strip.z), uvs.push(s, t);
      }
      index.push(base, base + 1, base + 3, base, base + 3, base + 2);
    }
  };
  add(-2, 3.7, 0.5, 0.75), add(-6, 3.9, 1.3, 0.42), add(2, 3.9, 1.3, 0.42);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3)), geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)), geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uTime: night.uNightTime, uMoonbeam: gloom.uMoonbeam },
    vertexShader: 'varying vec2 vUv; varying vec3 vWorld; void main() { vUv = uv; vWorld = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vWorld; uniform float uTime; uniform vec3 uMoonbeam;
      void main() {
        float edge = smoothstep(0.0, 0.22, vUv.y) * smoothstep(1.0, 0.72, vUv.y), fade = smoothstep(0.0, 0.05, vUv.x) * pow(clamp(1.0 - vUv.x, 0.0, 1.0), 1.6);
        float smoke = 0.65 + 0.35 * sin(vWorld.x * 1.7 + sin(vWorld.y * 2.3 + uTime * 0.21) + uTime * 0.13) * sin(vWorld.y * 3.1 - uTime * 0.17 + vWorld.z);
        gl_FragColor = vec4(uMoonbeam * 0.0065 * edge * fade * smoke * smoothstep(0.6, 3.2, distance(cameraPosition, vWorld)), 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 6;
  return mesh;
}

/** Where a bat hangs when it is not wanted: along the ribs that cross the middle of the hall. */
const ROOSTS = Array.from({ length: 34 }, (_, k) => { const s = ((k + 0.5) / 34) * 2 - 1, v = s * 1.35, reach = 1.625, x = Math.abs(v) / 2; return at(4.61 + (k % 2 ? 0.05 : -0.05), v, 2.6 + 2 * Math.sqrt(Math.max(reach ** 2 - (reach - 1 + x) ** 2, 0)) - 0.24); });

/** The company in the coffin. They come out when it is opened, go round the hall, and roost; when it shuts they go home. */
class Colony {
  constructor(flight, box, sounds) {
    Object.assign(this, { flight, box, sounds, out: 0, since: -99, group: flight.mesh });
    this.members = ROOSTS.map((roost, k) => ({ roost, late: 0.035 * k + 0.25 * Math.random(), long: 6.5 + 2.5 * Math.random(), spin: k % 2 ? 1 : -1, first: 1.2 + 0.8 * Math.random(), high: 2.5 + 1.5 * Math.random(), wide: 0.85 + 0.3 * Math.random(), beat: 13 + 4 * Math.random(), seed: Math.random() * 9 }));
    this.flight.mesh.visible = false;
  }

  send(out, time) {
    Object.assign(this, { out, since: time });
    this.flight.mesh.visible = true;
  }

  way(bat, s, target) {
    const turn = bat.first + bat.spin * s * 9.5, ease = smoothstep(s, 0, 0.16), home = smoothstep(s, 0.80, 1);
    target.copy(at(4.6 + 2.95 * bat.wide * Math.cos(turn), 3.35 * bat.wide * Math.sin(turn), bat.high + 0.35 * Math.sin(s * 22 + bat.seed)));
    return target.lerpVectors(rise.copy(this.box).setY(this.box.y + 1.2 * s * 6), target, ease).lerp(bat.roost, home);
  }

  update(time, eye) {
    if (!this.flight.mesh.visible) return;
    let flying = 0;
    this.members.forEach((bat, k) => {
      const run = clamp((time - this.since - bat.late) / bat.long, 0, 1), s = this.out ? run : 1 - run, hangs = this.out && run === 1;
      if (run > 0 && run < 1) flying++;
      this.way(bat, s, spot);
      this.way(bat, clamp(s + (this.out ? 0.012 : -0.012), 0, 1), ahead).sub(spot);
      if (ahead.lengthSq() < 1e-8) ahead.set(k % 2 ? 1 : -1, 0, 0.2);
      const folded = this.out ? smoothstep(run, 0.97, 1) : 1 - smoothstep(run, 0, 0.03), inside = this.out ? smoothstep(run, 0, 0.02) : 1 - smoothstep(run, 0.98, 1);
      this.flight.set(k, spot, hangs ? ahead.set(k % 2 ? 1 : -1, 0, 0.15) : ahead.normalize(), time * bat.beat + bat.seed, 1 - folded, folded > 0.5 ? 1 : 0, this.flight.size * Math.max(inside, 0.001));
    });
    this.flight.done();
    this.sounds.wings = flying / this.members.length * (0.4 + 0.6 / (1 + 0.4 * eye.distanceTo(this.box)));
    if (!this.out && flying === 0 && time - this.since > 3) this.flight.mesh.visible = false;
  }
}
const spot = new THREE.Vector3(), ahead = new THREE.Vector3(), rise = new THREE.Vector3();

/** A night in the Count's hall. */
export class Castle {
  constructor({ suite, files, sounds }) {
    const { facts } = files, where = (p) => new THREE.Vector3(...p);
    Object.assign(this, { facts, sounds, group: new THREE.Group(), last: null, alight: 1, wanted: 1, blown: -99, stroll: null, next: null, way: 1, open: 0, watched: 0 });
    gloom.uShape.value ??= figures();
    this.hearth = where(facts.hearth);
    gloom.uHearth.value.copy(this.hearth).add(new THREE.Vector3(0, 0.55, 0));
    sounds.thread(files.toccata);
    this.gorge = new Carpathia({ far: files.carpathia, moonFace: files.moon, moon: facts.moon });
    this.outdoors = this.gorge.group;
    this.pixel = { value: 0.001 };
    this.fire = blaze({ at: this.hearth, scale: 1.32, front: -1 });
    this.flames = candleFlames(facts.flames.map(([x, y, z]) => [x, y, z]), 0.042);
    this.timed = [this.fire, sparks({ at: this.hearth, count: 90, pixel: this.pixel, scale: 1.3 }), this.flames];
    this.wax = new Set(), this.burning = new Set();
    for (const { material } of meshesOf(suite)) {
      if (material.name === 'castlecount') this.gaze ??= watchful(material);
      if (material.name === 'castlewax' && !this.wax.has(material)) this.wax.add(material), translucent(material);
      if (material.name === 'table_wood') Object.assign(material, { metalness: 0, metalnessMap: null });
      if (material.name in SHADES && !this.shaded?.has(material)) (this.shaded ??= new Set()).add(material), material.color.multiply(new THREE.Color(...SHADES[material.name]));
      if (material.name.startsWith('chandelier')) this.burning.add(material);
      if (material.name === 'sheer_castlerose') material.emissive.set('#fff'), (material.emissiveMap = material.map), (material.emissiveIntensity = 0.6);
    }
    this.count = where(facts.count);
    const box = where(facts.coffin.slice(0, 3));
    this.colony = new Colony(this.gorge.bats(ROOSTS.length, 0.62), box, sounds);
    this.partitions = [this.balconyDoor(suite), this.coffin(suite, box), ...facts.stands.map(([x, , z]) => new Control(crate(new THREE.Vector3(x - 0.45, 0.9, z - 0.45), new THREE.Vector3(x + 0.45, 2.0, z + 0.45)), () => this.breathe())), this.organ()];
    this.group.add(this.outdoors, ...this.timed, motes(260, { u: facts.door[0] + 0.2 }), shafts(), this.colony.group);
  }

  balconyDoor(suite) {
    const { leaves, door: [inner, outer, half] } = this.facts, u = leaves[0][0] - 1.35;
    const pivots = ['balcony_right', 'balcony_left'].map((name, k) => hangFrom(suite.getObjectByName(name), new THREE.Vector3(...leaves[k])));
    const shut = crate(at(u - 0.1, -half, 0), at(u + 0.1, half, 2.35)), swung = [-1, 1].map((s) => crate(at(u, s * half - 0.08, 0), at(u + 0.95, s * half + 0.08, 2.3)));
    const { sounds } = this;
    return new Partition({
      half, doorway: 0.6, pace: 0.55,
      plane: (eye) => { const [a, b] = place(eye.x, eye.z); return [a - u - 0.4, b]; },
      move: (open) => { this.open = open; pivots.forEach((pivot, k) => (pivot.rotation.y = (k ? 1 : -1) * SWING * open)); },
      targets: (open) => (open > 0.5 ? swung : [shut]),
      shut: [footprint(inner + 0.2, -half, outer - 0.05, half)],
      ajar: [-1, 1].map((s) => footprint(u + 0.1, s * half - 0.05, u + 0.95, s * half + 0.05)),
      onMove: (open) => sounds.castleDoor(open),
      onShut: () => sounds.castleDoorShut(),
    });
  }

  coffin(suite, box) {
    const lid = hangFrom(suite.getObjectByName('coffin_lid'), new THREE.Vector3(...this.facts.lid)), { sounds } = this;
    const about = crate(box.clone().add(new THREE.Vector3(-1.1, -0.5, -0.42)), box.clone().add(new THREE.Vector3(1.1, 0.14, 0.42))), raised = crate(box.clone().add(new THREE.Vector3(-1.1, 0, -0.75)), box.clone().add(new THREE.Vector3(1.1, 0.85, -0.3)));
    return new Partition({
      half: 9, doorway: -1, pace: 0.62,
      plane: () => [9, 9],
      move: (open) => { this.lid = open; lid.rotation.x = -LID * open; },
      targets: (open) => (open > 0.5 ? [about, raised] : [about]),
      shut: [], ajar: [],
      onMove: (open) => { sounds.lid(open); if (this.last !== null) this.colony.send(open, this.last + (open ? 0.7 : 0)); },
      onShut: () => sounds.lidShut(),
    });
  }

  organ() {
    const { organ: [x, y, z] } = this.facts;
    return new Control(crate(new THREE.Vector3(x - 0.9, y - 0.45, z - 0.5), new THREE.Vector3(x + 0.9, y + 1.0, z + 0.9)), () => this.sounds.toccata());
  }

  /** One breath puts out every candle in the hall, or lights it again. */
  breathe() {
    this.wanted = this.wanted ? 0 : 1;
    this.blown = this.last;
    this.sounds.gust(this.wanted);
    if (!this.wanted && this.stroll === null) this.next = this.last + 3.5;
  }

  resize(height, fov) {
    this.pixel.value = (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2))) / height;
  }

  confine(position) {
    const [u, v] = place(position.x, position.z), { balcony: [, end, half] } = this.facts, over = u - (end - 0.75) + Math.abs(v) - (half - 0.42);
    if (over > 0 && u > this.facts.door[1]) position.x -= over / 2, position.z += (Math.sign(v) * over) / 2;
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    return Math.abs(v) < 0.77 && u > 0.4 && u < 8.65 ? 'carpet' : 'stone';
  }

  /** He walks between the fire and the wall, and is not there. */
  haunt(time) {
    this.next ??= time + 14;
    if (this.stroll === null && time > this.next) {
      Object.assign(this, { stroll: time, way: -this.way });
      this.sounds.presence();
    }
    if (this.stroll === null) return 0;
    const run = (time - this.stroll) / WALK.long;
    if (run >= 1) {
      Object.assign(this, { stroll: null, next: time + 38 + 30 * Math.random() });
      return 0;
    }
    const halts = run < 0.42 ? run * 1.05 : run < 0.66 ? 0.441 + 0.035 * smoothstep(run, 0.42, 0.66) : 0.476 + (run - 0.66) * 1.541, s = this.way > 0 ? halts : 1 - halts;
    const reach = smoothstep(run, 0.42, 0.50) * (1 - smoothstep(run, 0.63, 0.70)), there = smoothstep(run, 0, 0.09) * (1 - smoothstep(run, 0.91, 1));
    gloom.uCount.value.set(1.35 + lerp(WALK.from, WALK.to, s), there, this.way, reach);
    return there;
  }

  update(time, eye) {
    const delta = this.last === null ? 0.05 : clamp(time - this.last, 0, 0.1), [u, v] = place(eye.x, eye.z), { sounds } = this;
    this.last = time;
    for (const mesh of this.timed) mesh.material.uniforms.uTime.value = time;
    for (const inner of this.partitions) inner.update?.(time, eye);
    this.gorge.update(time);
    this.colony.update(time, eye);
    const there = this.haunt(time);
    if (!there) gloom.uCount.value.y = 0;
    this.alight += clamp(this.wanted - this.alight, -delta / 1.1, delta / 2.4);
    const loud = sounds.pealing?.() ?? 0, waver = (k, deep) => 1 + deep * (Math.sin(time * (5.1 + k)) * Math.sin(time * (2.3 + 0.7 * k) + k) + 0.6 * Math.sin(time * (11.3 + k)) * Math.sin(time * 1.7 + k));
    const gutter = 1 - 0.55 * there * (0.8 + 0.2 * Math.sin(time * 17)), lit = this.alight, draught = 0.05 + 0.10 * this.open;
    this.fan = lerp(this.fan ?? 1, (0.72 + 0.28 * lit) * (1 - 0.18 * there) + 0.35 * loud, 1 - Math.exp(-delta * 4));
    this.fire.material.uniforms.uFan.value = this.fan;
    this.flames.material.uniforms.uAlight.value = lit;
    gloom.uGloomTime.value = time;
    for (const wax of this.wax) wax.emissive.setRGB(1, 0.52, 0.20), (wax.emissiveIntensity = 0.10 * lit * gutter);
    for (const ring of this.burning) ring.emissiveIntensity = lit * gutter;
    gloom.uFire.value.set(1, 0.47, 0.17).multiplyScalar(GAIN.fire * this.fan * waver(0, 0.13));
    for (const [name, share, k] of [['uNear', GAIN.near, 1], ['uFar', GAIN.far, 2], ['uRings', GAIN.rings, 3]]) gloom[name].value.set(1, 0.60, 0.29).multiplyScalar(share * lit * gutter * waver(k, draught) * (1 + 0.8 * loud));
    gloom.uMoonbeam.value.set(0.46, 0.62, 1).multiplyScalar(GAIN.moon * (0.86 + 0.14 * Math.sin(time * 0.11)));
    gloom.uRed.value.set(1, 0.035, 0.025).multiplyScalar(GAIN.red * smoothstep(this.lid, 0.08, 0.8) * waver(4, 0.10));
    if (this.gaze) {
      const off = eye.clone().sub(this.count), aim = clamp(Math.atan2(off.x, -off.z), -1.1, 1.1);
      gazeAt.set(0.0095 * clamp(-aim * 1.15 + 0.35, -0.75, 1.0), 0.0035 * clamp(-(off.y + 0.2) / Math.max(-off.z, 0.6), -0.4, 1));
      this.gaze.value.lerp(gazeAt, 1 - Math.exp(-delta * 7));
    }
    sounds.abroad = Math.max(smoothstep(u, 8.9, 9.8), 0.35 * this.open);
    sounds.atHearth = 1 / (1 + 0.35 * Math.hypot(u - 6.85, v + 5.2) ** 1.4);
  }
}
const gazeAt = new THREE.Vector2();

/** What the night, or a single candle, leaves of a colour. */
const SHADES = { castleout: [0.30, 0.36, 0.44], castlevelvet: [0.55, 0.5, 0.5], castleshroud: [2.6, 2.4, 2.4], table_wood: [3, 2.4, 2] };

/** How strongly each light falls on the hall. */
const GAIN = { fire: 2.3, near: 3.7, far: 4.0, rings: 3.6, moon: 2.2, red: 0.13 };
