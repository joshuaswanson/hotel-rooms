import * as THREE from 'three';
import { DOORWAY, PERIOD, ROCK_CORNER, ROCK_SPAN, SEA, SWELL, TOWER, at, storm } from './gale.js';
import { POOL_AT } from './pool.js';

const CELLS = 512, SIDE = ROCK_SPAN / CELLS, STEP = 1 / 180, MOST_STEPS = 9;
const COVER = 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }';
const middle = at(TOWER.u, 0, 0), gate = at(0, 0, 0);
/** The stretch of rock whose water is told to whatever floats in it. */
const OUTLOOK = { wide: 112, tall: 104 };
/** How far into the doorway the rock's water is worked out; further in, the room's own is taken over. */
const HANDOVER = 8.0;

const GRID = /* glsl */ `
precision highp float; precision highp sampler2D;
uniform sampler2D uWater, uFlow, uPool, uTide; uniform float uAjar; ${SWELL} ${POOL_AT}
const float SIDE = ${SIDE.toFixed(6)}, STEP = ${STEP.toFixed(8)}, SEA = ${SEA.toFixed(2)};
vec2 whereabouts(ivec2 cell) { return (vec2(cell) + 0.5) * SIDE + rockCorner; }
bool outside(ivec2 cell) { return any(lessThan(cell, ivec2(0))) || any(greaterThanEqual(cell, ivec2(${CELLS}))); }
float inwards(vec2 xz) { return ${gate.x.toFixed(3)} - xz.x; }
bool passage(vec2 xz) { return uAjar > 0.5 && abs(xz.y - (${gate.z.toFixed(3)})) < ${DOORWAY.half.toFixed(2)} && inwards(xz) > 7.4 && inwards(xz) < 8.75; }
/** The rock, with the tower standing on it and the deep sea bed raised to where it no longer matters. */
float bed(ivec2 cell) { return passage(whereabouts(cell)) ? (inwards(whereabouts(cell)) < ${DOORWAY.sill.toFixed(2)} ? 0.0 : texelFetch(uRock, cell, 0).r) : distance(whereabouts(cell), vec2(${middle.x.toFixed(3)}, ${middle.z.toFixed(3)})) < 4.6 ? 12.0 : max(texelFetch(uRock, cell, 0).r, SEA - 1.6); }
`;

/** Volume a second leaving through each side of a cell, driven by the slope of the water and held back by the rock under it. */
const FLOW = /* glsl */ `${GRID}
layout(location = 0) out vec4 leaving;
float through(ivec2 cell, ivec2 way, float before, float ground, float depth) {
  ivec2 next = cell + way; if (outside(next)) return 0.0;
  float beyond = bed(next), other = texelFetch(uWater, next, 0).r, top = ground + depth, level = beyond + other, deep = max(top, level) - max(ground, beyond);
  if (deep < 1e-5 || depth < 1e-6) return 0.0;
  float pushed = max(before + STEP * 9.81 * deep * (top - level), 0.0), speed = pushed / (SIDE * max(deep, 0.003));
  return min(pushed / (1.0 + STEP * 0.055 * speed / max(deep, 0.003)), 8.0 * SIDE * deep);
}
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy); vec4 flow = texelFetch(uFlow, cell, 0); float ground = bed(cell), depth = texelFetch(uWater, cell, 0).r;
  flow = vec4(through(cell, ivec2(1, 0), flow.x, ground, depth), through(cell, ivec2(-1, 0), flow.y, ground, depth), through(cell, ivec2(0, 1), flow.z, ground, depth), through(cell, ivec2(0, -1), flow.w, ground, depth));
  float surge = passage(whereabouts(cell)) ? 0.0 : arriving(whereabouts(cell)).y, push = surge * depth * SIDE * 5.5;
  flow = max(flow, push * vec4(max(WAY.x, 0.0), max(-WAY.x, 0.0), max(WAY.y, 0.0), max(-WAY.y, 0.0)));
  leaving = flow * min(1.0, depth * SIDE * SIDE / max((flow.x + flow.y + flow.z + flow.w) * STEP, 1e-9));
}`;

