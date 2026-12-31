import * as THREE from 'three';
import { blaze, sparks } from './blaze.js';
import { candleFlames } from './candles.js';
import { at, place } from './discolight.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Paris, evening } from './paris.js';
import { Partition } from './partition.js';

const { clamp, smoothstep } = THREE.MathUtils;
const REACH = 2.7, SWING = 1.42, GRAVITY = 9.8, FLOOR = 0.03;
const SHOW = { first: 7, long: 26, rest: 75 };
const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };
const crate = (a, b) => new THREE.Box3().setFromPoints([a, b]);
const about = (spot, wide, tall) => crate(spot.clone().sub(new THREE.Vector3(wide, tall, wide)), spot.clone().add(new THREE.Vector3(wide, tall, wide)));

const glow = { uGrate: { value: new THREE.Vector3() }, uLustre: { value: new THREE.Vector3() }, uShades: { value: new THREE.Vector3() }, uDusk: { value: new THREE.Vector3(1, 1, 1) } };
/** Gives the fire, the chandelier and the little lamps their colours back, each from its own channel. */
export const soiree = {
  uniforms: glow,
  code: 'uniform vec3 uGrate, uLustre, uShades, uDusk;',
  light: 'lampLight = max(lampLight, 0.0); lampLight = lampLight.r * uGrate + lampLight.g * uLustre + lampLight.b * uShades; windowLight = max(windowLight, 0.0) * uDusk; windowLight /= 1.0 + 1.5 * dot(windowLight, vec3(0.3, 0.6, 0.1));',
};
const GAIN = { grate: 1.5, lustre: 1.7, shades: 1.6 };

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

/** Foam out of the neck of a bottle. */
function foam(mouth, axis, pixel) {
  const count = 260, geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uAge: { value: -1 }, uPixel: pixel, uMouth: { value: mouth }, uAxis: { value: axis } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uAge, uPixel; uniform vec3 uMouth, uAxis; varying float vShown;
      void main() {
        float age = uAge - aSeed.x * 0.9, fast = (1.1 + 1.9 * aSeed.y) * (1.0 - 0.55 * aSeed.x), turn = aSeed.z * 6.2832;
        vec3 p = uMouth + (uAxis * fast + vec3(cos(turn), 0.0, sin(turn)) * 0.45 * aSeed.w) * age - vec3(0.0, 4.9 * age * age, 0.0);
        vShown = step(0.0, age) * smoothstep(0.75, 0.35, age);
        vec4 view = viewMatrix * vec4(p, 1.0);
        gl_PointSize = vShown * clamp((0.003 + 0.007 * aSeed.w) / (uPixel * -view.z), 1.0, 24.0); gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: 'varying float vShown; void main() { float d = length(gl_PointCoord - 0.5) * 2.0; if (d > 1.0 || vShown < 0.01) discard; gl_FragColor = vec4(vec3(1.0, 0.90, 0.70) * (0.45 + 0.5 * (1.0 - gl_PointCoord.y)), vShown * smoothstep(1.0, 0.5, d) * 0.85); }',
  }));
  points.frustumCulled = false, points.visible = false, (points.renderOrder = 9);
  return points;
}

/** An evening under the roofs of Paris. */
export class France {
  constructor({ suite, street, files, interiors, sounds }) {
    const { facts } = files, where = (p) => new THREE.Vector3(...p);
    Object.assign(this, { facts, sounds, group: new THREE.Group(), last: null, open: 0, lustre: 1, wanted: 1, show: null, next: null, popped: null, pixel: { value: 0.001 } });
    this.view = new Paris({ files, street, interior: interiors.rue, rail: [facts.balcony[1] - 0.005, 1.035] });
    this.outdoors = this.view.group;
    this.hearth = where(facts.hearth);
    this.fire = blaze({ at: this.hearth, scale: 0.74, front: -1 });
    this.candles = candleFlames(facts.flames, 0.030);
    const lustre = where(facts.chandelier);
    this.bulbs = candleFlames(Array.from({ length: 8 }, (_, k) => [lustre.x + 0.444 * Math.cos((k * Math.PI) / 4), 3.180, lustre.z + 0.444 * Math.sin((k * Math.PI) / 4)]), 0.055);
    this.timed = [this.fire, sparks({ at: this.hearth, count: 40, pixel: this.pixel, scale: 0.7 }), this.candles, this.bulbs];
    this.burning = new Set(meshesOf(suite).map(({ material }) => material).filter(({ name }) => name.startsWith('chandelier')));
    for (const material of this.burning) {
      const crystal = material.name.endsWith('Transp');
      material.emissive.set(crystal ? '#ffd9a0' : '#ffb765'), (material.emissiveMap = material.map), (material.userData.full = crystal ? 1.5 : 0.14);
    }
    this.mouth = where(facts.cork), this.axis = where(facts.axis);
    this.cork = hangFrom(suite.getObjectByName('cork'), this.mouth), this.seat = this.cork.position.clone();
    this.froth = foam(this.mouth, this.axis, this.pixel);
    this.partitions = [this.windows(suite), new Control(about(this.mouth.clone().setY(this.mouth.y - 0.12), 0.13, 0.2), () => this.pop()), new Control(about(where(facts.gramophone), 0.34, 0.42), () => sounds.gramophone()), new Control(about(lustre, 0.6, 0.55), () => { this.wanted = this.wanted ? 0 : 1; sounds.lustre(); })];
    this.group.add(street, this.outdoors, ...this.timed, this.froth);
  }

