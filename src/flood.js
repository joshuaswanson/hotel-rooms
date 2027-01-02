import * as THREE from 'three';
import { AIR, ON_ROCK, RUNNING, PERIOD, at, place, storm } from './gale.js';
import { meshesOf } from './geometry.js';
import { steam } from './kitchen.js';
import { POOL, POOL_AT, Pool, STOVE } from './pool.js';
import { Wreckage } from './wreckage.js';

const { clamp, smoothstep } = THREE.MathUtils, { side, columns, rows } = POOL, SHADE = 1024;
/** How long things are taken off their feet for after the sea bursts in. */
const POURS = 3.5;
/** With the room left to itself this long, somebody has been in to put it straight. */
const HOUSEKEEPING = 90;
/** Water no deeper than this creeps, and need not be worked out for every frame. */
const CALM = 0.07;
const LAMP = at(3.72, 0, 2.25), LOOK = Math.tan(1.05);

const soaking = {
  uPool: { value: null },
  uTide: { value: null },
  uAfter: { value: 0 },
  uSoaked: { value: 0 },
  uWetSince: { value: 0 },
  uShade: { value: null },
  uGlowAt: { value: LAMP },
};

/** The one lamp still burning, which everything the sea has moved is lit by, and the shadow of whatever stands in its way. */
const LAMPLIGHT = /* glsl */ `
uniform sampler2D uPool, uTide, uShade; uniform float uAfter, uSoaked, uWetSince; uniform vec3 uGlowAt;
${POOL_AT}
float unshaded(vec3 p) {
  vec3 away = p - uGlowAt; if (away.y > -0.25) return 1.0;
  float far = length(away); vec2 uv = vec2(away.x, -away.z) / (-away.y * ${LOOK.toFixed(5)}) * 0.5 + 0.5, blur = vec2(0.0045, 0.0045); if (any(greaterThan(abs(uv - 0.5), vec2(0.495)))) return 1.0;
  if (texture2D(uShade, uv).r < 0.01 && texture2D(uShade, uv + 0.0045).r < 0.01 && texture2D(uShade, uv - 0.0045).r < 0.01 && texture2D(uShade, uv + vec2(0.0045, -0.0045)).r < 0.01 && texture2D(uShade, uv + vec2(-0.0045, 0.0045)).r < 0.01) return 1.0;
  float turn = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) * 6.2832, sum = 0.0;
  for (int k = 0; k < 8; k++) { float r = sqrt((float(k) + 0.5) / 8.0), a = turn + float(k) * 2.39996; sum += smoothstep(-0.035, -0.015, 1.0 / max(texture2D(uShade, uv + vec2(cos(a), sin(a)) * r * blur).r, 0.01) - far); }
  return sum / 8.0;
}
vec3 lampOn(vec3 p, vec3 n) { vec3 way = uGlowAt - p; float far2 = dot(way, way) + 0.05; return vec3(1.0, 0.56, 0.22) * 7.0 / far2 * max(dot(n, way) / sqrt(far2) * 0.94 + 0.06, 0.0); }
vec3 dimly(vec3 p, vec3 n) { return vec3(1.0, 0.60, 0.30) * (0.17 + 0.05 * n.y) * mix(0.55, 1.0, smoothstep(0.0, 0.5, p.y)) + vec3(0.012, 0.016, 0.02) * (1.0 + 12.0 * uFlash); }`;

