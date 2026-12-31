import * as THREE from 'three';
import { DOOR_AT, party } from './discolight.js';

const WATER = -118, SHORE = 430, PALE = 0.5;
export const BANDS = 8;

/** What the towers are listening to. */
export const town = { uBands: { value: new Float32Array(BANDS) }, uTownTime: { value: 0 }, uMoonTurn: { value: 0 }, uGlee: { value: 1 } };
/** The way to the moon, which here is a mirror ball. */
const MOON = new THREE.Vector3(0.95, 0.205, 0.2).normalize();

/** The room is lit for a camera that would burn the night out. */
const DIM = 0.40;

const NIGHT = /* glsl */ `
uniform float uBands[${BANDS}], uTownTime, uMoonTurn, uGlee, uBeat, uKick;
const vec3 MOON = vec3(${MOON.toArray().map((x) => x.toFixed(5)).join(', ')});
float speck(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float speck3(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
vec3 dusk(float up) {
  vec3 glow = mix(vec3(0.150, 0.040, 0.095), vec3(0.030, 0.014, 0.070), smoothstep(0.0, 0.16, up));
  return mix(glow, vec3(0.0045, 0.0045, 0.018), smoothstep(0.08, 0.62, up)) * (0.85 + 0.25 * uGlee * uKick * smoothstep(0.3, 0.0, up));
}
/** Squares of moonlight sliding over the rooftops, off a ball a mile wide. */
float moonlit(vec3 spot) {
  vec3 from = normalize(spot - MOON * 5200.0);
  vec2 cell = vec2(atan(from.z, from.x) + uMoonTurn * 0.05, asin(from.y)) * vec2(62.0, 74.0), name = floor(cell), off = abs(fract(cell) - 0.5);
  return step(0.45, speck(name)) * smoothstep(0.30, 0.22, max(off.x, off.y)) * (0.4 + 0.8 * speck(name + 3.0));
}
`;
const place = 'gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); gl_Position.z = min(gl_Position.z, 0.99999 * gl_Position.w);';
const material = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...town, uBeat: party.uBeat, uKick: party.uKick, ...options.uniforms } });

