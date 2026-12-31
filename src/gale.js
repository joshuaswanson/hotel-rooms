import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const { doorZ } = ROOMS.lighthouse;
/** The rock is laid out in metres out from the hotel's door, to the left, and up from the keeper's floor. */
export const at = (u, v, z) => new THREE.Vector3(-WALL_BACK - u, z, doorZ + v);
export const place = (x, z) => [-WALL_BACK - x, z - doorZ];

/** The middle of the tower, its lamp, and where the sea first meets the rock. */
export const TOWER = { u: 4, radius: 4.45, lamp: 11.35 }, SEA = -4.6, SHORE = 21;
/** The keeper's way out to sea: how wide and how high it is, and where it gives onto the rock. */
export const DOORWAY = { half: 0.5, tall: 2.1, mouth: 8.45, sill: 8.5 };
/** Which way wind and sea run, in world x and z. */
export const WAY = [0.955, 0.296];
export const PERIOD = 11.5, PACE = 13;
const { clamp, smoothstep } = THREE.MathUtils;

/** How high each great wave stands. Every third goes clean over the rock. */
export const crest = (n) => {
  const luck = Math.abs(Math.sin(n * 127.1 + 4.7) * 43758.5453) % 1, giant = ((n % 3) + 3) % 3 === 2;
  return giant ? 8.2 + 2.2 * luck : 3.2 + 2.9 * luck;
};
export const isGiant = (n) => crest(n) > 8;

export const storm = {
  uTime: { value: 0 },
  uFlash: { value: 0 },
  /** How brightly the cloud round a bolt is lit. */
  uGlow: { value: 0 },
  uBolt: { value: new THREE.Vector3(-0.7, 0.3, 0.6) },
  uBeam: { value: new THREE.Vector2(1, 0) },
  uLamp: { value: at(TOWER.u, 0, TOWER.lamp) },
  /** Depth, foam and movement of the water on the rock, and the pattern of its foam. */
  uRunoff: { value: null },
  uFroth: { value: null },
  uShore: { value: at(SHORE, 0, 0) },
  uCrests: { value: [0, 0, 0] },
  uFirst: { value: 0 },
  uRock: { value: null },
  /** What shows of the storm: nothing on the hotel's side while its door stands open. */
  uHotel: { value: 0 },
  uDoorLamp: { value: at(8.86, 0, 2.64) },
};
export const ROCK_SPAN = 64;
export const ROCK_CORNER = at(TOWER.u + 6 + ROCK_SPAN / 2, -ROCK_SPAN / 2, 0);

/** Every swell that matters now: the one last past the shore, the one before and the one to come. */
export function heave(time) {
  const first = Math.floor(time / PERIOD) - 1;
  storm.uTime.value = time;
  storm.uFirst.value = time - first * PERIOD;
  storm.uCrests.value = [0, 1, 2].map((k) => crest(first + k));
}

/** How deep a swell runs over the rock, `past` metres beyond the shore. Close to what `arriving` pours on in the shaders. */
export function washAt(position, time) {
  const past = (position.x - storm.uShore.value.x) * WAY[0] + (position.z - storm.uShore.value.z) * WAY[1];
  let depth = 0;
  for (let n = Math.floor(time / PERIOD) - 1; n <= Math.floor(time / PERIOD) + 1; n++) {
    const since = time - n * PERIOD - past / PACE;
    if (since < 0) continue;
    const over = Math.max(crest(n) - 4.6, 0) * Math.exp(-Math.max(past, 0) / 26);
    depth += over * smoothstep(since, 0, 0.35) * (0.62 * Math.exp(-since / 1.15) + 0.045 * Math.exp(-since / 4.5));
  }
  return depth;
}