/** What salt water leaves behind on everything in the keeper's room. */
export const SOAKED = {
  uniforms: { ...storm, ...soaking },
  code: `${AIR}${LAMPLIGHT}
  uniform sampler2D uAfterMap, uFroth;
  float wetness, lying, litHere; vec3 wetWay;
  float mottle(vec3 p) { return 0.6 * noise3(p * 7.0) + 0.4 * noise3(p * 23.0); }`,
  light: /* glsl */ `
    litHere = 1.0;
    #ifdef LOOSE
      if (uAfter > 0.0) { vec3 faced_ = inverseTransformDirection(normal, viewMatrix); litHere = unshaded(vWorld + faced_ * 0.03); vec3 shifted = lampOn(vWorld, faced_) * litHere + dimly(vWorld, faced_); float outside_ = smoothstep(7.2, 8.6, ${at(0, 0, 0).x.toFixed(3)} - vWorld.x); if (outside_ > 0.0) shifted = mix(shifted, dimSky(normalize(faced_ + vec3(0.0, 0.6, 0.0))) * 2.6 + beamOn(vWorld) + lanternOn(vWorld), outside_);
      float moved = smoothstep(0.0, 0.3, uAfter); lampLight = mix(lampLight, shifted, moved); windowLight *= 1.0 - 0.6 * moved; }
    #else
      if (uAfter > 0.0) { lampLight = mix(lampLight, texture2D(uAfterMap, bakedUv).rgb * uLamps * 1.25, uAfter); if (vWorld.y < 1.9) litHere = unshaded(vWorld); lampLight *= mix(1.0, 0.24 + 0.76 * litHere, uAfter); }
    #endif`,
  surface: /* glsl */ `
    wetness = 0.0; lying = 0.0; wetWay = inverseTransformDirection(nonPerturbedNormal, viewMatrix);
    if (uSoaked > 0.0 && vWorld.y < 3.0) {
      float speckle = 0.0;
      #ifdef LOOSE
        speckle = mottle(vWorld);
        wetness = smoothstep(0.2, 1.0, uAfter);
      #else
        float line = texture2D(uTide, poolUv(vWorld.xz + wetWay.xz * 0.14)).b, above = vWorld.y - line;
        if (line > 0.01 && above < 1.1) {
        speckle = mottle(vWorld);
        wetness = step(0.01, line) * smoothstep(0.05, -0.06, above - (speckle - 0.45) * 0.22);
        float splashed = step(0.01, line) * smoothstep(0.52, 0.78, fbm(vWorld * vec3(2.6, 1.7, 2.6) + 3.0, 4) + 0.10 * speckle - 0.22 * max(above, 0.0)) * smoothstep(1.1, 0.1, above);
        wetness = max(wetness, 0.85 * splashed);
        }
      #endif
      wetness *= uSoaked;
      if (wetness > 0.0) {
      float porous = smoothstep(0.25, 0.65, roughnessFactor) * (1.0 - metalnessFactor), level = smoothstep(0.86, 0.97, wetWay.y);
      vec4 water_ = texture2D(uPool, poolUv(vWorld.xz));
      #ifndef LOOSE
        lying = wetness * level * smoothstep(0.40, 0.50, fbm(vec3(vWorld.xz * 1.35, 5.0), 4) + 0.10 * smoothstep(60.0, 0.0, uWetSince) + 0.25 * smoothstep(0.004, 0.02, water_.g)) * step(vWorld.y, 0.9);
      #endif
      float across = abs(wetWay.x) > abs(wetWay.z) ? vWorld.z : vWorld.x, sheer = smoothstep(0.75, 0.35, abs(wetWay.y));
      float lane = across * 34.0 + 1.3 * noise3(vec3(across * 9.0, vWorld.y * 3.0, 1.0)), slot = floor(lane), chosen = step(0.70, hash31(vec3(slot, 3.0, 7.0))), beat = vWorld.y * 1.1 + uTime * (0.05 + 0.10 * hash31(vec3(slot, 5.0, 1.0))) + 9.0 * hash31(vec3(slot, 1.0, 2.0));
      float run = sheer * chosen * smoothstep(0.5, 0.2, abs(fract(lane) - 0.5)) * smoothstep(0.15, 0.75, fract(beat)) * smoothstep(1.0, 0.94, fract(beat)) * wetness;
      vec3 film_ = vec3(noise3(vWorld * 46.0), noise3(vWorld * 46.0 + 9.0), noise3(vWorld * 46.0 + 17.0)) - 0.5;
      diffuseColor.rgb = mix(diffuseColor.rgb, pow(diffuseColor.rgb, vec3(1.18)) * mix(0.86, 0.60, porous), wetness);
      diffuseColor.rgb *= 1.0 - 0.22 * lying;
      #ifdef WOVEN
        roughnessFactor = mix(roughnessFactor, 0.34 + 0.12 * speckle, wetness); normal = normalize(mix(normal, nonPerturbedNormal, 0.35 * wetness));
      #else
        roughnessFactor = mix(roughnessFactor, 0.11 + 0.16 * speckle * porous, wetness); normal = normalize(mix(normal, normalize(nonPerturbedNormal + (viewMatrix * vec4(film_ * 0.10, 0.0)).xyz), 0.72 * wetness));
      #endif
      vec3 ripple_ = vec3(noise3(vec3(vWorld.xz * 8.0, uTime * 0.6)) - 0.5, 0.0, noise3(vec3(vWorld.zx * 8.0 + 5.0, uTime * 0.6)) - 0.5);
      normal = normalize(mix(normal, normalize(nonPerturbedNormal + (viewMatrix * vec4(ripple_ * 0.09, 0.0)).xyz), lying)); roughnessFactor = mix(roughnessFactor, 0.03, lying);
      vec3 wayAcross = abs(wetWay.x) > abs(wetWay.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
      normal = normalize(normal + (viewMatrix * vec4(wayAcross * (fract(lane) - 0.5) * 1.5, 0.0)).xyz * run); roughnessFactor = mix(roughnessFactor, 0.05, run);
      }
    }`,
  /** The lamp is small, but the picture of the room that shiny things mirror is not a sharp one. */
  mirror: 'reflectedLight.indirectSpecular /= 1.0 + 6.0 * wetness * max(reflectedLight.indirectSpecular.r, reflectedLight.indirectSpecular.b);',
  apply: /* glsl */ `
    if (wetness > 0.0) {
      vec3 seen = normalize(cameraPosition - vWorld), faced = inverseTransformDirection(normal, viewMatrix), toLamp = uGlowAt - vWorld; float far2 = dot(toLamp, toLamp); toLamp /= sqrt(far2);
      float square = max(dot(faced, normalize(toLamp + seen)), 0.0), tight = 2.0 / max(pow(roughnessFactor, 4.0), 1e-5), edge = 0.03 + 0.97 * pow(1.0 - max(dot(seen, normalize(toLamp + seen)), 0.0), 5.0);
      float lit = litHere;
      gl_FragColor.rgb += vec3(1.0, 0.60, 0.27) * min(tight * 0.16, 420.0) * pow(square, min(tight, 9000.0)) * edge * 0.10 / (far2 + 0.4) * lit * wetness * step(0.0, dot(wetWay, toLamp));
      #ifndef LOOSE
        vec2 cell_ = poolUv(vWorld.xz + wetWay.xz * 0.14); vec4 mark = texture2D(uTide, cell_);
        float lace = 0.6 * texture2D(uFroth, vWorld.xz * 0.55 + vWorld.y * 0.4).r + 0.4 * texture2D(uFroth, vWorld.xz * 1.7 + vWorld.y).r, tideline = smoothstep(0.05, 0.0, abs(vWorld.y - mark.b + 0.015)) * (1.0 - abs(wetWay.y));
        lace = 0.55 * lace + 0.45 * texture2D(uFroth, vWorld.xz * 4.1 + vWorld.y).r; float raft = smoothstep(0.55, 0.72, fbm(vec3(vWorld.xz * 1.1, 21.0), 3)) * smoothstep(0.85, 0.97, wetWay.y) * step(vWorld.y, 0.9) * smoothstep(0.02, 0.35, mark.a) * smoothstep(75.0, 3.0, uWetSince);
        float froth = smoothstep(0.60, 0.80, lace + 0.06 * raft + 0.05 * tideline) * wetness * max(raft, 0.7 * tideline) * smoothstep(420.0, 40.0, uWetSince);
        gl_FragColor.rgb = mix(gl_FragColor.rgb, (lampOn(vWorld, wetWay) * lit + dimly(vWorld, wetWay)) * vec3(0.24, 0.29, 0.31) * (0.6 + 0.6 * lace), froth * 0.45);
      #endif
    }`,
};