  windows(suite) {
    const { leaves, door: [inner, , outer, half] } = this.facts, u = leaves[0][0] - 1.35, { sounds } = this;
    const pivots = ['window_right', 'window_left'].map((name, k) => hangFrom(suite.getObjectByName(name), new THREE.Vector3(...leaves[k])));
    const shut = crate(at(u - 0.08, -half, 0), at(u + 0.08, half, 2.5)), swung = [-1, 1].map((s) => crate(at(u - 0.72, s * half - 0.1, 0), at(u, s * half + 0.1, 2.5)));
    return new Partition({
      half, doorway: 0.6, pace: 0.7,
      plane: (eye) => { const [a, b] = place(eye.x, eye.z); return [a - u + 0.35, b]; },
      move: (open) => { this.open = open; pivots.forEach((pivot, k) => (pivot.rotation.y = (k ? -1 : 1) * SWING * open)); },
      targets: (open) => (open > 0.5 ? swung : [shut]),
      shut: [footprint(u - 0.1, -half, Math.min(u + 0.1, outer), half)],
      ajar: [-1, 1].map((s) => footprint(inner - 0.42, s * (half - 0.06) - 0.03, u, s * (half - 0.06) + 0.03)),
      onMove: (open) => sounds.casement(open),
      onShut: () => sounds.casementShut(),
    });
  }

  /** The cork goes over somebody's shoulder, and the tower takes it for a signal. The next bottle comes when that is over. */
  pop() {
    if (this.popped !== null) return;
    const side = this.axis.clone().setY(0).normalize();
    this.popped = { began: this.last, at: this.mouth.clone(), way: this.axis.clone().multiplyScalar(5.6).addScaledVector(side, 0.6).add(new THREE.Vector3(0.5, 0, -0.9)), spin: 19 };
    this.froth.visible = true;
    this.sounds.cork();
    if (this.show === null) this.next = this.last + 0.7;
  }

  fly(time, delta) {
    if (this.popped === null) return;
    const { popped, cork } = this, age = time - popped.began;
    this.froth.material.uniforms.uAge.value = age;
    if (age > 2) this.froth.visible = false;
    popped.way.y -= GRAVITY * delta, popped.at.addScaledVector(popped.way, delta);
    if (popped.at.y > 3.9) popped.at.y = 3.9, (popped.way.y *= -0.4);
    if (popped.at.y < FLOOR) {
      if (popped.way.y < -0.4) this.sounds.tap(Math.min(-popped.way.y / 6, 1));
      popped.at.y = FLOOR, (popped.way.y *= -0.42), (popped.way.x *= 0.6), (popped.way.z *= 0.6), (popped.spin *= 0.5);
    }
    if (popped.spin > 0.4) cork.rotation.x += popped.spin * delta, (cork.rotation.z += 0.6 * popped.spin * delta);
    cork.position.copy(cork.parent.worldToLocal(spot.copy(popped.at)));
    if (age > SHOW.long + 8) (this.popped = null), cork.position.copy(this.seat), cork.rotation.set(0, 0, 0);
  }

  resize(height, fov) {
    this.pixel.value = (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2))) / height;
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (u > 7.7) return 'stone';
    if (Math.abs(u - 4.35) < 1.75 && Math.abs(v + 2.75) < 1.25) return 'carpet';
    return u < 2.05 && v > 2.4 ? 'stone' : 'boards';
  }

  /** The tower glitters soon after somebody arrives, then every so often. */
  glitter(time) {
    this.next ??= time + SHOW.first;
    if (this.show === null && time > this.next) this.show = time;
    if (this.show === null) return 0;
    const run = time - this.show;
    if (run > SHOW.long) Object.assign(this, { show: null, next: time + SHOW.rest });
    return smoothstep(run, 0, 0.8) * (1 - smoothstep(run, SHOW.long - 1.2, SHOW.long));
  }

  update(time, eye) {
    const delta = this.last === null ? 0.02 : clamp(time - this.last, 0, 0.05), [u, v] = place(eye.x, eye.z), { sounds } = this;
    if (this.last !== null && Math.abs(time - this.last) > 1) Object.assign(this, { show: null, next: time + SHOW.first });
    this.last = time;
    for (const mesh of this.timed) mesh.material.uniforms.uTime.value = time;
    for (const inner of this.partitions) inner.update?.(time, eye);
    this.view.update(time, eye), this.fly(time, delta);
    const glitter = (evening.uGlitter.value = this.glitter(time)), waver = 1 + 0.13 * (Math.sin(time * 5.1) * Math.sin(time * 2.3) + 0.6 * Math.sin(time * 11.3) * Math.sin(time * 1.7));
    this.lustre += clamp(this.wanted - this.lustre, -delta / 0.9, delta / 0.9);
    for (const material of this.burning) material.emissiveIntensity = material.userData.full * this.lustre;
    this.bulbs.material.uniforms.uAlight.value = this.lustre;
    glow.uGrate.value.set(1, 0.47, 0.17).multiplyScalar(GAIN.grate * waver);
    glow.uLustre.value.set(1, 0.72, 0.43).multiplyScalar(GAIN.lustre * this.lustre);
    glow.uShades.value.set(1, 0.62, 0.32).multiplyScalar(GAIN.shades);
    glow.uDusk.value.set(1, 1, 1).addScaledVector(sparkle, glitter * (0.20 + 0.06 * Math.sin(time * 31) * Math.sin(time * 17)));
    sounds.above = Math.max(smoothstep(u, 7.2, 8.0), 0.45 * this.open, 0.08);
    sounds.passing = this.view.passing;
    sounds.atGrate = 1 / (1 + 0.4 * Math.hypot(u - 4.3, v + 5.2) ** 1.4);
    sounds.atHorn = 1 / (1 + 0.12 * Math.hypot(u - 0.5, v + 4.35) ** 1.6);
  }
}
const spot = new THREE.Vector3(), sparkle = new THREE.Vector3(1, 0.85, 0.6);
