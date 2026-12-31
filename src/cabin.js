import * as THREE from 'three';
import { blaze, sparks } from './blaze.js';
import { Blizzard, storm } from './blizzard.js';
import { candleFlames } from './candles.js';
import { hangFrom } from './geometry.js';
import { NOISE } from './glsl.js';
import { steam } from './kitchen.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.cabin.doorZ;
/** Cabin floor plan (out, across, up) to world space. */
const at = (out, across, up) => new THREE.Vector3(WALL_BACK + out, up, DOOR_Z - across);

const HEARTH = at(4.3, 3.5, 0.13);
const TREE = at(6.55, -2.42, 0);
const TREE_SIZE = { height: 2.94, radius: 1.07 };
const CHIMNEY = TREE.clone().add(new THREE.Vector3(1.1, 0.19, -0.098));
const GLOBE = at(8.0, 0.36, 0.609);
const CLOCK = at(5.06, -3.4, 1.7);
const MUGS = [[at(1.86, 3.42, 0.89), 0.075], [at(0.45, -1.56, 0.635), 0.07], [at(2.0, 1.5, 0.84), 0.07]];
const FOILS = { gold: [1, 0.56, 0.14], silver: [0.82, 0.86, 0.92], red: [0.9, 0.025, 0.03], green: [0.04, 0.5, 0.12] };
const CHAIR_RED = new THREE.Color(0.36, 0.03, 0.03);
const VAPOUR = new THREE.Color(0.36, 0.29, 0.22);
const DARK_WOOD = { vintage_cabinet: 5, vintage_grandfather_clock: 9, Rockingchair: 2, Lantern: 3.5 };
const TRAIN_SPEED = 0.26;
const HUES = { warm: [1, 0.56, 0.22], red: [1, 0.06, 0.03], green: [0.08, 0.85, 0.16], blue: [0.07, 0.22, 1], gold: [1, 0.42, 0.05], pink: [1, 0.12, 0.36] };
const vec = (v) => `vec3(${v.toArray().map((n) => n.toFixed(4)).join(', ')})`;
const between = (low, high) => low + (high - low) * Math.random();

/** What a sprig sees: its nearest bulb exactly, the rest as a wash. */
function lightFor(position, bulbs) {
  let nearest = null;
  let best = Infinity;
  const wash = [0, 0, 0];
  for (const bulb of bulbs) {
    const gap = (bulb[0] - position.x) ** 2 + (bulb[1] - position.y) ** 2 + (bulb[2] - position.z) ** 2;
    if (gap < best) [best, nearest] = [gap, bulb];
    if (gap > 0.5) continue;
    const share = 0.0032 / (gap + 0.02);
    HUES[bulb[3]].forEach((part, k) => (wash[k] += part * share));
  }
  return { nearest, wash };
}

function sprigGeometry({ needles, stems }) {
  const root = [], tip = [], corner = [];
  const vertex = (line, x, end, stem) => (root.push(...line.slice(0, 3)), tip.push(...line.slice(3)), corner.push(x, end, stem));
  for (const line of needles) (vertex(line, -1, 0, 0), vertex(line, 1, 0, 0), vertex(line, 0, 1, 0));
  for (const line of stems) for (const [x, end] of [[-1, 0], [1, 0], [0.5, 1], [-1, 0], [0.5, 1], [-0.5, 1]]) vertex(line, x, end, 1);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(root, 3));
  geometry.setAttribute('aTip', new THREE.Float32BufferAttribute(tip, 3));
  geometry.setAttribute('aCorner', new THREE.Float32BufferAttribute(corner, 3));
  return geometry;
}

