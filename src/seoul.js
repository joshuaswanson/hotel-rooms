import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const { doorZ } = ROOMS.hanok;
const turn = (degrees) => (degrees * Math.PI) / 180;
const MOON = [24, 15.5].map(turn);
const STRIDE = 13, SOIL = -0.5;
const { clamp } = THREE.MathUtils;

/** The house and yard are laid out in metres out from the hotel door, to the left of it, and up. */
export const at = (u, v, z) => new THREE.Vector3(-WALL_BACK - u, z, doorZ + v);
export const place = (x, z) => [-WALL_BACK - x, z - doorZ];
export const FROM_WORLD = `vec3 fromWorld(vec3 p) { return vec3(-p.x - ${WALL_BACK.toFixed(2)}, p.z - (${doorZ.toFixed(2)}), p.y); }`;

const view = { uTime: { value: 0 }, uHeaven: { value: null }, uCity: { value: null }, uMoon: { value: null } };
export const evening = {
  uTime: view.uTime,
  uGust: { value: 0.4 },
  uMoonward: { value: new THREE.Vector3(-Math.cos(MOON[0]) * Math.cos(MOON[1]), Math.sin(MOON[1]), Math.sin(MOON[0]) * Math.cos(MOON[1])) },
  uMoonColour: { value: new THREE.Color(0.30, 0.34, 0.42) },
  uShade: { value: new THREE.Color(0.40, 0.36, 0.50) },
};

/** The sky and the city under it, by direction alone. */
const HORIZON = /* glsl */ `
uniform sampler2D uHeaven, uCity, uMoon; uniform float uTime;
${NOISE}
const vec3 MOONWARD = vec3(${evening.uMoonward.value.toArray().map((x) => x.toFixed(5)).join(', ')});
vec3 decoded(vec3 coded) { vec3 c = pow(coded, vec3(2.2)); return c / max(1.0 - c, 0.02) * 0.25; }
vec3 heaven(vec3 ray) {
  float up = asin(clamp(ray.y, 0.0, 1.0)) / 1.5707963;
  vec3 sky = decoded(textureLod(uHeaven, vec2(0.5 - atan(ray.z, -ray.x) / 6.2831853, 1.0 - up), 0.0).rgb) * 2.1;
  float dark = smoothstep(0.42, 0.12, dot(sky, vec3(0.333)));
  vec3 cell = floor(ray * 210.0), spot = fract(ray * 210.0) - 0.5;
  float chance = hash31(cell + 7.0), shining = smoothstep(0.32, 0.0, length(spot)) * step(0.9972, chance);
  sky += vec3(0.85, 0.9, 1.0) * shining * dark * smoothstep(0.08, 0.45, ray.y) * (0.75 + 0.25 * sin(uTime * (2.0 + 3.0 * fract(chance * 991.0)) + chance * 9000.0)) * 0.9;
  float near = acos(clamp(dot(ray, MOONWARD), -1.0, 1.0)), size = 0.0245;
  float veil = 0.75 + 0.5 * fbm(vec3(ray.z * 7.0, ray.y * 24.0, uTime * 0.01), 4);
  sky += vec3(1.0, 0.80, 0.56) * (0.30 * exp(-near * 16.0) + 0.09 * exp(-near * 4.0)) * veil;
  if (near < size * 1.05) {
    vec3 across = normalize(cross(vec3(0.0, 1.0, 0.0), -MOONWARD)), over = cross(-MOONWARD, across);
    vec2 disc = vec2(dot(ray, across), dot(ray, over)) / sin(size);
    float r2 = min(dot(disc, disc), 1.0); vec3 globe = vec3(disc, sqrt(1.0 - r2));
    float tilt = -0.45; globe.xy = mat2(cos(tilt), -sin(tilt), sin(tilt), cos(tilt)) * globe.xy;
    vec3 ground = pow(textureLod(uMoon, vec2(0.5 + atan(globe.x, globe.z) / 6.2831853, 0.5 - asin(clamp(globe.y, -1.0, 1.0)) / 3.14159265), 1.0).rgb, vec3(2.2));
    float face = smoothstep(size, size * 0.965, near);
    float tone = dot(ground, vec3(0.333));
    sky = mix(sky, vec3(1.0, 0.86, 0.64) * (0.35 + 4.6 * tone) * (0.86 + 0.14 * globe.z), face);
  }
  return sky;
}
vec3 landscape(vec3 ray) {
  float azimuth = degrees(atan(ray.z, -ray.x)), up = degrees(asin(clamp(ray.y, -1.0, 1.0)));
  vec2 spot = vec2(0.5 - azimuth / 360.0, (20.0 - clamp(up, -13.95, 19.95)) / 34.0);
  vec4 land = textureLod(uCity, spot, 0.0);
  vec3 town = decoded(land.rgb);
  float lamp = smoothstep(0.35, 1.2, max(town.r, town.g));
  vec2 cell = floor(spot * vec2(3072.0, 290.0));
  float own = hash31(vec3(cell, 3.0));
  town *= 1.0 + lamp * (0.28 * sin(uTime * (1.2 + 4.0 * own) + own * 60.0) * step(0.55, own));
  vec3 colour = mix(heaven(ray), town * 1.55, max(land.a, step(up, -2.0)) * smoothstep(19.8, 18.8, up));
  float beat = smoothstep(0.55, 1.0, sin(uTime * 2.1));
  for (int k = 0; k < 5; k++) {
    vec2 mast = k == 0 ? vec2(4.62, 9.55) : k == 1 ? vec2(-14.0, 4.6) : k == 2 ? vec2(-27.5, 4.9) : k == 3 ? vec2(27.0, 2.9) : vec2(53.3, 2.45);
    vec2 off = (vec2(azimuth, up) - mast) * vec2(cos(ray.y), 1.0);
    colour += vec3(1.0, 0.09, 0.05) * exp(-dot(off, off) * 420.0) * (k == 0 ? 2.2 : 1.1) * (k % 2 == 0 ? beat : 1.0 - beat);
  }
  float flight = mod(uTime * 0.55, 150.0) - 75.0;
  vec2 plane = (vec2(azimuth, up) - vec2(-flight, 11.5 + 0.045 * flight)) * vec2(0.98, 1.0);
  colour += (vec3(1.0, 0.95, 0.85) * (0.6 + 2.6 * smoothstep(0.93, 1.0, sin(uTime * 6.0))) * exp(-dot(plane, plane) * 900.0));
  plane.x -= 0.11; colour += vec3(0.9, 0.05, 0.03) * exp(-dot(plane, plane) * 1400.0);
  return colour;
}
`;

