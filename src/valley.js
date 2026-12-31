import * as THREE from 'three';
import { TRAIN, WALL_BACK } from './layout.js';
import { Line, WINDING } from './line.js';
import { AFT, FORE, rollingStock } from './coaches.js';

const FLOOR_ABOVE_RAIL = 1.25;
export const TRACK_Z = TRAIN.doorZ - 0.22;
const WAGON_X = WALL_BACK + 3;
const MIRRORED = 3;
const HIDDEN_DEEP = 62;

/** `uRide` and `uHere` (place, then heading as cosine and sine) carry the valley to where it is now, relative to a wagon that never moves. */
export const outside = {
  uRide: { value: new THREE.Vector3() },
  uHere: { value: new THREE.Vector4(0, 0, 1, 0) },
  uAlong: { value: 0 },
  uTime: { value: 0 },
  uSurge: { value: 1 },
  uMoon: { value: new THREE.Vector3() },
  uMirrored: { value: 0 },
  uAurora: { value: null },
  uDice: { value: null },
};

/** Smooth noise read from a sheet of random numbers whose second channel is the next layer up. */
const NOISE = /* glsl */ `
float hash31(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float noise3(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  vec2 pair = textureLod(uDice, (i.xy + vec2(37.0, 239.0) * i.z + f.xy + 0.5) / 256.0, 0.0).rg;
  return mix(pair.x, pair.y, f.z);
}
float fbm(vec3 p, int octaves) {
  float sum = 0.0, weight = 0.5;
  for (int k = 0; k < octaves; k++) {
    sum += weight * noise3(p);
    p = p * 2.03 + vec3(17.1, 9.2, 5.7);
    weight *= 0.5;
  }
  return sum;
}
`;

/** The ground is surveyed along a straight line, then wound: `vPlace` is in the straight survey, `vTurn` how far it was turned there. */
const SEEN = /* glsl */ `
varying vec3 vWorld, vPlace; varying float vTurn; uniform vec3 uRide; uniform vec4 uHere;
vec3 toValley(vec3 v) { return vec3(uHere.z * v.x - uHere.w * v.z, v.y, uHere.w * v.x + uHere.z * v.z); }
vec3 turned(vec3 v, float angle) { float c = cos(angle), s = sin(angle); return vec3(c * v.x - s * v.z, v.y, s * v.x + c * v.z); }
`;
const RIDE = /* glsl */ `
${SEEN} ${WINDING}
vec3 ride(vec3 place) {
  vec3 bent = wind(place.xz);
  vTurn = bent.z;
  vec2 gap = bent.xy - uHere.xy;
  return vec3(uHere.z * gap.x + uHere.w * gap.y, place.y, uHere.z * gap.y - uHere.w * gap.x) + uRide;
}
`;
const COMMON = /* glsl */ `
${SEEN}
uniform vec3 uMoon; uniform float uTime, uSurge, uMirrored, uAlong; uniform sampler2D uAurora, uDice;
${NOISE}
const float PI_ = 3.14159265, FORE = ${FORE.toFixed(1)}, AFT = ${AFT.toFixed(1)};
vec2 skyUv(vec3 ray) { return vec2(atan(ray.z, ray.x) / (2.0 * PI_) + 0.5, pow(clamp(asin(clamp(ray.y, 0.0, 1.0)) / (0.5 * PI_), 0.0, 1.0), 0.7)); }
vec3 aurora(vec3 ray) { return texture2D(uAurora, skyUv(ray)).rgb; }
vec3 nightSky(vec3 ray) {
  float up = clamp(ray.y, 0.0, 1.0);
  vec3 tone = mix(vec3(0.020, 0.044, 0.066), vec3(0.0035, 0.008, 0.021), pow(up, 0.42));
  return tone + vec3(0.006, 0.030, 0.021) * uSurge * exp(-up * 5.0);
}
vec3 hazeTone(vec3 ray) { return nightSky(vec3(ray.x, 0.05, ray.z)) * 0.95 + aurora(normalize(vec3(ray.x, 0.32, ray.z))) * 0.07; }
vec3 lit(vec3 normal, float moon, float open_) {
  vec3 light = vec3(0.34, 0.47, 0.72) * 0.8 * max(dot(normal, uMoon), 0.0) * moon;
  light += vec3(0.062, 0.27, 0.165) * uSurge * (0.35 + 0.65 * clamp(normal.y * 0.5 + 0.5 + 0.25 * normal.z, 0.0, 1.0)) * open_;
  return light + vec3(0.036, 0.054, 0.092) * open_;
}
/** Every lit window along the train throws a warm patch on whatever stands beside the line. */
vec3 spill(vec3 world, vec3 normal) {
  float side = vPlace.z, out_ = abs(side) - 1.5, ahead = vPlace.x - uAlong;
  float past = ahead - FORE;
  if (past > 0.0) return vec3(1.0, 0.82, 0.55) * 2.4 * smoothstep(0.0, 9.0, past) * exp(-past * 0.028) * exp(-pow(side / (1.6 + past * 0.17), 2.0)) * exp(-max(world.y - 1.0, 0.0) * 0.3) * clamp(0.35 - normal.x * 0.8, 0.0, 1.0);
  if (out_ < 0.0) return vec3(0.0);
  float along = abs(fract(ahead / 3.4 + 0.5) - 0.5) * 3.4;
  float beam = smoothstep(0.95 + out_ * 0.42, 0.45, along);
  float drop = (world.y - 1.35) / (0.5 + out_ * 0.62);
  float facing = clamp(-normal.z * sign(side) * 0.75 + 0.42, 0.0, 1.0);
  float train = smoothstep(-AFT - 6.0, -AFT, ahead) * smoothstep(FORE + 6.0, FORE, ahead);
  return vec3(1.0, 0.50, 0.19) * train * (0.45 + 0.55 * beam) * exp(-drop * drop * 0.6) * facing * 2.3 / (1.0 + out_ * out_ * 0.34);
}
vec3 air(vec3 colour, vec3 world, vec3 place) {
  vec3 ray = world - cameraPosition;
  float away = length(ray);
  ray = toValley(ray / away);
  float haze = 1.0 - exp(-away * 0.000072);
  float eye = cameraPosition.y - uRide.y, mean = 0.5 * (max(place.y, 0.0) + max(eye, 0.0));
  float drift = fbm(vec3(place.x * 0.0046 - uTime * 0.011, place.y * 0.02, place.z * 0.0062), 3);
  float mist = 1.0 - exp(-max(away - 60.0, 0.0) * 0.00115 * exp(-max(place.y, 0.0) / 34.0) * smoothstep(0.28, 0.72, drift) * smoothstep(0.0, 60.0, place.z));
  colour = mix(colour, hazeTone(ray), haze);
  return mix(colour, hazeTone(ray) * 1.5 + vec3(0.004, 0.012, 0.012), mist * 0.8);
}
void keepOut() {
  if (cameraPosition.x < ${(WALL_BACK + 0.01).toFixed(2)} && vWorld.x < ${(WALL_BACK + 0.01).toFixed(2)}) discard;
  if (uMirrored > 0.5 && vPlace.y < 0.0) discard;
}
`;

