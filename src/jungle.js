import * as THREE from 'three';
import { Crossing, at, place } from './crossing.js';
import { hangFrom, meshesOf, plainGeometry } from './geometry.js';
import { Hideaway } from './hideaway.js';
import { Partition } from './partition.js';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.treehouse.doorZ;
const EYE = new THREE.Vector3(-WALL_BACK - 7.6, 1.64, DOOR_Z);
const ROOF_END = 7.7;
const RADII = [27, 56, 140, 460];
const PANORAMA = { azimuth: 115, low: -72, high: 58 };
const STRIKE = new THREE.Vector3(0.59, 0.66, -0.59).normalize().multiply(new THREE.Vector3(-1, 1, -1));

const GATE = { out: 9.13, hinge: 1.8, far: 2.7, swing: 2.98 };
const LANTERNS = [at(4.5, -0.35, 1.9), at(6.6, 1.55, 2.0), at(7.9, -2.55, 2.1), at(8.84, 3.14, 0.3), at(13.5, 4.1, 0.2), at(18.4, 6, 2.3)];
const POWERS = [1.5, 1.5, 1.1, 0.9, 0.9, 1.4];

const random = (() => {
  let seed = 4242;
  return () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
})();
const between = (low, high) => low + (high - low) * random();
const hash = (n) => {
  const s = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};

export const weather = {
  uTime: { value: 0 },
  uFlash: { value: new THREE.Vector3() },
  uDusk: { value: 1 },
  uBolt: { value: new THREE.Vector3(0, 0, 0) },
  uLantern: { value: LANTERNS },
  uPower: { value: POWERS },
  uTree: { value: new THREE.Vector3() },
  uThatch: { value: new THREE.Vector3() },
};

export const LANTERN_UNIFORMS = `uniform vec3 uLantern[${LANTERNS.length}]; uniform float uPower[${LANTERNS.length}];`;
export const LANTERN_COUNT = LANTERNS.length;

/** Air between the eye and anything outdoors. */
export const MIST = /* glsl */ `
uniform float uDusk;
uniform vec3 uFlash;
${NOISE}
vec3 mistColour(vec3 ray) {
  float ahead = max(dot(normalize(ray.xz + 1e-5), vec2(-1.0, 0.0)), 0.0);
  float height = (ray.y - 0.02) * 5.0, horizon = exp(-height * height);
  vec3 tone = mix(vec3(0.030, 0.050, 0.060), vec3(0.088, 0.122, 0.150), smoothstep(-0.7, 0.25, ray.y));
  tone += vec3(0.20, 0.105, 0.045) * horizon * ahead * ahead * ahead;
  return tone * uDusk + uFlash * vec3(0.085, 0.105, 0.145) * (0.4 + 0.6 * ahead);
}
float mistAmount(float distance_, vec3 ray) {
  float low = smoothstep(0.12, -0.55, ray.y);
  return 1.0 - exp(-distance_ * (0.0027 + 0.0062 * low));
}
vec3 throughMist(vec3 colour, vec3 world) {
  vec3 ray = world - cameraPosition;
  float distance_ = length(ray);
  ray /= distance_;
  return mix(colour, mistColour(ray), mistAmount(distance_, ray));
}
`;

const DIRECTION = /* glsl */ `
varying vec3 vRay;
void main() {
  vRay = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

function skyDome(texture) {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { ...weather, uSky: { value: texture } },
    vertexShader: DIRECTION,
    fragmentShader: /* glsl */ `
      varying vec3 vRay; uniform float uTime;
      uniform sampler2D uSky; uniform vec3 uBolt;
      ${MIST}
      vec3 cloud(vec3 ray, float drift) {
        float turn = atan(ray.z, -ray.x) + drift;
        vec2 uv = vec2(0.5 - turn / 6.2831853, asin(ray.y) / 3.1415927 + 0.5);
        return textureGrad(uSky, uv, dFdx(ray.xy) * 0.2, dFdy(ray.xy) * 0.2).rgb;
      }
      float channel(float along, float seed) {
        float x = 0.0, size = 0.075, rate = 5.0;
        for (int k = 0; k < 6; k++) { x += size * (noise3(vec3(along * rate, seed, float(k) * 3.1)) - 0.5) * 2.0; size *= 0.52; rate *= 2.1; }
        return x;
      }
      float strand(float gap, float width) { return exp(-pow(gap / width, 2.0)) + 0.10 * exp(-abs(gap) / (width * 9.0)); }
      void main() {
        vec3 ray = normalize(vRay);
        vec3 sky = cloud(ray, uTime * 0.0011) * vec3(0.70, 0.86, 1.10) * 0.62;
        sky += cloud(ray, uTime * 0.0011) * vec3(0.55, 0.22, 0.02) * exp(-pow((ray.y - 0.03) * 9.0, 2.0)) * max(-ray.x, 0.0);
        sky *= uDusk;
        float azimuth = atan(ray.z, -ray.x), lift = asin(ray.y);
        float spread = length(vec2(azimuth - uBolt.x, (lift - 0.42) * 0.8));
        float billow = 0.25 + 1.5 * dot(cloud(ray, uTime * 0.0011), vec3(0.4));
        sky += uFlash * vec3(0.62, 0.72, 1.0) * billow * (0.18 + 1.5 * exp(-spread * spread * 5.0));
        if (uBolt.z > 0.0 && lift > -0.06 && lift < 0.62) {
          float seed = uBolt.y * 91.0;
          float trunk = azimuth - uBolt.x - channel(lift, seed);
          float light_ = strand(trunk, 0.0016 + 0.0012 * lift);
          for (int k = 0; k < 4; k++) {
            float fork = 0.14 + 0.1 * float(k) + 0.05 * hash31(vec3(seed, float(k), 1.0));
            float below = fork - lift;
            if (below > 0.0 && below < 0.22) {
              float side = mod(float(k), 2.0) * 2.0 - 1.0;
              light_ += 0.5 * (1.0 - below / 0.22) * strand(azimuth - uBolt.x - channel(fork, seed) - side * below * 0.75 - (channel(lift * 1.3, seed + 7.0 * float(k + 1)) - channel(fork * 1.3, seed + 7.0 * float(k + 1))) * 0.8, 0.0011);
            }
          }
          sky += vec3(0.72, 0.80, 1.0) * light_ * uBolt.z * 5.0 * smoothstep(0.62, 0.45, lift);
        }
        gl_FragColor = vec4(mix(mistColour(ray), sky, smoothstep(-0.03, 0.16, ray.y)), 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), material);
  dome.renderOrder = -30;
  return dome;
}

