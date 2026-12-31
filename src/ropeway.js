import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const { doorZ } = ROOMS.cablecar;
const { degToRad, clamp, lerp } = THREE.MathUtils;
/** As in ropeway_plan.py. */
const SUN = [60, 45].map(degToRad);
/** Where the ropes are made fast, [to the left, above the river], and how far they sag between. The other car hangs behind this one. */
const HALTS = { left: [898, 640], right: [-985, 650] }, SPAN = HALTS.left[0] - HALTS.right[0], SAG = 112, SLACK = 26;
const HANGER = { out: 2.25, rope: 6.30, gauge: 0.42 }, OTHER = -13;
const PIECES = 6, GROVES = 10, RISES = 5, KINDS = 8;

const seeded = (seed) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};

/** The cabin is laid out in metres out from the hotel's door, to the left of it, and up. */
export const at = (u, v, z) => new THREE.Vector3(WALL_BACK + u, z, doorZ - v);
export const place = (x, z) => [x - WALL_BACK, doorZ - z];

/** `uValley` carries the valley past a cabin that never moves. */
export const morning = {
  uTime: { value: 0 },
  uHotelInView: { value: false },
  uValley: { value: new THREE.Matrix4() },
  uSky: { value: null },
  uSunward: { value: new THREE.Vector3(Math.cos(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1]), -Math.sin(SUN[0]) * Math.cos(SUN[1])) },
  uSunColour: { value: new THREE.Color(3.3, 2.95, 2.4) },
  uShade: { value: new THREE.Color(0.60, 0.78, 1.06) },
};

/** What the air of the valley does to whatever is seen through it. */
const HAZE = /* glsl */ `
bool inHotel(vec3 world) { return uHotelInView && world.x < ${(WALL_BACK + 0.02).toFixed(2)}; }
vec3 hazeTone(vec3 ray) {
  float toSun = max(dot(normalize(vec3(ray.x, 0.0, ray.z)), normalize(vec3(uSunward.x, 0.0, uSunward.z))), 0.0);
  return mix(vec3(0.42, 0.60, 0.84), vec3(0.80, 0.86, 0.92), 0.2 + 0.6 * toSun * toSun);
}
/** What is left of a colour after the air between, and the light that air adds. */
vec3 kept(vec3 world, float height, out vec3 added) {
  vec3 ray = world - cameraPosition; float far = length(ray);
  float eye = max(cameraPosition.y - uValley[3].y, 0.0), there = max(height, 0.0);
  float thick = 1300.0 * abs(exp(-there / 1300.0) - exp(-eye / 1300.0)) / max(abs(there - eye), 1.0);
  if (abs(there - eye) < 1.0) thick = exp(-eye / 1300.0);
  vec3 clear = exp(-far / 21000.0 * thick * vec3(0.60, 0.90, 1.40));
  added = hazeTone(ray / far) * (1.0 - clear);
  return clear;
}
`;

/** For things out in the valley whose light was baked. */
export const VALLEY_AIR = {
  around: /./,
  uniforms: { uHotelInView: morning.uHotelInView, uValley: morning.uValley, uSunward: morning.uSunward },
  code: `uniform bool uHotelInView; uniform mat4 uValley; uniform vec3 uSunward; ${HAZE}`,
  apply: 'if (inHotel(vWorld)) discard; vec3 air, clear_ = kept(vWorld, vWorld.y - uValley[3].y, air); gl_FragColor.rgb = gl_FragColor.rgb * clear_ + air;',
};

/** Light and air. A place in the valley is metres out, up from the river, and to the right. */
export const MORNING = /* glsl */ `
uniform float uTime; uniform bool uHotelInView; uniform mat4 uValley; uniform vec3 uSunward, uSunColour, uShade; uniform sampler2D uSky;
${NOISE}
vec3 decoded(vec3 coded) { vec3 c = pow(coded, vec3(2.2)); return c / max(1.0 - c, 0.02); }
/** A direction as the valley has it, however the cabin leans. */
vec3 levelled(vec3 ray) { return ray * mat3(uValley); }
vec3 skyAlong(vec3 ray) { return decoded(textureLod(uSky, vec2(0.5 - atan(-ray.z, ray.x) / 6.2831853, 1.0 - asin(clamp(ray.y, 0.0, 1.0)) / 1.5707963), 0.0).rgb); }
vec3 skyColour(vec3 ray) { return skyAlong(levelled(ray)); }
/** How far into the shadow of a passing cloud. */
float clouded(vec2 p) {
  vec2 q = (p - uSunward.xz * 900.0) * 0.00052 + vec2(uTime * 0.0016, uTime * 0.0009);
  return smoothstep(0.50, 0.62, 0.62 * noise3(vec3(q * 1.6, 3.0)) + 0.26 * noise3(vec3(q * 4.1, 8.0)) + 0.12 * noise3(vec3(q * 11.0, 1.0)));
}
vec3 shaded(vec2 p) { return mix(vec3(1.0), vec3(0.40, 0.46, 0.56), clouded(p)); }
${HAZE}`;