/** Carries the baked hillside over into the painted city. */
export const CITY_AIR = {
  around: /^(hillgrass|giwa|rooflime|villagewall|villagelight|hanokpine|palegranite)/,
  uniforms: { uHeaven: view.uHeaven, uCity: view.uCity, uMoon: view.uMoon },
  code: `${HORIZON.replace('uniform float uTime;', '').replace(NOISE, 'float hash31(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }\nfloat fbm(vec3 p, int octaves) { return 0.5; }')} ${FROM_WORLD}
vec3 intoTheCity(vec3 colour, vec3 where) {
  vec3 ray = where - cameraPosition; float far = length(ray); ray /= far;
  vec3 p = fromWorld(where);
  float haze = 1.0 - exp(-max(far - 14.0, 0.0) * 0.006);
  colour = mix(colour, vec3(0.105, 0.085, 0.125), haze);
  float edge = smoothstep(34.0, 62.0, max(p.x - 26.0, abs(p.y) * 1.15));
  return edge > 0.0 ? mix(colour, landscape(ray), edge) : colour;
}`,
  apply: 'gl_FragColor.rgb = intoTheCity(gl_FragColor.rgb, vWorld);',
};

const AIR = `uniform float uTime, uGust; uniform vec3 uMoonward, uMoonColour, uShade; ${NOISE}`;
const surface = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...evening, ...options.uniforms } });

