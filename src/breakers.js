import * as THREE from 'three';
import { AIR, INDOORS, PERIOD, SEA, SWELL, TOWER, at, isGiant, storm } from './gale.js';

const tower = at(TOWER.u, 0, 0), GRAIN = 256;
const TOWER_AT = `vec2(${tower.x.toFixed(3)}, ${tower.z.toFixed(3)})`;

/** Four unrelated random numbers to a texel, wrapping round. */
function chances() {
  let seed = 7;
  const roll = () => (seed = (seed * 16807) % 2147483647) / 2147483647, half = THREE.DataUtils.toHalfFloat;
  const texture = new THREE.DataTexture(Uint16Array.from({ length: GRAIN * GRAIN * 4 }, () => half(roll())), GRAIN, GRAIN, THREE.RGBAFormat, THREE.HalfFloatType);
  Object.assign(texture, { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
  return texture;
}

/**
 * Water leaves the stone as sheets. Neighbouring water leaves at nearly the same speed, so a sheet stretches, folds over itself, parts into strands and only
 * then into drops. Nothing here is drawn as a sheet: `sheet` gives each drop its place in one, and flight does the rest.
 */
const FLIGHT = /* glsl */ `
uniform sampler2D uChance;
vec4 chance(vec2 p) { vec2 cell = floor(p), f = p - cell; f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); return textureLod(uChance, (cell + 0.5 + f) / ${GRAIN.toFixed(1)}, 0.0) - 0.5; }
float roll(float k) { return fract(sin(dot(aSeed, vec4(12.9 + k, 78.2, 37.7 - k, 5.1))) * 43758.5453); }
/** Where something is after t seconds in this wind when the air drags on it by so much. */
vec3 flown(vec3 from, vec3 fly, float drag, vec3 wind, float t) { vec3 settled = wind - vec3(0.0, 9.81 / drag, 0.0); return from + settled * t + (fly - settled) * (1.0 - exp(-drag * t)) / drag; }
vec3 going(vec3 fly, float drag, vec3 wind, float t) { vec3 settled = wind - vec3(0.0, 9.81 / drag, 0.0); return settled + (fly - settled) * exp(-drag * t); }
/** The most recent great wave to have reached somewhere \`past\` metres beyond the shore: how long ago, and how high it stood. */
vec2 latest(float past) {
  vec2 found = vec2(-1.0, 0.0);
  for (int k = 0; k < 3; k++) { float since = uFirst - float(k) * ${PERIOD.toFixed(1)} - past / 13.0; if (since > 0.0 && (found.x < 0.0 || since < found.x)) found = vec2(since, uCrests[k]); }
  return found;
}`;

/** `launch` is GLSL that fills in \`from\`, \`fly\`, \`since\`, \`power\` and \`tone\` for each drop. */
function shatter(count, launch, uniforms) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const mesh = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { ...storm, ...uniforms },
    vertexShader: /* glsl */ `
      precision highp float; attribute vec4 aSeed; uniform float uTall; varying vec3 vLight, vWorld; varying vec4 vShape; varying float vThick, vWide; varying vec3 vPatch; ${SWELL} ${AIR} ${FLIGHT}
      const vec2 ALONG = vec2(-WAY.y, WAY.x);
      void main() {
        gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 1.0; vThick = 0.0; vLight = vWorld = vec3(0.0); vShape = vec4(1.0, 0.0, 1.0, 1.0); vPatch = vec3(0.0); vWide = 0.0;
        vec3 from, fly; float since, power, tone;
        ${launch}
        float kind = roll(2.0), mist = step(kind, 0.045), clot = step(0.84, kind), fine = pow(roll(1.0), 1.7) * mix(1.0, 0.45, clot), drag = mix(0.10, 1.5, fine * fine) + 1.3 * mist, t = since, life = mix(3.4, 2.3, fine) + 1.6 * mist, age = t / life;
        if (power < 0.01 || t < 0.0 || age > 1.0) return;
        vec3 wind = vec3(WAY.x, 0.02, WAY.y) * mix(7.0, 12.0, roll(3.0)) * smoothstep(0.0, 1.4, t);
        vec3 p = flown(from, fly, drag, wind, t), way = going(fly, drag, wind, t);
        vec2 eddy = vec2(dot(p.xz - wind.xz * t, ALONG), p.y) * 0.55;
        p += (chance(eddy + 3.0).xyz * 1.5 + chance(eddy * 2.7 + 40.0).xyz * 0.6) * t * t * (0.10 + 0.55 * fine + 0.5 * mist) / (1.0 + 0.6 * t);
        vec2 off = p.xz - ${TOWER_AT}; float near = length(off);
        if (near < 4.85 && p.y < 9.3) p.xz = ${TOWER_AT} + off / max(near, 0.01) * (4.85 + 0.25 * roll(4.0));
        if (p.y < max(rockAt(p.xz), ${SEA.toFixed(1)}) + 0.04) return;
        float far = distance(p, cameraPosition), pixel = 2.0 / (projectionMatrix[1][1] * uTall) * far;
        float drop = (mist > 0.5 ? 0.30 + 1.5 * sqrt(age) : clot > 0.5 ? mix(0.055, 0.20, sqrt(age)) : mix(0.017, 0.007, sqrt(fine)) * mix(1.4, 0.75, smoothstep(0.0, 0.7, age))) * mix(0.6, 1.4, roll(5.0));
        vec4 clip = projectionMatrix * viewMatrix * vec4(p, 1.0), next = projectionMatrix * viewMatrix * vec4(p + way * 0.004, 1.0);
        vec2 smear = (next.xy / next.w - clip.xy / clip.w) * vec2(projectionMatrix[1][1] / projectionMatrix[0][0], 1.0) * 0.5 * uTall;
        float loose = 1.0 - max(mist, clot), wide = max(drop / pixel, 0.62); wide = mix(wide, min(wide, uTall * 0.0036), loose); float reach = min(wide + length(smear) * (1.0 - mist), wide * mix(2.4, 1.5, clot));
        vWorld = p; vShape = vec4(length(smear) > 0.01 ? normalize(smear) : vec2(1.0, 0.0), reach / wide, mist + 0.5 * clot); vPatch = vec3(roll(6.0), roll(7.0), age); vWide = drop;
        gl_Position = clip; gl_PointSize = min(2.0 * reach + 1.0, 420.0);
        float solid = min(1.0, pow(drop / pixel / 0.62, 1.4));
        vThick = power * solid * smoothstep(1.0, 0.45, age) * smoothstep(0.5, 1.6, far) * (mist > 0.5 ? 0.055 * smoothstep(0.0, 0.2, age) * smoothstep(1.5, 5.0, far) : clot > 0.5 ? mix(0.80, 0.10, smoothstep(0.10, 0.62, age)) * smoothstep(0.8, 2.2, far) : mix(0.92, 0.66, fine) * mix(0.30, 1.0, smoothstep(1.2, 6.0, far)));
        vec3 toEye = normalize(cameraPosition - p);
        vLight = (dimSky(vec3(0.0, 1.0, 0.0)) * 2.6 + dimSky(vec3(-0.75, 0.1, 0.66)) * 1.2) * mix(tone * mix(0.62, 1.06, smoothstep(0.0, 9.0, p.y - from.y)), 0.95, max(mist, smoothstep(0.6, 2.2, t) * 0.45)) + beamOn(p) * 0.22 + lanternOn(p) * 0.35;
      }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying vec3 vLight, vWorld; varying vec4 vShape; varying float vThick, vWide; varying vec3 vPatch; uniform sampler2D uFroth; ${INDOORS} ${AIR}
      void main() {
        if (vThick < 0.003 || sheltered(vWorld)) discard;
        vec2 q = vec2(gl_PointCoord.x - 0.5, 0.5 - gl_PointCoord.y) * 2.0 * vShape.z; q = vec2(dot(q, vShape.xy) / vShape.z, dot(q, vec2(-vShape.y, vShape.x)));
        float r = dot(q, q); if (r > 1.0) discard;
        float body = smoothstep(1.0, 0.25, r), shade = 1.0;
        if (vShape.w > 0.75) body = (1.0 - r) * (1.0 - r);
        else if (vShape.w > 0.25) {
          vec2 patch_ = vPatch.xy + q * vec2(vShape.z * 0.8, 1.0) * (0.02 + vWide * 0.34); vec3 torn = texture2D(uFroth, patch_).rgb, grain = texture2D(uFroth, patch_ * 2.7 + 0.37).rgb; float ragged = clamp(sqrt(r) + (torn.g - 0.5) * 0.9, 0.0, 1.5);
          float lace = 0.34 * torn.r + 0.36 * torn.b + 0.34 * grain.b, edge = mix(0.36, 0.48, sqrt(vPatch.z)) + 0.20 * ragged * ragged;
          body = smoothstep(edge, edge + 0.13, lace) * (1.0 - smoothstep(0.55, 1.0, sqrt(r))); shade = mix(0.55, 1.18, smoothstep(0.38, 0.66, lace));
        }
        gl_FragColor = vec4(throughGale(vLight * shade, vWorld), vThick * body);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  const size = new THREE.Vector2();
  mesh.onBeforeRender = (renderer) => (uniforms.uTall.value = renderer.getRenderTarget()?.height ?? renderer.getDrawingBufferSize(size).y);
  return mesh;
}

/** What a sea throws up the face of the tower, and what each swell throws up along the edge of the rock. */
export function breakers() {
  const uniforms = { uChance: { value: chances() }, uTall: { value: 900 } };
  const upTower = shatter(480000, /* glsl */ `
        float turn = (aSeed.x - 0.5) * 2.9, face = max(cos(turn * 0.92), 0.0), late = aSeed.y * aSeed.y * 1.25;
        vec2 out_ = -WAY * cos(turn) + ALONG * sin(turn), foot = ${TOWER_AT} + out_ * (4.9 + 0.55 * aSeed.z * aSeed.z);
        vec2 last = latest(dot(foot - uShore.xz, WAY)); power = smoothstep(7.6, 8.4, last.y); since = last.x - late - 0.10 * (1.0 - face);
        if (power < 0.01 || since < 0.0) return;
        float layer = floor(aSeed.z * 4.0); vec2 sheet = vec2(turn * 5.0, late * 9.0) + vec2(floor(last.y * 91.0) * 3.0 + layer * 23.0, layer * 5.3);
        vec4 broad = chance(sheet * 0.30), middle = chance(sheet * 0.95 + 60.0), small = chance(sheet * 2.9 + 120.0), least = chance(sheet * 9.0 + 30.0);
        float push = 17.5 * mix(0.42, 1.0, face * face) * pow(1.0 - late / 1.6, 0.8) * clamp(last.y / 9.4, 0.85, 1.1), up = push * (0.40 + 0.85 * pow(broad.x + 0.5, 1.3) + 0.20 * middle.x + 0.055 * small.x + 0.016 * least.x) * (1.0 - 0.13 * layer);
        vec3 aside = vec3(broad.yzw * 0.22 + middle.yzw * 0.11 + small.yzw * 0.045 + least.yzw * 0.014) * push;
        vec2 fan = out_ * (1.0 + 0.10 * push * aSeed.z + abs(aside.x) * 0.9) + ALONG * (sin(turn) * 0.17 * push + aside.y);
        from = vec3(foot.x, 0.1 + 0.5 * aSeed.w, foot.y); fly = vec3(fan.x, max(up, 0.6), fan.y);
        tone = (0.30 + 0.92 * smoothstep(-0.34, 0.34, 0.55 * middle.w + 0.40 * broad.w + 0.34 * small.w)) * mix(1.05, 0.72, late / 1.25);`, uniforms);
  const onRock = shatter(300000, /* glsl */ `
        float side = (aSeed.x - 0.5) * 40.0, late = aSeed.y * aSeed.y * 0.95; vec4 where = chance(vec2(side * 0.16 + 7.0, 3.5));
        float past = -0.8 + 5.5 * (where.x + 0.5) * (where.y + 0.5) + 0.018 * side * side + 1.4 * aSeed.z * aSeed.z; vec2 foot = uShore.xz + ALONG * side + WAY * past;
        vec2 last = latest(past); since = last.x - late;
        if (since < 0.0) return;
        float layer = floor(aSeed.z * 4.0); vec2 sheet = vec2(side, late * 8.0) + vec2(floor(last.y * 91.0) * 3.0 + layer * 23.0, 40.0 + layer * 5.3);
        vec4 broad = chance(sheet * 0.21), middle = chance(sheet * 0.80 + 60.0), small = chance(sheet * 2.6 + 120.0), least = chance(sheet * 8.0 + 30.0);
        power = smoothstep(2.4, 4.0, last.y) * smoothstep(20.0, 15.0, abs(side));
        float push = mix(7.0, 14.5, smoothstep(3.0, 9.5, last.y)) * pow(1.0 - late / 1.3, 0.8) * smoothstep(-0.40, 0.42, broad.x + 0.25 * middle.x), up = push * (0.72 + 0.26 * middle.x + 0.07 * small.x + 0.02 * least.x);
        vec3 aside = vec3(broad.yzw * 0.32 + middle.yzw * 0.16 + small.yzw * 0.06 + least.yzw * 0.018) * push;
        from = vec3(foot.x, max(rockAt(foot), ${SEA.toFixed(1)} + swell(foot).x) + 0.05, foot.y); vec2 fan = WAY * (0.16 * push + aside.x) + ALONG * aside.y; fly = vec3(fan.x, max(up, 0.3), fan.y);
        tone = 0.42 + 0.80 * smoothstep(-0.34, 0.34, 0.60 * middle.w + 0.40 * small.w);`, uniforms);
  return {
    meshes: [onRock, upTower],
    /** Neither costs anything between one sea and the next. */
    update(time) {
      const since = [0, 1].map((back) => ({ n: Math.floor(time / PERIOD) - back, age: time - (Math.floor(time / PERIOD) - back) * PERIOD }));
      onRock.visible = since.some(({ age }) => age < 7.5);
      upTower.visible = since.some(({ n, age }) => isGiant(n) && age > 0.4 && age < 8);
    },
  };
}