const PLACED = `${RIDE} void main() { vPlace = position; vWorld = ride(position); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`;
const surface = (options) => new THREE.ShaderMaterial({ vertexShader: PLACED, ...options, uniforms: { ...outside, ...options.uniforms } });

function dice() {
  const rolls = Uint8Array.from({ length: 256 * 256 }, () => Math.random() * 256);
  const data = new Uint8Array(256 * 256 * 4);
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) data.set([rolls[y * 256 + x], rolls[((y + 239) % 256) * 256 + ((x + 37) % 256)], 0, 255], 4 * (y * 256 + x));
  const texture = new THREE.DataTexture(data, 256, 256, THREE.RGBAFormat);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

/** Curtains of light, marched once per frame into a small picture of the whole sky that everything else looks up. */
class Aurora {
  constructor() {
    this.targets = [0, 1].map(() => {
      const target = new THREE.WebGLRenderTarget(1536, 512, { type: THREE.HalfFloatType, depthBuffer: false });
      target.texture.wrapS = THREE.RepeatWrapping;
      return target;
    });
    this.uniforms = { uTime: outside.uTime, uSurge: outside.uSurge, uDice: outside.uDice, uBefore: { value: null }, uKeep: { value: 0 }, uJitter: { value: 0 } };
    const material = new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      uniforms: this.uniforms,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; uniform sampler2D uDice, uBefore; uniform float uTime, uSurge, uKeep, uJitter;
        float soft(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return texture2D(uDice, (i + f + 0.5) / 256.0).r; }
        float curtain(vec2 p, float t, out float glow, out float reach) {
          vec2 q = p * 0.34 + vec2(3.1, t * 0.013);
          q += 0.85 * vec2(soft(q * 0.8 + t * 0.017), soft(q * 0.8 + 19.0 - t * 0.014)) + 0.22 * vec2(soft(q * 2.6 + t * 0.05), soft(q * 2.6 + 7.0 - t * 0.04));
          float fold = soft(q * vec2(0.55, 1.35) + 31.0);
          float ridge = 1.0 - abs(2.0 * fold - 1.0) * 1.9;
          float sheet = pow(clamp(ridge, 0.0, 1.0), 17.0) * 1.35;
          float veil = pow(clamp(ridge, 0.0, 1.0), 2.4) * 0.05;
          float along = q.x * 7.0 + fold * 2.0;
          float rays = 0.16 + 1.25 * soft(vec2(along * 4.6 + t * 0.16, q.y * 2.0)) * soft(vec2(along * 11.0 - t * 0.1, 4.0 + q.y)) * 1.9;
          reach = 0.35 + 1.2 * soft(vec2(along * 1.7 + t * 0.06, 9.0 + q.y));
          glow = smoothstep(0.22, 0.7, soft(q * 0.9 + vec2(t * 0.021, 50.0)) + 0.42 * exp(-pow((p.y - 2.3) / 1.7, 2.0)));
          float sway = 0.55 * sin(p.x * 0.55 + t * 0.045) + 0.24 * sin(p.x * 1.35 - t * 0.07 + 1.0) + 0.5 * (soft(vec2(p.x * 1.1 + t * 0.03, 3.0)) - 0.5);
          float arcs = 0.0;
          for (int k = 0; k < 3; k++) {
            float gap = p.y - (k == 0 ? 2.75 : k == 1 ? 1.5 : 0.35) - sway * (1.0 + 0.4 * float(k)) + 0.3 * float(k) * sin(p.x * 0.8 + float(k) * 2.0);
            arcs += (k == 1 ? 1.0 : 0.75) * (exp(-gap * gap * 190.0) + 0.10 * exp(-gap * gap * 9.0)) * (0.45 + 0.75 * soft(vec2(p.x * 0.7 + t * 0.03, 11.0 + float(k) * 5.0)));
          }
          float comb = 0.30 + 1.5 * soft(vec2(p.x * 7.0 + t * 0.2, 21.0)) * (0.4 + soft(vec2(p.x * 19.0 - t * 0.13, 25.0)));
          reach = max(reach, 0.5 + 1.1 * soft(vec2(p.x * 2.6 + t * 0.07, 33.0)));
          return (sheet * rays + veil) * glow * 0.7 + arcs * comb * 0.9;
        }
        void main() {
          float turn = (vUv.x - 0.5) * 6.2831853, lift = pow(vUv.y, 1.0 / 0.7) * 1.5707963;
          vec3 ray = vec3(cos(turn) * cos(lift), sin(lift), sin(turn) * cos(lift));
          vec3 sum = vec3(0.0);
          float dither = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uJitter);
          const int STEPS = 34;
          for (int k = 0; k < STEPS; k++) {
            float s = (float(k) + dither) / float(STEPS), h = s * s * 1.5;
            vec2 p = ray.xz / (ray.y + 0.09) * (1.0 + h) + vec2(0.0, 1.2);
            float glow, reach, amount = curtain(p, uTime, glow, reach);
            float fade = smoothstep(0.0, 0.035, h) * exp(-h / (0.33 * reach));
            vec3 tone = mix(vec3(0.10, 1.0, 0.42), vec3(0.09, 0.75, 0.75), smoothstep(0.1, 0.34, h));
            tone = mix(tone, vec3(0.62, 0.20, 0.95), smoothstep(0.24, 0.75, h));
            tone = mix(vec3(0.85, 0.22, 0.42), tone, smoothstep(0.0, 0.06, h + 0.03 * reach));
            sum += tone * amount * fade * (0.4 + 1.2 * s) / float(STEPS);
          }
          sum *= 6.6 * uSurge * smoothstep(0.015, 0.16, ray.y) * mix(1.0, 0.62, smoothstep(0.5, 1.0, ray.y));
          gl_FragColor = vec4(mix(sum, texture2D(uBefore, vUv).rgb, uKeep), 1.0);
        }`,
    });
    this.scene = new THREE.Scene();
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
    this.camera = new THREE.Camera();
    this.frame = 0;
  }

  paint(renderer) {
    const [now, before] = this.targets;
    this.uniforms.uBefore.value = before.texture;
    this.uniforms.uKeep.value = this.frame ? 0.84 : 0;
    this.uniforms.uJitter.value = (this.frame * 0.61803) % 1;
    renderer.setRenderTarget(now);
    renderer.render(this.scene, this.camera);
    outside.uAurora.value = now.texture;
    this.targets.reverse();
    this.frame += 1;
  }
}

function sky({ stars }) {
  const material = surface({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { uStars: { value: stars } },
    vertexShader: `${SEEN} varying vec3 vRay; void main() { vTurn = 0.0; vRay = position; vPlace = vec3(0.0, 1.0, 0.0); vWorld = position * 100.0 + cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); gl_Position.z = gl_Position.w * 0.99999; }`,
    fragmentShader: /* glsl */ `
      ${COMMON} varying vec3 vRay; uniform sampler2D uStars;
      vec3 sharpStars(vec3 ray) {
        vec3 sum = vec3(0.0);
        for (int layer = 0; layer < 2; layer++) {
          float scale = layer == 0 ? 95.0 : 210.0;
          vec3 p = ray * scale, cell = floor(p);
          float pick = hash31(cell + float(layer) * 77.0);
          vec3 at = cell + 0.25 + 0.5 * vec3(hash31(cell + 1.7), hash31(cell + 5.1), hash31(cell + 9.3));
          float gap = length(cross(normalize(at), ray)) * scale;
          float power = pow(fract(pick * 91.7), 9.0) * (layer == 0 ? 5.0 : 1.4) + 0.12;
          float twinkle = 0.75 + 0.25 * sin(uTime * (3.0 + 5.0 * fract(pick * 13.0)) + pick * 90.0);
          sum += step(0.955, pick) * smoothstep(layer == 0 ? 0.16 : 0.22, 0.0, gap) * power * twinkle * mix(vec3(1.0, 0.86, 0.7), vec3(0.75, 0.87, 1.0), fract(pick * 37.0));
        }
        return sum;
      }
      void main() {
        keepOut();
        vec3 ray = toValley(normalize(vRay));
        if (ray.y < -0.03) discard;
        vec3 colour = nightSky(ray);
        vec3 light = aurora(ray);
        float clear = smoothstep(0.0, 0.3, ray.y);
        vec3 tilted = normalize(vec3(ray.x * 0.8 - ray.y * 0.6, ray.x * 0.6 + ray.y * 0.8, ray.z));
        vec3 band = textureGrad(uStars, vec2(atan(tilted.z, tilted.x) / (2.0 * PI_) + 0.5, asin(tilted.y) / PI_ + 0.5), vec2(0.0004, 0.0), vec2(0.0, 0.0004)).rgb;
        colour += (mix(vec3(dot(band, vec3(0.33))) * vec3(0.8, 0.92, 1.15), band, 0.35) * 0.05 + sharpStars(ray) * 0.55) * clear * exp(-dot(light, vec3(0.8)));
        float moon = dot(ray, uMoon);
        colour += vec3(0.75, 0.85, 1.0) * (9.0 * smoothstep(0.99994, 0.99997, moon) + 0.10 * pow(max(moon, 0.0), 900.0) + 0.03 * pow(max(moon, 0.0), 40.0));
        gl_FragColor = vec4(colour + light, 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), material);
  dome.frustumCulled = false;
  dome.renderOrder = 4;
  return dome;
}