export const surface = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...morning, ...options.uniforms } });

function heavens() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), surface({
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 vRay; ${MORNING} void main() { vec3 ray = levelled(normalize(vRay)); gl_FragColor = vec4(mix(hazeTone(ray), skyAlong(ray), smoothstep(-0.01, 0.10, ray.y)), 1.0); }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = 6;
  return dome;
}

/** Heights surveyed on a square: rows from the left of the valley to the right, columns outwards. */
class Survey {
  constructor(buffer, { across, low, high, u, v }) {
    this.heights = Float32Array.from(new Uint16Array(buffer), (k) => low + (k / 65535) * (high - low));
    Object.assign(this, { across, u, v, low, high });
  }

  outAt(i) { return lerp(...this.u, i / (this.across - 1)); }

  leftAt(j) { return lerp(this.v[1], this.v[0], j / (this.across - 1)); }

  height(u, v) {
    const x = clamp(((u - this.u[0]) / (this.u[1] - this.u[0])) * (this.across - 1), 0, this.across - 1.001), y = clamp(((this.v[1] - v) / (this.v[1] - this.v[0])) * (this.across - 1), 0, this.across - 1.001);
    const i = Math.floor(x), j = Math.floor(y), h = (a, b) => this.heights[(j + b) * this.across + i + a];
    return lerp(lerp(h(0, 0), h(1, 0), x - i), lerp(h(0, 1), h(1, 1), x - i), y - j);
  }
}

/** The ground, in pieces that can be left out when they are behind you. `gap` is where a finer survey takes over. */
function terrain(survey, light, detail, gap = null) {
  const material = surface({
    uniforms: { uLight: { value: light }, uWater: { value: detail }, uExtent: { value: new THREE.Vector4(survey.u[0], -survey.v[1], survey.u[1] - survey.u[0], survey.v[1] - survey.v[0]) } },
    vertexShader: 'uniform mat4 uValley; varying vec3 vPlace, vWorld, vFace; void main() { vPlace = position; vFace = normal; vWorld = (uValley * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); gl_Position.z = min(gl_Position.z, 0.99999 * gl_Position.w); }',
    fragmentShader: /* glsl */ `
      varying vec3 vPlace, vWorld, vFace; uniform sampler2D uLight, uWater; uniform vec4 uExtent; ${MORNING}
      void main() {
        if (inHotel(vWorld)) discard;
        vec2 uv = (vPlace.xz - uExtent.xy) / uExtent.zw;
        vec3 colour = decoded(texture2D(uLight, uv).rgb), face = normalize(vFace);
        float steep = smoothstep(0.80, 0.58, abs(face.y));
        ${detail ? `
        float grit = noise3(vPlace * vec3(0.9, 0.4, 0.9)) * 0.6 + noise3(vPlace * vec3(3.1, 1.0, 3.1)) * 0.4;
        vec3 q = mat3(0.80, 0.36, -0.48, -0.60, 0.48, -0.64, 0.0, 0.80, 0.60) * vPlace;
        float beds = fbm(q * vec3(0.045, 0.16, 0.05), 4) * 1.06, cracks = fbm(q * vec3(0.16, 0.06, 0.13) + 9.0, 5) * 1.03;
        colour = mix(colour, decoded(textureLod(uLight, uv, 4.0).rgb) * vec3(1.05, 1.0, 0.92) * (0.25 + 1.3 * beds) * (0.45 + 1.1 * smoothstep(0.28, 0.66, cracks)), steep);
        colour *= 0.72 + 0.56 * grit;
        float near_ = smoothstep(900.0, 250.0, length(vWorld - cameraPosition)), leafy = smoothstep(1.02, 1.35, colour.g / max(colour.r, 1e-4)) * near_;
        float bush = noise3(vPlace * 0.42) * 0.55 + noise3(vPlace * 1.35 + 7.0) * 0.45, sprig = noise3(vPlace * 4.7);
        colour *= mix(1.0, (0.35 + 1.5 * smoothstep(0.30, 0.72, bush)) * (0.7 + 0.6 * sprig), leafy);
        float wet = smoothstep(0.30, 0.62, texture2D(uWater, uv).r);
        vec3 ray = normalize(vWorld - cameraPosition);
        vec2 rush = vPlace.xz * vec2(0.35, 0.8) + vec2(uTime * 1.5, 0.0); float calm = clamp(1.0 - 0.9 * max(fwidth(vPlace.x) * 0.35, fwidth(vPlace.z) * 0.8), 0.0, 1.0);
        vec3 ripple = normalize(vec3((noise3(vec3(rush, uTime * 0.7)) - 0.5) * calm, 2.2, (noise3(vec3(rush + 40.0, uTime * 0.7)) - 0.5) * calm));
        vec3 seen = reflect(ray, ripple); seen.y = abs(seen.y);
        float mirror = 0.03 + 0.97 * pow(1.0 - max(dot(-ray, ripple), 0.0), 5.0);
        vec3 stream = vec3(0.20, 0.29, 0.28) * dot(colour, vec3(0.4)) * 1.6 + vec3(0.16, 0.18, 0.18) * calm * smoothstep(0.66, 0.92, noise3(vec3(vPlace.xz * vec2(0.10, 0.34) + vec2(uTime * 0.45, 0.0), uTime * 0.6)));
        stream = mix(stream, skyColour(seen), mirror) + uSunColour * 1.6 * pow(max(dot(seen, uSunward), 0.0), mix(26.0, 160.0, calm));
        colour = mix(colour, stream, wet);` : ''}
        colour *= shaded(vPlace.xz);
        vec3 added, clear = kept(vWorld, vPlace.y, added);
        gl_FragColor = vec4(colour * clear + added, 1.0);
      }`,
  });
  const meshes = [], cut = (k) => Math.round((k * (survey.across - 1)) / PIECES);
  const inside = (i, j) => gap && survey.outAt(i) > gap.u[0] && survey.outAt(i) < gap.u[1] && survey.leftAt(j) > gap.v[0] && survey.leftAt(j) < gap.v[1];
  for (let b = 0; b < PIECES; b++) for (let a = 0; a < PIECES; a++) {
    const [i0, i1, j0, j1] = [cut(a), cut(a + 1), cut(b), cut(b + 1)], wide = i1 - i0 + 1, points = new Float32Array(wide * (j1 - j0 + 1) * 3), index = [];
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      points.set([survey.outAt(i), survey.heights[j * survey.across + i] - (inside(i, j) ? 60 : 0), -survey.leftAt(j)], 3 * ((j - j0) * wide + i - i0));
      if (i === i1 || j === j1 || [0, 1].every((s) => [0, 1].every((t) => inside(i + s, j + t)))) continue;
      const k = (j - j0) * wide + i - i0;
      index.push(k, k + wide, k + 1, k + 1, k + wide, k + wide + 1);
    }
    if (!index.length) continue;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(points, 3)).setIndex(index);
    geometry.computeVertexNormals();
    meshes.push(new THREE.Mesh(geometry, material));
  }
  return meshes;
}

