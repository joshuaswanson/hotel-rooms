import * as THREE from 'three';
import { at } from './discolight.js';
import { meshesOf } from './geometry.js';
import { NOISE } from './glsl.js';

const { clamp, degToRad, smoothstep } = THREE.MathUtils;
/** The same lie of the land as pipeline/clearing_plan.py. */
const RIVER = { u: 16.6, sway: 0.8, wave: 0.32, half: 1.30, level: -0.50 }, BRIDGE = { half: 0.66, reach: 2.05, rise: 0.46 }, LIMIT = { out: 23.2, side: 7.6 }, SILL = -0.05;
const BANK = RIVER.half + 0.42, WALL = 7.8, STEP = { out: 8.42, half: 0.86 };
const SUN = at(Math.cos(degToRad(27)) * Math.cos(degToRad(15)), Math.cos(degToRad(27)) * Math.sin(degToRad(15)), Math.sin(degToRad(27))).sub(at(0, 0, 0));

export const sky = { uSkyTime: { value: 0 }, uSunWay: { value: SUN } };
/** An evening the colour of sherbet. */
export const SHERBET = /* glsl */ `
  uniform float uSkyTime; uniform vec3 uSunWay; ${NOISE}
  vec3 openSky(vec3 ray) {
    float up = max(ray.y, 0.0), toward = max(dot(ray, uSunWay), 0.0);
    vec3 colour = mix(vec3(1.35, 0.74, 0.46), vec3(1.02, 0.46, 0.62), smoothstep(0.0, 0.24, up));
    colour = mix(colour, vec3(0.26, 0.38, 0.88), smoothstep(0.14, 0.75, up));
    return colour + vec3(1.5, 0.75, 0.32) * (0.40 * pow(toward, 7.0) + 0.9 * pow(toward, 60.0));
  }`;