const shell = (radius) => new THREE.SphereGeometry(radius, 72, 48);

function painting(index, colour, effects, { near, far }) {
  const { azimuth, low, high } = PANORAMA;
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { ...weather, uColour: { value: colour }, uEffects: { value: effects }, uSpan: { value: new THREE.Vector2(near, far) }, uSway: { value: [0.0011, 0.0006, 0.0002, 0][index] } },
    vertexShader: DIRECTION,
    fragmentShader: /* glsl */ `
      varying vec3 vRay; uniform float uTime;
      uniform sampler2D uColour, uEffects; uniform vec2 uSpan; uniform float uSway;
      ${MIST}
      void main() {
        vec3 ray = normalize(vRay);
        float turn = degrees(atan(-ray.z, -ray.x)), lift = degrees(asin(ray.y));
        if (abs(turn) > ${azimuth.toFixed(1)}) turn = sign(turn) * (${(2 * azimuth).toFixed(1)} - abs(turn));
        vec2 uv = vec2((turn + ${azimuth.toFixed(1)}) / ${(2 * azimuth).toFixed(1)}, (lift - ${low.toFixed(1)}) / ${(high - low).toFixed(1)});
        float gust = 0.55 + 0.45 * sin(uTime * 0.31 + turn * 0.03);
        uv += uSway * gust * vec2(sin(uTime * 1.7 + uv.x * 190.0 + uv.y * 70.0) + 0.6 * sin(uTime * 2.9 + uv.x * 420.0), 0.5 * sin(uTime * 1.3 + uv.y * 240.0 + uv.x * 90.0));
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) discard;
        vec4 painted = texture2D(uColour, uv);
        if (painted.a < 0.004) discard;
        vec3 effects = texture2D(uEffects, uv).rgb;
        float distance_ = mix(uSpan.x, uSpan.y, clamp(pow(effects.g, 0.4545) / painted.a, 0.0, 1.0));
        vec3 leaves = painted.rgb * painted.rgb * 0.30 + painted.rgb * 0.52;
        vec3 colour = leaves * vec3(0.86, 0.94, 0.90) * uDusk * 0.62;
        colour += uFlash * vec3(0.66, 0.78, 1.0) * effects.r * 0.62 * (0.45 + painted.rgb * 1.6);
        colour += vec3(1.0, 0.44, 0.13) * effects.b * 1.5;
        float drift = fbm(vec3(ray.xz * 3.2 / (1.4 + ray.y), 0.0) * (1.0 + 30.0 / distance_) + vec3(uTime * 0.012, 0.0, uTime * 0.006), 4);
        float fog = mistAmount(distance_, ray);
        fog = clamp(fog + (drift - 0.42) * 1.15 * smoothstep(0.22, -0.18, ray.y) * smoothstep(15.0, 90.0, distance_), 0.0, 1.0);
        gl_FragColor = vec4(mix(colour, mistColour(ray) * painted.a, fog), painted.a);
      }`,
  });
  const mesh = new THREE.Mesh(shell(RADII[index]), material);
  mesh.renderOrder = -10 - index * 4;
  return mesh;
}

/** Slow sheets of vapour between the painted layers, streaked by distant rain. */
function vapour(radius, order, strength, rain) {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    transparent: true,
    depthWrite: false,
    uniforms: { ...weather, uStrength: { value: strength }, uRain: { value: rain } },
    vertexShader: DIRECTION,
    fragmentShader: /* glsl */ `
      varying vec3 vRay; uniform float uTime;
      uniform float uStrength, uRain;
      ${MIST}
      void main() {
        vec3 ray = normalize(vRay);
        float turn = atan(-ray.z, -ray.x);
        float bank = fbm(vec3(turn * 3.4 + uTime * 0.02, ray.y * 7.0 - uTime * 0.006, ${radius.toFixed(1)}), 5);
        float veil = smoothstep(0.40, 0.72, bank) * smoothstep(0.30, -0.25, ray.y) * uStrength;
        float slant = turn * 95.0 + ray.y * 9.0;
        float fall = noise3(vec3(slant * 2.6, ray.y * 7.0 + uTime * 5.5, floor(slant * 0.11)));
        float sheet = 0.35 + 0.65 * noise3(vec3(turn * 5.0 - uTime * 0.25, ray.y * 1.5, 3.0));
        veil += uRain * smoothstep(0.60, 0.92, fall) * sheet * smoothstep(-0.9, 0.1, ray.y);
        gl_FragColor = vec4(mistColour(ray) * 1.35 + uFlash * 0.12, clamp(veil, 0.0, 0.8));
      }`,
  });
  const mesh = new THREE.Mesh(shell(radius), material);
  mesh.renderOrder = order;
  return mesh;
}