/** Nearly half a million trees, each a picture of one taken from whichever height you see it from. */
function forest(buffer, { near }, { conifers, conifersNormal }) {
  const count = near.trees, whole = new Uint16Array(buffer), bytes = new Uint8Array(buffer);
  const groves = Array.from({ length: GROVES * GROVES }, () => []);
  for (let k = 0; k < count; k++) groves[Math.min(Math.floor((whole[6 * k + 1] / 65536) * GROVES), GROVES - 1) * GROVES + Math.floor((whole[6 * k] / 65536) * GROVES)].push(k);
  const material = surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: {
      uSheet: { value: conifers }, uFacing: { value: conifersNormal },
      uLow: { value: new THREE.Vector3(near.u[0], near.tree_low, -near.v[0]) }, uReach: { value: new THREE.Vector3(near.u[1] - near.u[0], near.tree_high - near.tree_low, near.v[0] - near.v[1]) },
    },
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; attribute vec2 aKind; attribute vec4 aTone; uniform vec3 uLow, uReach;
      varying vec2 vUv, vUp; varying vec4 vTone; varying vec3 vRight, vAbove, vToward, vKept, vAdded; ${MORNING}
      void main() {
        vec3 spot = uLow + aSpot.xzy * uReach; float tall = aKind.x * 63.75;
        vec3 centre = (uValley * vec4(spot + vec3(0.0, 0.5 * tall - 0.4, 0.0), 1.0)).xyz;
        if (inHotel(centre)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        vToward = normalize(cameraPosition - centre);
        vRight = normalize(cross(vec3(0.0, 1.0, 0.0), vToward)); vAbove = cross(vToward, vRight);
        float seed = fract(aSpot.x * 9301.7 + aSpot.y * 4973.3), flip = seed > 0.5 ? -1.0 : 1.0;
        float rise = clamp(asin(clamp(vToward.y, 0.0, 1.0)) / 1.5707963 * ${(RISES - 1).toFixed(1)}, 0.0, ${(RISES - 1.001).toFixed(3)});
        vec3 world = centre + (vRight * position.x * 0.5 + vAbove * (position.y - 0.5)) * tall * 1.04;
        vUv = vec2((aKind.y * 255.0 + 0.5 + position.x * flip * 0.98) / ${KINDS.toFixed(1)}, (1.0 - position.y * 0.99 - 0.005) / ${RISES.toFixed(1)});
        vUp = vec2(floor(rise), smoothstep(0.25, 0.75, fract(rise)));
        vRight *= flip;
        float cloud = clouded(spot.xz);
        vTone = vec4(aTone.yzw * 2.3, aTone.x * (1.0 - 0.94 * cloud));
        vec3 added, clear = kept(centre, spot.y, added);
        vKept = clear;
        vAdded = added;
        gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv, vUp; varying vec4 vTone; varying vec3 vRight, vAbove, vToward, vKept, vAdded; uniform sampler2D uSheet, uFacing; uniform vec3 uSunward, uSunColour, uShade;
      void main() {
        vec2 low = vUv + vec2(0.0, vUp.x / ${RISES.toFixed(1)}), high = low + vec2(0.0, 1.0 / ${RISES.toFixed(1)});
        vec2 texels = vUv * vec2(2048.0, 2560.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = mix(texture2D(uSheet, low), texture2D(uSheet, high), vUp.y);
        float cover = painted.a * (1.0 + 0.16 * level);
        cover = clamp((cover - 0.42) / max(fwidth(cover), 0.03) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 bend = mix(texture2D(uFacing, low).rgb, texture2D(uFacing, high).rgb, vUp.y) * 2.0 - 1.0;
        vec3 normal = normalize(vRight * bend.x + vAbove * bend.y + vToward * bend.z);
        float up = 1.0 - fract(vUv.y * ${RISES.toFixed(1)}), deep = mix(0.38, 1.0, smoothstep(0.1, 0.85, up));
        vec3 paint = pow(painted.rgb, vec3(2.2)) * vTone.rgb;
        float through = pow(max(dot(-vToward, uSunward), 0.0), 2.0);
        vec3 light = uSunColour * vTone.a * deep * (0.85 * max(dot(normal, uSunward), 0.0) + 0.16 + 0.5 * through) + uShade * deep * (0.85 + 0.35 * normal.y);
        gl_FragColor = vec4(paint * light * 1.5 * vKept + vAdded, cover);
      }`,
  });
  const quad = new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0], 3);
  const cabin = new THREE.Vector3(0, 500, 0);
  return groves.filter((members) => members.length).map((members) => {
    const spots = new Uint16Array(members.length * 3), kinds = new Uint8Array(members.length * 2), tones = new Uint8Array(members.length * 4), box = new THREE.Box3();
    members.forEach((k, n) => {
      spots.set(whole.subarray(6 * k, 6 * k + 3), 3 * n), kinds.set(bytes.subarray(12 * k + 6, 12 * k + 8), 2 * n), tones.set(bytes.subarray(12 * k + 8, 12 * k + 12), 4 * n);
      box.expandByPoint(new THREE.Vector3(lerp(...near.u, whole[6 * k] / 65535), lerp(near.tree_low, near.tree_high, whole[6 * k + 2] / 65535), -lerp(...near.v, whole[6 * k + 1] / 65535)));
    });
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', quad).setIndex([0, 1, 2, 0, 2, 3]);
    geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(spots, 3, true)).setAttribute('aKind', new THREE.InstancedBufferAttribute(kinds, 2, true)).setAttribute('aTone', new THREE.InstancedBufferAttribute(tones, 4, true));
    geometry.instanceCount = members.length;
    geometry.boundingBox = box.expandByScalar(60);
    geometry.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(geometry, material);
    mesh.renderOrder = -9 + Math.min(geometry.boundingSphere.center.distanceTo(cabin) / 1000, 8);
    return mesh;
  });
}

/** Banks of morning mist, thinning out wherever they touch the trees. */
function mist(near) {
  const dice = seeded(11), count = 50, spots = new Float32Array(count * 4), shapes = new Float32Array(count * 3);
  for (let k = 0; k < count; k++) {
    const low = k % 3 > 0, u = lerp(-1900, 5000, dice()), v = low ? lerp(-450, 450, dice()) : lerp(-2400, 2400, dice()), wide = lerp(260, 620, dice());
    spots.set([u, near.height(u, v) + (low ? lerp(45, 90, dice()) : lerp(60, 130, dice())), -v, dice() * 100], 4 * k);
    shapes.set([wide, wide * lerp(0.16, 0.30, dice()), lerp(0.30, 0.66, dice())], 3 * k);
  }
  const ground = new THREE.DataTexture(near.heights, near.across, near.across, THREE.RedFormat, THREE.FloatType);
  ground.magFilter = ground.minFilter = THREE.LinearFilter;
  ground.needsUpdate = true;
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(spots, 4)).setAttribute('aShape', new THREE.InstancedBufferAttribute(shapes, 3));
  geometry.instanceCount = count;
  const banks = new THREE.Mesh(geometry, surface({
    transparent: true, depthWrite: false,
    uniforms: { uGround: { value: ground }, uExtent: { value: new THREE.Vector4(near.u[0], -near.v[1], near.u[1] - near.u[0], near.v[1] - near.v[0]) } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot; attribute vec3 aShape; varying vec3 vPlace, vWorld; varying vec2 vAt; varying vec3 vSort; ${MORNING}
      void main() {
        vec3 spot = aSpot.xyz + vec3(mod(uTime * 1.6 + aSpot.w * 9.0, 500.0) - 250.0, 0.0, 0.0);
        vec3 centre = (uValley * vec4(spot, 1.0)).xyz, toward = normalize(cameraPosition - centre), right = normalize(cross(vec3(0.0, 1.0, 0.0), toward)), above = cross(toward, right);
        float tall = mix(aShape.y, aShape.x * 0.6, abs(toward.y));
        vec3 off = right * position.x * aShape.x + above * position.y * tall;
        vPlace = spot + off; vWorld = centre + off; vAt = position.xy;
        vSort = vec3(aSpot.w, aShape.z * smoothstep(250.0, 230.0, abs(mod(uTime * 1.6 + aSpot.w * 9.0, 500.0) - 250.0)), clouded(spot.xz));
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vPlace, vWorld; varying vec2 vAt; varying vec3 vSort; uniform sampler2D uGround; uniform vec4 uExtent; ${MORNING}
      void main() {
        if (inHotel(vWorld)) discard;
        float clearance = vPlace.y - texture2D(uGround, (vPlace.xz - uExtent.xy) / uExtent.zw).r;
        float cloud = fbm(vPlace * vec3(0.0070, 0.0125, 0.0070) + vec3(vSort.x + uTime * 0.010, -uTime * 0.006, vSort.x), 5) * 1.03;
        float edge = 1.0 - dot(vAt, vAt);
        float thick = smoothstep(0.40, 0.92, cloud + edge * 0.34 - 0.18) * smoothstep(0.0, 0.5, edge) * smoothstep(6.0, 75.0, clearance) * smoothstep(60.0, 260.0, length(vWorld - cameraPosition)) * vSort.y;
        if (thick < 0.004) discard;
        vec3 added, clear = kept(vWorld, vPlace.y, added);
        vec3 tone = mix(vec3(0.70, 0.79, 0.90), vec3(1.10, 1.08, 1.04), smoothstep(-0.7, 0.7, vAt.y + cloud - 0.5)) * mix(1.0, 0.62, vSort.z);
        gl_FragColor = vec4(tone * clear + added, thick);
      }`,
  }));
  banks.frustumCulled = false;
  banks.renderOrder = 12;
  return banks;
}

/** How high a cabin's floor rides when it is this far to the left. */
export function ride(along) {
  const t = (along - HALTS.right[0]) / SPAN;
  return lerp(HALTS.right[1], HALTS.left[1], t) - SAG * 4 * t * (1 - t) - HANGER.rope;
}

const plainly = (geometry, colour, glow = 0) => {
  const count = geometry.attributes.position.count, tones = new Float32Array(count * 4);
  for (let k = 0; k < count; k++) tones.set([...colour, glow], 4 * k);
  return geometry.deleteAttribute('uv').setAttribute('aTone', new THREE.BufferAttribute(tones, 4));
};
const PAINTS = { cedar: [0.16, 0.075, 0.035], roof: [0.035, 0.085, 0.055], concrete: [0.150, 0.145, 0.132], green: [0.022, 0.085, 0.052], cream: [0.62, 0.56, 0.42], steel: [0.20, 0.21, 0.22], dark: [0.015, 0.016, 0.018], pane: [0.09, 0.12, 0.14] };
/** A block from one corner to the other: out, up from the river, and to the right. */
const block = (low, high, paint, glow = 0) => plainly(new THREE.BoxGeometry(...low.map((x, k) => high[k] - x)).translate(...low.map((x, k) => (x + high[k]) / 2)), PAINTS[paint], glow);
const strut = (from, to, thick, paint) => {
  const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to), way = b.clone().sub(a);
  const geometry = new THREE.CylinderGeometry(thick, thick, way.length(), 8).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), way.normalize()));
  return plainly(geometry.translate(...a.add(b).multiplyScalar(0.5).toArray()), PAINTS[paint]);
};