/** Depth, the share of it that is foam, and which way it runs. What a great wave throws up the tower lands back round its foot. */
const WATER = /* glsl */ `${GRID}
layout(location = 0) out vec4 water;
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy);
  if (passage(whereabouts(cell)) && inwards(whereabouts(cell)) < ${HANDOVER.toFixed(2)}) { vec2 uv = poolUv(whereabouts(cell)); vec4 indoors = texture(uPool, uv); water = vec4(indoors.g, indoors.b, texture(uTide, uv).rg); return; }
  vec4 old = texelFetch(uWater, cell, 0), out_ = texelFetch(uFlow, cell, 0); vec2 xz = whereabouts(cell);
  float ground = bed(cell), depth = old.r, foam = old.r * old.g, lost = out_.x + out_.y + out_.z + out_.w, drop = 0.0; vec4 in_ = vec4(0.0);
  ivec2 ways[4] = ivec2[4](ivec2(-1, 0), ivec2(1, 0), ivec2(0, -1), ivec2(0, 1));
  for (int k = 0; k < 4; k++) {
    ivec2 from = cell + ways[k]; if (outside(from)) continue;
    in_[k] = texelFetch(uFlow, from, 0)[k]; vec2 source = texelFetch(uWater, from, 0).rg;
    foam += in_[k] * STEP / (SIDE * SIDE) * source.g; drop += in_[k] * max(bed(from) - ground, 0.0);
  }
  float gained = in_.x + in_.y + in_.z + in_.w, share = STEP / (SIDE * SIDE);
  foam -= lost * share * old.g; depth = max(depth + (gained - lost) * share, 0.0);
  float white = depth > 1e-6 ? clamp(foam / depth, 0.0, 1.0) : 0.0;
  vec2 speed = 0.5 * vec2(in_.x - out_.y + out_.x - in_.y, in_.z - out_.w + out_.z - in_.w) / (SIDE * max(0.5 * (depth + old.r), 0.006)); speed *= min(1.0, 9.0 / max(length(speed), 1e-3));
  float churn = smoothstep(1.3, 4.2, length(speed)) * 1.6 + smoothstep(0.0004, 0.006, drop) * 2.4;
  white += (1.0 - white) * (1.0 - exp(-STEP * churn)); white *= exp(-STEP / mix(0.8, 2.6, smoothstep(0.01, 0.30, depth)));

  if (passage(xz)) { water = vec4(min(depth, 4.0), white, speed); return; }
  vec2 surge = arriving(xz); if (surge.x > depth) { white = mix(0.92, white, depth / surge.x); depth = surge.x; }
  float round_ = distance(xz, vec2(${middle.x.toFixed(3)}, ${middle.z.toFixed(3)}));
  for (int k = 0; k < 3; k++) {
    float since = uFirst - float(k) * ${PERIOD.toFixed(1)} - 2.5; if (uCrests[k] < 7.8 || since < 0.0 || since > 1.9) continue;
    depth += STEP * 0.3 * smoothstep(0.0, 0.3, since) * smoothstep(1.9, 1.2, since) * smoothstep(8.6, 5.2, round_); if (round_ < 8.0) white = max(white, 0.75);
  }
  float rise = min(SEA + swell(xz).x * (1.0 - 0.45 * smoothstep(-6.0, 0.5, ground)) - ground, 1.8);
  if (rise > 0.0) { if (rise > depth) white = max(white, 0.45), depth = rise; if (ground < SEA - 1.0) depth = rise; }
  depth += STEP * 0.0009 * step(ground, 11.0); if (ground > 11.0) depth = 0.0;
  water = vec4(min(depth, 4.0), white, speed);
}`;

/** Smoothed a little, for drawing with. */
const PICTURE = /* glsl */ `${GRID}
layout(location = 0) out vec4 shown;
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy); vec4 sum = vec4(0.0); float total = 0.0;
  int far = bed(cell) > 11.0 ? 3 : 1;
  for (int j = -far; j <= far; j++) for (int i = -far; i <= far; i++) { ivec2 near = cell + ivec2(i, j); if (outside(near) || bed(near) > 11.0) continue; float weight = 1.0 / float(1 + i * i + j * j); sum += weight * texelFetch(uWater, near, 0); total += weight; }
  shown = total > 0.0 ? sum / total : vec4(0.0);
}`;

const sheet = (type, filter) => new THREE.WebGLRenderTarget(CELLS, CELLS, { type, minFilter: filter, magFilter: filter, depthBuffer: false });