const smooth = (low, high, x) => { const t = clamp((x - low) / (high - low), 0, 1); return t * t * (3 - 2 * t); };
const wander = (u, v, scale) => (Math.sin((u / scale) * 2.1 + 1.3 * Math.sin((v / scale) * 1.7)) + Math.sin((v / scale) * 2.6 + 1.1 * Math.sin((u / scale) * 1.9 + 2)) + 0.5 * Math.sin((u / scale) * 5.2 + (v / scale) * 4.1)) / 2.5;
/** The swept earth of `ground` in hanok_plan.py. */
export const ground = (u, v) => SOIL + 0.018 * wander(u, v, 2.6);

function distance() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: view,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 vRay; ${HORIZON} void main() { gl_FragColor = vec4(landscape(normalize(vRay)) + (hash31(vec3(gl_FragCoord.xy, 1.0)) - 0.5) * 0.004, 1.0); }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

/** Sprays of autumn leaves, each a pair of crossed pictures. */
function leaves(rows, sheet) {
  const geometry = new THREE.InstancedBufferGeometry();
  const corners = [], indices = [];
  for (const crossed of [0, 1]) {
    indices.push(...[0, 1, 2, 0, 2, 3].map((k) => k + 4 * crossed));
    corners.push(...[[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]].flatMap(([x, y]) => [x, y, crossed]));
  }
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3)).setIndex(indices);
  const data = new THREE.InstancedInterleavedBuffer(rows, STRIDE);
  const part = (name, size, offset) => geometry.setAttribute(name, new THREE.InterleavedBufferAttribute(data, size, offset));
  part('aPlace', 3, 0), part('aWay', 3, 3), part('aFacing', 3, 6), part('aKind', 4, 9);
  geometry.instanceCount = rows.length / STRIDE;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uSheet: { value: sheet } },
    vertexShader: /* glsl */ `
      attribute vec3 aPlace, aWay, aFacing; attribute vec4 aKind;
      varying vec2 vUv; varying vec3 vOut, vPlace, vLight; ${AIR}
      vec3 toWorld(vec3 p) { return vec3(-p.x, p.z, p.y); }
      void main() {
        float kind = aKind.y; vec2 corner = position.xy;
        vec3 way = normalize(aWay), side = normalize(cross(aFacing, way)), out_ = aFacing;
        if (position.z > 0.5) { out_ = -side; side = aFacing; }
        vec3 middle = toWorld(aPlace) + vec3(${(-WALL_BACK).toFixed(2)}, 0.0, ${doorZ.toFixed(2)});
        float phase = dot(middle, vec3(0.7, 1.3, 0.9));
        vec3 sway = vec3(sin(uTime * 1.1 + phase), 0.45 * sin(uTime * 1.7 + phase * 1.3), cos(uTime * 0.9 + phase)) * 0.026 * uGust;
        sway += vec3(sin(uTime * 4.7 + phase * 9.0), cos(uTime * 5.3 + phase * 7.0), 0.0) * 0.006 * uGust * (corner.x + 0.5);
        vOut = toWorld(out_); vPlace = aPlace;
        vUv = (vec2(mod(kind, 2.0), floor(kind / 2.0)) + vec2(0.5 + corner.x, 0.5 - corner.y) * 0.996 + 0.002) / 2.0;
        vLight = vec3(aKind.z, aKind.w, fract(phase * 3.7));
        gl_Position = projectionMatrix * viewMatrix * vec4(middle + (toWorld(way) * corner.x + toWorld(side) * corner.y) * aKind.x + sway, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vOut, vPlace, vLight; uniform sampler2D uSheet; ${AIR}
      void main() {
        vec2 texels = vUv * 2048.0;
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uSheet, vUv);
        float cover = painted.a * (1.0 + 0.26 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 paint = pow(painted.rgb, vec3(2.2)) * (0.8 + 0.4 * vLight.z);
        float facing = abs(dot(normalize(vOut), uMoonward));
        vec3 light = uMoonColour * vLight.x * (0.35 + 0.65 * facing) + uShade * (0.25 + 0.75 * vLight.y);
        float home = distance(vPlace, vec3(8.2, 0.0, 1.0)), lamp = distance(vPlace, vec3(12.8, -4.2, 0.2));
        light += vec3(1.0, 0.55, 0.26) * (4.0 / (6.0 + home * home) + 0.55 / (1.0 + lamp * lamp));
        vec3 colour = mix(paint * light * 1.25, vec3(0.105, 0.085, 0.125), 1.0 - exp(-max(length(vPlace.xy) - 18.0, 0.0) * 0.006));
        gl_FragColor = vec4(colour, cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

const FAN = /* glsl */ `
float fan(vec2 p) {
  float r = length(p), a = atan(p.x, p.y);
  float rim = 0.9 - 0.34 * exp(-pow(a / 0.09, 2.0)) - 0.05 * abs(sin(a * 11.0));
  float blade = smoothstep(rim + 0.03, rim - 0.03, r) * smoothstep(1.12, 1.04, abs(a));
  return max(blade, smoothstep(0.05, 0.02, abs(p.x)) * step(p.y, 0.05) * step(-0.75, p.y));
}`;

/** Single ginkgo leaves: some lying in the yard, the rest coming down across it. */
function fallen(lying = 420, falling = 46) {
  const random = (k) => Math.abs((Math.sin(k * 127.1 + 3.7) * 43758.5453) % 1);
  const rows = [];
  for (let k = 0; rows.length < lying * 8; k++) {
    const near = random(k + 0.1) < 0.6, u = near ? 16.6 - 3.8 * random(k * 3 + 1) ** 1.7 : 8.7 + 8 * random(k * 3 + 1), side = random(k + 0.7) < 0.6 ? -1 : 1;
    const v = side * (near ? 8.2 * Math.sqrt(random(k * 5 + 2)) : 8.3 - 4.5 * random(k * 5 + 2) ** 2);
    if (u > 12.5 && u < 16.4 && v > 4.5 || u > 11.2 && u < 13.4 && v < -2.4 && v > -5) continue;
    const { x, y, z } = at(u, v, ground(u, v) + 0.012 + 0.006 * random(k * 7));
    rows.push(x, y, z, 0, random(k + 5), random(k + 6), random(k + 7), 0.03 + 0.018 * random(k + 8));
  }
  for (let k = 0; k < falling; k++) {
    const { x, y, z } = at(8.8 + 10 * random(k + 50), -9 + 18 * random(k + 60), 0);
    rows.push(x, y, z, 1, random(k + 70), random(k + 80), random(k + 90), 0.036 + 0.016 * random(k + 95));
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  const data = new THREE.InstancedInterleavedBuffer(new Float32Array(rows), 8);
  geometry.setAttribute('aSpot', new THREE.InterleavedBufferAttribute(data, 4, 0)).setAttribute('aSeed', new THREE.InterleavedBufferAttribute(data, 4, 4));
  geometry.instanceCount = rows.length / 8;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    vertexShader: /* glsl */ `
      attribute vec4 aSpot, aSeed; varying vec2 vUv; varying vec3 vTone, vSpot; ${AIR}
      mat3 about(vec3 axis, float angle) {
        float c = cos(angle), s = sin(angle), t = 1.0 - c;
        return mat3(t * axis.x * axis.x + c, t * axis.x * axis.y + s * axis.z, t * axis.x * axis.z - s * axis.y, t * axis.x * axis.y - s * axis.z, t * axis.y * axis.y + c, t * axis.y * axis.z + s * axis.x, t * axis.x * axis.z + s * axis.y, t * axis.y * axis.z - s * axis.x, t * axis.z * axis.z + c);
      }
      void main() {
        vec3 p = vec3(position.x, 0.10 * dot(position.xy, position.xy), position.y);
        mat3 spin = about(vec3(0.0, 1.0, 0.0), aSeed.x * 6.28);
        vec3 spot = aSpot.xyz; float size = aSeed.w;
        if (aSpot.w > 0.5) {
          float age = fract(uTime * (0.055 + 0.03 * aSeed.y) + aSeed.z), high = 6.2 * (1.0 - age);
          spot += vec3(1.6 * age + 0.38 * sin(age * 21.0 + aSeed.x * 9.0), 0.0, -2.2 * age + 0.38 * cos(age * 17.0 + aSeed.y * 9.0));
          spot.y = ${(SOIL + 0.015).toFixed(3)} + high;
          float loose = smoothstep(0.0, 0.25, high);
          spin = about(normalize(vec3(aSeed.y - 0.5, 0.25, aSeed.z - 0.5)), loose * (uTime * (1.6 + 2.0 * aSeed.x))) * about(vec3(1.0, 0.0, 0.0), loose * 0.9 * sin(age * 40.0)) * spin;
          size *= smoothstep(0.0, 0.03, age) * smoothstep(1.0, 0.985, age);
        }
        vUv = position.xy; vSpot = spot;
        vTone = mix(vec3(0.72, 0.42, 0.035), vec3(0.62, 0.52, 0.10), aSeed.y) * (0.6 + 0.5 * aSeed.z);
        gl_Position = projectionMatrix * viewMatrix * vec4(spot + spin * p * size, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vTone, vSpot; ${AIR} ${FAN} ${FROM_WORLD}
      void main() {
        float shape = fan(vUv + vec2(0.0, 0.25)), cover = clamp((shape - 0.5) / max(fwidth(shape), 0.05) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 p = fromWorld(vSpot); float home = distance(p, vec3(8.2, 0.0, 1.0)), lamp = distance(p, vec3(12.8, -4.2, 0.2));
        vec3 light = uShade * 0.62 + uMoonColour * 0.5 + vec3(1.0, 0.55, 0.26) * (4.0 / (6.0 + home * home) + 0.55 / (1.0 + lamp * lamp));
        gl_FragColor = vec4(vTone * light * (0.85 + 0.15 * sin(atan(vUv.x, vUv.y + 0.25) * 26.0)), cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** Still water in the hollowed boulder, giving back the sky. */
function basinWater(middle) {
  const [u, v] = place(middle.x, middle.z), points = [middle.x, middle.y, middle.z], index = [], ROUND = 40, TURN = 0.4;
  for (let k = 0; k < ROUND; k++) {
    const angle = (k / ROUND) * Math.PI * 2, long = 0.372 * Math.cos(angle), wide = 0.283 * Math.sin(angle);
    const spot = at(u + long * Math.cos(TURN) - wide * Math.sin(TURN), v + long * Math.sin(TURN) + wide * Math.cos(TURN), middle.y);
    points.push(spot.x, spot.y, spot.z), index.push(0, k + 1, ((k + 1) % ROUND) + 1);
  }
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(points, 3)).setIndex(index);
  return new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: true, uniforms: view,
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 vWorld; ${HORIZON}
      void main() {
        vec3 look = normalize(vWorld - cameraPosition);
        vec2 p = vWorld.xz * 34.0;
        vec3 normal = normalize(vec3(0.012 * sin(p.x + uTime * 1.3 + sin(p.y * 0.7)), 1.0, 0.012 * sin(p.y * 1.2 - uTime * 1.1 + sin(p.x * 0.8))));
        vec3 bounce = reflect(look, normal); bounce.y = abs(bounce.y);
        float mirror = 0.03 + 0.97 * pow(1.0 - clamp(dot(-look, normal), 0.0, 1.0), 5.0);
        gl_FragColor = vec4(mix(vec3(0.020, 0.019, 0.022), landscape(bounce), min(mirror * 1.6, 1.0)), 0.78 + 0.22 * mirror);
      }`,
  }));
}

/** Everything past the porch that is not baked. */
export class Seoul {
  constructor({ heaven, city, moon, foliage, leaves: sheet, yardFacts }) {
    view.uHeaven.value = heaven;
    view.uCity.value = city;
    view.uMoon.value = moon;
    this.group = new THREE.Group();
    this.group.add(distance(), leaves(new Float32Array(foliage), sheet), fallen(), basinWater(new THREE.Vector3(...yardFacts.basin)));
  }

  update(time) {
    view.uTime.value = time;
    evening.uGust.value = 0.55 + 0.35 * Math.sin(time * 0.29) * Math.sin(time * 0.13 + 1);
  }
}