/** Every needle in the room, turned to face the eye so none is ever too thin to see. */
function greenery(greens) {
  const geometry = sprigGeometry(greens);
  const { sprigs, bulbs } = greens;
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uPixel: storm.uPixel, uFire: { value: 1 } },
    vertexShader: /* glsl */ `
      attribute vec3 aTip, aCorner, aBulb, aHue, aWash; attribute vec2 aNature;
      uniform float uPixel, uFire; varying vec3 vColour;
      void main() {
        mat4 place = modelMatrix * instanceMatrix;
        vec3 root = (place * vec4(position, 1.0)).xyz, tip = (place * vec4(aTip, 1.0)).xyz;
        float size = length(place[0].xyz);
        vec3 spot = mix(root, tip, aCorner.y);
        vec3 toEye = cameraPosition - spot;
        float distance_ = length(toEye);
        toEye /= distance_;
        vec3 axis = normalize(tip - root);
        vec3 side = normalize(cross(axis, toEye) + 1e-5);
        float width = size * mix(0.0074, 0.011, aCorner.z);
        spot += side * aCorner.x * min(max(width, 0.55 * uPixel * distance_), width * 3.0);
        vec3 facing = normalize(cross(side, axis));
        vec3 up = normalize(place[1].xyz);
        vec3 normal = normalize(facing * 0.55 + up * 0.35 + vec3(0.0, 0.25, 0.0));
        vec3 toBulb = aBulb - spot;
        float gap = dot(toBulb, toBulb);
        vec3 light = aWash * aNature.x;
        light += aHue * 0.0105 / (gap + 0.0022) * (0.3 + 0.7 * max(dot(normal, toBulb / sqrt(gap)), 0.0));
        light += vec3(0.17, 0.14, 0.11) * aNature.x * (0.55 + 0.45 * normal.y);
        vec3 toFire = ${vec(HEARTH.clone().setY(0.6).setZ(HEARTH.z + 0.5))} - spot;
        light += vec3(1.0, 0.42, 0.13) * uFire * aNature.x * 0.85 / (1.2 + dot(toFire, toFire)) * (0.35 + 0.65 * max(dot(normal, normalize(toFire)), 0.0));
        float tone = fract(aNature.y + dot(position, vec3(3.7, 9.1, 5.3)));
        vec3 green = mix(vec3(0.012, 0.040, 0.024), vec3(0.034, 0.072, 0.034), tone) * mix(0.75, 1.35, aCorner.y);
        vColour = mix(green, vec3(0.13, 0.075, 0.035), aCorner.z) * light;
        gl_Position = projectionMatrix * viewMatrix * vec4(spot, 1.0);
      }`,
    fragmentShader: 'varying vec3 vColour; void main() { gl_FragColor = vec4(vColour, 1.0); }',
  });
  const mesh = new THREE.InstancedMesh(geometry, material, sprigs.length);
  const place = new THREE.Matrix4(), position = new THREE.Vector3();
  const parts = { aBulb: new Float32Array(sprigs.length * 3), aHue: new Float32Array(sprigs.length * 3), aWash: new Float32Array(sprigs.length * 3), aNature: new Float32Array(sprigs.length * 2) };
  sprigs.forEach((row, k) => {
    mesh.setMatrixAt(k, place.set(...row, 0, 0, 0, 1));
    position.set(row[0] * 0.5 + row[3], row[4] * 0.5 + row[7], row[8] * 0.5 + row[11]);
    const { nearest, wash } = lightFor(position, bulbs);
    parts.aBulb.set(nearest.slice(0, 3), k * 3);
    parts.aHue.set(HUES[nearest[3]], k * 3);
    parts.aWash.set(wash, k * 3);
    const fromTrunk = Math.hypot(position.x - TREE.x, position.z - TREE.z);
    const reach = TREE_SIZE.radius * Math.max(1 - position.y / TREE_SIZE.height, 0.03);
    const inTree = fromTrunk < TREE_SIZE.radius + 0.2 && position.y < TREE_SIZE.height + 0.2;
    parts.aNature.set([inTree ? THREE.MathUtils.clamp((fromTrunk / reach) ** 1.6, 0.1, 1) : 0.85, Math.random()], k * 2);
  });
  for (const [name, values] of Object.entries(parts)) geometry.setAttribute(name, new THREE.InstancedBufferAttribute(values, values.length / sprigs.length));
  mesh.frustumCulled = false;
  return mesh;
}