/** Water left on the rock by each sea, running back down it: shallow water worked out over the rock's own shape. */
export class Runoff {
  constructor(renderer) {
    this.renderer = renderer;
    const exact = () => sheet(THREE.FloatType, THREE.NearestFilter);
    Object.assign(this, { flow: [exact(), exact()], water: [exact(), exact()], picture: new THREE.WebGLRenderTarget(CELLS, CELLS, { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false }), last: null, owed: 0 });
    const uniforms = { ...storm, uWater: { value: null }, uFlow: { value: null }, uFirst: { value: 0 }, uCrests: storm.uCrests, uPool: { value: null }, uTide: { value: null }, uAjar: { value: 0 } };
    this.uniforms = uniforms;
    this.passes = [FLOW, WATER, PICTURE].map((fragmentShader) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms, vertexShader: COVER, fragmentShader }));
    this.quad = Object.assign(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.passes[0]), { frustumCulled: false });
    this.eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    storm.uRunoff.value = this.picture.texture;
    const near = at(7.4, 0, 0);
    Object.assign(this, { corner: [Math.floor((near.x - ROCK_CORNER.x) / SIDE) - OUTLOOK.wide + 1, Math.floor((near.z - ROCK_CORNER.z) / SIDE) - OUTLOOK.tall / 2], told: new Float32Array(OUTLOOK.wide * OUTLOOK.tall * 4), telling: new Float32Array(OUTLOOK.wide * OUTLOOK.tall * 4), asked: null });
  }

  draw(pass, target) {
    this.quad.material = this.passes[pass];
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.quad, this.eye);
  }

  step(first) {
    const { flow, water, uniforms } = this;
    uniforms.uFirst.value = first;
    uniforms.uWater.value = water[0].texture;
    uniforms.uFlow.value = flow[0].texture;
    this.draw(0, flow[1]);
    flow.reverse();
    uniforms.uFlow.value = flow[0].texture;
    this.draw(1, water[1]);
    water.reverse();
  }

  update(time) {
    const { renderer } = this, former = renderer.getRenderTarget();
    this.owed = this.last === null ? 0 : THREE.MathUtils.clamp(this.owed + time - this.last, 0, MOST_STEPS * STEP);
    this.last = time;
    const count = Math.floor(this.owed / STEP);
    for (let k = count - 1; k >= 0; k--) this.step(storm.uFirst.value - k * STEP);
    this.owed -= count * STEP;
    this.uniforms.uWater.value = this.water[0].texture;
    this.draw(2, this.picture);
    renderer.setRenderTarget(former);
  }

  /** The room behind the sea door: its water, and whether the door lets the two meet. */
  join({ pool, tide }, ajar) {
    Object.assign(this.uniforms.uPool, { value: pool }), Object.assign(this.uniforms.uTide, { value: tide });
    this.uniforms.uAjar.value = ajar ? 1 : 0;
  }

  /** Asks the graphics card how the water lies about the door. The answer comes a frame or so later. */
  listen() {
    return this.asked ??= this.renderer.readRenderTargetPixelsAsync(this.water[0], ...this.corner, OUTLOOK.wide, OUTLOOK.tall, this.telling).then(() => {
      [this.told, this.telling] = [this.telling, this.told];
    }).finally(() => (this.asked = null));
  }

  /** The water at a point of the world, as last heard: how deep it is, how much of it is foam and which way it runs. */
  feel(x, z, target) {
    const s = (x - ROCK_CORNER.x) / SIDE - 0.5 - this.corner[0], t = (z - ROCK_CORNER.z) / SIDE - 0.5 - this.corner[1], { told } = this;
    const i = THREE.MathUtils.clamp(Math.floor(s), 0, OUTLOOK.wide - 2), j = THREE.MathUtils.clamp(Math.floor(t), 0, OUTLOOK.tall - 2), a = THREE.MathUtils.clamp(s - i, 0, 1), b = THREE.MathUtils.clamp(t - j, 0, 1);
    const at = (k) => { const p = (j * OUTLOOK.wide + i) * 4 + k, q = p + OUTLOOK.wide * 4; return (told[p] * (1 - a) + told[p + 4] * a) * (1 - b) + (told[q] * (1 - a) + told[q + 4] * a) * b; };
    target.depth = at(0), target.white = at(1), target.x = at(2), target.z = at(3);
    return target;
  }
}