/** How fast the water runs over the rock where you stand, along the way the sea is going: a rush inland, then the long haul back out as it drains. And how firmly it has you, from 0 to 1. */
export function tugAt(position, time) {
  const past = (position.x - storm.uShore.value.x) * WAY[0] + (position.z - storm.uShore.value.z) * WAY[1];
  let speed = 0, hold = 0;
  for (let n = Math.floor(time / PERIOD) - 1; n <= Math.floor(time / PERIOD) + 1; n++) {
    const since = time - n * PERIOD - past / PACE, over = Math.max(crest(n) - 4.6, 0) * Math.exp(-Math.max(past, 0) / 26);
    if (since < 0 || since > 7 || over < 0.05) continue;
    const force = clamp(over / 0.9, 0, 1.6), rush = 5.6 * smoothstep(since, 0, 0.18) * Math.exp(-since / 0.7), haul = 4.0 * smoothstep(since, 0.9, 1.9) * Math.exp(-Math.max(since - 1.9, 0) / 1.5);
    speed += force * (rush - haul);
    hold = Math.max(hold, Math.min(force, 1) * smoothstep(since, 0, 0.12) * (1 - smoothstep(since, 2.6, 6.5)));
  }
  return { speed, hold };
}

/** Finds a place on the map of the rock's height. */
export const ON_ROCK = /* glsl */ `
uniform sampler2D uRock;
const vec2 rockCorner = vec2(${ROCK_CORNER.x.toFixed(3)}, ${ROCK_CORNER.z.toFixed(3)});
vec2 onRock(vec2 xz) { return (xz - rockCorner) / ${ROCK_SPAN.toFixed(1)}; }
float rockAt(vec2 xz) { vec2 q = onRock(xz); return any(greaterThan(abs(q - 0.5), vec2(0.5))) ? -30.0 : textureLod(uRock, q, 0.0).r; }`;

/** Water on the rock: depth, foam and the way it runs. */
export const RUNNING = /* glsl */ `
uniform sampler2D uRunoff, uFroth;
vec4 runoff(vec2 xz) { return textureLod(uRunoff, onRock(xz), 0.0); }
vec2 lying(vec2 xz) { float film = runoff(xz).r; return vec2(film, film + rockAt(xz)); }
/** How high the water on the rock is drawn, and how deep it is there. */
vec2 laid(vec2 xz) {
  vec2 lie = 0.25 * (lying(xz + vec2(0.20, 0.09)) + lying(xz + vec2(-0.09, 0.20)) + lying(xz - vec2(0.20, 0.09)) + lying(xz - vec2(-0.09, 0.20)));
  float film = lie.x, rock = rockAt(xz); vec2 slope = vec2(rockAt(xz + vec2(0.2, 0.0)) - rockAt(xz - vec2(0.2, 0.0)), rockAt(xz + vec2(0.0, 0.2)) - rockAt(xz - vec2(0.0, 0.2))) / 0.4;
  return vec2(mix(rock + film * (1.0 - 0.75 * smoothstep(0.7, 2.4, length(slope))), lie.y, smoothstep(0.06, 0.35, film)) - 0.12 * (1.0 - smoothstep(0.0, 0.03, film)), film);
}
/** The way that water leans, and how the current braids it. */
vec2 leaning(vec2 xz) { vec2 e = vec2(0.14, 0.0); return clamp(vec2(lying(xz + e.xy).y - lying(xz - e.xy).y, lying(xz + e.yx).y - lying(xz - e.yx).y) / (2.0 * e.x), -1.6, 1.6); }
vec2 braided(vec2 xz, vec2 speed) { return (vec2(texture2D(uFroth, xz * 0.55 - speed * fract(uTime * 0.9) * 0.3).b, texture2D(uFroth, xz.yx * 0.55 - speed.yx * fract(uTime * 0.9 + 0.5) * 0.3).b) - 0.5) * clamp(length(speed) * 0.35, 0.15, 1.1); }
float skin(vec2 p, float cover) {
  float film = 0.60 * texture2D(uFroth, p).r + 0.40 * texture2D(uFroth, p * 2.7 + 0.31).r, edge = mix(0.90, 0.34, sqrt(clamp(cover, 0.0, 1.0)));
  return smoothstep(edge - 0.02, edge + 0.10, film) * smoothstep(0.0, 0.10, cover);
}
/** Froth pulled a little out of round by the current: how open its lace is, and how lumpy. */
vec2 torn(vec2 p, vec2 pull) {
  vec2 sum = vec2(0.0); for (int k = -2; k <= 2; k++) sum += texture2D(uFroth, p + pull * float(k) * 0.25).rb;
  return sum / 5.0;
}
/** The current without its smallest eddies, which would pull any pattern laid on it to threads. */
vec2 current(vec2 xz) { vec2 v = textureLod(uRunoff, onRock(xz), 3.5).zw; return v * min(1.0, 4.5 / max(length(v), 1e-3)); }
/** One moment of the foam: rafts with holes in them, broken again by smaller holes, thickest where the water tumbles. */
vec2 moment(vec2 xz, vec2 speed, float cover, float since, float salt) {
  vec2 p = xz - speed * since, pull = speed * 0.016;
  vec2 raft = torn(p * 0.115 + salt, pull * 0.115), lace = torn(p * 0.36 + salt * 1.7, pull * 0.36), bead = texture2D(uFroth, p * 1.15 + salt * 2.3).rb;
  float body = 0.50 * raft.x + 0.32 * lace.x + 0.18 * bead.x, edge = mix(0.70, 0.515, cover * cover);
  return vec2(smoothstep(edge - 0.02, edge + 0.10, body) * smoothstep(0.0, 0.12, cover), smoothstep(0.24, 0.74, 0.30 * raft.y + 0.40 * lace.y + 0.30 * bead.y));
}
/** Foam and its relief, carried by the water under it: two copies of the pattern, each let go before it is pulled out of shape. */
vec2 spume(vec2 xz, vec4 stream, vec2 speed) {
  float beat = uTime * 1.7 + 0.8 * texture2D(uFroth, xz * 0.03).g, one = fract(beat), two = fract(beat + 0.5), cover = clamp(stream.g, 0.0, 1.0) * smoothstep(0.002, 0.05, stream.r); if (cover < 0.02) return vec2(0.0, 0.5);
  return mix(moment(xz, speed, cover, (one - 0.5) / 1.7, floor(beat) * 0.37), moment(xz, speed, cover, (two - 0.5) / 1.7, floor(beat + 0.5) * 0.37 + 0.5), abs(one * 2.0 - 1.0));
}
/** Colour of foam lying on something that faces "up" by so much. */
vec3 spumeLit(vec3 light_, vec2 foam, float up) { return vec3(0.76, 0.83, 0.85) * light_ * (0.55 + 0.45 * up) * (0.42 + 0.80 * foam.y); }`;