function heaven() {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), material({
    side: THREE.DoubleSide, depthWrite: false,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * mat3(modelMatrix) * position, 1.0); gl_Position = vec4(p.xy, 0.99999 * p.w, p.w); }',
    fragmentShader: /* glsl */ `
      varying vec3 vRay; ${NIGHT}
      void main() {
        vec3 ray = normalize(vRay), colour = dusk(max(ray.y, 0.0));
        vec2 grid = vec2(atan(ray.z, ray.x) * 170.0 * cos(asin(ray.y)), asin(ray.y) * 170.0), cell = floor(grid), off = fract(grid) - 0.5 - 0.6 * (vec2(speck(cell), speck(cell + 9.0)) - 0.5);
        float fine = fwidth(grid.y);
        colour += vec3(0.75, 0.82, 1.0) * step(0.965, speck(cell + 2.0)) * smoothstep(0.10 + fine, 0.0, length(off)) * smoothstep(0.10, 0.5, ray.y) * (0.5 + 0.5 * sin(uTownTime * 2.0 + 40.0 * speck(cell)));
        float near = acos(clamp(dot(ray, MOON), -1.0, 1.0)), size = 0.088;
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), MOON)), top = cross(MOON, side);
        vec2 disc = vec2(dot(ray, side), dot(ray, top)) / sin(size);
        float rr = dot(disc, disc);
        colour += vec3(0.55, 0.50, 0.75) * (0.16 * exp(-near * 13.0) + 0.05 * exp(-near * 4.0));
        if (rr < 1.0) {
          vec3 n = vec3(disc, sqrt(1.0 - rr));
          float up = asin(n.y), rows = 0.105, level = (floor(up / rows) + 0.5) * rows, around = floor(6.2831853 * cos(level) / rows), turn = (atan(n.x, n.z) + uMoonTurn * 0.16) / 6.2831853 * around;
          vec2 name = vec2(floor(up / rows), mod(floor(turn), around)), tile = vec2(fract(turn) - 0.5, fract(up / rows) - 0.5);
          float lon = (floor(turn) + 0.5) / around * 6.2831853 - uMoonTurn * 0.16;
          vec3 face = vec3(cos(level) * sin(lon), sin(level), cos(level) * cos(lon));
          float day = smoothstep(-0.25, 0.9, dot(face, normalize(vec3(-0.62, 0.45, 0.50))));
          float glint = pow(max(sin(speck(name) * 90.0 + uTownTime * (0.5 + speck(name + 5.0)) + uMoonTurn * 6.0), 0.0), 22.0), gap = smoothstep(0.50, 0.42, max(abs(tile.x), abs(tile.y)) + 0.03);
          vec3 seen = mix(vec3(0.10, 0.09, 0.17), vec3(0.95, 0.93, 1.0), day * (0.35 + 0.65 * speck(name + 1.0))) + vec3(2.6, 2.4, 2.8) * glint * (0.25 + day);
          seen += mix(vec3(0.9, 0.15, 0.5), vec3(0.2, 0.5, 1.0), speck(name + 8.0)) * 0.16 * step(0.7, speck(name + 4.0));
          colour = mix(colour, seen * mix(0.12, 1.0, gap), smoothstep(1.0, 0.985, rr));
        }
        gl_FragColor = vec4(colour * ${DIM}, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}

/** Towers as [x, z, wide, deep, from, high, seed, kind]; kinds above PALE dance. */
function skyline() {
  let seed = 77;
  const dice = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646, rows = [];
  const tower = (x, z, w, d, high, kind) => {
    const s = dice();
    rows.push([x, z, w, d, 0, high, s, kind]);
    if (high > 90 && dice() < 0.65) {
      const step = high * (1.10 + 0.16 * dice());
      rows.push([x, z, w * 0.68, d * 0.68, high, step, s, kind]);
      if (dice() < 0.5) rows.push([x, z, w * 0.36, d * 0.36, step, step * 1.12, s, kind]), rows.push([x, z, 1.6, 1.6, step * 1.12, step * 1.34, s, 2]);
    } else if (high > 70) rows.push([x + w * 0.2, z, w * 0.25, d * 0.25, high, high + 7, s, 2]);
  };
  for (let k = 0; k < 1500; k++) {
    const x = SHORE + 26 + 2300 * dice() ** 1.7, z = (dice() * 2 - 1) * (900 + x * 0.9), downtown = Math.exp(-(((z + 330) / 330) ** 2)) + 0.85 * Math.exp(-(((z - 560) / 260) ** 2)), depth = Math.exp(-(((x - 900) / 620) ** 2));
    tower(x, z, 22 + 34 * dice(), 22 + 34 * dice(), 14 + 46 * dice() + 250 * downtown * depth * dice() ** 1.6, dice());
  }
  for (const [x, z, w, high] of [[640, -250, 58, 330], [780, -420, 64, 372], [700, 480, 54, 290], [980, -90, 70, 300], [560, -14, 46, 196], [620, -640, 50, 232], [860, 700, 60, 262]]) tower(x, z, w, w * 0.9, high, 0.92);
  for (const [x, z, w, high] of [[120, -210, 40, 96], [90, -330, 34, 128], [150, 236, 44, 104], [96, 350, 36, 142], [210, -420, 40, 88], [230, 420, 44, 100]]) tower(x, z, w, w, high, dice() * PALE);
  for (const side of [-1, 1]) for (let row = 0; row < 15; row++) for (let k = 0; k < 7; k++) {
    if (dice() < 0.16) continue;
    const wide = 20 + 9 * dice();
    rows.push([244 - 38 * k, side * (206 + 46 * row), wide, 24 + 12 * dice(), 0, 7 + 24 * dice() ** 2 + 0.03 * row * row * dice() * 9, dice(), dice() * PALE]);
  }
  return rows;
}

function towers() {
  const rows = skyline(), geometry = new THREE.InstancedBufferGeometry(), box = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
  geometry.index = box.index;
  geometry.setAttribute('position', box.attributes.position), geometry.setAttribute('normal', box.attributes.normal);
  geometry.setAttribute('aStand', new THREE.InstancedBufferAttribute(new Float32Array(rows.flatMap((r) => r.slice(0, 4))), 4));
  geometry.setAttribute('aBuilt', new THREE.InstancedBufferAttribute(new Float32Array(rows.flatMap((r) => r.slice(4, 8))), 4));
  const mesh = new THREE.Mesh(geometry, material({
    vertexShader: /* glsl */ `
      attribute vec4 aStand, aBuilt; varying vec3 vWorld, vSpot, vFace; varying vec4 vBuilt; varying float vWide;
      void main() {
        vSpot = vec3(aStand.x + position.x * aStand.z, mix(aBuilt.x, aBuilt.y, position.y), aStand.y + position.z * aStand.w);
        vFace = normal; vBuilt = aBuilt; vWide = abs(normal.x) > 0.5 ? aStand.w : aStand.z;
        vWorld = (modelMatrix * vec4(vSpot.x, vSpot.y + ${WATER.toFixed(1)} + 3.0, vSpot.z, 1.0)).xyz; ${place}
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vSpot, vFace; varying vec4 vBuilt; varying float vWide; ${NIGHT}
      void main() {
        float seed = vBuilt.z, kind = vBuilt.w, high = vSpot.y, far = length(vWorld - cameraPosition);
        vec3 colour = vec3(0.013, 0.012, 0.022) * (0.6 + 0.8 * seed) + vec3(0.13, 0.055, 0.030) * exp(-high / 16.0);
        if (kind > 1.5) colour = vec3(0.02) + vec3(2.2, 0.06, 0.03) * smoothstep(0.90, 0.97, (high - vBuilt.x) / (vBuilt.y - vBuilt.x)) * (0.35 + 0.65 * step(0.5, fract(uTownTime * 0.45 + seed)));
        else if (abs(vFace.y) < 0.5) {
          float along = abs(vFace.x) > 0.5 ? vSpot.z : vSpot.x, bay = mix(2.4, 4.2, fract(seed * 7.0)), storey = mix(3.3, 4.0, fract(seed * 13.0));
          vec2 grid = vec2(along / bay, high / storey), cell = floor(grid), blur = clamp(fwidth(grid), 0.0, 1.0), off = abs(fract(grid) - 0.5);
          vec2 pane = mix(smoothstep(vec2(0.36, 0.34) + blur * 0.6, vec2(0.36, 0.34) - blur * 0.6, off), vec2(0.72, 0.68), smoothstep(0.35, 0.9, blur));
          float shaded = pane.x * pane.y, name = speck3(vec3(cell, floor(seed * 999.0) + vFace.x * 3.0 + vFace.z));
          float lively = 0.16 + 0.42 * fract(seed * 23.0), floors = step(0.88, speck(vec2(cell.y, seed * 77.0)));
          float lit = max(step(name, lively), floors * step(name, 0.85)), fine = smoothstep(0.55, 1.4, max(blur.x, blur.y));
          lit = mix(lit * (0.35 + 1.1 * speck3(vec3(cell, seed + 4.0))), lively * 0.75, fine);
          vec3 warm = mix(vec3(1.0, 0.56, 0.24), mix(vec3(1.0, 0.80, 0.55), vec3(0.62, 0.80, 1.0), step(0.72, fract(seed * 31.0))), speck3(vec3(cell, 9.0)));
          colour += warm * lit * shaded * 0.72;
          if (kind > ${PALE + 0.24}) {
            float column = floor((along / vWide + 0.5 + seed * 5.0) * 6.0), level = uBands[int(mod(column, float(${BANDS})))], tall = high / 240.0 / (0.55 + 0.5 * fract(seed * 3.0));
            float on = smoothstep(0.03, -0.02, tall - level) * uGlee;
            vec3 hue = mix(mix(vec3(0.10, 0.55, 1.0), vec3(1.0, 0.08, 0.55), smoothstep(0.10, 0.45, tall)), vec3(1.0, 0.62, 0.10), smoothstep(0.45, 0.85, tall));
            colour = mix(colour, hue * shaded * 1.7 + colour * 0.3, on * step(0.18, speck(cell)));
          }
          float crown = smoothstep(9.0, 0.0, vBuilt.y - high) * step(0.60, fract(seed * 17.0)) * step(60.0, vBuilt.y);
          colour += mix(vec3(1.0, 0.20, 0.45), mix(vec3(0.2, 0.6, 1.0), vec3(1.0, 0.7, 0.3), step(0.6, fract(seed * 41.0))), step(0.4, fract(seed * 29.0))) * crown * 0.55 * (0.6 + 0.4 * uGlee * uKick);
        }
        colour += vec3(0.42, 0.42, 0.60) * moonlit(vWorld) * max(dot(vFace, MOON), 0.12) * 0.9;
        gl_FragColor = vec4(mix(dusk(0.02) * 0.9, colour, exp(-far / 2700.0)) * ${DIM}, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** The road along the far bank, and the ground behind it. */
function bank() {
  const group = new THREE.Group(), road = new THREE.Mesh(new THREE.PlaneGeometry(5200, 7).rotateY(-Math.PI / 2).translate(SHORE, WATER + 3.5, 0), material({
    side: THREE.DoubleSide,
    vertexShader: `varying vec3 vWorld, vSpot; void main() { vSpot = position; vWorld = (modelMatrix * vec4(position, 1.0)).xyz; ${place} }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vSpot; ${NIGHT}
      void main() {
        float high = vSpot.y - ${WATER.toFixed(1)}; vec3 colour = vec3(0.020, 0.014, 0.018);
        for (int k = 0; k < 2; k++) {
          float way = k == 0 ? 1.0 : -1.0, run = vSpot.z / 15.0 + way * uTownTime * 1.15, cell = floor(run), off = fract(run) - 0.5;
          colour += (k == 0 ? vec3(2.6, 2.2, 1.6) : vec3(2.2, 0.10, 0.05)) * step(0.42, speck(vec2(cell, float(k)))) * smoothstep(0.14, 0.02, abs(off)) * smoothstep(1.2, 0.4, abs(high - 4.4 - 1.4 * float(k)));
        }
        float lamp = abs(fract(vSpot.z / 34.0) - 0.5) * 34.0;
        colour += vec3(1.0, 0.52, 0.18) * (1.8 * smoothstep(1.3, 0.3, length(vec2(lamp, high - 6.4))) + 0.16 * exp(-lamp * 0.14) * smoothstep(7.0, 2.0, high));
        gl_FragColor = vec4(mix(dusk(0.02) * 0.9, colour, exp(-length(vWorld - cameraPosition) / 2700.0)) * ${DIM}, 1.0);
      }`,
  })), ground = new THREE.Mesh(new THREE.PlaneGeometry(3600, 9000).rotateX(-Math.PI / 2).translate(SHORE + 1800, WATER + 3, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.030, 0.014, 0.012).multiplyScalar(DIM) }));
  const quay = material({
    vertexShader: `varying vec3 vWorld, vSpot; void main() { vSpot = (modelMatrix * vec4(position, 1.0)).xyz; vWorld = vSpot; ${place} }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vSpot; ${NIGHT}
      void main() {
        vec2 street = abs(fract(vec2((vSpot.x - 225.0) / 38.0, (abs(vSpot.z - ${DOOR_AT.z.toFixed(1)}) - 229.0) / 46.0) + 0.5) - 0.5) * vec2(38.0, 46.0);
        float lamp = min(length(vec2(street.x, abs(fract(vSpot.z / 23.0) - 0.5) * 23.0)), length(vec2(street.y, abs(fract(vSpot.x / 19.0) - 0.5) * 19.0)));
        gl_FragColor = vec4((vec3(0.016, 0.010, 0.012) + vec3(1.0, 0.50, 0.17) * (0.10 * exp(-lamp * 0.22) + 1.6 * smoothstep(0.9, 0.4, lamp))) * ${DIM}, 1.0);
      }`,
  });
  for (const [z, x] of [[-1330, 262], [1330, 270]]) {
    const pier = new THREE.Mesh(new THREE.BoxGeometry(700, 5, 2300), quay);
    pier.position.set(x - 350, WATER, z);
    group.add(pier);
  }
  group.add(road, ground);
  return group;
}

/** A suspension bridge strung with bulbs. */
function bridge() {
  const from = new THREE.Vector3(40, WATER + 34, 640), to = new THREE.Vector3(SHORE + 60, WATER + 34, 330), along = to.clone().sub(from), spots = [], masts = [0.22, 0.78], tall = 74;
  const add = (t, up, size, colour) => spots.push([from.x + along.x * t, from.y + up, from.z + along.z * t, size, ...colour]);
  const hang = (t) => (t < masts[0] ? tall * (t / masts[0]) ** 1.6 : t > masts[1] ? tall * ((1 - t) / (1 - masts[1])) ** 1.6 : 6 + (tall - 6) * ((t - 0.5) / (masts[1] - 0.5)) ** 2);
  for (let k = 0; k <= 150; k++) add(k / 150, hang(k / 150), 1.5, [1.7, 1.25, 0.75]);
  for (let k = 0; k <= 90; k++) add(k / 90, 0, 1.0, [1.5, 0.62, 0.20]);
  for (const t of masts) for (let k = 0; k < 16; k++) add(t, -20 + (tall + 22) * (k / 15), 1.6, [0.55, 0.40, 1.4]);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(spots.flatMap((s) => s.slice(0, 3)), 3)), geometry.setAttribute('aSize', new THREE.Float32BufferAttribute(spots.map((s) => s[3]), 1)), geometry.setAttribute('aHue', new THREE.Float32BufferAttribute(spots.flatMap((s) => s.slice(4)), 3));
  const points = new THREE.Points(geometry, material({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTall: { value: 900 } },
    vertexShader: `attribute float aSize; attribute vec3 aHue; uniform float uTall; varying vec3 vHue, vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; ${place} float size = aSize * uTall / gl_Position.w; gl_PointSize = max(size, 1.6); vHue = aHue * min(size / 1.6, 1.0); }`,
    fragmentShader: 'varying vec3 vHue; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; gl_FragColor = vec4(vHue * smoothstep(1.0, 0.2, r), 1.0); }',
  }));
  points.frustumCulled = false;
  return points;
}