/** Foil fringe: every strand is its own little mirror, so it glitters as the eye moves. */
function tinsel({ strands, tinsel: tufts, bulbs }) {
  const root = [], tip = [], corner = [];
  strands.forEach((line, k) => {
    for (const [x, end] of [[-1, 0], [1, 0], [1, 1], [-1, 0], [1, 1], [-1, 1]]) (root.push(...line.slice(0, 3)), tip.push(...line.slice(3)), corner.push(x, end, k));
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(root, 3));
  geometry.setAttribute('aTip', new THREE.Float32BufferAttribute(tip, 3));
  geometry.setAttribute('aCorner', new THREE.Float32BufferAttribute(corner, 3));
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uPixel: storm.uPixel, uFire: { value: 1 }, uTime: { value: 0 } },
    vertexShader: /* glsl */ `
      attribute vec3 aTip, aCorner, aFoil, aWash; attribute float aSeed;
      uniform float uPixel, uFire, uTime; varying vec3 vColour;
      void main() {
        mat4 place = modelMatrix * instanceMatrix;
        float size = length(place[0].xyz);
        float seed = fract(aSeed + aCorner.z * 0.618);
        vec3 root = (place * vec4(position, 1.0)).xyz, tip = (place * vec4(aTip, 1.0)).xyz;
        tip += size * vec3(0.06 * sin(uTime * 0.8 + seed * 40.0), -0.22, 0.06 * cos(uTime * 0.7 + seed * 50.0));
        vec3 spot = mix(root, tip, aCorner.y);
        vec3 toEye = cameraPosition - spot;
        float distance_ = length(toEye);
        toEye /= distance_;
        vec3 axis = normalize(tip - root), side = normalize(cross(axis, toEye) + 1e-5);
        spot += side * aCorner.x * max(size * 0.028, 0.5 * uPixel * distance_);
        float roll = seed * 6.2832 + aCorner.y * 1.9;
        vec3 across = normalize(cross(axis, vec3(0.31, 0.92, 0.22)));
        vec3 normal = across * cos(roll) + cross(axis, across) * sin(roll);
        vec3 mirror = reflect(-toEye, normal);
        vec3 toFire = normalize(${vec(HEARTH.clone().setY(0.6).setZ(HEARTH.z + 0.5))} - spot);
        float lamps = pow(0.5 + 0.5 * sin(dot(mirror, vec3(9.0, 13.0, 11.0)) + seed * 20.0), 14.0);
        vec3 light = vec3(0.20, 0.155, 0.11) * (0.45 + 0.75 * abs(mirror.y)) + aWash / (1.0 + 2.5 * max(aWash.r, max(aWash.g, aWash.b))) * 0.6;
        light += vec3(1.0, 0.72, 0.42) * lamps * 1.25;
        light += vec3(1.0, 0.45, 0.15) * uFire * 1.6 * pow(max(dot(mirror, toFire), 0.0), 6.0);
        vColour = aFoil * light + vec3(1.0, 0.8, 0.55) * pow(lamps, 5.0) * 0.5;
        gl_Position = projectionMatrix * viewMatrix * vec4(spot, 1.0);
      }`,
    fragmentShader: 'varying vec3 vColour; void main() { gl_FragColor = vec4(vColour, 1.0); }',
  });
  const mesh = new THREE.InstancedMesh(geometry, material, tufts.length);
  const parts = { aFoil: [], aWash: [], aSeed: [] };
  const place = new THREE.Matrix4(), position = new THREE.Vector3();
  tufts.forEach((row, k) => {
    mesh.setMatrixAt(k, place.set(...row.slice(0, 12), 0, 0, 0, 1));
    parts.aFoil.push(...FOILS[row[12]]);
    parts.aWash.push(...lightFor(position.setFromMatrixPosition(place), bulbs).wash);
    parts.aSeed.push(Math.random());
  });
  for (const [name, values] of Object.entries(parts)) geometry.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(values), values.length / tufts.length));
  mesh.frustumCulled = false;
  return mesh;
}

/** The storm in miniature. */
function globeSnow(count) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uTime: { value: 0 }, uPixel: storm.uPixel },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime, uPixel;
      void main() {
        float fall = fract(aSeed.x - uTime * (0.03 + 0.04 * aSeed.w));
        float y = mix(-0.034, 0.064, fall), turn = aSeed.y * 6.283 + uTime * (0.25 + 0.3 * aSeed.z);
        float reach = sqrt(max(0.0676 * 0.0676 - y * y, 0.0)) * sqrt(aSeed.z);
        vec4 view = viewMatrix * vec4(${vec(GLOBE)} + vec3(cos(turn) * reach, y, sin(turn) * reach), 1.0);
        gl_PointSize = max(0.0017 / (uPixel * -view.z), 1.0);
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: 'void main() { gl_FragColor = vec4(vec3(0.62, 0.55, 0.47), smoothstep(0.5, 0.2, length(gl_PointCoord - 0.5))); }',
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 4;
  return points;
}