/** Paint in the valley's own light and air. The fourth part of a tone is a lamp behind it, or below nought for glass. */
const painted = () => surface({
  uniforms: { uSwing: { value: 0 } },
  side: THREE.DoubleSide,
  vertexShader: 'attribute vec4 aTone; varying vec4 vTone; varying vec3 vWorld, vFace, vPlace; uniform mat4 uValley; void main() { vTone = aTone; vPlace = (modelMatrix * vec4(position, 1.0)).xyz; vWorld = vPlace; vFace = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }',
  fragmentShader: /* glsl */ `
    varying vec4 vTone; varying vec3 vWorld, vFace, vPlace; ${MORNING}
    void main() {
      if (inHotel(vWorld)) discard;
      vec3 face = normalize(vFace) * (gl_FrontFacing ? 1.0 : -1.0), ray = normalize(vWorld - cameraPosition), seen = reflect(ray, face);
      vec3 valley = vec3(vWorld.x - uValley[3].x, vWorld.y - uValley[3].y, vWorld.z - uValley[3].z);
      vec3 light = uSunColour * max(dot(face, uSunward), 0.0) * shaded(valley.xz) + uShade * (0.62 + 0.38 * face.y);
      float glazed = step(vTone.a, -0.5), mirror = mix(0.04, 0.42, glazed) + 0.5 * pow(1.0 - max(dot(-ray, face), 0.0), 5.0);
      vec3 colour = mix(vTone.rgb * light * (0.86 + 0.28 * noise3(valley * 2.3)), skyColour(vec3(seen.x, abs(seen.y), seen.z)) * (seen.y < 0.0 ? 0.25 : 1.0), mirror) + vec3(1.9, 1.0, 0.42) * max(vTone.a, 0.0);
      vec3 added, clear = kept(vWorld, valley.y, added);
      gl_FragColor = vec4(colour * clear + added, 1.0);
    }`,
});