/** Searchlights that keep time. */
function searchlights() {
  const group = new THREE.Group(), geometry = new THREE.CylinderGeometry(58, 3, 1500, 20, 1, true).translate(0, 750, 0);
  for (const [k, x, z] of [[0, 640, -520], [1, 900, -150], [2, 760, 300], [3, 1150, 760]]) {
    const beam = new THREE.Mesh(geometry, material({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: `varying float vFar, vEdge; varying vec3 vWorld; void main() { vFar = position.y / 1500.0; vWorld = (modelMatrix * vec4(position, 1.0)).xyz; vEdge = abs(dot(normalize(mat3(modelMatrix) * normal), normalize(cameraPosition - vWorld))); ${place} }`,
      fragmentShader: `varying float vFar, vEdge; varying vec3 vWorld; ${NIGHT} void main() { gl_FragColor = vec4(vec3(0.55, 0.50, 0.85) * 0.085 * uGlee * pow(1.0 - vFar, 1.6) * vEdge * vEdge * ${DIM}, 1.0); }`,
    }));
    beam.position.set(x, WATER + 60, z);
    beam.frustumCulled = false;
    beam.userData.sway = (time) => beam.rotation.set(0.55 * Math.sin(time * 0.21 + k * 1.9), 0, 0.42 * Math.sin(time * 0.17 + k * 2.6) + 0.1);
    group.add(beam);
  }
  return group;
}