/** Charred wood with fire still working in its cracks. */
function smoulder(material, time, strength) {
  material.emissive.setRGB(1, 1, 1);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = time;
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSpot;').replace('#include <project_vertex>', '#include <project_vertex>\nvSpot = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vSpot; uniform float uTime;\n${NOISE}`).replace(
      '#include <emissivemap_fragment>',
      /* glsl */ `
        float cracks = pow(1.0 - abs(noise3(vSpot * vec3(26.0, 48.0, 48.0)) * 2.0 - 1.0), 5.0);
        float breath = 0.55 + 0.45 * noise3(vec3(vSpot.xz * 7.0, uTime * 0.7));
        float heat = (cracks + 0.35 * smoothstep(0.45, 0.8, noise3(vSpot * 17.0))) * breath * smoothstep(0.55, 0.14, vSpot.y);
        totalEmissiveRadiance = mix(vec3(1.0, 0.10, 0.008), vec3(1.0, 0.42, 0.08), heat) * heat * ${strength.toFixed(1)};`,
    );
  };
  material.customProgramCacheKey = () => `smoulder-${strength}`;
}

/** Christmas Eve indoors, and the blizzard kept outside. */
export class Cabin {
  constructor({ house, greens, facts, textures, layers, interior, onTick, onVisit }) {
    this.group = new THREE.Group();
    this.interior = interior;
    this.onTick = onTick;
    this.hearthGain = interior.uniforms.uWindow.value;
    this.blizzard = new Blizzard({ textures, layers, onVisit });
    this.greenery = greenery(greens);
    this.tinsel = tinsel(greens);
    this.clock = { value: 0 };
    this.timed = [blaze({ at: HEARTH }), sparks({ at: HEARTH, count: 70, pixel: storm.uPixel }), candleFlames(facts.flames), globeSnow(130), this.tinsel, ...MUGS.map(([spot, size]) => steam(spot, size, VAPOUR))];
    this.train = hangFrom(house.getObjectByName('train'), TREE);
    const puff = steam(new THREE.Vector3(), 0.11, VAPOUR);
    this.train.add(puff);
    puff.position.copy(CHIMNEY).sub(TREE);
    this.timed.push(puff);
    this.group.add(this.blizzard.group, this.greenery, ...this.timed.filter((part) => part !== puff));
    this.bulbs = new Map();
    house.traverse(({ material }) => {
      if (!material) return;
      if (material.name.startsWith('fairy_')) this.bulbs.set(material, material.emissiveIntensity);
      const lift = Object.entries(DARK_WOOD).find(([name]) => material.name.startsWith(name));
      if (lift && material.name.includes('glass')) Object.assign(material, { transparent: true, opacity: 0.1, metalness: 0, depthWrite: false });
      else if (lift) material.color.setScalar(lift[1]);
      if (material.name.startsWith('painted_wooden_chair')) material.color.copy(CHAIR_RED);
      if (material.name === 'charredlog') smoulder(material, this.clock, 1.8);
      if (material.name === 'ember') smoulder(material, this.clock, 3);
    });
    this.last = null;
    this.second = -1;
  }

  resize(height, fov) {
    this.blizzard.resize(height, fov);
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : THREE.MathUtils.clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.clock.value = time;
    for (const { material } of this.timed) material.uniforms.uTime.value = time;
    this.blizzard.update(time, delta);
    const flicker = 1 + 0.085 * Math.sin(time * 7.3) * Math.sin(time * 3.1) + 0.06 * Math.sin(time * 12.7 + 1) * Math.sin(time * 1.9) + 0.05 * Math.sin(time * 4.4);
    this.interior.uniforms.uWindow.value = this.hearthGain * flicker;
    this.greenery.material.uniforms.uFire.value = flicker;
    this.tinsel.material.uniforms.uFire.value = flicker;
    this.train.rotation.y += (TRAIN_SPEED / 1.1) * delta;
    let k = 0;
    for (const [material, power] of this.bulbs) material.emissiveIntensity = power * (material.name === 'fairy_warm' ? 1 : 0.7 + 0.3 * Math.sin(time * 0.9 + 1.9 * k++));
    const second = Math.floor(time);
    if (second !== this.second) {
      this.second = second;
      this.onTick(1 / (1 + 0.6 * eye.distanceToSquared(CLOCK)), second % 2);
    }
  }
}
