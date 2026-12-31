import * as THREE from 'three';
import { daylight, setEvening, skyDome, SKY, SUN, SunShadow } from './daylight.js';
import { hangFrom, plainGeometry } from './geometry.js';
import { CAUSTICS, NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.villa.doorZ;
const SEA = -1.15;
const DECK_END = 10.6;
const DECK_HALF = 4.72;
const STAIR_HALF = 1.72;
const STAIR_END = DECK_END + 1.1;
const { clamp, lerp, smoothstep } = THREE.MathUtils;
const at = (out, across, up) => new THREE.Vector3(WALL_BACK + out, up, DOOR_Z - across);

const random = (() => {
  let seed = 9091;
  return () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
})();
const between = (low, high) => low + (high - low) * random();

/** The bay, exactly as pipeline/shore.py shapes it. */
const shoreline = (across) => 23 + 45 * (1 - Math.exp(-((across / 55) ** 2)));
function groundHeight(out, across) {
  const beyond = out - shoreline(across);
  if (beyond > 0) return SEA - 3.2 * (1 - Math.exp(-0.028 * beyond));
  const inland = -beyond;
  const ripple = 0.045 * Math.sin(out * 0.7 + across * 0.3) * Math.sin(across * 0.55 - out * 0.2);
  const dune = 1.1 * clamp((Math.abs(across) - 9) / 14, 0, 1) * clamp((inland - 11) / 12, 0, 1);
  return SEA + 0.75 * (1 - Math.exp(-0.11 * inland)) + ripple * Math.min(1, inland / 8) + dune;
}

/** How far the latest wave has run up the sand, in metres above the still waterline. */
const waveClock = (across, time) => time / 7.5 + 0.35 * Math.sin(across * 0.11 + 0.7) + 0.12 * Math.sin(across * 0.37 + 2);
function runUp(across, time) {
  const clock = waveClock(across, time);
  const wave = Math.floor(clock);
  const phase = clock - wave;
  const lobes = 0.8 + 0.22 * Math.sin(across * 0.55 + wave * 2.1) + 0.14 * Math.sin(across * 1.3 + wave * 4.7);
  const reach = (1.7 + 0.9 * Math.sin(wave * 12.9) ** 2) * lobes;
  return reach * (phase < 0.3 ? Math.sin((phase / 0.3) * 1.5708) : Math.cos(((phase - 0.3) / 0.7) * 1.5708)) - 0.3;
}

const BAY = /* glsl */ `
uniform float uTime;
float shoreline(float across) { float q = across / 55.0; return 23.0 + 45.0 * (1.0 - exp(-q * q)); }
vec2 onBay(vec3 world) { return vec2(world.x - ${WALL_BACK.toFixed(2)}, ${DOOR_Z.toFixed(1)} - world.z); }
float groundHeight(vec2 bay) {
  float beyond = bay.x - shoreline(bay.y);
  if (beyond > 0.0) return ${SEA} - 3.2 * (1.0 - exp(-0.028 * beyond));
  float inland = -beyond;
  float ripple = 0.045 * sin(bay.x * 0.7 + bay.y * 0.3) * sin(bay.y * 0.55 - bay.x * 0.2);
  float dune = 1.1 * clamp((abs(bay.y) - 9.0) / 14.0, 0.0, 1.0) * clamp((inland - 11.0) / 12.0, 0.0, 1.0);
  return ${SEA} + 0.75 * (1.0 - exp(-0.11 * inland)) + ripple * min(1.0, inland / 8.0) + dune;
}
float waveClock(float across) { return uTime / 7.5 + 0.35 * sin(across * 0.11 + 0.7) + 0.12 * sin(across * 0.37 + 2.0); }
float runUp(float across, out float phase) {
  float clock = waveClock(across), wave = floor(clock);
  phase = clock - wave;
  float lobes = 0.8 + 0.22 * sin(across * 0.55 + wave * 2.1) + 0.14 * sin(across * 1.3 + wave * 4.7);
  float big = sin(wave * 12.9), reach = (1.7 + 0.9 * big * big) * lobes;
  return reach * (phase < 0.3 ? sin(phase / 0.3 * 1.5708) : cos((phase - 0.3) / 0.7 * 1.5708)) - 0.3;
}
`;

const SWAY = /* glsl */ `
attribute float aLimb;
vec3 swayed(vec3 p, mat4 stand) {
  float beat = stand[3].x * 0.37 + stand[3].z * 0.61, tall = p.y / 9.0;
  float gust = 0.65 + 0.35 * sin(uTime * 0.31 + stand[3].x * 0.06);
  p.xz += tall * tall * gust * vec2(0.16 * sin(uTime * 0.83 + beat), 0.11 * cos(uTime * 0.67 + beat * 1.7));
  float limb = aLimb * aLimb;
  float turn = atan(p.z, p.x) * 3.0;
  p.y += limb * gust * (0.020 * sin(uTime * 1.9 + turn + beat) + 0.007 * sin(uTime * 4.7 + turn * 2.0 + p.x * 3.0));
  p.xz += aLimb * gust * 0.016 * vec2(sin(uTime * 2.6 + p.y * 2.0 + beat), cos(uTime * 2.2 + turn));
  return p;
}
`;

/** A dolphin's path: ballistic through the air, then a mirrored dip that meets it at the same angle. */
const LEAP = { height: 1.55, air: 6, dip: 6.6, speed: 5.4, jumps: 5 };
LEAP.stride = LEAP.air + LEAP.dip;
const ARC = /* glsl */ `
attribute vec3 aLeap;
vec2 arc(float x) {
  float q = mod(x, ${LEAP.stride.toFixed(2)}), slope = ${((4 * LEAP.height) / LEAP.air).toFixed(4)};
  if (q < ${LEAP.air.toFixed(2)}) { float f = q / ${LEAP.air.toFixed(2)}; return vec2(slope * ${LEAP.air.toFixed(2)} * f * (1.0 - f), slope * (1.0 - 2.0 * f)); }
  float f = (q - ${LEAP.air.toFixed(2)}) / ${LEAP.dip.toFixed(2)};
  return vec2(-slope * ${LEAP.dip.toFixed(2)} * f * (1.0 - f), -slope * (1.0 - 2.0 * f));
}
void leaping(inout vec3 p, inout vec3 n) {
  float s = clamp(0.5 - p.z / 2.6, 0.0, 1.0);
  float beat = aLeap.z - 2.6 * s;
  p.y += 0.24 * s * s * sin(beat);
  n.z += n.y * 0.42 * s * cos(beat);
  float c = cos(aLeap.y), d = sin(aLeap.y);
  p.xy = mat2(c, d, -d, c) * p.xy; n.xy = mat2(c, d, -d, c) * n.xy;
  vec2 middle = arc(aLeap.x);
  float run = p.z / sqrt(1.0 + middle.y * middle.y);
  vec2 here = arc(aLeap.x + run);
  float slope = mix(middle.y, here.y, 0.8);
  float height = mix(middle.x + run * middle.y, here.x, 0.8);
  vec2 up = normalize(vec2(1.0, -slope));
  p = vec3(p.x, height + p.y * up.x, run + p.y * up.y);
  n = normalize(vec3(n.x, n.y * up.x - n.z * up.y, n.y * up.y + n.z * up.x));
}`;

const LEAVES = {
  palmleaf: [new THREE.Color(0.05, 0.14, 0.016), new THREE.Color(0.17, 0.26, 0.032), 0.8],
  palmdry: [new THREE.Color(0.30, 0.18, 0.07), new THREE.Color(0.44, 0.30, 0.13), 0.45],
};

/** Sunlit greenery and small props, all instanced. `thin` lets the sun glow through. */
function growing(source, { sway = true, thin = 0, tint = null, flap = false, leap = false } = {}) {
  const material = new THREE.MeshStandardMaterial({
    name: source.name, color: tint ? 0xffffff : source.color, map: source.map, normalMap: source.normalMap, roughness: thin ? 0.42 : Math.max(source.roughness, 0.45),
    alphaTest: source.alphaTest || (source.transparent ? 0.4 : 0), side: thin || source.side === THREE.DoubleSide ? THREE.DoubleSide : THREE.FrontSide,
  });
  if (material.map) material.map.anisotropy = 8;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, daylight, tint && { uYoung: { value: tint[0] }, uOld: { value: tint[1] } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\nuniform float uTime; varying vec3 vWorld; varying vec2 vLeaf;\n${sway ? SWAY : ''}\n${leap ? ARC : ''}`)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${leap ? 'vec3 leapt = position; leaping(leapt, objectNormal);' : ''}`)
      .replace('#include <project_vertex>', `
        vLeaf = uv;
        ${sway ? 'transformed = swayed(transformed, instanceMatrix);' : ''}${leap ? 'transformed = leapt;' : ''}
        ${flap ? `float beat = uTime * 9.0 + instanceMatrix[3].x; float effort = smoothstep(-0.2, 0.7, sin(uTime * 0.6 + instanceMatrix[0].y * 9.0 + float(gl_InstanceID) * 2.1));
        float span = abs(transformed.z); transformed.y += span * (0.10 + effort * 0.62 * sin(beat - span * 1.6)); transformed.z *= 1.0 - 0.16 * effort * abs(sin(beat));` : ''}
        #include <project_vertex>
        vWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWorld; varying vec2 vLeaf; ${tint ? 'uniform vec3 uYoung, uOld;' : ''}\n${SUN} ${SKY}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n${tint ? 'diffuseColor.rgb = mix(uYoung, uOld, vLeaf.x) * mix(0.8, 1.15, vLeaf.y);' : ''}`)
      .replace('#include <lights_fragment_maps>', /* glsl */ `
        keepOutOfHallway(vWorld);
        vec3 facing = inverseTransformDirection(normal, viewMatrix);
        float lit = sunShade(vWorld, facing);
        irradiance += PI * uAmbient * mix(vec3(0.42, 0.38, 0.32), vec3(1.0), 0.5 + 0.5 * facing.y) * ${thin ? '0.85' : '1.0'};
        IncidentLight beam;
        beam.color = uSunColour * lit;
        beam.direction = normalize((viewMatrix * vec4(uSunDirection, 0.0)).xyz);
        beam.visible = true;
        RE_Direct(beam, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
        irradiance += uSunColour * lit * max(-dot(facing, uSunDirection), 0.0) * vec3(1.0, 1.25, 0.55) * ${thin.toFixed(2)};`)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = hazed(gl_FragColor.rgb, vWorld) * uExposure;');
  };
  material.customProgramCacheKey = () => `growing-${sway}-${thin}-${Boolean(tint)}-${flap}-${leap}`;
  return material;
}