const LEAF_LIGHT = /* glsl */ `
vec3 facing = inverseTransformDirection(normal, viewMatrix);
vec3 toEye = normalize(cameraPosition - vWorld);
vec3 skyTone = vec3(0.21, 0.29, 0.34) * uDusk;
irradiance += skyTone * vClear * (0.4 + 0.6 * max(facing.y, 0.0)) * 3.4;
irradiance += skyTone * vec3(0.8, 1.15, 0.45) * vClear * max(-facing.y, 0.0) * 2.0;
for (int k = 0; k < ${LANTERNS.length}; k++) {
  vec3 toLamp = uLantern[k] - vWorld;
  float reach = dot(toLamp, toLamp);
  toLamp *= inversesqrt(reach);
  float facingLamp = dot(facing, toLamp);
  irradiance += vec3(1.0, 0.56, 0.26) * uPower[k] * (max(facingLamp, 0.0) + 0.45 * max(-facingLamp, 0.0)) * 3.4 / (0.25 + reach);
}
float struck = dot(facing, vec3(${STRIKE.toArray().map((v) => v.toFixed(4))}));
irradiance += uFlash * vec3(0.72, 0.84, 1.0) * (max(struck, 0.0) + 0.7 * max(-struck, 0.0) * vec3(0.7, 1.0, 0.5)) * (0.15 + vClear) * 3.0;
vec3 bounce = reflect(-toEye, facing);
float rim = 0.05 + 0.95 * pow(1.0 - max(dot(facing, toEye), 0.0), 5.0);
vec3 wetShine = (skyTone * 2.0 + uFlash * 1.2) * smoothstep(-0.1, 0.8, bounce.y) * vClear * rim * 1.3;
`;

function foliage(source) {
  const material = new THREE.MeshStandardMaterial({
    name: source.name, map: source.map, normalMap: source.normalMap, roughness: 0.5, metalness: 0,
    alphaTest: source.alphaTest || (source.transparent ? 0.4 : 0.35), side: THREE.DoubleSide,
  });
  if (material.map) material.map.anisotropy = 8;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, weather);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aClear; varying float vClear; varying vec3 vWorld; uniform float uTime;')
      .replace('#include <project_vertex>', /* glsl */ `
        vec3 root = instanceMatrix[3].xyz;
        float gust = 0.6 + 0.4 * sin(uTime * 0.37 + root.x * 0.13 + root.z * 0.17);
        float limber = dot(position, position);
        float beat = uTime * 1.9 + root.x * 1.7 + root.z * 2.3;
        float patter = pow(max(sin(uTime * 2.3 + root.x * 9.1 + position.x * 7.0 + position.z * 5.0), 0.0), 24.0);
        transformed += (vec3(sin(beat), 0.35 * sin(beat * 1.37 + 1.0), cos(beat * 0.83)) * 0.032 * gust + vec3(0.0, -0.022, 0.0) * patter) * min(limber, 1.6);
        #include <project_vertex>
        vWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
        vClear = aClear;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying float vClear; varying vec3 vWorld; uniform vec3 uLantern[${LANTERNS.length}]; uniform float uPower[${LANTERNS.length}];\n${MIST}`)
      .replace('#include <lights_fragment_maps>', LEAF_LIGHT)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = throughMist(gl_FragColor.rgb + wetShine, vWorld);');
  };
  return material;
}

function plantAll(models, placements) {
  const group = new THREE.Group();
  group.position.z = ROOMS.treehouse.shift;
  const materials = new Map();
  for (const [name, list] of Object.entries(placements)) {
    const meshes = [];
    models.getObjectByName(name).traverse((node) => node.isMesh && meshes.push(node));
    const clear = new THREE.InstancedBufferAttribute(Float32Array.from(list, (entry) => entry[16]), 1);
    for (const mesh of meshes) {
      if (!materials.has(mesh.material)) materials.set(mesh.material, foliage(mesh.material));
      const geometry = plainGeometry(mesh).clone();
      geometry.setAttribute('aClear', clear);
      const crowd = new THREE.InstancedMesh(geometry, materials.get(mesh.material), list.length);
      list.forEach((entry, index) => crowd.setMatrixAt(index, new THREE.Matrix4().fromArray(entry)));
      crowd.frustumCulled = false;
      group.add(crowd);
    }
  }
  return group;
}

/** The hallway runs through the space the forest grows in. The cut falls inside the wall, just behind the door leaf. */
const OUT_OF_HALLWAY = [[-1, 0, -WALL_BACK + 0.05], [1, 0, -3], [0, -1, -0.3], [0, 1, -3]].map(([x, y, constant]) => new THREE.Plane(new THREE.Vector3(x, y, 0), constant));