/** A surveyed grid: its spacing along both axes, then heights packed into 16 bits. */
function unpack(buffer, { columns, rows, low, high }) {
  const x = new Float32Array(buffer, 0, columns), z = new Float32Array(buffer, 4 * columns, rows);
  const packed = new Uint16Array(buffer, 4 * (columns + rows), columns * rows);
  const at = (i, j) => low + (packed[j * columns + i] / 65535) * (high - low);
  const cell = (axis, value) => {
    let a = 0, b = axis.length - 1;
    while (b - a > 1) {
      const middle = (a + b) >> 1;
      if (axis[middle] > value) b = middle;
      else a = middle;
    }
    return a;
  };
  const height = (px, pz) => {
    const i = cell(x, px), j = cell(z, pz);
    const s = THREE.MathUtils.clamp((px - x[i]) / (x[i + 1] - x[i]), 0, 1), t = THREE.MathUtils.clamp((pz - z[j]) / (z[j + 1] - z[j]), 0, 1);
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(at(i, j), at(i + 1, j), s), THREE.MathUtils.lerp(at(i, j + 1), at(i + 1, j + 1), s), t);
  };
  return { x, z, columns, rows, at, height };
}

function patch(grid, [i0, i1], [j0, j1], keep, shaded) {
  const wide = i1 - i0 + 1, deep = j1 - j0 + 1;
  const position = new Float32Array(wide * deep * 3), index = [];
  for (let j = 0; j < deep; j++) for (let i = 0; i < wide; i++) position.set([grid.x[i0 + i], grid.at(i0 + i, j0 + j), grid.z[j0 + j]], (j * wide + i) * 3);
  for (let j = 0; j < deep - 1; j++) {
    for (let i = 0; i < wide - 1; i++) {
      if (!keep(i0 + i, j0 + j)) continue;
      const a = j * wide + i;
      index.push(a, a + wide, a + 1, a + 1, a + wide, a + wide + 1);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setIndex(index);
  if (shaded) geometry.computeVertexNormals();
  return geometry;
}

const PIECES = 6;
function pieces(grid, material, keep, shaded, mirrored) {
  const cuts = (count, parts) => Array.from({ length: parts }, (_, k) => [Math.round((k * (count - 1)) / parts), Math.round(((k + 1) * (count - 1)) / parts)]);
  const meshes = [];
  for (const across of cuts(grid.columns, PIECES)) {
    for (const along of cuts(grid.rows, 2)) {
      const mesh = new THREE.Mesh(patch(grid, across, along, keep, shaded), material);
      if (mirrored) mesh.layers.enable(MIRRORED);
      meshes.push(mesh);
    }
  }
  return meshes;
}

function mountains(grid, near, { land, cover }, extent) {
  const material = surface({
    uniforms: { uLand: { value: land }, uCover: { value: cover }, uExtent: { value: new THREE.Vector4(...extent) } },
    fragmentShader: /* glsl */ `
      ${COMMON} uniform sampler2D uLand, uCover; uniform vec4 uExtent;
      void main() {
        keepOut();
        vec2 uv = (vPlace.xz - uExtent.xz) / (uExtent.yw - uExtent.xz);
        vec3 shape = texture2D(uLand, uv).rgb, cover = texture2D(uCover, uv).rgb;
        vec2 lean = shape.rg * 2.0 - 1.0;
        float away = distance(cameraPosition, vWorld);
        float grain = fbm(vPlace * vec3(0.09, 0.05, 0.09), 4), crag = fbm(vPlace * vec3(0.021, 0.05, 0.021), 4);
        float fine = smoothstep(9000.0, 1500.0, away);
        lean += (vec2(noise3(vPlace * 0.11), noise3(vPlace * 0.11 + 40.0)) - 0.5) * 0.7 * fine;
        vec3 normal = normalize(vec3(lean.x, sqrt(max(1.0 - dot(lean, lean), 0.02)), lean.y));
        vec3 rock = mix(vec3(0.030, 0.034, 0.036), vec3(0.15, 0.15, 0.155), crag * (0.5 + grain));
        vec3 meadow = vec3(0.045, 0.058, 0.024);
        vec3 colour = mix(rock, meadow, smoothstep(0.62, 0.85, normal.y) * 0.8);
        colour = mix(colour, mix(vec3(0.008, 0.017, 0.011), vec3(0.030, 0.050, 0.030), grain), smoothstep(0.25, 0.6, cover.r + (grain - 0.5) * 1.1));
        colour = mix(colour, vec3(0.80, 0.86, 0.94), smoothstep(0.35, 0.62, cover.g + (crag - 0.5) * 0.45));
        gl_FragColor = vec4(air(colour * lit(normal, cover.b, 0.25 + 0.75 * shape.b), vWorld, vPlace), 1.0);
      }`,
  });
  const inside = (i, j) => grid.x[i] > near.x[0] + 4 && grid.x[i + 1] < near.x.at(-1) - 4 && grid.z[j] > near.z[0] + 4 && grid.z[j + 1] < near.z.at(-1) - 4;
  const drowned = (i, j) => Math.max(grid.at(i, j), grid.at(i + 1, j), grid.at(i, j + 1), grid.at(i + 1, j + 1)) < -1;
  return pieces(grid, material, (i, j) => !inside(i, j) && !drowned(i, j), false, true);
}

const EARTH = /* glsl */ `
uniform sampler2D uRock, uFloor, uLitter; uniform float uRail;
vec3 onAllSides(sampler2D sheet, vec3 place, vec3 weight) {
  return texture2D(sheet, place.zy).rgb * weight.x + texture2D(sheet, place.xz).rgb * weight.y + texture2D(sheet, place.xy).rgb * weight.z;
}
vec3 earth(vec3 place, inout vec3 normal, float side) {
  float coarse = fbm(place * 0.31, 4);
  vec3 weight = pow(abs(normal), vec3(4.0));
  weight /= weight.x + weight.y + weight.z;
  float cliff = smoothstep(0.80, 0.60, normal.y + 0.22 * (coarse - 0.5));
  vec3 bent = place + 0.8 * (coarse - 0.5);
  vec3 stone = onAllSides(uRock, bent * 0.17, weight) * 0.55 + onAllSides(uRock, bent.zyx * 0.047, weight.zyx) * 0.55;
  stone = pow(stone, vec3(1.5)) * (0.5 + 0.9 * smoothstep(0.25, 0.65, fbm(place * vec3(0.10, 0.34, 0.10) + 9.0, 4)));
  vec2 turned = mat2(0.8, 0.6, -0.6, 0.8) * bent.xz;
  vec3 ground_ = mix(texture2D(uLitter, bent.xz * 0.31).rgb * 0.5 + texture2D(uLitter, turned * 0.083).rgb * 0.5, texture2D(uFloor, bent.xz * 0.23).rgb * 0.5 + texture2D(uFloor, turned * 0.061).rgb * 0.5, smoothstep(0.35, 0.6, fbm(place * 0.17 + 5.0, 3)));
  ground_ *= mix(vec3(0.75, 0.68, 0.58), vec3(0.72, 0.92, 0.55), smoothstep(0.35, 0.65, coarse));
  float grit = dot(mix(ground_, stone, cliff), vec3(0.4, 0.45, 0.15));
  normal = normalize(normal + (vec3(noise3(place * 5.0), noise3(place * 5.0 + 30.0), noise3(place * 5.0 + 60.0)) - 0.5) * 0.7 + normal * (grit - 0.2));
  vec3 across = dFdx(place), along = dFdy(place), rib = cross(along, normal), dip = cross(normal, across);
  float area = dot(across, rib);
  vec3 slope = sign(area) * (dFdx(grit) * rib + dFdy(grit) * dip);
  normal = normalize(abs(area) * normal - slope * mix(0.35, 1.5, cliff));
  vec3 colour = mix(ground_ * 0.62, stone * 0.8, cliff);
  float ballast = smoothstep(4.4, 3.3, side) * step(abs(place.y - uRail + 0.3), 1.2);
  colour = mix(colour, pow(texture2D(uRock, place.xz * 0.53).rgb * 0.5 + texture2D(uRock, turned * 0.37).rgb * 0.5, vec3(1.6)) * 0.5 * (0.3 + 0.8 * noise3(place * 17.0) + 0.6 * noise3(place * 5.3)), ballast);
  float beside = abs(side - 0.72), level = step(abs(place.y - uRail + 0.75), 0.3);
  float sleeper = smoothstep(0.17, 0.13, abs(fract(place.x / 0.62) - 0.5) * 0.62) * smoothstep(1.3, 1.26, side) * level;
  colour = mix(colour, vec3(0.045, 0.034, 0.026) * (0.6 + 0.8 * noise3(place * vec3(4.0, 1.0, 21.0))), sleeper);
  float iron = smoothstep(0.075, 0.055, beside) * level;
  colour = mix(colour, mix(vec3(0.05, 0.03, 0.02), vec3(0.5, 0.52, 0.55), smoothstep(0.04, 0.028, beside)), iron);
  float beach = smoothstep(1.3, 0.4, place.y);
  colour = mix(colour, texture2D(uRock, place.xz * 0.5).rgb * 0.34 * (0.5 + noise3(place * 6.0)), beach);
  return colour * mix(1.0, 0.45, smoothstep(0.32, 0.05, place.y));
}
`;

/** The hill carried on over the top of a tunnel, down to its portals. */
function crown(grid, centre, bore, rail, material) {
  const position = [], index = [], across = 10, count = 104;
  for (let i = 0; i <= count; i++) {
    const inner = THREE.MathUtils.clamp(i - 1, 0, count - 2) / (count - 2), x = centre + (inner * 2 - 1) * (bore - 2);
    const lip = i === 0 || i === count;
    for (let k = 0; k <= across; k++) {
      const t = k / across, z = THREE.MathUtils.lerp(-10, 10, t), rim = k === 0 || k === across;
      const span = THREE.MathUtils.lerp(grid.height(x, -8), grid.height(x, 8), THREE.MathUtils.clamp((z + 8) / 16, 0, 1));
      const high = rim ? grid.height(x, z) - 0.6 : Math.max(span, Math.abs(z) > 7 ? grid.height(x, z) : 0) + 0.3 + 1.6 * Math.sin(Math.PI * t) * (1 + 0.6 * Math.sin(x * 0.4 + k) * Math.sin(x * 0.17));
      position.push(lip ? x + Math.sign(i - 1) * 1.6 : x, lip ? rail + 5.6 : Math.max(high, rail + 7.5), z);
    }
  }
  for (let i = 0; i < count; i++) for (let k = 0; k < across; k++) {
    const a = i * (across + 1) + k;
    index.push(a, a + 1, a + across + 1, a + 1, a + across + 2, a + across + 1);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(geometry, material);
  mesh.layers.enable(MIRRORED);
  return mesh;
}

function verge(grid, { bore, loop, rail }, { rock, floor, litter }) {
  const material = surface({
    side: THREE.DoubleSide,
    uniforms: { uRock: { value: rock }, uFloor: { value: floor }, uLitter: { value: litter }, uRail: { value: rail } },
    vertexShader: `${RIDE} varying vec3 vNormal; void main() { vNormal = normal; vPlace = position; vWorld = ride(position); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      ${COMMON} varying vec3 vNormal; ${EARTH}
      void main() {
        keepOut();
        vec3 normal = normalize(vNormal);
        vec3 colour = earth(vPlace, normal, abs(vPlace.z));
        float shade = smoothstep(0.25, 0.7, noise3(vPlace * vec3(0.12, 0.0, 0.12)));
        gl_FragColor = vec4(air(colour * (lit(turned(normal, vTurn), 0.3 + 0.6 * shade, 0.95) + spill(vWorld, normal)), vWorld, vPlace), 1.0);
      }`,
  });
  const bored = (i, j) => Math.min(Math.abs(grid.x[i] + 1), Math.abs(grid.x[i] + 1 - loop)) < bore && Math.abs(grid.z[j]) < 6;
  return [...pieces(grid, material, (i, j) => !bored(i, j), true, true), ...[0, loop].map((centre) => crown(grid, centre, bore, rail, material))];
}

const SHEET = { columns: 5, rows: 4, sides: 4 };
const ASPECT = 600 / 1000;

function forest(data, line, { spruces, sprucesNormal }) {
  const material = surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uSheet: { value: spruces }, uFacing: { value: sprucesNormal } },
    vertexShader: /* glsl */ `
      ${RIDE} attribute vec4 aSpot; attribute vec2 aKind; varying vec2 vUv; varying vec3 vRight; varying float vShade, vUp;
      void main() {
        vec3 root = ride(aSpot.xyz);
        vec2 toward = normalize(cameraPosition.xz - root.xz);
        vec3 right = vec3(toward.y, 0.0, -toward.x);
        float turn = floor(fract(atan(toward.x, toward.y) / 6.2831853 + aKind.y * 7.0) * ${SHEET.sides}.0);
        float slot = aKind.x * ${SHEET.sides}.0 + turn;
        float flip = fract(aKind.y * 13.0) > 0.5 ? -1.0 : 1.0;
        vec2 cell = vec2(mod(slot, ${SHEET.columns}.0), floor(slot / ${SHEET.columns}.0));
        vUv = vec2((cell.x + 0.5 + position.x * flip * 0.98) / ${SHEET.columns}.0, (cell.y + 1.0 - position.y * 0.995) / ${SHEET.rows}.0);
        vRight = right * flip;
        vShade = 0.65 + 0.7 * fract(aKind.y * 29.0);
        vUp = position.y;
        vWorld = root + right * position.x * aSpot.w * ${ASPECT.toFixed(4)} + vec3(0.0, position.y * aSpot.w, 0.0);
        vPlace = aSpot.xyz + turned(toValley(vWorld - root), -vTurn);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      ${COMMON} varying vec2 vUv; varying vec3 vRight; varying float vShade, vUp; uniform sampler2D uSheet, uFacing;
      void main() {
        keepOut();
        vec2 texels = vUv * vec2(3000.0, 4000.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uSheet, vUv);
        float cover = painted.a * (1.0 + 0.22 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.3) discard;
        vec3 facing = texture2D(uFacing, vUv).rgb * 2.0 - 1.0;
        vec3 out_ = normalize(cross(vRight, vec3(0.0, 1.0, 0.0)));
        if (dot(out_, cameraPosition - vWorld) < 0.0) out_ = -out_;
        vec3 normal = normalize(vRight * facing.x + vec3(0.0, facing.y, 0.0) + out_ * facing.z);
        vec3 there = toValley(normal);
        vec3 light = lit(there, 0.8 * smoothstep(0.1, 0.8, vUp), 0.35 + 0.65 * vUp) + spill(vWorld, turned(there, -vTurn));
        vec3 colour = pow(painted.rgb, vec3(2.2)) * vec3(0.80, 0.94, 1.05) * vShade * 1.5;
        gl_FragColor = vec4(air(colour * light, vWorld, vPlace), cover);
      }`,
  });
  const rows = data.length / 6;
  const groups = [[], [], []];
  for (let k = 0; k < rows; k++) if (!line.hidesTrain(data[6 * k], data[6 * k + 2])) groups[data[6 * k + 2] > 299 ? 1 : data[6 * k + 2] < -250 ? 2 : 0].push(k);
  return groups.map((members) => {
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0], 3));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(Float32Array.from(members.flatMap((k) => [...data.subarray(6 * k, 6 * k + 4)])), 4));
    geometry.setAttribute('aKind', new THREE.InstancedBufferAttribute(Float32Array.from(members.flatMap((k) => [...data.subarray(6 * k + 4, 6 * k + 6)])), 2));
    geometry.instanceCount = members.length;
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.layers.enable(MIRRORED);
    return mesh;
  });
}