const depthMaterial = new THREE.ShaderMaterial({
  uniforms: daylight, side: THREE.DoubleSide, colorWrite: false,
  vertexShader: `uniform float uTime; ${SWAY} void main() { gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(swayed(position, instanceMatrix), 1.0); }`,
  fragmentShader: 'void main() {}',
});

/** Distance from the crown, so tips move most and trunks not at all. */
function withLimb(geometry, crown) {
  const { position } = geometry.attributes;
  const limb = new Float32Array(position.count);
  if (crown) for (let k = 0; k < limb.length; k++) limb[k] = Math.hypot(position.getX(k) - crown.x, position.getY(k) - crown.y, position.getZ(k) - crown.z);
  const copy = geometry.clone();
  copy.setAttribute('aLimb', new THREE.BufferAttribute(limb, 1));
  return copy;
}

function meshesOf(root) {
  const list = [];
  root.traverse((node) => node.isMesh && list.push(node));
  return list;
}

const pose = new THREE.Object3D();
const placed = (x, y, z, turn, scale) => {
  pose.position.set(x, y, z);
  pose.rotation.set(0, turn, 0);
  pose.scale.setScalar(scale);
  pose.updateMatrix();
  return pose.matrix.clone();
};

function crowd(geometry, material, matrices) {
  const mesh = new THREE.InstancedMesh(geometry, material, matrices.length);
  matrices.forEach((matrix, index) => mesh.setMatrixAt(index, matrix));
  mesh.frustumCulled = false;
  return mesh;
}