function heaven() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: sky,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */ `varying vec3 vRay; ${SHERBET}
      float puff(vec3 p) { return fbm(p, 5) + 0.35 * abs(noise3(p * 2.7) - 0.5); }
      void main() {
        vec3 ray = normalize(vRay), colour = openSky(ray);
        float toward = max(dot(ray, uSunWay), 0.0);
        if (ray.y > 0.02) {
          vec2 plane = ray.xz / (ray.y + 0.16);
          vec3 p = vec3(plane * 1.25 + vec2(uSkyTime * 0.006, 0.0), 2.0);
          float here = puff(p), thick = smoothstep(0.50, 0.72, here);
          float sunny = clamp(0.55 + 3.2 * (here - puff(p + vec3(uSunWay.x, uSunWay.z, 0.0) * 0.16)), 0.0, 1.0);
          vec3 floss = mix(vec3(0.72, 0.36, 0.62), vec3(1.60, 0.95, 0.86), sunny) + vec3(1.4, 0.75, 0.40) * pow(toward, 5.0) * 0.5;
          colour = mix(colour, floss, thick * 0.88 * smoothstep(0.02, 0.16, ray.y));
        }
        float azimuth = atan(ray.z, ray.x);
        for (int k = 0; k < 3; k++) {
          float far = float(2 - k), crest = 0.030 + 0.030 * far + 0.050 * noise3(vec3(cos(azimuth) * (3.0 + float(k)), sin(azimuth) * (3.0 + float(k)), float(k) * 7.0));
          vec3 hill = mix(vec3(0.34, 0.42, 0.16), vec3(0.92, 0.50, 0.58), far * 0.5);
          colour = mix(colour, hill * mix(1.0, 1.3, toward), smoothstep(crest, crest - 0.004, ray.y) * 0.94);
        }
        colour += vec3(9.0, 6.0, 3.4) * smoothstep(0.99955, 0.99985, dot(ray, uSunWay));
        gl_FragColor = vec4(colour, 1.0);
      }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

/** Works on the surface of a baked material before the light falls on it: `code` may move `normal`, `roughnessFactor` and `diffuseColor`, knowing `vWorld`. */
export function restless(mesh, interior, code, paint = [1, 1, 1]) {
  const source = mesh.material, material = source.clone();
  material.defines = source.defines;
  Object.assign(material, { normalMap: null, clearcoat: 0, roughness: 0.2, roughnessMap: null, specularIntensity: 0.55 });
  material.color.multiply(new THREE.Color(...paint));
  material.onBeforeCompile = (shader, renderer) => {
    source.onBeforeCompile(shader, renderer);
    Object.assign(shader.uniforms, sky);
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uSkyTime;\n${NOISE}`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${code}`);
  };
  material.customProgramCacheKey = () => `${source.customProgramCacheKey()}-${code}`;
  mesh.material = material;
  interior.materials.add(material);
}

const CURRENT = /* glsl */ `{
  float along = vWorld.z + uSkyTime * 0.30, over = vWorld.x + 0.8 * sin(0.32 * (vWorld.z + 2.0));
  vec3 a = vec3(over * 1.3, along * 0.55, uSkyTime * 0.10), b = vec3(over * 3.6 + 2.0 * noise3(a), along * 1.5, uSkyTime * 0.16);
  float e = 0.03, h = fbm(a, 2) + 0.35 * noise3(b);
  vec2 slope = vec2(fbm(a + vec3(e * 1.3, 0.0, 0.0), 2) + 0.35 * noise3(b + vec3(e * 3.6, 0.0, 0.0)) - h, fbm(a + vec3(0.0, e * 0.55, 0.0), 2) + 0.35 * noise3(b + vec3(0.0, e * 1.5, 0.0)) - h) / e;
  normal = normalize(normal - (viewMatrix * vec4(slope.x, 0.0, slope.y, 0.0)).xyz * 0.16);
  float swirl = smoothstep(0.50, 0.75, noise3(vec3(over * 2.0 + 3.0 * noise3(a), along * 0.42, 5.0)));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.34, 0.145, 0.055), 0.6 * swirl);
}`;

const FIBRES = /* glsl */ `
  uniform float uIndoors, uWarm;
  float strandOf(vec3 p) {
    vec3 bent = p + 3.0 * vec3(noise3(p * 0.22), noise3(p * 0.22 + 9.0), noise3(p * 0.22 + 19.0));
    return min(abs(noise3(bent * vec3(1.0, 0.35, 1.0)) - 0.5), abs(noise3(bent.zxy * vec3(0.9, 0.4, 1.1) + 31.0) - 0.5));
  }
  /** Light goes some way into spun sugar, so it wraps round and comes out of the folds. */
  vec3 flossLight(vec3 out_, float stands, vec3 toEye) {
    float deep = smoothstep(0.02, 0.62, stands), rim = pow(1.0 - abs(dot(out_, toEye)), 2.0);
    float wrap = pow(clamp(0.5 + 0.5 * dot(out_, uSunWay), 0.0, 1.0), 1.6), through = pow(max(dot(-toEye, uSunWay), 0.0), 3.0);
    vec3 open_ = vec3(1.75, 1.28, 0.95) * wrap * mix(0.55, 1.0, deep) + mix(vec3(0.42, 0.40, 0.36), vec3(0.62, 0.62, 0.86), 0.5 + 0.5 * out_.y) * mix(0.42, 0.85, deep) + vec3(1.6, 1.0, 0.7) * rim * through;
    vec3 roofed = vec3(1.0, 0.80, 0.62) * (0.62 - 0.34 * out_.y) * mix(0.55, 1.0, deep) * uWarm + vec3(0.9, 0.62, 0.42) * wrap * 0.25;
    return mix(open_, roofed, uIndoors);
  }`;

/** Spun sugar: a cloud to give it body, and fibres in shells that stand off it. */
function fuzz(mesh, tint, { long, shells = 7, indoors = 0 }) {
  const geometry = new THREE.InstancedBufferGeometry(), layers = Float32Array.from({ length: shells + 1 }, (_, k) => k / shells);
  geometry.setIndex(mesh.geometry.index);
  for (const name of ['position', 'normal', 'uv']) geometry.setAttribute(name, mesh.geometry.attributes[name]);
  geometry.setAttribute('aShell', new THREE.InstancedBufferAttribute(layers, 1));
  geometry.instanceCount = layers.length;
  const fur = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    alphaToCoverage: true,
    uniforms: { uTint: { value: new THREE.Color(...tint) }, uLong: { value: long }, uIndoors: { value: indoors }, uWarm: { value: 1 }, ...sky },
    vertexShader: /* glsl */ `attribute float aShell; varying float vShell, vStands; varying vec3 vSpot, vWorld, vOut; uniform float uLong;
      void main() {
        vShell = aShell; vStands = uv.y;
        vSpot = (modelMatrix * vec4(position, 1.0)).xyz; vOut = normalize(mat3(modelMatrix) * normal);
        vWorld = vSpot + (vOut + vec3(0.0, 0.25, 0.0) * aShell) * aShell * uLong;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `varying float vShell, vStands; varying vec3 vSpot, vWorld, vOut; uniform vec3 uTint; ${SHERBET} ${FIBRES}
      void main() {
        vec3 toEye = normalize(cameraPosition - vWorld), out_ = normalize(vOut);
        float far = distance(cameraPosition, vWorld), strand = strandOf(vSpot * 95.0), cover = 1.0, stands = min(vStands, 1.0);
        if (vShell > 0.0) {
          cover = smoothstep(0.17 * (1.12 - vShell), 0.02, strand) * (1.0 - 0.6 * vShell);
          cover = mix(cover, 0.42 * (1.0 - vShell), smoothstep(2.5, 9.0, far));
          if (cover < 0.04) discard;
        }
        vec3 paint = pow(uTint, vec3(1.0 + 0.5 * (1.0 - stands))) * mix(1.0, 0.82 + 0.5 * smoothstep(0.2, 0.0, strand), smoothstep(9.0, 2.0, far));
        gl_FragColor = vec4(paint * flossLight(out_, stands, toEye) * (0.86 + 0.2 * vShell), cover);
      }`,
  }));
  fur.matrixAutoUpdate = false;
  mesh.updateWorldMatrix(true, false);
  fur.matrix.copy(mesh.matrixWorld);
  fur.frustumCulled = false;
  mesh.visible = false;
  return fur;
}