/** The house at each end that the ropes come out of. */
function halt(side, near) {
  const [v, z] = HALTS[side], way = side === 'left' ? -1 : 1, parts = [], face = -v, back = face + way * 36, deck = z - HANGER.rope - 0.3;
  const wall = (u0, y0, w0, u1, y1, w1, paint, glow) => parts.push(block([u0, y0, Math.min(w0, w1)], [u1, y1, Math.max(w0, w1)], paint, glow));
  const [u0, u1] = [OTHER - 7, 12];
  wall(u0, deck - 1.2, face - way * 1.5, u1, deck, back, 'concrete');
  const foot = Math.min(...[u0, 0, u1].flatMap((u) => [0, 18, 36].map((w) => near.height(u, -(face + way * w))))) - 6;
  wall(u0 + 1.2, foot, face, u1 - 1.2, deck - 1, back, 'concrete');
  for (let u = u0 + 0.6; u < u1; u += 5.9) wall(u, foot, face - way * 1.1, u + 1.1, deck - 1, face + way * 3, 'concrete');
  wall(u0, deck, back, u1, deck + 9, back - way * 0.4, 'cedar');
  for (const u of [u0, u1]) wall(u - 0.25, deck, face, u + 0.25, deck + 9, back, 'cedar');
  for (const u of [u0, OTHER / 2 + 1, u1]) wall(u - 0.45, deck, face - way * 0.4, u + 0.45, deck + 9.4, face + way * 0.5, 'green');
  wall(u0, deck + 8.2, face, u1, deck + 9.4, face + way * 0.5, 'green');
  for (let k = 0; k < 6; k++) wall(u1 + 0.24, deck + 2.6, face + way * (4 + 5 * k), u1 + 0.30, deck + 5.2, face + way * (7.4 + 5 * k), 'pane', 0.35);
  wall(u0 + 1, deck + 0.02, face + way * 9, u1 - 1, deck + 8, face + way * 9.3, 'dark', 0.05);
  for (const u of [-9, -2, 5]) wall(u, deck + 7.4, face + way * 5, u + 2, deck + 7.6, face + way * 6, 'cream', 1.4);
  const ridge = (u0 + u1) / 2, half = (u1 - u0) / 2 + 2, rise = 6.5;
  for (const s of [-1, 1]) {
    const panel = new THREE.BoxGeometry(Math.hypot(half, rise), 0.35, 40).rotateZ(-s * Math.atan2(rise, half)).translate(ridge + (s * half) / 2, deck + 9.3 + rise / 2, (face + back) / 2 - way * 1);
    parts.push(plainly(panel, PAINTS.roof));
  }
  const gable = new THREE.ExtrudeGeometry(new THREE.Shape([new THREE.Vector2(u0, 0), new THREE.Vector2(u1, 0), new THREE.Vector2(ridge, rise * 0.93)]), { depth: 0.3, bevelEnabled: false }).translate(0, deck + 9.3, face);
  parts.push(plainly(gable, PAINTS.cedar));
  for (const u of [HANGER.out, OTHER]) for (const s of [-1, 1]) parts.push(strut([u + s * HANGER.gauge, z + 0.1, face - way * 0.5], [u + s * HANGER.gauge, z + 0.1, face + way * 9], 0.10, 'steel'));
  return mergeGeometries(parts.map((part) => (part.index ? part.toNonIndexed() : part)));
}