function sandSheet(textures) {
  const rows = [];
  for (let s = -62; s < -30; s += 2) rows.push(s);
  for (let s = -30; s <= 12; s += 0.35) rows.push(s);
  const columns = [];
  for (let k = -170; k <= 170; k++) columns.push(Math.sign(k) * (Math.abs(k) * 0.32 + 6e-7 * Math.abs(k) ** 4 * 0.8));
  const positions = [], normals = [], index = [];
  const slope = 0.05;
  for (const s of rows) for (const across of columns) {
    const out = shoreline(across) + s;
    const spot = at(out, across, groundHeight(out, across));
    positions.push(spot.x, spot.y, spot.z);
    const dx = (groundHeight(out + slope, across) - groundHeight(out - slope, across)) / (2 * slope);
    const dz = -(groundHeight(out, across + slope) - groundHeight(out, across - slope)) / (2 * slope);
    const length = Math.hypot(dx, 1, dz);
    normals.push(-dx / length, 1 / length, -dz / length);
  }
  const wide = columns.length;
  for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < wide - 1; i++) {
    const a = j * wide + i;
    index.push(a, a + wide, a + 1, a + 1, a + wide, a + wide + 1);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geometry.setIndex(index);
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...daylight, uSand: { value: textures.beachSand }, uRelief: { value: textures.beachSandNormal }, uLampMap: { value: textures.sand_lamps }, uDayMap: { value: textures.sand_day }, uDuskMap: { value: textures.sand_dusk } },
    vertexShader: 'varying vec3 vWorld, vUp; void main() { vWorld = position; vUp = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vUp;
      uniform sampler2D uSand, uRelief, uLampMap, uDayMap, uDuskMap;
      ${NOISE} ${BAY} ${SUN} ${SKY}
      void main() {
        keepOutOfHallway(vWorld);
        vec2 bay = onBay(vWorld);
        float beyond = bay.x - shoreline(bay.y), phase, reach = runUp(bay.y, phase);
        vec2 uv = bay / 2.3, turned = mat2(0.8, -0.6, 0.6, 0.8) * bay / 5.9;
        float mixing = smoothstep(0.35, 0.65, noise3(vec3(bay * 0.45, 1.0)));
        vec3 albedo = mix(texture2D(uSand, uv).rgb, texture2D(uSand, turned).rgb, mixing);
        vec3 relief = mix(texture2D(uRelief, uv).xyz, texture2D(uRelief, turned).xyz, mixing) * 2.0 - 1.0;
        float away = distance(cameraPosition, vWorld);
        float line = beyond + 0.55 * noise3(vec3(bay.y * 0.9, 0.0, 3.0)) + 0.18 * noise3(vec3(bay.y * 3.1, 1.0, 5.0));
        float wet = smoothstep(-3.1, -2.2, line);
        float film = wet * smoothstep(-reach - 1.5, -reach + 0.1, beyond) * mix(1.0, 0.75, phase);
        vec2 ripple = vec2(cos(bay.x * 21.0 + 3.0 * noise3(vec3(bay * 1.1, 2.0))), 0.0) * 0.10 * smoothstep(-13.0, -8.0, beyond) * (1.0 - wet) * smoothstep(9.0, 2.0, away);
        vec3 normal = normalize(vUp + (vec3(relief.x, 0.0, -relief.y) * mix(0.8, 0.42, uEvening) + vec3(ripple.x, 0.0, ripple.y)) * mix(1.0, 0.12, wet) * smoothstep(60.0, 8.0, away));
        albedo *= 0.90 + 0.2 * noise3(vec3(bay * 0.16, 7.0));
        vec2 drift = bay + 0.09 * vec2(fbm(vec3(bay * 9.0, 4.0), 3), fbm(vec3(bay.yx * 9.0, 8.0), 3));
        float strands = 1.0 - abs(fbm(vec3(mat2(0.8, -0.6, 0.6, 0.8) * drift * 15.0, 2.0), 5) * 2.0 - 0.97) * 5.0;
        float tideline = exp(-pow((line + 3.25) * 3.6, 2.0)) * smoothstep(0.0, 0.7, strands) * smoothstep(0.38, 0.62, fbm(vec3(bay * 2.6, 9.0), 3)) * smoothstep(22.0, 6.0, away);
        albedo = mix(albedo, vec3(0.16, 0.12, 0.07), tideline * 0.55);
        albedo = mix(albedo, vec3(0.05, 0.08, 0.02), smoothstep(-20.0, -30.0, beyond) * smoothstep(26.0, 40.0, abs(bay.y)) * 0.9);
        albedo = mix(albedo, albedo * vec3(0.52, 0.45, 0.38), wet);
        vec2 plan = (bay + vec2(6.0, 24.0)) / 48.0;
        vec2 edge = smoothstep(vec2(0.0), vec2(0.06), plan) * smoothstep(vec2(1.0), vec2(0.94), plan);
        float known = edge.x * edge.y;
        vec3 baked = mix(texture2D(uDayMap, plan).rgb, texture2D(uDuskMap, plan).rgb, uEvening);
        vec3 light = mix(uAmbient, baked, known) + texture2D(uLampMap, plan).rgb * uNight * known;
        float lit = sunShade(vWorld, vUp);
        light += uSunColour / 3.14159 * max(dot(normal, uSunDirection), 0.0) * lit;
        vec3 colour = albedo * light;
        vec3 toEye = normalize(cameraPosition - vWorld);
        vec3 glaze = normalize(mix(normal, vUp, 0.85));
        float fresnel = 0.02 + 0.98 * pow(1.0 - max(dot(glaze, toEye), 0.0), 5.0);
        vec3 bounce = reflect(-toEye, glaze);
        bounce.y = abs(bounce.y) + 0.01;
        colour = mix(colour, skyAt(normalize(bounce)), fresnel * film * 0.9);
        vec3 glint = reflect(-toEye, normalize(mix(normal, vUp, 0.35)));
        colour += uSunColour * lit * film * min(0.3, 2.2 * fresnel) * pow(max(dot(glint, uSunDirection), 0.0), 220.0);
        float grain = step(0.9985, hash31(floor(vec3(bay * 420.0, 1.0)))) * smoothstep(3.5, 1.0, away) * (1.0 - wet);
        colour += uSunColour * lit * grain * 0.25;
        gl_FragColor = vec4(hazed(colour, vWorld) * uExposure, 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  return mesh;
}

function sea() {
  const rows = [];
  for (let s = -4.6; s < 14; s += 0.14) rows.push(s);
  for (let s = 14, step = 0.2; s < 1500; s += step, step *= 1.075) rows.push(s);
  const columns = [];
  for (let k = -190; k <= 190; k++) columns.push(Math.sign(k) * (Math.abs(k) * 0.3 + 1.05e-6 * Math.abs(k) ** 4));
  const spots = [], index = [];
  for (const s of rows) for (const across of columns) spots.push(s, across, 0);
  const wide = columns.length;
  for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < wide - 1; i++) {
    const a = j * wide + i;
    index.push(a, a + wide, a + 1, a + 1, a + wide, a + wide + 1);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(spots, 3));
  geometry.setIndex(index);
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: true, uniforms: daylight,
    vertexShader: /* glsl */ `
      varying vec3 vWorld; varying float vSwell;
      ${BAY}
      float crest(float s, float across) {
        float q = fract(waveClock(across) + s / 9.0 + 0.5) - 0.5;
        float tall = 0.34 * smoothstep(-0.4, 3.2, s) * smoothstep(38.0, 7.0, s);
        return tall * exp(-pow(q * (q < 0.0 ? 11.0 : 5.0), 2.0));
      }
      void main() {
        float s = position.x, across = position.y, phase, reach = runUp(across, phase);
        float out_ = shoreline(across) + s, bed = groundHeight(vec2(out_, across));
        vSwell = crest(s, across);
        float swell = 0.05 * smoothstep(20.0, 90.0, s) * (sin(s * 0.11 + uTime * 0.7 + across * 0.02) + 0.6 * sin(s * 0.07 - across * 0.09 + uTime * 0.5));
        float level = ${SEA} + vSwell + swell;
        float film = bed + 0.004 + 0.035 * smoothstep(0.0, 1.8, s + reach);
        level = s > -reach - 0.1 ? mix(max(level, film), level, smoothstep(1.5, 4.0, s)) : bed - 0.05;
        vWorld = vec3(${WALL_BACK.toFixed(2)} + out_, level, ${DOOR_Z.toFixed(1)} - across);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; varying float vSwell;
      ${NOISE} ${CAUSTICS} ${BAY} ${SUN} ${SKY}
      float chop(vec2 p) {
        float sum = 0.0, size = 0.5;
        vec2 drift = vec2(-0.55, 0.18) * uTime;
        for (int k = 0; k < 4; k++) { sum += size * noise3(vec3(p + drift, uTime * 0.42 + float(k) * 7.0)); p = mat2(0.8, -0.6, 0.6, 0.8) * p * 2.1; drift *= -1.25; size *= 0.48; }
        return sum;
      }
      float lace(vec2 p, float cover) {
        p *= 1.7;
        vec2 warp = vec2(noise3(vec3(p * 1.7, uTime * 0.16)), noise3(vec3(p.yx * 1.7 + 9.0, uTime * 0.16)));
        float net = abs(noise3(vec3(p * 2.6 + warp * 2.2, uTime * 0.1)) - 0.5) * 2.0;
        float fine = abs(noise3(vec3(p * 7.0 + warp * 3.0, uTime * 0.2)) - 0.5) * 2.0;
        return smoothstep(cover, cover * 0.35, net * 0.75 + fine * 0.35);
      }
      void main() {
        vec2 bay = onBay(vWorld);
        float s = bay.x - shoreline(bay.y), phase, reach = runUp(bay.y, phase);
        float behind = s + reach + 0.16 * (noise3(vec3(bay.y * 4.0, uTime * 0.3, 1.0)) - 0.5) + 0.05 * (noise3(vec3(bay.y * 17.0, uTime * 0.5, 2.0)) - 0.5);
        if (behind < 0.0) discard;
        vec3 toEye = cameraPosition - vWorld;
        float away = length(toEye);
        toEye /= away;
        float thin = smoothstep(0.0, 4.0, s + reach * 0.6);
        float gap = 0.03 + away * 0.004;
        vec2 p = bay * 1.15;
        float here = chop(p);
        vec2 slope = vec2(chop(p + vec2(gap, 0.0)) - here, chop(p + vec2(0.0, gap)) - here) / gap;
        float rough = mix(0.05, 0.13, thin) / (1.0 + away * 0.012);
        vec3 bend = normalize(cross(dFdy(vWorld), dFdx(vWorld)));
        if (bend.y < 0.0) bend = -bend;
        bend = normalize(mix(vec3(0.0, 1.0, 0.0), bend, smoothstep(40.0, 12.0, away) * 0.9));
        vec3 normal = normalize(bend + vec3(-slope.x, 0.0, slope.y) * rough);
        float facing = max(dot(normal, toEye), 0.02);
        float fresnel = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
        fresnel *= mix(1.0, 0.62, smoothstep(15.0, 160.0, away));
        vec3 bounce = reflect(-toEye, normal);
        bounce.y = abs(bounce.y) + 0.012;
        bounce = normalize(bounce);
        float lit = s < 14.0 ? sunShade(vWorld, vec3(0.0, 1.0, 0.0)) : 1.0;
        vec3 mirrored = skyAt(bounce);
        float gather = mix(900.0, 160.0, smoothstep(5.0, 200.0, away));
        mirrored += uSunColour * lit * (3.4 * pow(max(dot(bounce, uSunDirection), 0.0), gather) + 0.25 * pow(max(dot(bounce, uSunDirection), 0.0), 40.0) * uEvening);

        float depth = max(vWorld.y - groundHeight(bay), 0.0) + 9.0 * smoothstep(95.0, 190.0, s) + 0.7 * smoothstep(25.0, 60.0, s);
        vec3 inward = refract(-toEye, normal, 0.75);
        float path = depth / max(-inward.y, 0.3);
        vec2 bed = bay + vec2(inward.x, -inward.z) * path;
        vec3 sunward = uSunColour / 3.14159 * max(uSunDirection.y, 0.10) * lit;
        vec3 daylight_ = uAmbient * 0.9 + sunward;
        vec3 sand = vec3(0.74, 0.65, 0.49) * (0.86 + 0.28 * noise3(vec3(bed * 1.3, 2.0)));
        float reef = smoothstep(0.50, 0.66, fbm(vec3(bed * vec2(0.13, 0.075), 3.0), 4)) * smoothstep(16.0, 34.0, s) * smoothstep(300.0, 120.0, s);
        sand = mix(sand, vec3(0.13, 0.15, 0.08), reef * 0.8);
        float web = depth > 0.02 ? caustics(bed * 0.75, uTime * 0.8) : 0.5;
        vec3 seabed = sand * (uAmbient * 0.9 + sunward * mix(1.0, 0.45 + 1.9 * web, smoothstep(0.02, 0.35, depth) * smoothstep(60.0, 12.0, away)));
        vec3 absorb = vec3(0.46, 0.070, 0.045);
        vec3 water = seabed * exp(-absorb * (path + depth));
        water += vec3(0.010, 0.31, 0.33) * daylight_ * (1.0 - exp(-path * 0.20)) * mix(1.0, 0.34, smoothstep(100.0, 210.0, s));
        water += vec3(0.05, 0.42, 0.38) * uSunColour * 0.05 * smoothstep(0.06, 0.3, vSwell) * lit;
        vec3 colour = mix(water, mirrored, fresnel);

        float q = fract(waveClock(bay.y) + s / 9.0 + 0.5) - 0.5;
        float breaking = smoothstep(9.0, 4.5, s + 2.5 * noise3(vec3(bay.y * 0.3, floor(waveClock(bay.y)), 1.0))) * smoothstep(-0.6, 0.8, s);
        float roller = breaking * smoothstep(-0.055, -0.005, q) * exp(-max(q, 0.0) * 9.0);
        float edge = smoothstep(0.0, 0.03, behind) * smoothstep(0.34, 0.04, behind) * mix(1.0, 0.45, phase);
        float trail = smoothstep(4.2, 0.2, behind) * step(s, 3.0) * mix(0.62, 0.30, phase);
        float cover = clamp(max(roller * 1.35, max(edge * 1.2, trail)), 0.0, 1.25);
        float foam = max(lace(bay * vec2(1.0, 0.8), 0.05 + 0.50 * cover) * step(0.03, cover), smoothstep(0.85, 1.15, cover));
        float outer = 104.0 + 9.0 * noise3(vec3(bay.y * 0.03, 0.0, 6.0));
        float bank = exp(-pow((s - outer) / 5.0, 2.0)) * smoothstep(0.45, 0.75, noise3(vec3(bay.y * 0.07, uTime * 0.12, 2.0)) * 0.6 + noise3(vec3(bay * vec2(0.6, 0.25), uTime * 0.3)) * 0.5);
        foam = clamp(max(foam, bank * 0.9), 0.0, 1.0);
        colour = mix(colour, vec3(0.86) * (daylight_ * 1.05 + 0.03 * uSunColour), foam * 0.93);

        float body = smoothstep(0.004, 0.11, depth);
        float alpha = max(max(body, foam), 0.16 + fresnel * 0.6) * smoothstep(0.0, 0.03, behind);
        gl_FragColor = vec4(hazed(colour, vWorld) * uExposure, clamp(alpha, 0.0, 1.0));
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  return mesh;
}

function torchFlames(spots) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(Float32Array.from(spots.flat()), 3));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: daylight,
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; uniform float uTime, uNight; varying vec2 vUv; varying float vSeed;
      void main() {
        vUv = position.xy; vSeed = aSpot.x * 3.7 + aSpot.z * 1.9;
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - aSpot));
        vec3 p = aSpot + side * position.x * 0.15 + vec3(0.0, position.y * 0.46 * uNight, 0.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vSeed; uniform float uTime, uNight;
      ${NOISE}
      void main() {
        float y = vUv.y, t = uTime * 1.5 + vSeed * 7.0;
        float lick = (noise3(vec3(y * 2.6 - t * 1.5, vSeed, t * 0.3)) - 0.5) * 0.75 * y;
        float tear = noise3(vec3(vUv.x * 3.0, y * 3.4 - t * 2.3, vSeed));
        float wide = 0.36 * pow(max(sin(3.14159 * pow(y * 0.92 + 0.05, 0.62)), 0.0), 0.9);
        float body = smoothstep(wide, wide * 0.35, abs(vUv.x + lick)) * smoothstep(1.0, 0.55, y + tear * 0.45) * smoothstep(0.0, 0.06, y);
        vec3 fire = mix(vec3(1.0, 0.20, 0.02), vec3(1.0, 0.62, 0.20), body) * body * 2.6;
        fire += vec3(1.0, 0.36, 0.08) * 0.12 * exp(-4.5 * length(vec2(vUv.x, (y - 0.35) * 1.4))) * smoothstep(1.0, 0.6, abs(vUv.x)) * smoothstep(0.0, 0.1, y) * smoothstep(1.0, 0.8, y);
        gl_FragColor = vec4(fire * uNight, 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  return mesh;
}

/** Prints you leave in the sand, washed out by the next wave to reach them. */
class Footprints {
  constructor(count) {
    this.next = 0;
    this.left = false;
    this.count = count;
    this.prints = Array.from({ length: count }, () => null);
    const geometry = new THREE.PlaneGeometry(0.15, 0.34).rotateX(-Math.PI / 2);
    this.life = new THREE.InstancedBufferAttribute(new Float32Array(count), 1);
    geometry.setAttribute('aLife', this.life);
    const material = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -40, uniforms: daylight,
      blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor,
      vertexShader: /* glsl */ `
        attribute float aLife; varying vec2 vUv; varying float vLife; varying vec3 vAhead; varying vec3 vRight;
        void main() {
          vUv = uv; vLife = aLife; vAhead = normalize(mat3(instanceMatrix) * vec3(0.0, 0.0, -1.0)); vRight = normalize(mat3(instanceMatrix) * vec3(1.0, 0.0, 0.0));
          gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying float vLife; varying vec3 vAhead; varying vec3 vRight;
        ${SUN}
        float dent(vec2 p) {
          float heel = smoothstep(0.42, 0.24, length((p - vec2(0.0, -0.62)) * vec2(0.9, 1.35)));
          float ball = smoothstep(0.56, 0.32, length((p - vec2(0.03, 0.26)) * vec2(0.85, 1.25)));
          float arch = smoothstep(0.34, 0.16, abs(p.x - 0.16)) * smoothstep(-0.7, -0.5, p.y) * smoothstep(0.3, 0.1, p.y);
          float toes = 0.0;
          for (int k = 0; k < 5; k++) { float n = float(k); toes = max(toes, smoothstep(0.17 - 0.017 * n, 0.07, length((p - vec2(-0.36 + 0.185 * n, 0.83 - 0.045 * n * n * 0.62)) * vec2(1.0, 1.7)))); }
          return max(max(heel, ball), max(arch * 0.75, toes * 0.8));
        }
        void main() {
          vec2 p = (vUv * 2.0 - 1.0) * vec2(1.0, 1.08);
          float here = dent(p);
          vec2 slope = vec2(dent(p + vec2(0.06, 0.0)) - here, dent(p + vec2(0.0, 0.03)) - here);
          vec3 normal = normalize(vec3(0.0, 1.0, 0.0) + (vRight * slope.x + vAhead * slope.y) * 3.2);
          float shade = (max(dot(normal, uSunDirection), 0.0) + 0.35) / (max(uSunDirection.y, 0.0) + 0.35);
          shade = clamp(shade, 0.4, 1.4) * (1.0 - 0.3 * here);
          gl_FragColor = vec4(vec3(mix(1.0, shade, vLife)), 1.0);
        }`,
    });
    this.mesh = new THREE.InstancedMesh(geometry, material, count);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1;
  }

  tread(out, across, yaw) {
    this.left = !this.left;
    const side = this.left ? -0.13 : 0.13;
    const spot = at(out + side * Math.cos(yaw), across + side * Math.sin(yaw), 0);
    const bayOut = spot.x - WALL_BACK;
    const bayAcross = DOOR_Z - spot.z;
    const k = this.next++ % this.count;
    pose.position.set(spot.x, groundHeight(bayOut, bayAcross) + 0.012, spot.z);
    pose.rotation.set(0, yaw + (this.left ? 0.1 : -0.1), 0);
    pose.scale.set(this.left ? -1 : 1, 1, 1);
    pose.updateMatrix();
    this.mesh.setMatrixAt(k, pose.matrix);
    this.mesh.instanceMatrix.needsUpdate = true;
    this.prints[k] = { beyond: bayOut - shoreline(bayAcross), across: bayAcross, life: 1, shown: 0 };
  }

  update(time, delta) {
    this.prints.forEach((print, k) => {
      if (!print) return;
      const washed = print.beyond > -runUp(print.across, time);
      print.life = Math.max(0, print.life - delta * (washed ? 1.6 : 0.008));
      print.shown = Math.min(1, print.shown + delta / 0.9);
      this.life.array[k] = Math.min(1, print.life * 1.6) * smoothstep(print.shown, 0, 1);
    });
    this.life.needsUpdate = true;
  }
}

/** Cloth that lets the sun through and moves with the sea breeze. */
function breezy(material) {
  Object.assign(material, { transparent: true, side: THREE.DoubleSide, depthWrite: false, opacity: 1, envMapIntensity: 0, roughness: 1 });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, daylight);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uTime; varying vec3 vWorld;')
      .replace('#include <project_vertex>', /* glsl */ `
        #include <project_vertex>
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
        float seaward = step(8.0, vWorld.x), loose = clamp((2.55 - vWorld.y) / 2.5, 0.0, 1.0);
        float gust = 0.55 + 0.45 * sin(uTime * 0.43 + vWorld.z * 0.2);
        float wave = sin(uTime * 1.25 - loose * 2.6 + vWorld.z * 1.4) + 0.4 * sin(uTime * 2.3 - loose * 4.0 + vWorld.z * 3.1);
        vWorld.x += mix(0.012, -0.17, seaward) * loose * loose * gust * (seaward > 0.5 ? 1.0 + 0.75 * wave : wave);
        vWorld.z += 0.02 * loose * wave * gust;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWorld;\n${SUN}`)
      .replace('#include <opaque_fragment>', /* glsl */ `
        vec3 facing = inverseTransformDirection(normal, viewMatrix);
        float lit = sunShade(vWorld, vec3(0.0)), against = dot(facing, uSunDirection);
        float inside = smoothstep(9.4, 3.0, vWorld.x);
        vec3 cloth = vec3(0.88, 0.86, 0.81);
        vec3 glow = uAmbient * mix(0.9, 0.42, inside) + uSunColour / 3.14159 * lit * (0.55 * abs(against) + 0.12) + vec3(1.0, 0.55, 0.27) * 0.16 * uNight * inside;
        float grazing = 1.0 - abs(dot(normal, normalize(vViewPosition)));
        gl_FragColor = vec4(cloth * glow * uExposure, mix(0.60, 0.93, grazing));`);
  };
  material.needsUpdate = true;
}

/** Spray thrown up where something breaks the surface. */
function splashes(count) {
  const drops = 240;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(count * drops * 3), 3));
  geometry.setAttribute('aDrop', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * drops * 4 }, (_, k) => (k % 4 === 3 ? Math.floor(k / 4 / drops) : Math.random())), 4));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { ...daylight, uBursts: { value: Array.from({ length: count }, () => new THREE.Vector4(0, 0, 99, 0)) } },
    vertexShader: /* glsl */ `
      attribute vec4 aDrop; uniform vec4 uBursts[${count}]; varying float vFade; varying vec3 vWorld;
      void main() {
        vec4 burst = uBursts[int(aDrop.w)];
        float age = burst.z - 0.22 * aDrop.y * aDrop.x, turn = aDrop.x * 40.0, power = burst.w;
        float lift = power * (1.2 + 3.0 * aDrop.y * aDrop.y), outward = power * (0.25 + 1.1 * aDrop.z);
        vec3 p = vec3(burst.x + cos(turn) * (0.18 + outward * age), ${SEA.toFixed(2)} + lift * age - 4.9 * age * age, burst.y + sin(turn) * (0.35 + outward * age) - 1.3 * power * age);
        float landed = 2.0 * lift / 9.8;
        vFade = step(0.0, age) * smoothstep(landed + 0.12, landed * 0.6, age) * (0.3 + 0.45 * aDrop.z);
        vWorld = p;
        vec4 view = viewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * view;
        gl_PointSize = vFade > 0.0 ? projectionMatrix[1][1] * 420.0 * (0.018 + 0.075 * pow(aDrop.x, 4.0)) * (1.0 + 1.6 * max(age, 0.0)) / -view.z : 0.0;
      }`,
    fragmentShader: /* glsl */ `
      varying float vFade; varying vec3 vWorld; ${SUN} ${SKY}
      void main() {
        float r = length(gl_PointCoord * 2.0 - 1.0);
        vec3 white = uAmbient * 0.95 + uSunColour * 0.22;
        gl_FragColor = vec4(hazed(white, vWorld) * uExposure, smoothstep(1.0, 0.25, r) * vFade);
      }`,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 3;
  return points;
}

/** Slide a plant outward until no leaf reaches through the hotel wall or the villa's side walls. */
function clearOfWalls(plant, matrix) {
  const point = new THREE.Vector3();
  const spots = meshesOf(plant).map((mesh) => plainGeometry(mesh).attributes.position);
  const side = Math.sign(matrix.elements[14] - DOOR_Z);
  let hall = 0, wall = 0;
  for (const spot of spots) for (let k = 0; k < spot.count; k += 2) {
    point.fromBufferAttribute(spot, k).applyMatrix4(matrix);
    hall = Math.max(hall, WALL_BACK + 0.12 - point.x);
    if (point.x < WALL_BACK + 7.7 && Math.abs(matrix.elements[14] - DOOR_Z) < 8) wall = Math.max(wall, 4.2 - side * (point.z - DOOR_Z));
  }
  matrix.elements[12] += hall;
  matrix.elements[14] += side * wall;
  return matrix;
}

/** Everything beyond the villa's open wall, from first light on the sand to the last of the sun. */
export class Lagoon {
  constructor({ villa, beach, palms, plants, creatures, layout, textures }) {
    this.group = new THREE.Group();
    daylight.uNoonSky.value = textures.noonSky;
    daylight.uDuskSky.value = textures.duskSky;
    for (const sky of [textures.noonSky, textures.duskSky]) {
      sky.generateMipmaps = false;
      sky.minFilter = THREE.LinearFilter;
      sky.wrapS = THREE.RepeatWrapping;
    }
    this.shadow = new SunShadow([1.2, -1.4, DOOR_Z - 15.5], [29.5, 11, DOOR_Z + 15.5]);
    this.groveShadow = new SunShadow([-14, -1.4, DOOR_Z - 62], [58, 11, DOOR_Z + 62], { map: daylight.uGroveMap, matrix: daylight.uGroveMatrix, reach: 60 });
    this.frame = 0;
    this.steps = new Footprints(90);
    this.group.add(skyDome(), sandSheet(textures), sea(), beach, torchFlames(layout.flames), this.steps.mesh);
    for (const root of [villa, beach]) for (const mesh of meshesOf(root)) {
      if (mesh.material.name.startsWith('sheer')) (breezy(mesh.material), (mesh.renderOrder = 4));
      else if (!/^door_|fan_blades/.test(mesh.name) && !/^door_/.test(mesh.parent.name)) this.shadow.cast(mesh);
    }
    this.plant(palms, layout);
    this.sealEdges(villa.getObjectByName('door_210_inner'));
    this.undergrowth(plants, layout.plants);
    this.fan = hangFrom(villa.getObjectByName('fan_blades'), at(3.75, 0, 3.3));
    this.lanterns = [...new Set([villa, beach].flatMap(meshesOf).map((mesh) => mesh.material))].filter((material) => material.name.startsWith('lantern_'));
    this.glows = this.lanterns.map((material) => material.emissiveIntensity);
    this.fly(palms);
    this.sail(palms, layout);
    this.leap(creatures);
    this.clock = 0;
    this.trodden = new THREE.Vector2();
    this.pinned = null;
    this.last = null;
    this.eyes = null;
    setEvening(0);
  }

  /** Strips on both edges keep daylight from showing between door and frame. */
  sealEdges(leaf) {
    leaf.updateWorldMatrix(true, false);
    for (const [size, x, z] of [[[0.004, 2.1, 0.07], WALL_BACK - 0.045, DOOR_Z - 0.465], [[0.046, 2.1, 0.003], WALL_BACK - 0.0205, DOOR_Z + 0.457]]) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(...size), new THREE.MeshBasicMaterial({ color: 0x0b0906 }));
      strip.position.set(x, 1.05, z);
      leaf.attach(strip);
    }
  }

  plant(palms, { near, far }) {
    const materials = new Map();
    const dressed = (source) => {
      if (!materials.has(source.name)) {
        const leaf = LEAVES[source.name];
        materials.set(source.name, growing(source, leaf ? { thin: leaf[2], tint: leaf } : {}));
      }
      return materials.get(source.name);
    };
    for (const [prefix, list] of [['palm', near], ['farpalm', far]]) for (const shape of new Set(list.map(([name]) => name))) {
      const meshes = meshesOf(palms.getObjectByName(`${prefix}_${shape}`));
      const matrices = list.filter(([name]) => name === shape).map(([, x, y, z, turn, scale]) => placed(x, y, z, turn, scale));
      const crown = new THREE.Box3().setFromBufferAttribute(plainGeometry(meshes.find((mesh) => mesh.material.name === 'coconut')).attributes.position).getCenter(new THREE.Vector3());
      crown.y += 0.25;
      for (const mesh of meshes) {
        const geometry = withLimb(plainGeometry(mesh), /leaf|dry|stalk/.test(mesh.material.name) ? crown : null);
        const trees = crowd(geometry, dressed(mesh.material), matrices);
        this.group.add(trees);
        if (prefix === 'palm') this.shadow.cast(trees, depthMaterial);
        this.groveShadow.cast(trees, depthMaterial);
      }
    }
  }

  undergrowth(plants, placements) {
    const materials = new Map();
    const rooted = new Map(Object.entries(placements).map(([name, list]) => [name, list.map((entry) => clearOfWalls(plants.getObjectByName(name), new THREE.Matrix4().fromArray(entry)))]));
    for (const name of Object.keys(placements)) for (const mesh of meshesOf(plants.getObjectByName(name))) {
      if (!materials.has(mesh.material)) materials.set(mesh.material, growing(mesh.material, { thin: 0.5 }));
      this.group.add(crowd(withLimb(plainGeometry(mesh), new THREE.Vector3()), materials.get(mesh.material), rooted.get(name)));
    }
  }

  fly(palms) {
    this.gulls = { meshes: [], paths: [] };
    for (let k = 0; k < 6; k++) this.gulls.paths.push({ centre: at(between(22, 44), between(-22, 22), between(6, 13)), radius: between(9, 21), rate: between(0.24, 0.42) * (k % 2 ? 1 : -1), phase: between(0, 6.28) });
    for (const mesh of meshesOf(palms.getObjectByName('gull'))) {
      const birds = crowd(plainGeometry(mesh), growing(mesh.material, { sway: false, flap: true }), this.gulls.paths.map(() => new THREE.Matrix4()));
      this.gulls.meshes.push(birds);
      this.group.add(birds);
    }
  }

  sail(palms) {
    const still = (name, matrices) => meshesOf(palms.getObjectByName(name)).map((mesh) => {
      const source = mesh.material;
      source.side = THREE.DoubleSide;
      const copy = crowd(plainGeometry(mesh), growing(source, { sway: false, thin: name === 'canoe' && source.name.includes('sail') ? 0.7 : 0 }), matrices);
      this.group.add(copy);
      return copy;
    });
    const islet = at(330, 130, SEA);
    still('islet', [placed(islet.x, islet.y, islet.z, 0.9, 1.5), placed(islet.x + 90, islet.y, islet.z + 62, 2.2, 0.8)]);
    this.canoes = still('canoe', [new THREE.Matrix4()]);
    const trees = Array.from({ length: 22 }, (_, k) => {
      const turn = between(0, 6.28), reach = between(0, 30) * (k % 3 ? 1 : 0.4);
      return placed(islet.x + Math.cos(turn) * reach, islet.y + 1 + 7 * (1 - reach / 36), islet.z + Math.sin(turn) * reach, turn * 5, between(1.1, 1.7));
    });
    const shapes = ['tall', 'mid'];
    shapes.forEach((shape, index) => {
      for (const mesh of meshesOf(palms.getObjectByName(`farpalm_${shape}`))) {
        const leaf = LEAVES[mesh.material.name];
        this.group.add(crowd(plainGeometry(mesh), growing(mesh.material, leaf ? { sway: false, thin: leaf[2], tint: leaf } : { sway: false }), trees.filter((_, k) => k % 2 === index)));
      }
    });
  }

  leap(creatures) {
    this.strides = new THREE.InstancedBufferAttribute(new Float32Array(12), 3);
    this.pod = meshesOf(creatures.getObjectByName('dolphin')).map((mesh) => {
      const material = growing(mesh.material, { sway: false, leap: true });
      material.roughness = 0.18;
      material.color.multiplyScalar(1.9);
      const pod = crowd(plainGeometry(mesh), material, [0, 1, 2, 3].map(() => new THREE.Matrix4()));
      pod.geometry.setAttribute('aLeap', this.strides);
      this.group.add(pod);
      return pod;
    });
    this.spray = splashes(8);
    this.group.add(this.spray);
  }

  /** Hold the light at one moment, or let it run again with null. */
  hold(evening) {
    this.pinned = evening;
  }

  /** Pose the light and its shadow for a reflection picture. */
  photograph(renderer, moment) {
    this.hold(moment);
    this.update(20, new THREE.Vector3(0, 1.6, DOOR_Z));
    daylight.uExposure.value = 1;
    this.shade(renderer, true);
  }

  /** Shadows of the outer grove move too slowly to need drawing every frame. */
  shade(renderer, all = false) {
    this.shadow.render(renderer);
    if (all || this.frame++ % 6 === 0) this.groveShadow.render(renderer);
  }

  floor(x, z) {
    const out = x - WALL_BACK, across = DOOR_Z - z;
    if (out < DECK_END && Math.abs(across) < DECK_HALF) return 0;
    const sand = groundHeight(out, across);
    return Math.abs(across) < STAIR_HALF ? Math.max(sand, (DECK_END - out) * 0.56) : sand;
  }

  onSand(x, z) {
    const out = x - WALL_BACK, across = Math.abs(DOOR_Z - z);
    return across > DECK_HALF || out > STAIR_END || (out > DECK_END && across > STAIR_HALF);
  }

  /** One print for every stride across open sand. */
  tread(eye) {
    const dx = eye.x - this.trodden.x, dz = eye.z - this.trodden.y;
    const stride = Math.hypot(dx, dz);
    if (stride < 0.66) return;
    this.trodden.set(eye.x, eye.z);
    if (stride < 1.2 && this.onSand(eye.x, eye.z)) this.steps.tread(eye.x - WALL_BACK, DOOR_Z - eye.z, Math.atan2(-dx, -dz));
  }

  /** How loud the surf is here and now, from 0 to 1. */
  surf(time, eye) {
    const across = DOOR_Z - eye.z;
    const clock = waveClock(across, time);
    const phase = clock - Math.floor(clock);
    const wash = phase < 0.3 ? phase / 0.3 : (1 - (phase - 0.3) / 0.7) ** 1.6;
    const gap = Math.max(0, shoreline(across) - (eye.x - WALL_BACK));
    return (0.35 + 0.65 * wash) / (1 + gap * 0.09);
  }

  get evening() {
    return this.pinned ?? smoothstep(this.clock, 40, 215);
  }

  update(time, eye) {
    const fresh = this.last === null || time - this.last > 1.5 || time < this.last;
    const delta = fresh ? 0 : Math.min(time - this.last, 0.1);
    this.last = time;
    if (fresh) this.clock = 0;
    if (eye.x > WALL_BACK) this.clock += delta;
    daylight.uTime.value = time;
    setEvening(this.evening);
    const outside = smoothstep(eye.x - WALL_BACK, 4.5, 10.5);
    const wanted = lerp(lerp(2.15, 1.35, daylight.uEvening.value), lerp(0.74, 0.95, daylight.uEvening.value), outside);
    this.eyes = this.eyes === null || fresh ? wanted : this.eyes + (wanted - this.eyes) * (1 - Math.exp(-delta * 2.5));
    daylight.uExposure.value = this.eyes;
    this.fan.rotation.y = -time * 1.5;
    this.lanterns.forEach((material, k) => (material.emissiveIntensity = this.glows[k] * lerp(0.09, 0.34, daylight.uNight.value)));
    this.tread(eye);
    this.steps.update(time, delta);
    this.moveGulls(time);
    this.moveBoat(time);
    this.moveDolphins(time);
  }

  moveGulls(time) {
    this.gulls.paths.forEach(({ centre, radius, rate, phase }, k) => {
      const turn = time * rate + phase;
      pose.position.set(centre.x + Math.cos(turn) * radius, centre.y + 1.6 * Math.sin(time * 0.21 + phase * 3), centre.z + Math.sin(turn) * radius * 1.3);
      pose.rotation.set(-Math.sign(rate) * -0.42, Math.atan2(-Math.cos(turn) * 1.3 * rate, -Math.sin(turn) * rate), 0.06 * Math.sin(time * 0.4 + phase), 'YXZ');
      pose.scale.setScalar(1.15);
      pose.updateMatrix();
      for (const mesh of this.gulls.meshes) mesh.setMatrixAt(k, pose.matrix);
    });
    for (const mesh of this.gulls.meshes) mesh.instanceMatrix.needsUpdate = true;
    pose.rotation.order = 'XYZ';
  }

  moveBoat(time) {
    const spot = at(150 + 14 * Math.sin(time * 0.011), 34 - 60 * Math.sin(time * 0.006), SEA + 0.05 + 0.1 * Math.sin(time * 0.9));
    pose.position.copy(spot);
    pose.rotation.set(0.05 * Math.sin(time * 0.8), 1.45 + 0.1 * Math.sin(time * 0.05), 0.03 * Math.sin(time * 1.1));
    pose.scale.setScalar(1.1);
    pose.updateMatrix();
    for (const mesh of this.canoes) (mesh.setMatrixAt(0, pose.matrix), (mesh.instanceMatrix.needsUpdate = true));
  }

  moveDolphins(time) {
    const lap = 26;
    const round = Math.floor(time / lap);
    const start = -52 + 26 * Math.abs(Math.sin(round * 7.3));
    const bursts = this.spray.material.uniforms.uBursts.value;
    for (let k = 0; k < 4; k++) {
      const age = (time % lap) - 2 - k * 0.47 - 0.2 * Math.sin(k * 5 + round);
      const gone = age * LEAP.speed;
      const phase = gone + LEAP.stride - LEAP.dip / 2;
      const alive = age > 0 && gone < LEAP.jumps * LEAP.stride;
      const out = 54 + 2.6 * (k % 2) + 1.5 * k;
      const across = start + gone;
      pose.position.copy(at(out, across, SEA - 0.08));
      pose.rotation.set(0, Math.PI, 0);
      pose.scale.setScalar(alive ? 1 - 0.09 * (k % 3) : 0);
      pose.updateMatrix();
      for (const mesh of this.pod) mesh.setMatrixAt(k, pose.matrix);
      this.strides.setXYZ(k, phase, 0.22 * Math.sin(k * 2.7 + round), -time * 9 - k * 2);

      const within = phase % LEAP.stride;
      [[1.0, 0], [LEAP.air - 1.0, LEAP.air]].forEach(([nose, surface], side) => {
        const since = (((within - nose + (side ? 0 : 1.9)) % LEAP.stride) + LEAP.stride) % LEAP.stride;
        const wet = alive && gone - since > 0;
        const spot = at(out, across - within + surface, SEA);
        bursts[k * 2 + side].set(spot.x, spot.z, wet ? since / LEAP.speed : 99, side ? 1 : 0.6);
      });
    }
    this.strides.needsUpdate = true;
    for (const mesh of this.pod) mesh.instanceMatrix.needsUpdate = true;
  }
}