/** Shreds of coconut that stand up out of the lawn, lit as the lawn is. */
function shreds(mesh, interior, long) {
  const SHELLS = 6, geometry = new THREE.InstancedBufferGeometry(), { uWindowMap, uWindow } = interior.uniforms;
  geometry.setIndex(mesh.geometry.index);
  for (const name of ['position', 'normal', 'uv1']) geometry.setAttribute(name, mesh.geometry.attributes[name]);
  geometry.setAttribute('aShell', new THREE.InstancedBufferAttribute(Float32Array.from({ length: SHELLS }, (_, k) => (k + 1) / SHELLS), 1));
  geometry.instanceCount = SHELLS;
  const lawn = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    alphaToCoverage: true, uniforms: { uWindowMap, uWindow, uLong: { value: long }, ...sky },
    vertexShader: /* glsl */ `attribute float aShell; attribute vec2 uv1; varying float vShell; varying vec2 vBaked; varying vec3 vSpot; uniform float uLong;
      void main() {
        vShell = aShell; vBaked = vec2(uv1.x, 1.0 - uv1.y); vSpot = (modelMatrix * vec4(position, 1.0)).xyz;
        gl_Position = projectionMatrix * viewMatrix * vec4(vSpot + vec3(0.0, aShell * uLong, 0.0), 1.0);
      }`,
    fragmentShader: /* glsl */ `varying float vShell; varying vec2 vBaked; varying vec3 vSpot; uniform sampler2D uWindowMap; uniform float uWindow; ${SHERBET}
      void main() {
        float far = distance(cameraPosition, vSpot); if (far > 11.0) discard;
        float cover = 0.0, tone = 0.0;
        for (int k = 0; k < 3; k++) {
          float a = float(k) * 1.05 + 0.4; vec2 p = mat2(cos(a), sin(a), -sin(a), cos(a)) * vSpot.xz * vec2(1.0) + 0.010 * vShell * vec2(sin(float(k) * 2.0), cos(float(k) * 3.0));
          vec2 cell = vec2(p.x * 20.0, p.y * 190.0) + vec2(3.0 * hash31(vec3(floor(p.y * 190.0), float(k), 1.0)), 0.0), id = floor(cell), spot = fract(cell) - 0.5;
          float seed = hash31(vec3(id, float(k) + 3.0)), here = step(vShell, 0.25 + 0.85 * seed) * step(0.35, hash31(vec3(id.yx, float(k)))) * smoothstep(0.5, 0.36, abs(spot.x)) * smoothstep(0.5, 0.25, abs(spot.y));
          if (here > cover) cover = here, tone = seed;
        }
        cover *= smoothstep(11.0, 6.0, far);
        if (cover < 0.06) discard;
        vec3 paint = mix(vec3(0.050, 0.150, 0.016), vec3(0.30, 0.42, 0.095), tone * tone) * mix(0.55, 1.25, vShell);
        vec3 light = texture2D(uWindowMap, vBaked).rgb * uWindow;
        if (max(light.r, light.g) < 0.05) discard;
        gl_FragColor = vec4(paint * light, cover);
      }`,
  }));
  lawn.matrixAutoUpdate = false;
  mesh.updateWorldMatrix(true, false);
  lawn.matrix.copy(mesh.matrixWorld);
  lawn.frustumCulled = false;
  return lawn;
}

const FLOSS = { flosspink: [0.96, 0.42, 0.62], flossblue: [0.40, 0.70, 0.96], flosscream: [0.98, 0.78, 0.44], flosslilac: [0.64, 0.46, 0.94], candyfloss: [0.97, 0.45, 0.63] };

