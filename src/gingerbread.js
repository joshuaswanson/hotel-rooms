import * as THREE from 'three';
import { blaze } from './blaze.js';
import { Clearing, SHERBET, fluffed, restless, sky } from './clearing.js';
import { at, place } from './discolight.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Gingerfolk } from './gingerfolk.js';
import { Partition } from './partition.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;
const FRONT = 7.6, WALL = 7.8, REACH = 2.5;
const DOOR = { u: 7.7, half: 0.588, tall: 2.15, swing: 1.72 };
const OVEN = { u: 2.60, face: -3.12, half: 0.46, low: 0.78, high: 1.42, swing: 2.0 };
const BACK_AGAIN = 40;
const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };
const crate = (a, b) => new THREE.Box3().setFromPoints([a, b]);

const warmth = { uOven: { value: new THREE.Vector3() }, uLanterns: { value: new THREE.Vector3() }, uSpill: { value: new THREE.Vector3() }, uDaylight: { value: 1.9 } };
/** Gives the oven, the lanterns and the open oven their colours back. */
export const hearthlight = {
  uniforms: warmth,
  code: 'uniform vec3 uOven, uLanterns, uSpill; uniform float uDaylight;',
  light: 'lampLight = max(lampLight, 0.0); lampLight = lampLight.r * uOven + lampLight.g * uLanterns + lampLight.b * uSpill; windowLight = max(windowLight, 0.0) * uDaylight; windowLight /= 1.0 + 0.16 * max(windowLight.r, max(windowLight.g, windowLight.b));',
};
const GAIN = { oven: 2.4, lanterns: 8.5, spill: 5 };

/** So much warm light turns every brown to red; this takes some of it back. */
const SHADES = { milkchoc: [1.05, 1.35, 1.6], darkchoc: [1.2, 1.55, 1.8], darkginger: [1.05, 1.18, 1.35], bakedginger: [1.02, 1.08, 1.2], pretzelcrust: [1.2, 1.4, 1.6] };
const SUGARS = { cherry: [0.85, 0.035, 0.05], amber: [1.0, 0.42, 0.05], lemon: [1.0, 0.72, 0.10], lime: [0.30, 0.72, 0.08], rose: [1.0, 0.22, 0.42], sky: [0.14, 0.50, 0.92], grape: [0.42, 0.12, 0.72] };

/** Boiled sugar, poured by hand: it colours what is behind it, and has some light in it of its own. */
function sugarPane(name) {
  return new THREE.ShaderMaterial({
    name, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.SrcColorFactor,
    uniforms: { ...sky, uTint: { value: new THREE.Vector3(...SUGARS[name.replace('glass_sugar_', '')]) }, uOutside: warmth.uDaylight },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `varying vec3 vWorld; uniform vec3 uTint; ${SHERBET}
      float dimple(vec3 p) { return fbm(p * 9.0, 3) + 0.25 * noise3(p * 31.0); }
      void main() {
        vec3 view = normalize(vWorld - cameraPosition); float here = dimple(vWorld), e = 0.012;
        vec3 slope = vec3(dimple(vWorld + vec3(e, 0.0, 0.0)), dimple(vWorld + vec3(0.0, e, 0.0)), dimple(vWorld + vec3(0.0, 0.0, e))) - here;
        vec3 bent = normalize(view + slope * 2.4), cell = vWorld * 62.0, spot = fract(cell) - 0.5; vec3 id = floor(cell);
        float bubble = step(0.90, hash31(id)) * smoothstep(0.30, 0.20, length(spot)) * smoothstep(0.08, 0.20, length(spot));
        float out_ = step(${(1.35 + 7.7).toFixed(2)}, cameraPosition.x), thick = 0.75 + 0.5 * here;
        vec3 colour = pow(uTint, vec3(thick)), beyond = openSky(normalize(vec3(bent.x, abs(bent.y) + 0.12, bent.z)));
        float lit = mix(0.62, 0.20, out_), sun = pow(max(dot(bent, uSunWay), 0.0), 14.0) * (1.0 - out_);
        vec3 glow = colour * (beyond * lit + vec3(0.8, 0.5, 0.3) * sun) * (1.0 + 0.7 * bubble);
        float shine = pow(max(dot(reflect(view, normalize(vec3(1.0, 0.0, 0.0) + slope * 1.6)), uSunWay), 0.0), 90.0) * out_;
        gl_FragColor = vec4(glow + vec3(1.6, 1.3, 1.0) * shine, 1.0);
      }`,
  });
}