/** Grass and fern along the ballast, close enough for the windows to light. */
function undergrowth(grid, { bore, loop, rail }) {
  const blades = [], bends = [], index = [];
  for (let k = 0; k < 16; k++) {
    const turn = k * 2.4, lean = 0.12 + 0.42 * ((k * 0.37) % 1), tall = 0.55 + 0.45 * ((k * 0.61) % 1), base = blades.length / 3;
    for (const [t, w] of [[0, 0.006], [0.5, 0.005], [1, 0]]) {
      for (const side of [-1, 1]) {
        blades.push(Math.cos(turn) * lean * t * t + Math.sin(turn) * w * side * 1.6, tall * t * (1 - 0.25 * t * lean), Math.sin(turn) * lean * t * t - Math.cos(turn) * w * side * 1.6);
        bends.push(t);
      }
    }
    index.push(base, base + 1, base + 2, base + 2, base + 1, base + 3, base + 2, base + 3, base + 4);
  }
  const spots = [], kinds = [];
  for (let k = 0; k < 52000; k++) {
    const x = -200 + Math.random() * (loop + 400), z = (4.0 + 11 * Math.random() ** 1.7) * (Math.random() < 0.5 ? -1 : 1), y = grid.height(x, z);
    if (y < rail - 16 || Math.min(Math.abs(x), Math.abs(x - loop)) < bore + 2) continue;
    if (Math.sin(x * 0.31 + z) * Math.sin(x * 0.083) + 0.5 * Math.random() < 0.05) continue;
    spots.push(x, y - 0.03, z, 0.3 + 0.6 * Math.random() ** 1.5);
    kinds.push(Math.random());
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(blades, 3));
  geometry.setAttribute('aBend', new THREE.Float32BufferAttribute(bends, 1));
  geometry.setIndex(index);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(new Float32Array(spots), 4));
  geometry.setAttribute('aKind', new THREE.InstancedBufferAttribute(new Float32Array(kinds), 1));
  geometry.instanceCount = kinds.length;
  const material = surface({
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      ${RIDE} attribute vec4 aSpot; attribute float aKind, aBend; uniform float uAlong; varying float vTip, vKind;
      void main() {
        float a = aKind * 40.0;
        vec3 p = vec3(cos(a) * position.x - sin(a) * position.z, position.y, sin(a) * position.x + cos(a) * position.z) * aSpot.w;
        vPlace = aSpot.xyz + p;
        if (abs(vPlace.x - uAlong) > 90.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        vWorld = ride(vPlace); vTip = aBend; vKind = aKind;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      ${COMMON} varying float vTip, vKind;
      void main() {
        keepOut();
        vec3 normal = vec3(0.0, 0.8, -0.6 * sign(vPlace.z));
        vec3 colour = mix(vec3(0.022, 0.034, 0.010), mix(vec3(0.05, 0.068, 0.022), vec3(0.10, 0.082, 0.04), smoothstep(0.5, 0.9, vKind)), vTip);
        gl_FragColor = vec4(colour * (lit(turned(normal, vTurn), 0.4, 0.9) + spill(vWorld, normal)), 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  return mesh;
}

function lake(extent, mirror) {
  const material = surface({
    uniforms: mirror.uniforms,
    vertexShader: `${SEEN} uniform mat4 uMirrorView; varying vec4 vMirror; void main() { vPlace = vec3(position.x, 0.0, position.z); vTurn = 0.0; vec2 gap = position.xz - uHere.xy; vWorld = vec3(uHere.z * gap.x + uHere.w * gap.y, 0.0, uHere.z * gap.y - uHere.w * gap.x) + uRide; vMirror = uMirrorView * vec4(vWorld, 1.0); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      ${COMMON} uniform sampler2D uMirror; varying vec4 vMirror;
      vec2 slope(vec2 p, float t) {
        vec2 sum = vec2(0.0);
        float size = 1.0;
        for (int k = 0; k < 4; k++) {
          vec2 q = p * size + vec2(t * 0.35, -t * 0.22) * sqrt(size) + float(k) * 9.0;
          float here = noise3(vec3(q, t * 0.12));
          sum += vec2(noise3(vec3(q + vec2(0.12, 0.0), t * 0.12)) - here, noise3(vec3(q + vec2(0.0, 0.12), t * 0.12)) - here) / 0.12 / sqrt(size);
          size *= 2.3;
          p = mat2(0.8, -0.6, 0.6, 0.8) * p;
        }
        return sum;
      }
      void main() {
        keepOut();
        vec3 ray = vWorld - cameraPosition;
        float away = length(ray);
        ray /= away;
        float breeze = smoothstep(0.35, 0.7, noise3(vec3(vPlace.x * 0.004, uTime * 0.02, vPlace.z * 0.011)));
        vec2 lean = slope(vPlace.xz * vec2(0.42, 0.8), uTime) * (0.010 + 0.034 * breeze) / (1.0 + away * 0.0016);
        vec3 normal = normalize(vec3(-lean.x, 1.0, -lean.y));
        vec2 seen = vMirror.xy / vMirror.w * 0.5 + 0.5;
        vec2 shift = vec2(lean.x, lean.y * 2.6) * 0.9;
        vec3 mirrored = vec3(0.0);
        float smear = 0.0016 + 0.010 * breeze;
        for (int k = -2; k <= 2; k++) mirrored += texture2D(uMirror, clamp(seen + shift + vec2(0.0, float(k) * smear), 0.002, 0.998)).rgb * 0.2;
        float grazing = 1.0 - max(dot(-ray, normal), 0.0);
        float fresnel = 0.02 + 0.98 * pow(grazing, 3.4);
        vec3 deep = vec3(0.0016, 0.0058, 0.0066) * (1.0 + uSurge);
        vec3 colour = mix(deep, mirrored, clamp(fresnel * 1.12, 0.0, 1.0));
        colour += vec3(1.0, 0.5, 0.2) * 0.05 * exp(-abs(vPlace.z) * 0.09) * fresnel;
        gl_FragColor = vec4(air(colour, vWorld, vPlace), 1.0);
      }`,
  });
  const [x0, x1, z0, z1] = extent;
  const position = [], index = [];
  const zs = [-140, 0, 60, 130, 260, 600, 1800, 5000, z1];
  zs.forEach((z) => position.push(x0, 0, z, x1, 0, z));
  for (let k = 0; k < zs.length - 1; k++) index.push(2 * k, 2 * k + 2, 2 * k + 1, 2 * k + 1, 2 * k + 2, 2 * k + 3);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  return mesh;
}

/** The valley upside down, for the lake to show. */
class Mirror {
  constructor() {
    this.target = new THREE.WebGLRenderTarget(1024, 576, { type: THREE.HalfFloatType });
    this.camera = new THREE.PerspectiveCamera();
    this.camera.layers.set(MIRRORED);
    this.uniforms = { uMirror: { value: this.target.texture }, uMirrorView: { value: new THREE.Matrix4() } };
    this.angles = new THREE.Euler(0, 0, 0, 'YXZ');
  }

  paint(renderer, scene, camera) {
    const { camera: eye, uniforms } = this;
    camera.updateMatrixWorld();
    eye.projectionMatrix.copy(camera.projectionMatrix);
    eye.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    this.angles.setFromQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()), 'YXZ');
    this.angles.x *= -1;
    eye.quaternion.setFromEuler(this.angles);
    camera.getWorldPosition(eye.position);
    eye.position.y = 2 * outside.uRide.value.y - eye.position.y;
    eye.updateMatrixWorld();
    uniforms.uMirrorView.value.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
    outside.uMirrored.value = 1;
    renderer.setRenderTarget(this.target);
    renderer.clear();
    renderer.render(scene, eye);
    outside.uMirrored.value = 0;
  }
}

const ARCH = { half: 2.35, spring: 2.9, floor: -0.9 };
const archPoint = (t, grow = 0) => {
  const { half, spring, floor } = ARCH;
  if (t < 0.25) return [-(half + grow), THREE.MathUtils.lerp(floor, spring, t / 0.25)];
  if (t > 0.75) return [half + grow, THREE.MathUtils.lerp(spring, floor, (t - 0.75) / 0.25)];
  const a = Math.PI * (1 - (t - 0.25) / 0.5);
  return [Math.cos(a) * (half + grow), spring + Math.sin(a) * (half + grow)];
};

function tunnels({ loop, rail, bore }) {
  const group = new THREE.Group();
  const material = surface({
    side: THREE.DoubleSide,
    fragmentShader: /* glsl */ `
      ${COMMON}
      void main() {
        keepOut();
        vec3 slant = vPlace * vec3(0.9, 1.5, 1.5);
        float rough = fbm(slant, 5);
        vec3 normal = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
        if (dot(normal, cameraPosition - vWorld) < 0.0) normal = -normal;
        normal = turned(toValley(normal), -vTurn);
        normal = normalize(normal + 1.1 * (vec3(noise3(slant * 2.6), noise3(slant * 2.6 + 20.0), noise3(slant * 2.6 + 40.0)) - 0.5));
        float inward = smoothstep(26.0, 0.0, ${bore.toFixed(1)} - min(abs(vPlace.x), abs(vPlace.x - ${loop.toFixed(1)})));
        vec3 colour = mix(vec3(0.035, 0.034, 0.033), vec3(0.15, 0.145, 0.135), rough) * (0.6 + 0.6 * smoothstep(0.4, 0.55, fbm(slant * vec3(0.4, 1.6, 0.4), 3)));
        gl_FragColor = vec4(colour * (spill(vWorld, normal) * 0.36 + lit(normal, 0.0, 1.0) * inward * inward), 1.0);
      }`,
  });
  const stone = surface({
    side: THREE.DoubleSide,
    fragmentShader: /* glsl */ `
      ${COMMON}
      void main() {
        keepOut();
        vec2 wall = vec2(vPlace.z, vPlace.y) * vec2(1.0, 1.9);
        float row = floor(wall.y);
        wall.x += 0.5 * mod(row, 2.0);
        vec2 spot = fract(wall);
        float joint = smoothstep(0.0, 0.06, min(min(spot.x, 1.0 - spot.x), min(spot.y, 1.0 - spot.y)));
        float tone = hash31(vec3(floor(wall), 3.0));
        vec3 colour = mix(vec3(0.11, 0.108, 0.10), vec3(0.21, 0.20, 0.18), tone) * mix(0.35, 1.0, joint) * (0.6 + 0.8 * fbm(vPlace * 2.0, 4));
        colour = mix(colour, vec3(0.03, 0.045, 0.015), smoothstep(0.5, 0.7, fbm(vPlace * 0.9 + 7.0, 4)) * 0.8);
        vec3 normal = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
        if (dot(normal, cameraPosition - vWorld) < 0.0) normal = -normal;
        normal = turned(toValley(normal), -vTurn);
        gl_FragColor = vec4(colour * (lit(normal, 0.3, 0.9) + spill(vWorld, normal)), 1.0);
      }`,
  });
  const ribs = 34, step = 1.6;
  for (const centre of [0, loop]) {
    const position = [], index = [], count = Math.ceil((2 * bore + 2) / step);
    for (let i = 0; i <= count; i++) {
      const x = centre - bore - 1 + i * step;
      for (let k = 0; k <= ribs; k++) {
        const wobble = 0.24 * Math.sin(x * 1.31 + k * 1.7) * Math.sin(x * 0.47 + k * 0.9) + 0.12 * Math.sin(x * 2.9 + k * 3.1);
        const [z, y] = archPoint(k / ribs, i > 1 && i < count - 1 ? Math.max(wobble, -0.1) + 0.12 : 0);
        position.push(x, rail + y, z);
      }
    }
    for (let i = 0; i < count; i++) for (let k = 0; k < ribs; k++) {
      const a = i * (ribs + 1) + k;
      index.push(a, a + 1, a + ribs + 1, a + 1, a + ribs + 2, a + ribs + 1);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    geometry.setIndex(index);
    const tube = new THREE.Mesh(geometry, material);
    tube.frustumCulled = false;
    group.add(tube);
    const face = new THREE.Shape([[-9, -3], [9, -3], [9, 7.6], [3.4, 8.6], [-3.4, 8.6], [-9, 7.6]].map(([z, y]) => new THREE.Vector2(z, y)));
    face.holes.push(new THREE.Path(Array.from({ length: 41 }, (_, k) => new THREE.Vector2(...archPoint(k / 40)))));
    for (const end of [-1, 1]) {
      const portal = new THREE.Mesh(new THREE.ExtrudeGeometry(face, { depth: 1.1, bevelEnabled: false }).rotateY(-Math.PI / 2).translate(centre + end * (bore + 1.4) + 0.55, rail, 0), stone);
      portal.frustumCulled = false;
      portal.userData.open = true;
      group.add(portal);
    }
  }
  return group;
}

/** A line of telegraph poles on the mountain side, wires dipping from one to the next. */
function telegraph(grid, { loop, rail, bore }) {
  const poles = [], position = [], index = [];
  for (let x = -bore - 330; x < loop + bore + 340; x += 44) if (Math.min(Math.abs(x), Math.abs(x - loop)) > bore + 6 && grid.height(x, -7.4) > rail - 5) poles.push(new THREE.Vector3(x, Math.min(grid.height(x, -7.4), rail + 6), -7.4));
  const beam = (a, b, w) => {
    const ahead = b.clone().sub(a).normalize(), side = new THREE.Vector3(0, 1, 0).cross(ahead);
    if (side.lengthSq() < 1e-3) side.set(1, 0, 0);
    side.normalize();
    const up = ahead.clone().cross(side), base = position.length / 3;
    for (const end of [a, b]) for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) position.push(...end.clone().addScaledVector(side, p * w).addScaledVector(up, q * w));
    for (let k = 0; k < 4; k++) index.push(base + k, base + ((k + 1) % 4), base + 4 + k, base + ((k + 1) % 4), base + 4 + ((k + 1) % 4), base + 4 + k);
  };
  const arms = [6.9, 6.3], reach = [-0.85, -0.35, 0.35, 0.85];
  poles.forEach((at, k) => {
    beam(at.clone().setY(at.y - 1), at.clone().setY(at.y + 7.4), 0.11);
    for (const y of arms) beam(at.clone().add(new THREE.Vector3(0, y, -1)), at.clone().add(new THREE.Vector3(0, y, 1)), 0.05);
    const next = poles[k + 1];
    if (!next || next.x - at.x > 140) return;
    for (const y of arms) for (const z of reach) {
      const wire = (t) => new THREE.Vector3().lerpVectors(at, next, t).add(new THREE.Vector3(0, y + 0.12 - 3.2 * t * (1 - t) * 0.9, z));
      for (let s = 0; s < 8; s++) beam(wire(s / 8), wire((s + 1) / 8), 0.009);
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    fragmentShader: `${COMMON} void main() { keepOut(); vec3 normal = vec3(0.0, 0.3, 0.95); gl_FragColor = vec4(vec3(0.055, 0.042, 0.032) * (lit(normal, 0.4, 0.9) + spill(vWorld, normal)), 1.0); }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

export class Valley {
  constructor({ files }) {
    const { facts } = files;
    this.facts = facts;
    this.group = new THREE.Group();
    outside.uDice.value = dice();
    outside.uMoon.value.set(...facts.moon).normalize();
    this.aurora = new Aurora();
    this.mirror = new Mirror();
    outside.uAurora.value = this.aurora.targets[0].texture;
    this.line = new Line(facts);
    this.stock = rollingStock({ surface, common: COMMON, line: this.line, rail: facts.rail, mirrored: MIRRORED, wagon: [WAGON_X, TRACK_Z], outside });
    const near = unpack(files.nearLand, facts.near), far = unpack(files.farLand, facts.far);
    this.dome = sky(files);
    this.dome.layers.enable(MIRRORED);
    this.open = [this.dome, ...mountains(far, near, files, facts.extent), ...verge(near, facts, files), ...forest(new Float32Array(files.trees), this.line, files), this.stock.group, undergrowth(near, facts), lake(facts.extent, this.mirror), telegraph(near, facts)];
    this.tunnels = tunnels(facts);
    this.group.add(...this.open, this.tunnels);
    for (const mesh of this.group.children) mesh.frustumCulled = false;
    this.travel(300);
  }

  /** Puts the train `along` metres round the loop, with the valley leaning as the wagon rocks. */
  travel(along, rock = 0) {
    const { loop, rail, bore } = this.facts;
    this.along = ((along % loop) + loop) % loop;
    const heading = this.line.heading(this.along);
    outside.uAlong.value = this.along;
    outside.uHere.value.set(this.along, this.line.offset(this.along), Math.cos(heading), Math.sin(heading));
    outside.uRide.value.set(WAGON_X, -rail - FLOOR_ABOVE_RAIL + rock, TRACK_Z);
    const portal = Math.min(this.along, loop - this.along);
    this.depth = bore - portal;
    this.stock.follow(this.along);
    const deep = this.depth > bore - HIDDEN_DEEP;
    for (const mesh of this.open) mesh.visible = !deep;
  }

  paint(renderer, scene, camera, mirrored) {
    if (!this.open[0].visible) return;
    const before = renderer.getRenderTarget();
    this.turn = !this.turn;
    if (this.turn) this.aurora.paint(renderer);
    if (mirrored) this.mirror.paint(renderer, scene, camera);
    renderer.setRenderTarget(before);
  }
}