/** The river, holding the whole picture upside down and shaking it. */
function river(target) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(SHORE + 260, 9000, 1, 1).rotateX(-Math.PI / 2).translate((SHORE - 260) / 2, WATER, 0), material({
    uniforms: { uPicture: { value: target.texture }, uDirect: { value: 1 }, uScreen: { value: new THREE.Vector2(1, 1) } },
    vertexShader: `varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; ${place} }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform sampler2D uPicture; uniform vec2 uScreen; uniform float uDirect; ${NIGHT}
      float swell(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        vec3 away = vWorld - cameraPosition; float far = length(away), steep = abs(away.y) / far;
        vec2 seen = gl_FragCoord.xy / uScreen, p = vWorld.xz; vec3 sum = vec3(0.0);
        float a = swell(p * vec2(0.16, 0.05) + uTownTime * vec2(0.55, 0.2)) - 0.5, b = swell(p * vec2(0.42, 0.13) - uTownTime * vec2(0.9, -0.3)) - 0.5;
        float calm = clamp(180.0 / far, 0.25, 1.0);
        for (int k = 0; k < 7; k++) sum += 1.75 * texture2D(uPicture, clamp(seen + vec2(0.006 * b * calm, (0.040 * a + 0.022 * b) * calm + (float(k) - 3.0) * 0.0085), 0.002, 0.998)).rgb;
        sum = mix(vec3(0.42, 0.20, 0.26) * (0.4 + 1.2 * swell(p * vec2(0.012, 0.05))), sum, uDirect);
        float mirror = 0.04 + 0.96 * pow(1.0 - steep, 3.2);
        gl_FragColor = vec4(mix(vec3(0.004, 0.005, 0.013), sum / 7.0, mirror * 0.92), 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** The city across the water, and what the water makes of it. */
export class NightCity {
  constructor() {
    this.group = new THREE.Group();
    this.shown = new THREE.Group();
    this.heaven = heaven();
    this.lights = searchlights();
    this.shown.add(this.heaven, towers(), bank(), bridge(), this.lights);
    this.target = new THREE.WebGLRenderTarget(960, 540, { type: THREE.HalfFloatType });
    this.river = river(this.target);
    this.group.add(this.shown, this.river);
    this.group.position.z = DOOR_AT.z;
  }

  update(time) {
    town.uTownTime.value = time;
    town.uMoonTurn.value = time * 0.6;
    for (const beam of this.lights.children) beam.userData.sway(time);
  }

  /** Draws the far bank upside down, for the river to show. */
  paint(renderer, scene, camera) {
    const { shown, river, target } = this, seen = scene.children.map((child) => child.visible), root = this.group.parent, rest = root.children.map((child) => child.visible), former = renderer.getRenderTarget();
    scene.children.forEach((child) => (child.visible = child === root));
    root.children.forEach((child) => (child.visible = child === this.group));
    river.visible = false;
    shown.scale.y = -1, shown.position.y = 2 * WATER;
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.setRenderTarget(former);
    shown.scale.y = 1, shown.position.y = 0;
    river.visible = true;
    root.children.forEach((child, index) => (child.visible = rest[index]));
    scene.children.forEach((child, index) => (child.visible = seen[index]));
    renderer.getDrawingBufferSize(river.material.uniforms.uScreen.value);
  }
}