const CHOCOLATE = /* glsl */ `{
  vec2 axis = vec2(${(1.35 + 0.92).toFixed(3)}, ${(-2 + 2.28).toFixed(3)}), off = vWorld.xz - axis; float round_ = atan(off.y, off.x), wide = length(off), steep = 1.0 - smoothstep(0.3, 0.8, abs(inverseTransformDirection(normal, viewMatrix).y));
  float run = mix(-wide * 4.0, vWorld.y * 1.5, steep) + uSkyTime * mix(0.35, 0.85, steep);
  vec3 p = vec3(cos(round_) * 7.0, run, sin(round_) * 7.0); float e = 0.05;
  float h = noise3(p) + 0.5 * noise3(p * vec3(2.6, 1.7, 2.6)), a = noise3(p + vec3(-sin(round_), 0.0, cos(round_)) * e * 7.0) + 0.5 * noise3((p + vec3(-sin(round_), 0.0, cos(round_)) * e * 7.0) * vec3(2.6, 1.7, 2.6)), b = noise3(p + vec3(0.0, e, 0.0)) + 0.5 * noise3((p + vec3(0.0, e, 0.0)) * vec3(2.6, 1.7, 2.6));
  vec3 tilt = vec3(-sin(round_), 0.0, cos(round_)) * (a - h) * 0.5 + vec3(0.0, 1.0, 0.0) * (b - h) * 0.8;
  normal = normalize(normal - (viewMatrix * vec4(tilt, 0.0)).xyz);
}`;

/** Something to press, for as long as it is `there`. */
class Control {
  constructor(where, use, there = () => true) {
    Object.assign(this, { where, use, there, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
  }

  aimed(camera) {
    if (!this.there()) return null;
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}
}

/** Crumbs that fly when something is bitten. */
class Crumbs {
  constructor() {
    const count = 60;
    this.mesh = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1, 0), new THREE.MeshBasicMaterial(), count);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.bits = Array.from({ length: count }, () => ({ at: new THREE.Vector3(), way: new THREE.Vector3(), size: 0, turn: Math.random() * 6 }));
    this.began = -9;
  }

  burst(spot, tones, time, floor) {
    Object.assign(this, { began: time, floor });
    this.mesh.visible = true;
    this.bits.forEach((bit, k) => {
      const a = Math.random() * 2 * Math.PI, fast = 0.25 + 0.9 * Math.random();
      bit.at.copy(spot).add(new THREE.Vector3(Math.random() - 0.5, Math.random(), Math.random() - 0.5).multiplyScalar(0.05));
      bit.way.set(Math.cos(a) * fast, 0.5 + 1.5 * Math.random(), Math.sin(a) * fast);
      bit.size = 0.0016 + 0.0045 * Math.random() ** 2;
      this.mesh.setColorAt(k, new THREE.Color(...tones[k % tones.length]).multiplyScalar(0.7 + 0.5 * Math.random()));
    });
    this.mesh.instanceColor.needsUpdate = true;
  }