export function fluffed(root, options) {
  return meshesOf(root).filter(({ material }) => material.name in FLOSS).map((mesh) => fuzz(mesh, FLOSS[mesh.material.name], options));
}

/** Icing sugar coming down through the sun. */
function sugarFall(count) {
  const geometry = new THREE.BufferGeometry(), low = at(8.4, 9, 0), span = new THREE.Vector3(15, 6, 18);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * 3 }, Math.random), 3));
  const mesh = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...sky, uLow: { value: low }, uSpan: { value: span } },
    vertexShader: /* glsl */ `uniform vec3 uLow, uSpan; varying float vBright; ${SHERBET}
      void main() {
        vec3 seed = position, p = fract(seed + vec3(0.010 * uSkyTime * (seed.y - 0.3), -0.022 * uSkyTime * (0.5 + seed.x), 0.008 * uSkyTime * (seed.x - 0.5))) * uSpan + uLow;
        p.xz += 0.25 * vec2(sin(uSkyTime * 0.5 + seed.y * 40.0), cos(uSkyTime * 0.4 + seed.x * 40.0));
        vec4 view = viewMatrix * vec4(p, 1.0); float toward = max(dot(normalize(p - cameraPosition), uSunWay), 0.0);
        vBright = (0.10 + 1.1 * pow(toward, 4.0)) * (0.4 + 0.6 * pow(0.5 + 0.5 * sin(uSkyTime * (2.0 + 3.0 * seed.x) + seed.z * 50.0), 3.0)) * smoothstep(0.3, 1.2, -view.z);
        gl_Position = projectionMatrix * view; gl_PointSize = clamp(16.0 / -view.z, 1.5, 9.0);
      }`,
    fragmentShader: 'varying float vBright; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; gl_FragColor = vec4(vec3(1.0, 0.86, 0.72) * vBright * smoothstep(1.0, 0.0, r), 1.0); }',
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** The garden: what moves in it, and how to walk on it. */
export class Clearing {
  constructor(yard, interior) {
    this.group = new THREE.Group();
    for (const mesh of meshesOf(yard)) if (mesh.material.name === 'chocriver') restless(mesh, interior, CURRENT, [1.25, 1.35, 1.2]);
    this.group.add(heaven(), sugarFall(700), ...fluffed(yard, { long: 0.055 }), ...meshesOf(yard).filter(({ material }) => material.name === 'coconutgrass').map((mesh) => shreds(mesh, interior, 0.024)));
  }

  river(v) {
    return RIVER.u + RIVER.sway * Math.sin(RIVER.wave * v);
  }

  onBridge(u, v) {
    return Math.abs(u - RIVER.u) < BRIDGE.reach + 0.05 && Math.abs(v) < BRIDGE.half + 0.05;
  }

  floor(u, v) {
    if (u < WALL) return 0;
    if (u < STEP.out && Math.abs(v) < STEP.half) return 0;
    if (this.onBridge(u, v)) return SILL + 0.02 + BRIDGE.rise * Math.cos(clamp((u - RIVER.u) / BRIDGE.reach, -1, 1) * Math.PI / 2);
    return SILL + 0.15 * Math.sin(0.55 * u + 1) * Math.sin(0.5 * v + 0.4) * smoothstep(u, 9, 12);
  }

  /** Whether there is chocolate, or the edge of the garden, where somebody would like to stand. */
  barred(u, v) {
    return u > WALL && (u > LIMIT.out || Math.abs(v) > LIMIT.side || (Math.abs(u - this.river(v)) < BANK && !this.onBridge(u, v)));
  }

  confine(u, v, before) {
    if (before[0] > WALL + 0.1 && Math.abs(v) > 0.62) u = Math.max(u, WALL + 0.30);
    if (u < WALL + 0.1) return [u, v];
    u = Math.min(u, LIMIT.out), v = clamp(v, -LIMIT.side, LIMIT.side);
    const over = u - this.river(v), rail = BRIDGE.half - 0.26, ends = Math.abs(u - RIVER.u) < BRIDGE.reach + 0.22;
    if (ends && Math.abs(before[1]) <= rail + 0.02) return [u, clamp(v, -rail, rail)];
    if (Math.abs(over) < BANK + 0.12) return [this.river(v) + Math.sign(over || -1) * (BANK + 0.12), v];
    return [u, v];
  }

  underfoot(u, v) {
    return this.onBridge(u, v) || (u < STEP.out && Math.abs(v) < STEP.half) ? 'boards' : 'grass';
  }

  update(time) {
    sky.uSkyTime.value = time;
  }
}