/** Puts woven things where their knots are. */
export const WOVEN = {
  head: 'attribute vec4 aCell; attribute vec3 aRest, aWay; attribute vec4 aFlat; uniform highp sampler2D uKnots; uniform float uRows, uSmooth; vec3 clothRest, clothWay, knotAt, knotOne, knotTwo, knotOut;',
  gather: /* glsl */ `
    { vec2 woven = mix(aCell.xy + aCell.zw, aFlat.xy, uSmooth), t = fract(woven); ivec2 k = ivec2(floor(woven)), s = ivec2(1), held = ivec2(aCell.xy); int down = int(uRows);
      ivec2 cells[4] = ivec2[4](k, k + ivec2(s.x, 0), k + ivec2(0, s.y), k + s); float shares[4] = float[4]((1.0 - t.x) * (1.0 - t.y), t.x * (1.0 - t.y), (1.0 - t.x) * t.y, t.x * t.y);
      clothRest = mix(aRest, vec3(0.0, 0.0, aFlat.z), uSmooth); clothWay = normalize(mix(aWay, vec3(0.0, 0.0, aFlat.w < 0.0 ? -1.0 : 1.0), uSmooth));
      knotAt = knotOne = knotOut = vec3(0.0);
      for (int q = 0; q < 4; q++) { ivec2 c = cells[q]; if (shares[q] <= 0.0) continue; vec4 found = texelFetch(uKnots, c, 0); if (found.a < 0.5) { c = held; found = texelFetch(uKnots, c, 0); } knotAt += shares[q] * found.xyz; knotOne += shares[q] * texelFetch(uKnots, c + ivec2(0, down), 0).xyz; knotOut += shares[q] * texelFetch(uKnots, c + ivec2(0, 2 * down), 0).xyz; }
      knotOne = normalize(knotOne); knotOut = normalize(knotOut); knotTwo = normalize(cross(knotOut, knotOne)); }`,
  normal: 'vec3 objectNormal = transpose(mat3(modelMatrix)) * (knotOne * clothWay.x + knotTwo * clothWay.y + knotOut * clothWay.z);',
  place: 'vec3 transformed = (inverse(modelMatrix) * vec4(knotAt + knotOne * clothRest.x + knotTwo * clothRest.y + knotOut * clothRest.z, 1.0)).xyz;',
};