  update(time, delta) {
    if (!this.mesh.visible) return;
    const age = time - this.began, matrix = new THREE.Matrix4(), spin = new THREE.Quaternion(), axis = new THREE.Vector3(0.5, 0.7, 0.5).normalize(), size = new THREE.Vector3();
    this.bits.forEach((bit, k) => {
      if (bit.at.y > this.floor || bit.way.y > 0) bit.way.y -= 9.8 * delta, bit.at.addScaledVector(bit.way, delta), (bit.turn += delta * 9);
      else bit.at.y = this.floor;
      matrix.compose(bit.at, spin.setFromAxisAngle(axis, bit.turn), size.setScalar(bit.size * (1 - smoothstep(age, 6, 8))));
      this.mesh.setMatrixAt(k, matrix);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
    if (age > 8) this.mesh.visible = false;
  }
}

const TASTES = {
  cupcake: { size: [0.13, 0.14, 0.13], crisp: 0.35, tones: [[0.75, 0.66, 0.55], [0.32, 0.15, 0.06], [0.5, 0.05, 0.07]] },
  berry: { size: [0.10, 0.08, 0.10], crisp: 0.12, tones: [[0.55, 0.03, 0.03], [0.7, 0.2, 0.12]] },
};

/** A house that was baked, one golden evening, and the garden it stands in. */
export class Gingerbread {
  constructor({ house, yard, files, interiors, sounds }) {
    const { facts } = files, where = (p) => new THREE.Vector3(...p), indoors = interiors.gingerbread;
    Object.assign(this, { facts, sounds, group: new THREE.Group(), last: null, open: 0, baking: 0, spin: 0.25, whirl: 0 });
    this.clearing = new Clearing(yard, interiors.clearing);
    const panes = new Map(), shaded = new Set();
    for (const mesh of meshesOf(house)) {
      const { name } = mesh.material;
      if (name.startsWith('glass_sugar')) mesh.material = panes.get(name) ?? panes.set(name, sugarPane(name)).get(name);
      if (name === 'chocflow') restless(mesh, indoors, CHOCOLATE, [0.42, 0.52, 0.62]);
      if (name in SHADES && !shaded.has(mesh.material)) shaded.add(mesh.material), mesh.material.color.multiply(new THREE.Color(...SHADES[name]));
    }
    this.fire = blaze({ at: at(OVEN.u, OVEN.face - 0.62, OVEN.low + 0.03), scale: 0.62, front: -1 });
    this.folk = new Gingerfolk({ tray: house.getObjectByName('loose_gingerman'), boxes: [...files.boxes, ...files.yardBoxes], clearing: this.clearing, sounds, brink: [OVEN.u, OVEN.face - 0.02], probe: indoors.probeMaterials });
    this.crumbs = new Crumbs();
    this.lolly = hangFrom(house.getObjectByName('loose_lolly'), where(facts.lolly));
    this.treats = facts.treats.map(({ kind, name, at: spot }) => this.treat(hangFrom(house.getObjectByName(name), where(spot)), where(spot), kind));
    const lolly = crate(where(facts.lolly).addScalar(-0.29), where(facts.lolly).addScalar(0.29));
    this.partitions = [this.gardenDoor(house), this.ovenDoor(house), new Control(lolly, () => { this.whirl = this.last + this.sounds.musicBox(); }, () => this.last > this.whirl), ...this.treats.map(({ control }) => control), ...this.folk.members];
    this.group.add(yard, this.clearing.group, this.fire, this.folk.group, this.crumbs.mesh, ...fluffed(house, { long: 0.035, indoors: 1 }));
  }

  gardenDoor(house) {
    const leaf = hangFrom(house.getObjectByName('door_garden'), new THREE.Vector3(...this.facts.door_garden)), { u, half, tall, swing } = DOOR, { sounds } = this;
    return new Partition({
      half: 0.62, doorway: 0.65,
      plane: (eye) => { const [a, b] = place(eye.x, eye.z); return [a - u - 0.3, b]; },
      move: (open) => { this.open = open; leaf.rotation.y = -swing * open; },
      targets: (open) => (open > 0.4 ? [crate(at(u - 1.25, half - 0.1, 0), at(u + 0.05, half + 0.45, tall))] : [crate(at(u - 0.12, -half, 0), at(u + 0.12, half, tall))]),
      shut: [footprint(u - 0.08, -half - 0.02, u + 0.08, half + 0.02)],
      ajar: [footprint(u - 1.15, half + 0.04, u - 0.05, half + 0.26)],
      onMove: () => sounds.biscuitDoor(),
      onShut: () => sounds.biscuitShut(),
    });
  }

  ovenDoor(house) {
    const leaf = hangFrom(house.getObjectByName('door_oven'), new THREE.Vector3(...this.facts.door_oven)), { u, face, half, low, high, swing } = OVEN, { sounds } = this;
    return new Partition({
      half: 9, doorway: -1, pace: 0.8,
      plane: () => [9, 9],
      move: (open) => { this.baking = open; leaf.rotation.y = swing * open; },
      targets: (open) => (open > 0.5 ? [crate(at(u - half - 0.55, face, low), at(u - half + 0.06, face + 0.9, high)), crate(at(u - half, face - 0.1, low), at(u + half, face + 0.05, high))] : [crate(at(u - half, face, low), at(u + half, face + 0.2, high))]),
      shut: [], ajar: [],
      onMove: (open) => { sounds.ovenDoor(open); if (open) this.folk.release(this.last); },
      onShut: () => { sounds.ovenShut(); this.folk.fill(); },
    });
  }

  treat(node, spot, kind) {
    const { size, crisp, tones } = TASTES[kind], [x, y, z] = size, treat = { node, eaten: null };
    treat.control = new Control(crate(spot.clone().add(new THREE.Vector3(-x / 2, 0, -z / 2)), spot.clone().add(new THREE.Vector3(x / 2, y, z / 2))), () => {
      treat.eaten = this.last;
      node.visible = false;
      this.sounds.munch(crisp);
      this.crumbs.burst(spot.clone().setY(spot.y + y / 2), tones, this.last, spot.y + 0.002);
    }, () => treat.eaten === null);
    return treat;
  }

  floor(x, z) {
    return this.clearing.floor(...place(x, z));
  }

  confine(position) {
    const [u, v] = place(position.x, position.z), [a, b] = this.clearing.confine(u, v, this.stood ?? [u, v]);
    this.stood = [a, b];
    position.x += a - u;
    position.z -= b - v;
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (u > WALL) return this.clearing.underfoot(u, v);
    return Math.abs(v) < 0.52 && u > 0.45 && u < 7.05 ? 'carpet' : 'stone';
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05), [u, v] = place(eye.x, eye.z), { sounds } = this;
    this.last = time;
    this.clearing.update(time);
    this.fire.material.uniforms.uTime.value = time;
    for (const inner of this.partitions.slice(0, 2)) inner.update(time, eye);
    this.folk.update(time, [u, v], this.open > 0.6);
    this.crumbs.update(time, delta);
    this.spin += ((time < this.whirl ? 1.7 : 0.25) - this.spin) * (1 - Math.exp(-delta * 1.5));
    this.lolly.rotation.y += this.spin * delta;
    for (const treat of this.treats) {
      if (treat.eaten === null) continue;
      const back = (time - treat.eaten - BACK_AGAIN) / 0.5;
      if (back < 0) continue;
      treat.node.visible = true;
      treat.node.scale.setScalar(Math.max(0.01, 1 - (1 - clamp(back, 0, 1)) ** 3 * Math.cos(back * 9)));
      if (back >= 1) treat.eaten = null, treat.node.scale.setScalar(1);
    }
    const waver = 1 + 0.10 * Math.sin(time * 6.1) * Math.sin(time * 2.7) + 0.06 * Math.sin(time * 13.7) * Math.sin(time * 3.9);
    warmth.uOven.value.set(1, 0.42, 0.12).multiplyScalar(GAIN.oven * waver);
    warmth.uLanterns.value.set(1, 0.80, 0.58).multiplyScalar(GAIN.lanterns * (1 + 0.012 * Math.sin(time * 5.3)));
    warmth.uSpill.value.set(1, 0.44, 0.14).multiplyScalar(GAIN.spill * waver * smoothstep(this.baking, 0.05, 0.9));
    const outside = smoothstep(u, FRONT - 0.2, WALL + 0.5);
    Object.assign(sounds.sweet, {
      airy: lerp(0.10 + 0.40 * this.open, 1, outside),
      oven: (0.35 + 0.65 * this.baking) / (1 + 0.5 * Math.hypot(u - OVEN.u, v - OVEN.face) ** 1.5),
      fountain: 1 / (1 + 0.7 * Math.hypot(u - 0.92, v + 2.28) ** 1.6),
      river: outside / (1 + 0.25 * Math.abs(u - this.clearing.river(v)) ** 1.5),
    });
  }
}