export const SWELL = /* glsl */ `
uniform float uTime, uFirst, uCrests[3]; uniform vec3 uShore;
const vec2 WAY = vec2(${WAY.join(', ')});
${ON_ROCK}
/** Height of the great swells, and how close by the last crest is. */
vec2 swell(vec2 xz) {
  float past = dot(xz - uShore.xz, WAY), side = dot(xz - uShore.xz, vec2(-WAY.y, WAY.x));
  float build = smoothstep(-330.0, -25.0, past) * smoothstep(150.0, 10.0, past), sum = 0.0, face = 0.0;
  for (int k = 0; k < 3; k++) {
    float bow = 0.0011 * side * side + 2.2 * sin(side * 0.06 + float(k) * 2.0);
    float ahead = past + bow - ${PACE.toFixed(1)} * (uFirst - float(k) * ${PERIOD.toFixed(1)});
    float wide = ahead > 0.0 ? mix(24.0, 8.5, build) : 25.0, hump = exp(-ahead * ahead / (wide * wide));
    float lateral = exp(-side * side / 16000.0) * (0.86 + 0.14 * sin(side * 0.09 + uCrests[k] * 5.0));
    sum += uCrests[k] * build * lateral * (hump * 1.25 - 0.42 * exp(-(ahead - 30.0) * (ahead - 30.0) / 420.0));
    face = max(face, hump * build * lateral * uCrests[k] / 9.0 * smoothstep(-16.0, 1.0, ahead));
  }
  return vec2(sum, face);
}
/** How deep the front of a sea lies as it goes over, and how hard it is still driving. After that the water is left to find its own way. */
vec2 arriving(vec2 xz) {
  float past = dot(xz - uShore.xz, WAY); vec2 front = vec2(0.0);
  for (int k = 0; k < 3; k++) {
    float since = uFirst - float(k) * ${PERIOD.toFixed(1)} - past / ${PACE.toFixed(1)};
    if (since < 0.0 || since > 1.1) continue;
    float over = max(uCrests[k] - 4.6, 0.0) * exp(-max(past, 0.0) / 26.0) * smoothstep(-4.0, 0.0, past);
    front = max(front, vec2(over * 0.62 * smoothstep(0.0, 0.35, since) * exp(-since / 1.15) * smoothstep(1.1, 0.7, since), step(0.05, over) * smoothstep(1.1, 0.5, since)));
  }
  return front;
}`;