function keepOutOfHallway(forest) {
  forest.traverse((node) => node.isMesh && Object.assign(node.material, { clippingPlanes: OUT_OF_HALLWAY, clipIntersection: true }));
  return forest;
}

/** Backs the plank door, so no daylight shows between its boards or round its edges. */
function sealDoor(treehouse) {
  let leaf = null;
  treehouse.traverse((node) => (leaf ??= /^door_\d+_inner/.test(node.name) ? node : null));
  leaf.updateWorldMatrix(true, false);
  const backing = new THREE.Mesh(new THREE.BoxGeometry(0.003, 2.11, 0.945), new THREE.MeshBasicMaterial({ color: 0x0b0906 }));
  backing.position.set(-WALL_BACK + 0.043, 1.056, DOOR_Z);
  leaf.attach(backing);
}

const SHELTER = /* glsl */ `
uniform vec3 uTree, uThatch;
bool sheltered(vec3 p) {
  vec3 q = p - uTree; float bole = length(q.xz);
  if (bole < uThatch.z && q.y > -0.2 && q.y < uThatch.x + 0.2 - uThatch.y * (bole - 1.0)) return true;
  float out_ = ${(-WALL_BACK).toFixed(2)} - p.x, across = abs(p.z - ${DOOR_Z.toFixed(1)});
  if (out_ < 0.4) return true;
  return out_ < ${(ROOF_END + 0.15).toFixed(2)} && across < 4.55 && p.y < 4.5 - 0.537 * across && p.y > -0.2;
}
`;

const LAMP_GLOW = /* glsl */ `
vec3 lampGlow(vec3 p) {
  vec3 sum = vec3(0.0);
  for (int k = 0; k < ${LANTERNS.length}; k++) { vec3 d = uLantern[k] - p; sum += vec3(1.0, 0.56, 0.26) * uPower[k] / (0.5 + dot(d, d)); }
  return sum;
}
`;

function rain(count) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, random), 4));
  geometry.instanceCount = count;
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    uniforms: weather,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed;
      uniform float uTime, uDusk; uniform vec3 uFlash; uniform vec3 uLantern[${LANTERNS.length}]; uniform float uPower[${LANTERNS.length}];
      varying vec3 vGlow; varying vec2 vUv;
      ${SHELTER} ${LAMP_GLOW}
      void main() {
        vec3 room = vec3(20.0, 15.0, 20.0);
        float speed = 8.0 + 2.5 * aSeed.w;
        vec3 wind = vec3(0.9, -speed, 0.5);
        vec3 p = aSeed.xyz * room + wind * uTime;
        p = cameraPosition + mod(p - cameraPosition, room) - room * 0.5;
        vec3 fall = normalize(wind), toEye = normalize(cameraPosition - p);
        vec3 side = normalize(cross(fall, toEye));
        float away = distance(cameraPosition, p);
        float wide = max(0.0011, away * 0.00055);
        vec3 corner = p + side * position.x * wide - fall * position.y * (0.16 + 0.2 * aSeed.w);
        vGlow = (vec3(0.10, 0.13, 0.15) * uDusk + uFlash * vec3(0.5, 0.6, 0.8) * 0.8 + lampGlow(p) * 0.45) * smoothstep(0.35, 1.4, away) * smoothstep(10.0, 6.0, away) * min(1.0, 0.0011 / (away * 0.00055) + 0.35);
        vUv = position.xy;
        gl_Position = sheltered(p) || sheltered(corner) ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(corner, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vGlow; varying vec2 vUv;
      void main() { gl_FragColor = vec4(vGlow * max(1.0 - vUv.x * vUv.x, 0.0) * smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.5, vUv.y), 1.0); }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}