/** Steel ropes from house to house, bent where a car hangs on them. Never thinner than the eye can follow. */
function ropes() {
  const lines = [[HANGER.out - HANGER.gauge, 0, 0.026], [HANGER.out + HANGER.gauge, 0, 0.026], [HANGER.out, -0.24, 0.014], [OTHER - HANGER.gauge, 0, 0.026], [OTHER + HANGER.gauge, 0, 0.026], [OTHER, -0.24, 0.014]];
  const steps = 160, ring = 7, spots = [], turns = [], index = [];
  lines.forEach(([u, drop, thick], n) => {
    const base = spots.length / 4;
    for (let k = 0; k <= steps; k++) for (let j = 0; j <= ring; j++) spots.push((2 * k) / steps - 1, u, drop, thick), turns.push((j / ring) * Math.PI * 2, n < 3 ? 0 : 1);
    for (let k = 0; k < steps; k++) for (let j = 0; j < ring; j++) { const a = base + k * (ring + 1) + j, b = a + ring + 1; index.push(a, b, a + 1, a + 1, b, b + 1); }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(spots.flatMap((x, k) => (k % 4 === 3 ? [] : [x])), 3)).setAttribute('aThick', new THREE.Float32BufferAttribute(spots.filter((_, k) => k % 4 === 3), 1)).setAttribute('aTurn', new THREE.Float32BufferAttribute(turns, 2)).setIndex(index);
  const mesh = new THREE.Mesh(geometry, surface({
    uniforms: { uCars: { value: new THREE.Vector4() }, uLeft: { value: new THREE.Vector2(...HALTS.left) }, uRight: { value: new THREE.Vector2(...HALTS.right) } },
    vertexShader: /* glsl */ `
      attribute float aThick; attribute vec2 aTurn; uniform vec4 uCars; uniform vec2 uLeft, uRight; varying vec3 vWorld, vFace; varying vec2 vLay; varying float vHigh, vTrue; ${MORNING}
      void main() {
        vec2 car = aTurn.y < 0.5 ? uCars.xy : uCars.zw, end = position.x > 0.0 ? uLeft : uRight;
        float s = abs(position.x); s = s * s * s;
        float reach = abs(end.x - car.x), bow = ${SLACK.toFixed(1)} * reach * reach / ${(SPAN * SPAN).toFixed(1)};
        vec3 spot = vec3(position.y, mix(car.y, end.y, s) - bow * 4.0 * s * (1.0 - s) + position.z, -mix(car.x, end.x, s));
        vec3 world = (uValley * vec4(spot, 1.0)).xyz;
        float thick = max(aThick, length(world - cameraPosition) * 0.00105);
        vFace = vec3(cos(aTurn.x), sin(aTurn.x), 0.0); vWorld = world + vFace * thick; vLay = vec2(aTurn.x, spot.z); vHigh = spot.y; vTrue = aThick / thick;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vFace; varying vec2 vLay; varying float vHigh, vTrue; ${MORNING}
      void main() {
        if (inHotel(vWorld)) discard;
        vec3 face = normalize(vFace);
        float strand = sin(vLay.x * 6.0 + vLay.y * 42.0), fine = smoothstep(0.75, 1.0, vTrue) * clamp(1.0 - fwidth(vLay.y * 42.0) * 0.5, 0.0, 1.0);
        vec3 colour = vec3(0.17, 0.165, 0.16) * (1.0 + 0.45 * strand * fine) * (uSunColour * max(dot(face, uSunward), 0.0) + uShade * (0.6 + 0.4 * face.y));
        vec3 added, clear = kept(vWorld, vHigh, added);
        gl_FragColor = vec4(colour * clear + added, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** Bald eagles on the morning's rising air: broad wings held flat, hardly beating. */
class Eagles {
  constructor() {
    const half = [[0, 0, 0.36], [0, 0, -0.30], [0.95, 0, -0.26], [0.70, 0, 0.17], [0.95, 0, -0.26], [0.70, 0, 0.17], [1.12, 0, 0.10], [0, 0, 0.62], [0.09, 0, 0.36], [0.07, 0, -0.42], [0.17, 0, -0.74], [0, 0, -0.76]];
    const faces = [[0, 1, 2], [0, 2, 3], [3, 2, 6], [7, 9, 8], [7, 11, 9], [9, 11, 10]], spots = [], tones = [];
    for (const side of [-1, 1]) for (const face of faces) for (const k of side > 0 ? face : [...face].reverse()) {
      const [x, y, z] = half[k];
      spots.push(side * x, y, z), tones.push(z > 0.42 || z < -0.55 ? 1 : 0);
    }
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(spots, 3)).setAttribute('aWhite', new THREE.Float32BufferAttribute(tones, 1));
    geometry.instanceCount = 5;
    const dice = seeded(29), rounds = new Float32Array(20);
    for (let k = 0; k < 5; k++) rounds.set([lerp(45, 120, dice()), lerp(-60, 34, dice()), lerp(28, 60, dice()), dice() * 40], 4 * k);
    geometry.setAttribute('aRound', new THREE.InstancedBufferAttribute(rounds, 4));
    this.mesh = new THREE.Mesh(geometry, surface({
      side: THREE.DoubleSide,
      uniforms: { uAbout: { value: new THREE.Vector3() } },
      vertexShader: /* glsl */ `
        attribute float aWhite; attribute vec4 aRound; uniform vec3 uAbout; varying vec3 vWorld; varying float vWhite; ${MORNING}
        void main() {
          float way = aRound.w > 20.0 ? 1.0 : -1.0, turn = way * uTime * 9.5 / aRound.z + aRound.w;
          vec3 ahead = vec3(-sin(turn), 0.0, cos(turn)) * way, side = vec3(ahead.z, 0.0, -ahead.x), above = vec3(0.0, 1.0, 0.0);
          float bank = 0.42 * way; vec3 wing = side * cos(bank) + above * sin(bank), lift = above * cos(bank) - side * sin(bank);
          float beat = smoothstep(0.80, 0.95, sin(uTime * 0.23 + aRound.w * 5.0)) * sin(uTime * 13.0 + aRound.w), x = abs(position.x);
          vec3 off = wing * position.x + ahead * position.z + lift * (x * x * 0.10 + beat * x * 0.38);
          vWorld = uAbout + mat3(uValley) * (vec3(aRound.x + cos(turn) * aRound.z, aRound.y + 5.0 * sin(uTime * 0.17 + aRound.w), 60.0 * sin(aRound.w * 3.0) + sin(turn) * aRound.z) + off);
          vWhite = aWhite;
          gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; varying float vWhite; ${MORNING}
        void main() {
          if (inHotel(vWorld)) discard;
          vec3 added, clear = kept(vWorld, vWorld.y - uValley[3].y, added);
          gl_FragColor = vec4(mix(vec3(0.030, 0.021, 0.015), vec3(0.75, 0.74, 0.70), vWhite) * (uShade * 0.7 + uSunColour * 0.35) * clear + added, 1.0);
        }`,
    }));
    this.mesh.frustumCulled = false;
  }
}

/** The Carbon River's valley, two mountainsides of forest, and everything strung between them. */
export class Ropeway {
  constructor(files) {
    const { map } = files;
    Object.assign(files.heaven, { minFilter: THREE.LinearFilter, generateMipmaps: false, wrapS: THREE.RepeatWrapping });
    morning.uSky.value = files.heaven;
    this.near = new Survey(files.nearGround, map.near);
    this.far = new Survey(files.farGround, map.far);
    this.valley = new THREE.Group();
    const paint = painted();
    this.other = files.gondola;
    this.ropes = ropes();
    this.eagles = new Eagles();
    this.valley.add(...['left', 'right'].map((side) => new THREE.Mesh(halt(side, this.near), paint)), this.other);
    this.still = new THREE.Group();
    this.still.add(...forest(files.trees, map, files), ...terrain(this.near, files.nearLight, files.river), ...terrain(this.far, files.farLight, null, map.near));
    this.valley.add(this.still);
    this.group = new THREE.Group();
    this.group.add(this.valley, heavens(), mist(this.near), this.ropes, this.eagles.mesh);
    this.pivot = at(HANGER.out, 0, HANGER.rope);
  }

  /** Puts the valley where it belongs about a cabin that hangs this far to the left, tipped a little about the wheels it hangs from. */
  hang(along, tilt) {
    const { valley, pivot, other } = this, height = ride(along), beyond = HALTS.left[0] + HALTS.right[0] - along;
    valley.rotation.copy(tilt);
    valley.position.copy(at(0, 0, 0)).add(new THREE.Vector3(0, -height, along)).sub(pivot).applyEuler(tilt).add(pivot);
    other.position.set(OTHER, ride(beyond), -beyond);
    valley.updateMatrixWorld(true);
    morning.uValley.value.copy(valley.matrixWorld);
    this.ropes.material.uniforms.uCars.value.set(along, height + HANGER.rope, beyond, ride(beyond) + HANGER.rope);
    this.eagles.mesh.material.uniforms.uAbout.value.copy(at(0, 0, 0));
  }
}