/** Call `keepOut` on every bit of weather, so that none of it comes indoors or into the hotel. */
export const INDOORS = /* glsl */ `
uniform float uHotel;
bool sheltered(vec3 p) {
  vec2 off = p.xz - vec2(${at(TOWER.u, 0, 0).x.toFixed(3)}, ${doorZ.toFixed(3)}); float wall = -${WALL_BACK.toFixed(3)};
  if (dot(off, off) < 19.6 && p.y < 9.05) return true;
  if (dot(off, off) < 10.4 && p.y < 13.7 - 0.14 * dot(off, off)) return true;
  if (uHotel < 0.5 || p.x < wall) return false;
  if (cameraPosition.x > wall) return true;
  vec3 through = mix(cameraPosition, p, (wall - cameraPosition.x) / (p.x - cameraPosition.x));
  return abs(through.z - (${doorZ.toFixed(3)})) < 0.5 && through.y > -0.05 && through.y < 2.15;
}`;

/** Sky, haze and the lights that sweep through them. */
export const LIGHTS = /* glsl */ `
uniform float uFlash; uniform vec3 uBolt, uLamp, uDoorLamp; uniform vec2 uBeam;
const float DROOP = 0.034;
vec3 dimSky(vec3 ray) {
  float up = clamp(ray.y, 0.0, 1.0), glow = 0.5 + 0.5 * dot(normalize(ray.xz + 1e-5), normalize(vec2(-0.75, 0.66)));
  vec3 tone = mix(vec3(0.060, 0.076, 0.084), vec3(0.021, 0.028, 0.035), smoothstep(0.0, 0.45, up));
  tone += vec3(0.050, 0.050, 0.040) * exp(-up * 9.0) * glow * glow;
  float near = max(dot(ray, uBolt), 0.0);
  return tone + uFlash * vec3(0.33, 0.40, 0.55) * (0.22 + 1.5 * pow(near, 5.0));
}
/** Light the lamp's turning beam lays on something at p. */
vec3 beamOn(vec3 p) {
  vec3 away = p - uLamp; float far = length(away.xz); vec2 way = away.xz / max(far, 1e-3);
  float toward = abs(dot(way, uBeam)), wide = 0.034, level = exp(-pow((away.y + DROOP * far) / (1.2 + far * 0.075), 2.0));
  return vec3(1.0, 0.86, 0.62) * exp(-(1.0 - toward) / (wide * wide)) * level * 17.0 / (1.0 + far * 0.035) * exp(-far * 0.006) * smoothstep(3.0, 8.0, far);
}
/** The lamp over the sea door, and what of it falls in through the doorway. */
vec3 lanternOn(vec3 p) {
  vec3 away = p - uDoorLamp; float within = p.x - (${at(DOORWAY.mouth, 0, 0).x.toFixed(3)}), share = 1.0;
  if (within > 0.0) { float t = (within + 0.0001) / away.x; vec3 gate = mix(p, uDoorLamp, t); share = smoothstep(2.9, 1.5, gate.y) * smoothstep(0.75, 0.3, abs(gate.z - (${doorZ.toFixed(3)}))); }
  return vec3(1.0, 0.58, 0.25) * 1.5 / (1.3 + dot(away, away)) * share;
}
float murk(float far) { return 1.0 - exp(-far * 0.0030 - pow(far * 0.0016, 2.0)); }
vec3 throughGale(vec3 colour, vec3 where) {
  vec3 ray = where - cameraPosition; float far = length(ray); ray /= far;
  return mix(colour, dimSky(vec3(ray.x, max(ray.y, 0.015), ray.z)), max(murk(far), 0.55 * smoothstep(20.0, 260.0, far) * smoothstep(4.0, -9.0, where.y)));
}`;
export const AIR = `${NOISE}${LIGHTS}`;