/** Cloth is bent by its knots in every material it wears. */
export function weave(cloths, interior) {
  for (const { pivot, uniforms } of cloths) for (const mesh of meshesOf(pivot)) {
    const source = mesh.material, material = source.clone();
    material.defines = { ...source.defines, WOVEN: '' };
    material.onBeforeCompile = (shader, renderer) => {
      source.onBeforeCompile(shader, renderer);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${WOVEN.head}`).replace('#include <beginnormal_vertex>', `${WOVEN.gather}\n${WOVEN.normal}`).replace('#include <begin_vertex>', WOVEN.place);
    };
    material.customProgramCacheKey = () => `${source.customProgramCacheKey()}-woven`;
    mesh.material = material;
    interior.materials.add(material);
  }
}

const half = THREE.DataUtils.toHalfFloat;
/** Somewhere to write ordinary numbers that a half-float texture is read from, where the browser has such arrays. */
const halves = (data) => (typeof Float16Array === 'undefined' ? null : new Float16Array(data.buffer));
const grid = () => Object.assign(new THREE.DataTexture(new Uint16Array(columns * rows * 4), columns, rows, THREE.RGBAFormat, THREE.HalfFloatType), { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });

/** How white water heaves on top of the swell that carries it. */
const CHURN = /* glsl */ `
float churned(vec2 xz, float white, float deep) {
  float lump = noise3(vec3(xz * 3.4, uTime * 2.1)) + 0.55 * noise3(vec3(xz * 8.3 + 4.0, uTime * 3.4)) + 0.30 * noise3(vec3(xz * 19.0 + 9.0, uTime * 5.0)) - 0.92;
  return lump * 0.24 * smoothstep(0.15, 0.8, white) * smoothstep(0.02, 0.35, deep);
}`;

/** How far through the doorway, from the keeper's boards to the open rock. */
const THRESHOLD = /* glsl */ `float through_(vec2 xz, float from, float to) { return smoothstep(from, to, ${(POOL.x + 8.7).toFixed(4)} - xz.x); }`;
/** Where the water stands. In the doorway it is one with the water on the rock. */
const STANDING = /* glsl */ `${ON_ROCK} ${RUNNING} ${CHURN} ${POOL_AT} ${THRESHOLD}
float standing(vec2 xz, vec4 here) {
  float leaving = through_(xz, 7.7, 8.4), inner = here.r + churned(xz, here.b, here.g) * (1.0 - leaving);
  return leaving > 0.0 ? mix(inner, laid(xz).x, leaving) : inner;
}`;

/** The water standing in the room. */
function surface(interior, waves) {
  const geometry = new THREE.PlaneGeometry(columns * side, rows * side, columns * 2, rows * 2).rotateX(-Math.PI / 2).translate(POOL.x + columns * side / 2, 0, POOL.z + rows * side / 2);
  const material = new THREE.ShaderMaterial({
    transparent: true, side: THREE.DoubleSide, depthWrite: true,
    uniforms: { ...storm, ...soaking, ...waves, uCube: { value: null } },
    vertexShader: /* glsl */ `
      uniform sampler2D uPool; uniform float uTime; varying vec3 vWorld; ${AIR} ${STANDING}
      void main() { vWorld = position; vec4 here = textureLod(uPool, poolUv(position.xz), 0.0); vWorld.y = standing(position.xz, here); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying vec3 vWorld; uniform float uTime; uniform samplerCube uCube; uniform sampler2D uTilt[3]; uniform float uSides[3]; ${AIR} ${ON_ROCK} ${RUNNING} ${LAMPLIGHT} ${CHURN} ${THRESHOLD}
      vec2 foamAt(vec2 xz, vec2 speed, float cover) {
        float beat = uTime * 1.7 + 0.8 * texture2D(uFroth, xz * 0.03).g, one = fract(beat), two = fract(beat + 0.5);
        return mix(moment(xz, speed, cover, (one - 0.5) / 1.7, floor(beat) * 0.37), moment(xz, speed, cover, (two - 0.5) / 1.7, floor(beat + 0.5) * 0.37 + 0.5), abs(one * 2.0 - 1.0));
      }
      /** Foam lies along the surface however steeply the water stands. */
      vec2 foamOver(vec3 p, vec3 n, vec2 speed, float cover, float flat_) {
        if (cover < 0.02) return vec2(0.0, 0.5);
        vec3 faces = pow(abs(n), vec3(3.0)); faces = mix(faces / (faces.x + faces.y + faces.z), vec3(0.0, 1.0, 0.0), flat_); vec2 sum = vec2(0.0); float fall = -1.2;
        if (faces.y > 0.03) sum += faces.y * foamAt(p.xz, speed, cover);
        if (faces.x > 0.03) sum += faces.x * foamAt(p.zy + 7.0, vec2(speed.y, fall), cover);
        if (faces.z > 0.03) sum += faces.z * foamAt(p.xy + 3.0, vec2(speed.x, fall), cover);
        return sum;
      }
      void main() {
        vec2 uv = poolUv(vWorld.xz), e = vec2(${(1 / columns).toFixed(6)}, ${(1 / rows).toFixed(6)}); vec4 here = texture2D(uPool, uv); vec2 speed = texture2D(uTide, uv).rg;
        float leaving = through_(vWorld.xz, 7.5, 8.4), outdoors = through_(vWorld.xz, 5.4, 8.4); vec4 stream = runoff(vWorld.xz);
        if (leaving < 0.99 && (here.g < 0.0025 || here.r < -0.5)) discard;
        if (leaving > 0.0 && stream.r < leaving * (0.045 + 0.05 * texture2D(uFroth, vWorld.xz * 0.7).b)) discard;
        float deep = mix(here.g, stream.r, leaving), cover = mix(here.b, stream.g, leaving);
        vec2 slope = vec2(texture2D(uPool, uv + vec2(e.x, 0.0)).r - texture2D(uPool, uv - vec2(e.x, 0.0)).r, texture2D(uPool, uv + vec2(0.0, e.y)).r - texture2D(uPool, uv - vec2(0.0, e.y)).r) / ${(2 * side).toFixed(3)};
        float heap = churned(vWorld.xz, here.b, here.g); slope += (vec2(churned(vWorld.xz + vec2(0.02, 0.0), here.b, here.g), churned(vWorld.xz + vec2(0.0, 0.02), here.b, here.g)) - heap) / 0.02; heap *= 1.0 - leaving;
        speed *= min(1.0, 4.5 / max(length(speed), 1e-3)); speed = leaving > 0.0 ? mix(speed, current(vWorld.xz), leaving) : speed;
        slope = clamp(slope, -2.2, 2.2); if (leaving > 0.0) slope = mix(slope, leaning(vWorld.xz) * 0.75, leaving);
        vec3 toEye = cameraPosition - vWorld; float far = length(toEye); toEye /= far;
        vec2 fine = (texture2D(uTilt[1], vWorld.xz / uSides[1]).xy * 0.55 + texture2D(uTilt[2], vWorld.xz / uSides[2]).xy * 1.15) * 0.5, lean = slope + (braided(vWorld.xz, mix(speed, stream.zw, leaving)) + fine) * smoothstep(0.0, 0.12, deep);
        vec3 n = normalize(vec3(-lean.x, 1.0, -lean.y)); if (dot(n, toEye) < 0.02) n = normalize(n + toEye * (0.04 - dot(n, toEye)));
        vec3 day = dimSky(vec3(0.0, 1.0, 0.0)) * 2.1 + dimSky(vec3(n.x, 0.12, n.z)) * 0.7, beam = beamOn(vWorld) * outdoors + lanternOn(vWorld);
        float lit = unshaded(vWorld); vec3 lamp = lampOn(vWorld, n) * lit + dimly(vWorld, n); lamp *= (1.0 - through_(vWorld.xz, 6.2, 8.4)) / (1.0 + 0.5 * max(lamp.r, max(lamp.g, lamp.b)));
        vec3 sunk = mix(vec3(dot(lamp, vec3(0.3, 0.6, 0.1))), lamp, 0.25) * 0.55;
        vec2 foam = foamOver(vWorld, normalize(vec3(-slope.x, 1.0, -slope.y)), speed, clamp(cover, 0.0, 1.0) * smoothstep(0.002, 0.05, deep), leaving);
        vec2 carried = vWorld.xz - speed * (fract(uTime * 1.3) - 0.5) / 1.3, later = vWorld.xz - speed * (fract(uTime * 1.3 + 0.5) - 0.5) / 1.3 + 3.7; float bits = (mix(texture2D(uFroth, (carried + vWorld.y * 0.7) * 2.9).r, texture2D(uFroth, (later + vWorld.y * 0.7) * 2.9).r, abs(fract(uTime * 1.3) * 2.0 - 1.0)) - 0.5) * (1.0 - leaving);
        foam.x = mix(smoothstep(0.18, 0.62, foam.x + 0.55 * bits), foam.x, leaving); foam.y = clamp(foam.y + 1.1 * bits, 0.0, 1.0);
        float through = deep / max(dot(toEye, vec3(0.0, 1.0, 0.0)), 0.22), thick = mix(1.0 - exp(-through * (3.4 + 5.0 * cover)), 1.0, leaving);
        float rough = 0.10 + far * 0.00055, sheen = 0.02 + 0.98 * pow(1.0 - max(dot(n, toEye), 0.0), 5.0) / (1.0 + 5.5 * rough); vec3 bounced = reflect(-toEye, n); bounced.y = abs(bounced.y);
        vec3 mirrored = mix(min(textureCube(uCube, bounced).rgb, 4.0), dimSky(normalize(bounced + vec3(0.0, rough * 0.6, 0.0))), outdoors), toLamp = normalize(uGlowAt - vWorld);
        vec3 colour = mix((sunk + day * outdoors + beam * 0.35) * vec3(0.016, 0.050, 0.053), mirrored, sheen) + vec3(1.0, 0.62, 0.28) * 5.0 * pow(max(dot(n, normalize(toLamp + toEye)), 0.0), 420.0) * lit * smoothstep(0.45, 0.75, n.y) * (1.0 - outdoors) + beamOn(vWorld) * outdoors * pow(max(dot(n, normalize(normalize(uLamp - vWorld) + toEye)), 0.0), 90.0) * 1.6;
        colour = mix(colour, (sunk + day * outdoors + beam * 0.4) * vec3(0.085, 0.150, 0.148), smoothstep(0.05, 0.8, cover) * 0.55);
        float white = clamp(foam.x, 0.0, 1.0) * smoothstep(0.004, 0.03, deep) * 0.93; vec3 lather = spumeLit(lamp * 0.8 + day * outdoors * 1.1 + beam, foam, n.y) * mix(0.72 + 0.4 * smoothstep(-0.07, 0.06, heap), 1.0, leaving);
        float alpha = mix(clamp(thick + sheen, 0.0, 1.0), 1.0, white);
        gl_FragColor = vec4(mix(colour * mix(thick, 1.0, sheen), lather, white) / max(alpha, 0.02), alpha * mix(smoothstep(0.0025, 0.010, here.g), 1.0, leaving) * step(through_(vWorld.xz, 8.0, 9.0), 0.52));
      }`,
  });
  interior.glass.push(material);
  return Object.assign(new THREE.Mesh(geometry, material), { frustumCulled: false, renderOrder: 6, visible: false });
}

const DROPS = 1800;
/** Water in the air: drops thrown up by the rush or falling from whatever is still wet, each drawn out along its way as the eye sees it. */
class Spray {
  constructor() {
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
    this.spot = new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 4), 4), this.way = new THREE.InstancedBufferAttribute(new Float32Array(DROPS * 4), 4);
    geometry.setAttribute('aSpot', this.spot).setAttribute('aWay', this.way);
    this.drops = Array.from({ length: DROPS }, () => ({ alive: false, p: new THREE.Vector3(), v: new THREE.Vector3(), size: 0, age: 0, last: 1, heard: false }));
    this.next = 0;
    this.mesh = Object.assign(new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...storm, ...soaking },
      vertexShader: /* glsl */ `
        attribute vec4 aSpot, aWay; varying vec2 vUv; varying vec3 vWorld; varying float vThere;
        void main() {
          vUv = position.xy; vec3 eye = cameraPosition - aSpot.xyz; float far = length(eye); eye /= far;
          vec3 way = aWay.xyz - eye * dot(aWay.xyz, eye); float quick = length(way); way = quick > 0.05 ? way / quick : vec3(0.0, 1.0, 0.0);
          vThere = smoothstep(0.45, 1.1, far) * (1.0 - smoothstep(0.7, 1.0, aWay.w)) / (1.0 + quick * 0.25);
          vWorld = aSpot.xyz + normalize(cross(way, eye)) * position.x * aSpot.w * 0.6 + way * position.y * (aSpot.w + quick * 0.008); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        precision highp float; varying vec2 vUv; varying vec3 vWorld; varying float vThere; ${AIR} ${LAMPLIGHT}
        void main() {
          float r = length(vUv); if (r > 1.0) discard;
          vec3 light_ = lampOn(vWorld, normalize(uGlowAt - vWorld)) * 0.6 + dimly(vWorld, vec3(0.0, 1.0, 0.0)); light_ /= 1.0 + 0.5 * light_.r;
          gl_FragColor = vec4(light_ * vec3(0.72, 0.82, 0.88), 0.55 * smoothstep(1.0, 0.2, r) * vThere);
        }`,
    }), DROPS), { frustumCulled: false, renderOrder: 7, visible: false });
  }

  throw(x, y, z, vx, vy, vz, size, last, heard = false) {
    const drop = this.drops[this.next = (this.next + 1) % DROPS];
    drop.p.set(x, y, z), drop.v.set(vx, vy, vz);
    Object.assign(drop, { alive: true, size, age: 0, last, heard });
  }

  clear() {
    for (const drop of this.drops) drop.alive = false;
  }

  update(delta, pool, onLand) {
    let alive = 0;
    for (const drop of this.drops) {
      if (!drop.alive) continue;
      drop.age += delta;
      drop.v.y -= 9.81 * delta;
      drop.v.multiplyScalar(Math.exp(-delta * 0.3));
      drop.p.addScaledVector(drop.v, delta);
      pool.feel(drop.p.x, drop.p.z, feel);
      const [u, v] = place(drop.p.x, drop.p.z), off = Math.hypot(u - 4, v);
      if (off > 3.24 && Math.abs(v) > 0.45) drop.v.x *= -0.2, drop.v.z *= -0.2, drop.p.set(at(4 + (u - 4) * 3.22 / off, 0, 0).x, drop.p.y, -10 + v * 3.22 / off);
      if (drop.age > drop.last || drop.p.y < Math.max(feel.drawn, 0.004)) { drop.alive = false; if (drop.heard) onLand(drop.p); continue; }
      this.spot.setXYZW(alive, drop.p.x, drop.p.y, drop.p.z, drop.size);
      this.way.setXYZW(alive, drop.v.x, drop.v.y, drop.v.z, drop.age / drop.last);
      alive++;
    }
    this.mesh.visible = alive > 0;
    this.mesh.geometry.instanceCount = alive;
    this.spot.needsUpdate = this.way.needsUpdate = true;
  }
}
const feel = {}, under = {};

/** Bladder wrack torn off the rock, a flat tuft of forked ribbons to each piece. */
function wrack(count) {
  const places = [], ways = [], faces = [], shades = [];
  let seed = 11;
  const luck = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const ribbon = (x, z, angle, long, wide, depth) => {
    const steps = 9; let a = angle;
    for (let k = 0; k <= steps; k++) {
      const t = k / steps, w = wide * (0.55 + 0.6 * Math.sin(Math.min(t * 1.25, 1) * Math.PI * 0.8)) * (1 + 0.35 * Math.sin(k * 2.4 + seed % 7)), base = places.length / 3, y = 0.006 + 0.012 * Math.abs(Math.sin(k * 1.3 + angle * 3)) + 0.004 * depth + 0.003 * luck();
      for (const s of [-1, 0, 1]) places.push(x - Math.sin(a) * w * s, y + (s ? 0 : 0.0035), z + Math.cos(a) * w * s), ways.push(-Math.sin(a) * s * 0.5, 1, Math.cos(a) * s * 0.5), shades.push(t);
      if (k < steps) for (const s of [0, 1]) faces.push(base + s, base + s + 1, base + s + 4, base + s, base + s + 4, base + s + 3);
      a += (luck() - 0.5) * 0.7, x += Math.cos(a) * long / steps, z += Math.sin(a) * long / steps;
      if (depth < 2 && k === 5 && luck() < 0.8) ribbon(x, z, a + 0.6 * (luck() < 0.5 ? -1 : 1), long * 0.55, wide * 0.8, depth + 1);
    }
  };
  for (let k = 0; k < 9; k++) ribbon((luck() - 0.5) * 0.04, (luck() - 0.5) * 0.04, k * 0.7 + luck(), 0.13 + 0.16 * luck(), 0.011 + 0.006 * luck(), 0);
  const geometry = new THREE.BufferGeometry().setIndex(faces);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3)).setAttribute('normal', new THREE.Float32BufferAttribute(ways, 3)).setAttribute('aShade', new THREE.Float32BufferAttribute(shades, 1));
  return Object.assign(new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...storm, ...soaking },
    vertexShader: /* glsl */ `
      attribute float aShade; varying float vShade; varying vec3 vWorld, vOut; uniform sampler2D uPool; uniform float uTime; ${AIR} ${STANDING}
      void main() {
        vShade = aShade; vWorld = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz; vOut = mat3(instanceMatrix) * normal;
        vec4 here = textureLod(uPool, poolUv(vWorld.xz), 0.0); float swims = here.r > -0.5 ? smoothstep(0.012, 0.05, here.g) : 0.0;
        vWorld.y = mix(vWorld.y, standing(vWorld.xz, here) + position.y * 0.5 - 0.006 - 0.05 * smoothstep(0.35, 0.8, here.b), swims);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying float vShade; varying vec3 vWorld, vOut; ${AIR} ${LAMPLIGHT}
      void main() {
        vec3 n = normalize(vOut + 0.35 * (vec3(noise3(vWorld * 90.0), 0.5, noise3(vWorld.zyx * 90.0)) - 0.5)), toEye = normalize(cameraPosition - vWorld), toLamp = normalize(uGlowAt - vWorld); float lit = unshaded(vWorld + vec3(0.0, 0.03, 0.0));
        vec3 leaf = mix(vec3(0.014, 0.013, 0.006), vec3(0.050, 0.044, 0.016), vShade * (0.6 + 0.5 * noise3(vWorld * 40.0)));
        vec3 light_ = lampOn(vWorld, n) * lit + dimly(vWorld, n);
        gl_FragColor = vec4(leaf * light_ + vec3(1.0, 0.62, 0.30) * (0.22 * pow(max(dot(n, normalize(toLamp + toEye)), 0.0), 90.0) * lit + 0.03 * pow(1.0 - max(dot(n, toEye), 0.0), 4.0)), 1.0);
      }`,
  }), count), { frustumCulled: false, visible: false });
}

/** The sea in the keeper's room: let in by an open door, and slow to leave. */
export class Flood {
  constructor({ house, facts, interior, sounds, renderer, sea, rock }) {
    Object.assign(this, { house, interior, sounds, renderer, sea, pool: new Pool(rock), last: null, burst: null, wetAt: null, wave: null, out: false, pushed: { x: 0, z: 0, hold: 0 }, shaded: false, dripped: 0, knocked: 0 });
    this.wreck = new Wreckage(house, facts, rock, { onKnock: (mass, hard, name) => this.knock(mass, hard, name) });
    this.textures = [grid(), grid()];
    this.pens = this.textures.map(({ image }) => halves(image.data) ?? image.data);
    this.write = this.pens[0] === this.textures[0].image.data ? half : (value) => value;
    [soaking.uPool.value, soaking.uTide.value] = this.textures;
    this.surface = surface(interior, sea.waves.maps), this.spray = new Spray();
    this.weed = Array.from({ length: 11 }, () => ({ x: 0, y: 0, z: 0, yaw: Math.random() * 6.3, size: 0.75 + Math.random() * 0.7, afloat: false }));
    this.wrack = wrack(this.weed.length);
    this.puff = steam(at(STOVE.u - 0.12, STOVE.v - 0.06, 0.45), 0.62, new THREE.Color(0.30, 0.24, 0.19));
    this.puff.visible = false;
    this.meshes = [this.surface, this.spray.mesh, this.wrack, this.puff];
    this.prepareShade();
    weave(this.wreck.cloths, interior);
    this.tidy();
  }

  prepareShade() {
    this.shade = new THREE.WebGLRenderTarget(SHADE, SHADE, { type: THREE.HalfFloatType, format: THREE.RedFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    soaking.uShade.value = this.shade.texture;
    this.lamp = new THREE.PerspectiveCamera(THREE.MathUtils.radToDeg(2 * Math.atan(LOOK)), 1, 0.1, 6);
    this.lamp.position.copy(LAMP);
    this.lamp.up.set(0, 0, -1);
    this.lamp.lookAt(LAMP.x, 0, LAMP.z);
    this.lamp.updateMatrixWorld(true);
    const fragmentShader = `varying vec3 vWorld; void main() { gl_FragColor = vec4(1.0 / distance(vWorld, vec3(${LAMP.toArray().map((x) => x.toFixed(4)).join(', ')})), 0.0, 0.0, 1.0); }`;
    const plain = new THREE.ShaderMaterial({ side: THREE.DoubleSide, fragmentShader, vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }' });
    this.casters = this.wreck.pivots.flatMap((pivot) => meshesOf(pivot)).filter(({ material }) => !material.name.startsWith('glass')).map((mesh) => {
      const { cloth } = mesh.userData;
      const material = cloth ? new THREE.ShaderMaterial({ side: THREE.DoubleSide, fragmentShader, uniforms: cloth.uniforms, vertexShader: `varying vec3 vWorld; ${WOVEN.head} void main() { ${WOVEN.gather} vWorld = knotAt + knotOne * clothRest.x + knotTwo * clothRest.y + knotOut * clothRest.z; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }` }) : plain;
      const caster = new THREE.Mesh(mesh.geometry, material);
      caster.matrixAutoUpdate = caster.matrixWorldAutoUpdate = false;
      caster.frustumCulled = false;
      return { caster, mesh };
    });
    this.scene = new THREE.Scene();
    this.scene.add(...this.casters.map(({ caster }) => caster));
  }

  /** What stands between the hanging lamp and the floor, as the lamp sees it. */
  castShade() {
    const { renderer } = this, former = renderer.getRenderTarget(), colour = renderer.getClearColor(_colour).clone(), alpha = renderer.getClearAlpha();
    for (const { caster, mesh } of this.casters) mesh.updateWorldMatrix(true, false), caster.matrixWorld.copy(mesh.matrixWorld);
    renderer.setRenderTarget(this.shade);
    renderer.setClearColor(0, 1);
    renderer.clear();
    renderer.render(this.scene, this.lamp);
    renderer.setRenderTarget(former);
    renderer.setClearColor(colour, alpha);
  }

  /** The room as the keeper left it. */
  tidy() {
    this.pool.clear(), this.wreck.restore(), this.spray.clear();
    for (const uniform of [soaking.uAfter, soaking.uSoaked, soaking.uWetSince]) uniform.value = 0;
    Object.assign(this, { burst: null, wetAt: null, out: false, steamed: null });
    for (const weed of this.weed) weed.afloat = false;
    for (const mesh of this.meshes) mesh.visible = false;
    this.paint();
  }

  get wet() {
    return this.wetAt !== null;
  }

  get wading() {
    return this.pool.wettest > 0.03;
  }

  /** How deep the sea stands above the sill. */
  outside() {
    const { x, z } = at(8.45, 0, 0), { depth, ground } = this.pool.rock.feel(x, z, feel);
    return Math.max(depth + Math.min(ground, 0) - 0.02, 0);
  }

  begin(time) {
    this.burst = time;
    this.wetAt ??= time;
    this.sounds.inrush(1);
    for (const weed of this.weed) if (!weed.afloat && (!weed.ashore || Math.random() < 0.5)) {
      const door = at(7.6 + Math.random() * 0.6, (Math.random() - 0.5) * 0.7, 0);
      Object.assign(weed, { x: door.x, z: door.z, y: 0.1, afloat: true, ashore: true, wait: Math.random() * 2.2 });
    }
  }

  knock(mass, hard, name) {
    if (this.now < this.knocked) return;
    this.knocked = this.now + 0.05 + 0.08 * Math.random();
    this.sounds.knock(Math.min(mass / 14, 1), Math.min((hard - 0.6) / 3.5, 1), /mug|kettle|lamp|dividers/.test(name) ? 'metal' : /jug/.test(name) ? 'stone' : /pillow|cushion|hat|boot|oilskin/.test(name) ? 'soft' : 'wood');
  }

  update(time, { open, hotel }) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    if (this.last !== null && time - this.last > HOUSEKEEPING && this.wet) this.tidy();
    this.last = this.now = time;
    const ajar = open && !hotel, sea = ajar ? this.outside() : 0;
    this.sea.runoff.join({ pool: this.textures[0], tide: this.textures[1] }, ajar);
    if (ajar || this.wreck.abroad) this.sea.runoff.listen();
    if (!sea && !this.wet) return;
    if (sea > 0.3 && (this.burst === null || time - this.burst > PERIOD)) this.begin(time);
    if (sea && !this.wet) this.wetAt = time;
    if (delta) this.run(time, delta, sea, ajar);
    this.show(time);
  }

  run(time, delta, sea, open) {
    const { pool, wreck } = this, since = this.burst === null ? -1 : time - this.burst;
    this.ebbed = (this.ebbed ?? 0) + delta;
    if (sea || pool.wettest > CALM || !pool.idle && this.ebbed > 0.05) pool.advance(this.ebbed, sea, open), this.paint(), this.ebbed = 0;
    if (pool.idle) this.ebbed = 0;
    if (since > 0 && since < 2 * POURS) wreck.reach(pool, since > 2.1);
    const middle = this.out || since > 0.8;
    if (middle) this.out = true, soaking.uAfter.value = Math.min(soaking.uAfter.value + delta / 1.1, 1);
    soaking.uSoaked.value = Math.min(soaking.uSoaked.value + delta * 3, 1);
    if (sea || pool.wettest > 0.03) this.soakedLast = time;
    soaking.uWetSince.value = time - (this.soakedLast ?? time);
    if (wreck.update(delta, time, pool, open) || !this.shaded) this.castShade(), this.shaded = true;
    if (!pool.idle || !wreck.asleep) this.drift(delta);
    this.splash(delta, sea);
    if (this.out && this.steamed === null) {
      const stove = at(STOVE.u - 0.35, STOVE.v - 0.18, 0);
      if (pool.feel(stove.x, stove.z, feel).depth > 0.3) this.steamed = time, this.sounds.quench();
    }
  }

  get lampLost() {
    return this.out || this.wreck.named.tablelamp.loose;
  }

  get quenched() {
    return this.steamed !== null;
  }

  /** Whether something as wide as a tuft of weed would lie flat here. */
  level(x, z) {
    return [[0, 0], [0.24, 0], [-0.24, 0], [0, 0.24], [0, -0.24]].every(([dx, dz]) => this.pool.feel(x + dx, z + dz, under).ground < 0.06);
  }

  drift(delta) {
    const { pool, weed, wrack: mesh } = this;
    mesh.visible = true;
    weed.forEach((piece, k) => {
      if (!piece.ashore) return void mesh.setMatrixAt(k, _m.makeScale(0, 0, 0));
      pool.feel(piece.x, piece.z, feel);
      if (piece.wait > 0) piece.wait -= delta;
      else if (feel.depth > 0.012) {
        const x = piece.x + feel.x * delta * 0.9, z = piece.z + feel.z * delta * 0.9, [u, v] = place(x, z), off = Math.hypot(u - 4, v);
        if (off < 3.05 && this.level(x, z) || Math.abs(v) < 0.3 && u > 6.9 && u < 8.1) piece.x = x, piece.z = z;
        piece.yaw += (feel.x * 0.7 - feel.z * 0.4) * delta;
      }
      const rest = pool.feel(piece.x, piece.z, feel).depth > 0.02 ? feel.drawn : Math.max(feel.ground, this.wreck.spread(piece)) + 0.004;
      piece.y += (rest - piece.y) * (1 - Math.exp(-delta * 8));
      mesh.setMatrixAt(k, _m.compose(_a.set(piece.x, piece.wait > 0 ? -5 : piece.y, piece.z), _q.setFromAxisAngle(_b.set(0, 1, 0), piece.yaw), _s.setScalar(piece.size)));
    });
    mesh.instanceMatrix.needsUpdate = true;
  }

  /** Lumps of water leave wherever it is stopped short, and drops fall from the edges for as long as they are wet. */
  splash(delta, sea) {
    const { pool, spray } = this;
    const often = 4, eager = delta * 60 * often * 0.12;
    if (pool.wettest > 0.25) for (let k = Math.floor(Math.random() * often); k < pool.depth.length; k += often) {
      const deep = pool.depth[k];
      if (deep < 0.05) continue;
      const vx = pool.east[k], vz = pool.south[k], quick = Math.hypot(vx, vz), stopped = Math.max(quick - Math.hypot(pool.east[k + 1] ?? 0, pool.south[k + columns] ?? 0), 0);
      if (k % columns < 6) continue;
      const step = Math.abs((pool.depth[k + 1] ?? deep) - (pool.depth[k - 1] ?? deep)), leading = quick > 1.2 && Math.min(pool.depth[k + 1] ?? 1, pool.depth[k - 1] ?? 1, pool.depth[k + columns] ?? 1, pool.depth[k - columns] ?? 1) < 0.02 ? 1 : 0;
      if (Math.random() / eager > stopped * 0.10 + Math.max(quick - 2.4, 0) * 0.03 + Math.max(step - 0.2, 0) * 0.5 + leading * 0.6) continue;
      const [u, v] = pool.spot(k), spot = at(u, v, 0), up = (0.8 + 2.6 * Math.random()) * Math.min(quick / 3, 1.4);
const ahead = 0.35 + 0.75 * leading, vx_ = vx * ahead + Math.random() - 0.5, vz_ = vz * ahead + Math.random() - 0.5, loose = () => 0.7 * (Math.random() - 0.5);
      for (let drops = 1 + Math.floor(6 * Math.random() ** 2); drops > 0; drops--) spray.throw(spot.x + 0.12 * loose(), Math.max(pool.level[k], 0) + 0.06 * Math.random(), spot.z + 0.12 * loose(), vx_ + loose(), up + loose(), vz_ + loose(), 0.002 + 0.004 * Math.random() ** 2, 1.2, Math.random() < 0.15);
    }
    const since = soaking.uWetSince.value, rate = 46 * Math.exp(-since / 40) + 2.2;
    this.dripped += delta * rate;
    while (this.dripped > 1) {
      this.dripped -= 1;
      const [x, y, z] = this.edge();
      spray.throw(x, y, z, 0, 0, 0, 0.002 + 0.0015 * Math.random(), 2, true);
    }
    spray.update(delta, pool, (spot) => Math.random() < 0.25 && this.sounds.plink(spot));
  }

  /** Somewhere wet for a drop to fall from: a hem, a sill, the lip of a stair or whatever has come to rest above the floor. */
  edge() {
    const pick = Math.random();
    if (pick < 0.28) return at(2.95 + 2.1 * Math.random(), 1.755, 0.46).toArray();
    if (pick < 0.5) { const angle = (-62 - 101 * Math.random()) * Math.PI / 180, turned = -62 - angle * 180 / Math.PI; return at(4 + 2.335 * Math.cos(angle), 2.335 * Math.sin(angle), Math.min(3.2 * (Math.floor(turned / 7.9) + 1) / 17, 1.2) - 0.03).toArray(); }
    if (pick < 0.7) { const { pivot, axis, side: along } = this.wreck.hung[Math.random() < 0.5 ? 0 : 1], aside = (Math.random() - 0.5) * 0.4; return [pivot.position.x + axis.x * 0.12 + along.x * aside, 0.68, pivot.position.z + axis.z * 0.12 + along.z * aside]; }
    const near = this.wreck.solids.filter(({ gone, pivot }) => !gone && place(pivot.position.x, pivot.position.z)[0] < 8), { pivot, reach } = near[Math.floor(Math.random() * near.length)];
    return [pivot.position.x + (Math.random() - 0.5) * reach, pivot.position.y, pivot.position.z + (Math.random() - 0.5) * reach];
  }

  show(time) {
    const { puff } = this, steaming = this.steamed === null ? 0 : time - this.steamed;
    this.surface.visible = !this.pool.idle;
    puff.visible = this.quenched && steaming < 24;
    puff.material.uniforms.uTime.value = time * 2.2;
    puff.material.uniforms.uFade.value = smoothstep(steaming, 0, 0.4) * (2.2 * Math.exp(-steaming / 4) + 0.65 * (1 - smoothstep(steaming, 10, 24)));
  }

  paint() {
    const { pool, textures, write: half } = this, [first, second] = this.pens;
    for (let k = 0; k < pool.depth.length; k++) {
      const a = k * 4, deep = pool.depth[k];
      first[a] = half(pool.level[k]), first[a + 1] = half(pool.shown[k]), first[a + 2] = half(deep > 0.004 ? pool.foam[k] / deep : pool.shown[k] > 0.004 ? 0.7 : 0);
      second[a] = half(pool.east[k]), second[a + 1] = half(pool.south[k]), second[a + 2] = half(pool.tide[k]), second[a + 3] = half(pool.scum[k]);
    }
    for (const texture of textures) texture.needsUpdate = true;
  }

  /** How the water where you stand carries you, and how much of your footing it takes. */
  current(position, delta) {
    const { pushed, pool } = this;
    pool.feel(position.x, position.z, feel);
    const deep = feel.depth, hold = this.wet ? smoothstep(deep, 0.05, 1.0) : 0, catching = 1 - Math.exp(-delta * 7);
    if (hold > 0.45 && pushed.hold <= 0.45) this.sounds.drench(hold);
    pushed.x += (feel.x * hold * 0.62 - pushed.x) * catching, pushed.z += (feel.z * hold * 0.62 - pushed.z) * catching;
    pushed.hold = hold;
    return pushed;
  }

  /** How far under the water something is. */
  over({ x, y, z }) {
    return this.wet && !this.pool.idle ? this.pool.feel(x, z, feel).surface - y : -9;
  }
}
const _m = new THREE.Matrix4(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _s = new THREE.Vector3(), _q = new THREE.Quaternion(), _colour = new THREE.Color();