/** Water running off the thatch: each bead swells on its straw, lets go and accelerates. */
function drips() {
  const starts = [];
  const eave = 4.6;
  for (const side of [-1, 1]) for (let k = 0; k < 150; k++) starts.push([at(between(0.4, ROOF_END + 0.1), side * (eave + between(-0.05, 0.1)), 1.78 + between(-0.06, 0.05)), -14]);
  for (let k = 0; k < 90; k++) {
    const across = between(-4.4, 4.4);
    starts.push([at(ROOF_END + between(0.12, 0.3), across, 4.3 - 0.537 * Math.abs(across) + between(-0.16, 0)), Math.abs(across) < 3.55 ? 0 : -14]);
  }
  for (let k = 0; k < 130; k++) {
    const turn = random() * 6.283, reach = weather.uThatch.value.z + between(0, 0.12);
    starts.push([weather.uTree.value.clone().add(new THREE.Vector3(reach * Math.cos(turn), 2.24 + between(-0.05, 0.05), reach * Math.sin(turn))), -14]);
  }
  for (let k = 0; k < 90; k++) starts.push([at(between(6, 13), between(-9, 9), between(3, 8)), -14]);
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aStart', new THREE.InstancedBufferAttribute(Float32Array.from(starts.flatMap(([p, floor]) => [p.x, p.y, p.z, floor])), 4));
  geometry.setAttribute('aBeat', new THREE.InstancedBufferAttribute(Float32Array.from(starts.flatMap(() => [random(), between(0.9, 2.6)])), 2));
  geometry.instanceCount = starts.length;
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: weather,
    vertexShader: /* glsl */ `
      attribute vec4 aStart; attribute vec2 aBeat;
      uniform float uTime, uDusk; uniform vec3 uFlash; uniform vec3 uLantern[${LANTERNS.length}]; uniform float uPower[${LANTERNS.length}];
      varying vec3 vGlow; varying vec2 vUv;
      ${LAMP_GLOW}
      void main() {
        float age = fract(uTime / aBeat.y + aBeat.x) * aBeat.y;
        float hold = 0.35 * aBeat.y, fall = max(age - hold, 0.0);
        float drop_ = 4.9 * fall * fall, speed = 9.8 * fall;
        vec3 p = aStart.xyz - vec3(0.0, drop_, 0.0);
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - p));
        float swell = min(age / hold, 1.0);
        float wide = 0.0032 * swell * (fall > 0.0 ? 0.7 : 1.0), tall = 0.007 * swell + min(speed * 0.022, 0.16);
        vec3 corner = p + side * position.x * max(wide, distance(cameraPosition, p) * 0.0005) + vec3(0.0, position.y * tall, 0.0);
        vGlow = vec3(0.24, 0.31, 0.36) * uDusk + uFlash * 0.9 + lampGlow(p) * 0.9;
        vUv = position.xy;
        gl_Position = p.y < aStart.w ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(corner, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vGlow; varying vec2 vUv;
      void main() { gl_FragColor = vec4(vGlow * max(1.0 - vUv.x * vUv.x, 0.0) * smoothstep(0.0, 0.15, vUv.y) * smoothstep(1.0, 0.4, vUv.y), 1.0); }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}

/** Tiny crowns where rain hits the open boards and the handrail. */
function splashes(count) {
  const positions = [];
  for (let k = 0; k < count; k++) {
    const rail = k % 4 === 0;
    const spot = rail ? at(9.14, between(-3.4, 1.7), 1.1) : at(between(ROOF_END + 0.1, 9.05), between(-3.4, 3.4), 0.006);
    positions.push(spot.x, spot.y, spot.z);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(Array.from({ length: count }, random), 1));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { ...weather, uPixels: { value: 900 } },
    vertexShader: /* glsl */ `
      attribute float aSeed; uniform float uTime, uDusk, uPixels; uniform vec3 uFlash; uniform vec3 uLantern[${LANTERNS.length}]; uniform float uPower[${LANTERNS.length}];
      varying float vAge; varying vec3 vGlow;
      ${LAMP_GLOW}
      void main() {
        float beat = uTime * (2.2 + aSeed) + aSeed * 40.0;
        vAge = fract(beat);
        vec3 p = position;
        float turn = floor(beat);
        if (p.y < 0.5) p.xz += (fract(sin(vec2(turn, turn + 3.7) * (12.9 + aSeed * 60.0)) * 4375.5) - 0.5) * vec2(0.5, 0.9);
        else p.z += fract(sin(turn * (17.1 + aSeed * 50.0)) * 4375.5) - 0.5;
        p.x = clamp(p.x, ${at(9.16, 0, 0).x.toFixed(2)}, ${at(ROOF_END, 0, 0).x.toFixed(2)});
        vec4 view = viewMatrix * vec4(p + vec3(0.0, 0.012, 0.0), 1.0);
        vGlow = vec3(0.2, 0.26, 0.3) * uDusk + uFlash * 0.8 + lampGlow(p) * 0.6;
        gl_Position = projectionMatrix * view;
        gl_PointSize = uPixels * 0.05 / -view.z;
      }`,
    fragmentShader: /* glsl */ `
      varying float vAge; varying vec3 vGlow;
      void main() {
        if (vAge > 0.3) discard;
        float t = vAge / 0.3;
        vec2 p = (gl_PointCoord - 0.5) * 2.0;
        p.y = -p.y;
        float arc = abs(p.y - (1.0 - pow(p.x / (0.25 + 0.65 * t), 2.0)) * 0.55 * sin(t * 3.14));
        float beads = 0.45 + 0.55 * sin(p.x * 26.0);
        float spark = smoothstep(0.16, 0.0, arc) * beads * step(abs(p.x), 0.25 + 0.65 * t);
        gl_FragColor = vec4(vGlow * spark * (1.0 - t), 1.0);
      }`,
  });
  const mesh = new THREE.Points(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  return mesh;
}

function fireflies(count) {
  const homes = [];
  const seeds = [];
  for (let k = 0; k < count; k++) {
    const spot = k < 9 ? at(between(1.5, 7.5), between(-2.6, 2.6), between(1.1, 2.4)) : at(between(8, 19), between(-10, 10), between(-3.5, 3.4));
    if (k >= 9 && spot.distanceTo(weather.uTree.value) < 6) spot.y -= 6;
    homes.push(...spot.toArray());
    seeds.push(random(), random());
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(homes, 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(seeds, 2));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { ...weather, uPixels: { value: 900 } },
    vertexShader: /* glsl */ `
      attribute vec2 aSeed; uniform float uTime, uPixels; varying float vGlow;
      void main() {
        float t = uTime * (0.16 + 0.12 * aSeed.x) + aSeed.y * 60.0;
        vec3 p = position + vec3(sin(t * 1.3) + 0.5 * sin(t * 3.1 + 1.0), 0.55 * sin(t * 1.9 + 2.0) + 0.2 * sin(t * 4.3), cos(t * 1.1) + 0.5 * cos(t * 2.7)) * 0.75;
        float pulse = sin(uTime * (0.9 + aSeed.x) + aSeed.y * 6.28);
        vGlow = smoothstep(0.15, 0.95, pulse);
        vec4 view = viewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * view;
        gl_PointSize = clamp(uPixels * 0.075 / -view.z, 3.0, 60.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vGlow;
      void main() {
        float r = length(gl_PointCoord - 0.5) * 2.0;
        float light_ = exp(-r * r * 90.0) * 9.0 + exp(-r * r * 9.0) * 0.32 * smoothstep(1.0, 0.7, r);
        gl_FragColor = vec4(vec3(0.72, 1.0, 0.24) * light_ * vGlow, 1.0);
      }`,
  });
  const mesh = new THREE.Points(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  return mesh;
}

/** A scarlet macaw as one mesh: `aWing` is the signed distance along the wing, used for flapping. */
function macawGeometry() {
  const positions = [], colours = [], wings = [], index = [];
  const colour = new THREE.Color();
  const vertex = (x, y, z, hex, wing = 0) => {
    positions.push(x, y, z);
    colours.push(...colour.set(hex).toArray());
    wings.push(wing);
    return positions.length / 3 - 1;
  };
  const RED = '#b3140c', YELLOW = '#d99a12', BLUE = '#123f9c', WHITE = '#e9dfd2', BLACK = '#161210', TEAL = '#1b6f8c';
  const rings = [[0.27, 0.004, BLACK, -0.035], [0.255, 0.018, WHITE, -0.012], [0.225, 0.038, WHITE, 0.004], [0.18, 0.046, RED, 0.008], [0.12, 0.05, RED, 0], [0.04, 0.066, RED, -0.006], [-0.06, 0.062, RED, -0.006], [-0.15, 0.04, RED, 0], [-0.24, 0.026, BLUE, 0.004], [-0.45, 0.017, RED, 0.002], [-0.66, 0.003, RED, 0]];
  const sides = 12;
  const loops = rings.map(([z, r, hex, lift]) => Array.from({ length: sides }, (_, k) => {
    const t = (k / sides) * Math.PI * 2;
    const flat = z < -0.2 ? 0.35 : 1;
    return vertex(Math.cos(t) * r * (z < -0.2 ? 1.5 : 1), Math.sin(t) * r * flat + lift, z, hex);
  }));
  for (let j = 0; j + 1 < loops.length; j++) for (let k = 0; k < sides; k++) {
    const a = loops[j][k], b = loops[j][(k + 1) % sides], c = loops[j + 1][(k + 1) % sides], d = loops[j + 1][k];
    index.push(a, b, c, a, c, d);
  }
  const spans = [0, 0.09, 0.18, 0.28, 0.38, 0.47, 0.54];
  const front = [0.1, 0.125, 0.13, 0.11, 0.07, 0.0, -0.09];
  const back = [-0.1, -0.12, -0.12, -0.13, -0.16, -0.18, -0.14];
  for (const side of [-1, 1]) {
    const rows = spans.map((s, k) => [0, 0.3, 0.55, 0.8, 1].map((f) => {
      const hex = f < 0.42 ? (s > 0.4 ? BLUE : RED) : f < 0.65 ? (s > 0.36 ? BLUE : YELLOW) : s < 0.06 ? TEAL : BLUE;
      const feather = f === 1 ? 0.014 * ((k % 2) * 2 - 1) : 0;
      return vertex(side * (0.035 + s), 0.03 + 0.02 * Math.sin(f * 3) - 0.01 * f, front[k] + (back[k] - front[k]) * f + feather, hex, side * s);
    }));
    for (let k = 0; k + 1 < rows.length; k++) for (let f = 0; f < 4; f++) index.push(rows[k][f], rows[k + 1][f], rows[k + 1][f + 1], rows[k][f], rows[k + 1][f + 1], rows[k][f + 1]);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colours, 3));
  geometry.setAttribute('aWing', new THREE.Float32BufferAttribute(wings, 1));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

class Macaws {
  constructor() {
    const count = 5;
    const geometry = macawGeometry();
    this.beat = new THREE.InstancedBufferAttribute(new Float32Array(count * 2), 2);
    geometry.setAttribute('aBeat', this.beat);
    const material = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      vertexColors: true,
      uniforms: weather,
      vertexShader: /* glsl */ `
        attribute float aWing; attribute vec2 aBeat;
        varying vec3 vWorld; varying vec3 vFacing; varying vec3 vTint;
        void main() {
          vec3 p = position, n = normal;
          float s = abs(aWing) / 0.54, side = sign(aWing);
          float lift = aBeat.y * (sin(aBeat.x) * 0.68 + 0.2) + aBeat.y * s * 0.3 * sin(aBeat.x - 1.0) + (1.0 - aBeat.y) * 0.13;
          if (s > 0.0) {
            float reach = abs(p.x);
            p.x = side * reach * cos(lift * s);
            p.y += reach * sin(lift * s);
            n = normalize(vec3(-side * sin(lift), cos(lift), 0.1));
          }
          vec4 world = modelMatrix * instanceMatrix * vec4(p, 1.0);
          vWorld = world.xyz; vFacing = mat3(instanceMatrix) * n; vTint = color;
          gl_Position = projectionMatrix * viewMatrix * world;
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; varying vec3 vFacing; varying vec3 vTint;
        ${MIST}
        void main() {
          vec3 normal = normalize(vFacing) * (gl_FrontFacing ? 1.0 : -1.0);
          vec3 light_ = vec3(0.30, 0.38, 0.43) * uDusk * (0.55 + 0.45 * normal.y) + uFlash * (0.35 + 0.65 * max(normal.y, 0.0)) * 0.9;
          gl_FragColor = vec4(throughMist(vTint * light_ * 1.5, vWorld), 1.0);
        }`,
    });
    this.mesh = new THREE.InstancedMesh(geometry, material, count);
    this.mesh.frustumCulled = false;
    this.routes = [
      [at(36, 26, 9), at(29, 13, 8.4), at(18.4, 0.6, 6.4), at(20.6, -14.1, 2.6), at(34, -32, -2)],
      [at(70, -30, -14), at(46, -12, -9), at(38, 4, -7), at(42, 20, -4), at(62, 42, 2)],
      [at(23, -24.3, 0.4), at(18.7, -8.1, 1.5), at(18.6, 0.1, 2.8), at(27.1, -3.2, 3.8), at(44, 16, 6.5)],
    ].map((points) => new THREE.CatmullRomCurve3(points));
    this.spot = new THREE.Vector3();
    this.ahead = new THREE.Vector3();
    this.pose = new THREE.Object3D();
  }

  update(time) {
    const cycle = 26;
    const flight = Math.floor(time / cycle);
    const route = this.routes[flight % this.routes.length];
    const length = route.getLength();
    const flock = 2 + Math.floor(hash(flight) * 4);
    for (let k = 0; k < this.mesh.count; k++) {
      const travelled = (((time % cycle) - 3 - k * 0.45) * 9.5) / length;
      const flying = k < flock && travelled > 0 && travelled < 0.995;
      if (flying) {
        route.getPointAt(travelled, this.spot);
        route.getPointAt(Math.min(travelled + 0.005, 1), this.ahead);
        const shift = new THREE.Vector3(hash(k + 1) - 0.5, hash(k + 9) - 0.5, hash(k + 5) - 0.5).multiplyScalar(k ? 2.6 : 0);
        const phase = time * (17 + hash(k)) + k * 2;
        this.spot.add(shift).y += 0.05 * Math.sin(phase - 1.4);
        this.pose.position.copy(this.spot);
        this.pose.up.set(0, 1, 0);
        this.pose.lookAt(this.ahead.add(shift));
        this.pose.scale.setScalar(1.05);
        const glide = THREE.MathUtils.smoothstep(Math.sin(time * 0.9 + k * 1.7), 0.55, 0.9);
        this.beat.setXY(k, phase, 1 - glide);
      } else this.pose.scale.setScalar(0);
      this.pose.updateMatrix();
      this.mesh.setMatrixAt(k, this.pose.matrix);
    }
    this.mesh.instanceMatrix.needsUpdate = true;
    this.beat.needsUpdate = true;
  }
}

/** One strike per cycle, each a stutter of return strokes. Returns brightness and the strike being shown. */
const CYCLE = 11;
export function lightning(time) {
  const strike = Math.floor(time / CYCLE);
  const start = strike * CYCLE + 1 + hash(strike) * (CYCLE - 4);
  let brightness = 0;
  let stroke = start;
  for (let k = 0; k < 2 + Math.floor(hash(strike + 0.3) * 4); k++) {
    const age = time - stroke;
    if (age > 0) brightness += (0.45 + 0.75 * hash(strike * 7 + k)) * Math.exp(-age * (k === 2 ? 5 : 13));
    stroke += 0.05 + 0.17 * hash(strike * 3.1 + k);
  }
  return { strike, start, brightness, azimuth: (hash(strike + 0.7) - 0.5) * 1.5, near: hash(strike + 0.9), bolt: hash(strike + 0.5) < 0.62 };
}

/** The trunk behind the bed is a piece of the tree outside, and above the thatch the tree itself shows. */
function trimTrunk(house) {
  const roof = ([, across]) => 4.32 - 0.537 * Math.abs(across), corner = new THREE.Vector3();
  for (const mesh of meshesOf(house)) {
    if (mesh.material.name !== 'bark') continue;
    const { position } = mesh.geometry.attributes, { index } = mesh.geometry;
    mesh.updateWorldMatrix(true, false);
    const above = Array.from({ length: position.count }, (_, k) => {
      corner.fromBufferAttribute(position, k).applyMatrix4(mesh.matrixWorld);
      const spot = place(corner.x, corner.z);
      return spot[0] < 0.3 && corner.y > roof(spot);
    });
    const kept = [];
    for (let k = 0; k < index.count; k += 3) {
      const triangle = [index.getX(k), index.getX(k + 1), index.getX(k + 2)];
      if (!triangle.every((vertex) => above[vertex])) kept.push(...triangle);
    }
    mesh.geometry.setIndex(kept);
  }
}

/** The same wood, greyer for being out in the rain. */
function weathered(source, interior) {
  const { onBeforeCompile, customProgramCacheKey, defines } = source;
  const material = Object.assign(source.clone(), { onBeforeCompile, customProgramCacheKey, defines });
  material.color.multiplyScalar(0.5);
  for (const kept of [interior.materials, interior.probeMaterials]) if (kept.has(source)) kept.add(material);
  return material;
}

/** Planks lashed into a gate, that swings in over the balcony. */
function bridgeGate(leaf, sounds) {
  const { out, hinge, far, swing } = GATE, wide = far - hinge;
  const box = (u0, v0, u1, v1) => new THREE.Box3().setFromPoints([at(u0, v0, 0), at(u1, v1, 1.05)]);
  const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });
  return new Partition({
    leaf, half: 0.5,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - out, v - (hinge + far) / 2]; },
    move: (open) => (leaf.rotation.y = swing * open),
    shut: [footprint(box(out - 0.05, hinge, out + 0.03, far))],
    ajar: [footprint(box(out - 0.16, hinge - wide, out + 0.03, hinge))],
    onMove: () => sounds.porchDoor(),
    onShut: () => sounds.screenShut(),
  });
}

export class Jungle {
  constructor({ treehouse, canopy, station, plants, placements, textures, layers, facts, sizes, interiors, night, sounds }) {
    this.group = new THREE.Group();
    this.sounds = sounds;
    this.onThunder = (near) => sounds.thunder(near, 'treehouse', 1 - sounds.muffled);
    weather.uTree.value.copy(at(...facts.hub));
    weather.uThatch.value.set(...facts.roof);
    keepOutOfHallway(treehouse);
    sealDoor(treehouse);
    trimTrunk(treehouse);
    this.heard = null;
    this.crossing = new Crossing(facts);
    this.gate = bridgeGate(hangFrom(treehouse.getObjectByName('door_bridge'), at(GATE.out, GATE.hinge, 0)), sounds);
    this.hideaway = new Hideaway({ house: station, facts, interior: interiors.station, night, moths: textures.moths, sizes, sounds, crossing: this.crossing, flash: weather.uFlash });
    for (const mesh of meshesOf(treehouse.getObjectByName('door_bridge'))) mesh.material = weathered(mesh.material, interiors.treehouse);
    this.partitions = [this.gate, ...this.hideaway.touched];
    const backdrop = new THREE.Group();
    this.backdrop = backdrop;
    backdrop.position.copy(EYE);
    backdrop.add(skyDome(textures.jungleSky));
    for (let k = 0; k < 4; k++) backdrop.add(painting(k, textures[`jungle${k}`], textures[`jungle${k}Fx`], layers[k]));
    backdrop.add(vapour(300, -20, 0.75, 0), vapour(100, -16, 0.6, 0.1), vapour(42, -12, 0.42, 0.14), vapour(16, -8, 0.16, 0.12));
    this.macaws = new Macaws();
    this.points = [splashes(170), fireflies(120)];
    this.weatherOnly = [rain(5200), drips(), ...this.points];
    this.group.add(backdrop, station, this.hideaway.group, keepOutOfHallway(canopy), keepOutOfHallway(plantAll(plants, placements)), this.macaws.mesh, ...this.weatherOnly);
  }

  resize(height, fov) {
    const pixels = height / Math.tan(THREE.MathUtils.degToRad(fov / 2)) / 2;
    for (const cloud of this.points) cloud.material.uniforms.uPixels.value = pixels;
    this.hideaway.uniforms.uPixels.value = pixels;
  }

  floor(x, z) {
    return this.crossing.height(...place(x, z));
  }

  confine(position) {
    const kept = at(...this.crossing.confine(...place(position.x, position.z)), 0);
    position.x = kept.x;
    position.z = kept.z;
  }

  underfoot(x, z) {
    return this.crossing.swing(...place(x, z)) > 0 ? 'bridge' : 'boards';
  }

  /** The bridge gives underfoot and sways in the wind. */
  drift(camera, player, time) {
    const loose = this.crossing.swing(...place(player.position.x, player.position.z));
    if (!loose) return;
    camera.position.y += loose * (0.022 * player.sway * Math.sin(player.stride) + 0.008 * Math.sin(time * 1.9));
    camera.rotation.z += loose * (0.006 * Math.sin(time * 1.15) + 0.007 * player.sway * Math.sin(player.stride / 2));
  }

  update(time, eye) {
    weather.uTime.value = time;
    const { strike, start, brightness, azimuth, near, bolt } = lightning(time);
    const power = brightness * (0.45 + 0.75 * near);
    weather.uFlash.value.setScalar(power);
    weather.uBolt.value.set(azimuth, hash(strike), bolt ? Math.min(1, brightness) : 0);
    if (time > start && this.heard !== strike) {
      if (this.heard !== null) this.onThunder(near);
      this.heard = strike;
    }
    this.macaws.update(time);
    this.gate.update(time, eye);
    this.hideaway.update(time, eye);
    POWERS[POWERS.length - 1] = 1.4 * this.hideaway.lamp;
    const [out] = place(eye.x, eye.z), follow = 0.85 * THREE.MathUtils.smoothstep(out, 9, 19);
    this.backdrop.position.lerpVectors(EYE, eye, follow).setY(EYE.y);
  }
}
