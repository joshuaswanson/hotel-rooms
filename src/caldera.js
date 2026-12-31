import * as THREE from 'three';
import { at } from './discolight.js';
import { NOISE } from './glsl.js';

const { smoothstep } = THREE.MathUtils;
const LAKE = -17, REACH = 46, MIDDLE = at(50.4, 0, LAKE), TALL = 62;
/** Where the rocket stands, on a shelf across the lake. */
export const PAD = at(58, -13, -9);
const ROCKET = 15;

/** What the volcano and the people in it are up to. Shared by every surface that shows it. */
export const fury = {
  uFuryTime: { value: 0 }, uHeat: { value: 1 }, uBurn: { value: 0 }, uFlameAt: { value: PAD.clone() },
  uLava: { value: new THREE.Vector3() }, uRiver: { value: new THREE.Vector3() }, uAlarm: { value: new THREE.Vector3() },
};

/** Puts the colours back into the light map that holds the lake, the river and the alarm to a channel each. */
export const fireLight = {
  uniforms: fury,
  code: 'uniform vec3 uLava, uRiver, uAlarm;',
  light: 'windowLight = max(windowLight.r, 0.0) * uLava + max(windowLight.g, 0.0) * uRiver + max(windowLight.b, 0.0) * uAlarm; windowLight /= 1.0 + 0.45 * max(windowLight.r, max(windowLight.g, windowLight.b));',
};

/** Still columns, as basalt cools into: the nearest joint and a number for the column. */
const COLUMNS = /* glsl */ `
vec2 crust0(vec2 p) {
  vec2 cell = floor(p), spot = fract(p); float first = 9.0, second = 9.0, name = 0.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 step_ = vec2(i, j), at_ = cell + step_, away = step_ + vec2(hash31(vec3(at_, 3.3)), hash31(vec3(at_, 8.8))) - spot; float d = dot(away, away);
    if (d < first) { second = first; first = d; name = hash31(vec3(at_, 5.5)); } else if (d < second) second = d;
  }
  return vec2(sqrt(second) - sqrt(first), name);
}`;

const MOLTEN = /* glsl */ `
uniform float uFuryTime, uHeat;
vec2 seat(vec2 p) { return vec2(hash31(vec3(p, 1.7)), hash31(vec3(p, 9.1))); }
/** Distance to the nearest gap between plates of crust, and a number for the plate. */
vec2 crust(vec2 p) {
  vec2 cell = floor(p), spot = fract(p); float first = 9.0, second = 9.0, name = 0.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 step_ = vec2(i, j), home = seat(cell + step_), away = step_ + 0.5 + 0.42 * sin(uFuryTime * 0.05 + 6.2831 * home) - spot;
    float d = dot(away, away);
    if (d < first) { second = first; first = d; name = home.x; } else if (d < second) second = d;
  }
  return vec2(sqrt(second) - sqrt(first), name);
}
vec3 embers(float heat) { return vec3(1.0, 0.0, 0.0) * smoothstep(0.02, 0.35, heat) * 0.9 + vec3(1.6, 0.30, 0.01) * smoothstep(0.25, 0.75, heat) + vec3(2.4, 1.5, 0.35) * smoothstep(0.70, 1.1, heat); }
vec3 molten(vec2 p, vec2 flow, float scale) {
  p += flow * uFuryTime;
  vec2 bent = p + 2.6 / scale * 0.3 * (vec2(fbm(vec3(p * scale * 1.6, uFuryTime * 0.03), 4), fbm(vec3(p.yx * scale * 1.6 + 7.0, uFuryTime * 0.03), 4)) - 0.5) * 2.0;
  vec2 large = crust(bent * scale), small = crust(bent * scale * 2.7 + 4.0);
  float swell = fbm(vec3(p * scale * 0.38, uFuryTime * 0.05), 5), grain = fbm(vec3(p * scale * 7.0, 2.0), 5), ropes = fbm(vec3(bent * scale * vec2(3.0, 14.0), 5.0), 4);
  float open_ = smoothstep(0.36, 0.66, swell), wide = mix(26.0, 5.0, open_ * open_);
  float heat = (0.35 + 0.95 * open_) * exp(-large.x * wide) + 0.55 * open_ * exp(-small.x * 14.0) + 1.3 * smoothstep(0.60, 0.80, swell) - 0.42 * grain * (1.0 - 0.5 * open_) + 0.10 * open_;
  vec3 skin = vec3(0.030, 0.021, 0.019) * (0.25 + 1.3 * grain * ropes * 2.0) * (0.6 + 0.8 * large.y) + vec3(0.09, 0.010, 0.0) * open_ * (0.4 + large.y);
  return skin + embers(max(heat, 0.0) * uHeat) * (0.8 + 0.4 * uHeat);
}`;

const WORLD_VARYING = 'varying vec3 vWorld; varying vec3 vFacing; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * world; }';

const HAZE = /* glsl */ `
vec3 hazy(vec3 colour, vec3 spot) {
  float far = distance(spot, cameraPosition), low = exp(-max(spot.y - ${LAKE.toFixed(1)}, 0.0) / 13.0);
  float thick = 1.0 - exp(-far * (0.0014 + 0.0050 * low));
  return mix(colour, vec3(0.23, 0.055, 0.018) * (0.18 + 1.2 * low) * uHeat, thick);
}`;

function lake() {
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(REACH * 1.12, 96).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: fury, vertexShader: WORLD_VARYING,
    fragmentShader: `varying vec3 vWorld; ${NOISE} ${MOLTEN} ${HAZE}
      void main() {
        vec3 colour = molten(vWorld.xz, vec2(0.10, 0.05), 0.20);
        gl_FragColor = vec4(hazy(colour * 1.35, vWorld), 1.0);
      }`,
  }));
  mesh.position.copy(MIDDLE);
  return mesh;
}

/** The lava that runs under the floor, in its stone channel. */
export function river([near, far, right, left, deep]) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(far - near + 0.2, left - right).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: fury, vertexShader: WORLD_VARYING,
    fragmentShader: `varying vec3 vWorld; ${NOISE} ${MOLTEN} void main() { gl_FragColor = vec4(molten(vWorld.xz * 0.8, vec2(0.02, 0.32), 2.4) * 1.35, 1.0); }`,
  }));
  mesh.position.copy(at((near + far) / 2, (left + right) / 2, deep));
  return mesh;
}

const hashed = (a, b) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
function lumps(x, y) {
  const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (hashed(i, j) * (1 - u) + hashed(i + 1, j) * u) * (1 - v) + (hashed(i, j + 1) * (1 - u) + hashed(i + 1, j + 1) * u) * v;
}
const ROUND = 40;
const wrapped = (turn, height, scale, tall) => { const x = turn * ROUND * scale, whole = ROUND * scale, share = turn; return lumps(x, height * tall) * (1 - share) + lumps(x - whole, height * tall) * share; };

/** The inside of the mountain, up to its broken rim. Nothing of it is drawn where the suite has been cut into it. */
function walls() {
  const around = 320, up = 90, places = [], faces = [];
  for (let j = 0; j <= up; j++) for (let i = 0; i <= around; i++) {
    const turn = i / around, h = j / up, rim = 0.72 + 0.28 * wrapped(turn, 0.3, 0.35, 1), y = h * TALL * rim;
    const crag = 7.5 * (wrapped(turn, h, 0.4, 5) - 0.5) + 4.2 * (wrapped(turn, h, 1, 13) - 0.5) + 2.2 * (wrapped(turn, h, 2, 27) - 0.5) + 0.9 * (wrapped(turn, h, 5, 60) - 0.5);
    const ledge = 1.6 * Math.abs(((y / 7) % 1) - 0.5), r = REACH * (1 + 0.10 * h + 0.55 * h * h) - crag - ledge, a = turn * Math.PI * 2;
    places.push(MIDDLE.x + r * Math.cos(a), LAKE - 1 + y, MIDDLE.z + r * Math.sin(a));
    if (i < around && j < up) { const k = j * (around + 1) + i; faces.push(k, k + around + 1, k + 1, k + 1, k + around + 1, k + around + 2); }
  }
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(places, 3));
  geometry.setIndex(faces), geometry.computeVertexNormals();
  return new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: fury, vertexShader: WORLD_VARYING,
    fragmentShader: `varying vec3 vWorld, vFacing; uniform float uBurn; uniform vec3 uFlameAt; ${NOISE} ${COLUMNS} ${MOLTEN} ${HAZE}
      void main() {
        vec3 inside = vec3(vWorld.x - ${at(0, 0, 0).x.toFixed(2)}, ${at(0, 0, 0).z.toFixed(2)} - vWorld.z, vWorld.y);
        if (inside.x < 10.6 && abs(inside.y) < 14.0 && inside.z > -2.0 && inside.z < 5.0) discard;
        vec3 n = normalize(vFacing), eye = normalize(cameraPosition - vWorld);
        if (dot(n, eye) < 0.0) n = -n;
        float along = atan(vWorld.z - ${MIDDLE.z.toFixed(2)}, vWorld.x - ${MIDDLE.x.toFixed(2)}) * 46.0, rise = vWorld.y;
        float bed = rise + 9.0 * fbm(vec3(along * 0.045, rise * 0.11, 3.0), 4), tier = bed / 4.6, course = fract(tier), name = floor(tier);
        vec2 column = crust0(vec2(along * 0.85 + name * 7.3, rise * 0.16 + name * 3.1));
        float joint = smoothstep(0.0, 0.16, column.x), lip = smoothstep(0.0, 0.10, course) * smoothstep(1.0, 0.86, course);
        vec3 q = vWorld * 1.3; float e = 0.10, rough = fbm(q, 5);
        vec3 grain = vec3(fbm(q + vec3(e, 0, 0), 5), fbm(q + vec3(0, e, 0), 5), fbm(q + vec3(0, 0, e), 5)) - rough;
        n = normalize(n - grain * 2.6 + vec3(0.0, 0.7 * (smoothstep(0.80, 1.0, course) - smoothstep(0.16, 0.0, course)), 0.0) + (column.y - 0.5) * 0.7 * normalize(vec3(-n.z, 0.0, n.x)));
        float height = max(vWorld.y - ${LAKE.toFixed(1)}, 0.0);
        vec3 rock = mix(vec3(0.046, 0.041, 0.041), vec3(0.088, 0.058, 0.046), 0.55 * hash31(vec3(name, 1.0, 4.0)) + 0.30 * column.y) * (0.55 + 0.9 * rough) * mix(0.62, 1.0, joint) * mix(1.0, mix(0.45, 1.0, lip), smoothstep(0.30, 0.60, fbm(vec3(along * 0.10, name, 6.0), 3)));
        vec3 toMiddle = normalize(vec3(${MIDDLE.x.toFixed(2)}, ${(LAKE - 6).toFixed(1)}, ${MIDDLE.z.toFixed(2)}) - vWorld);
        float glow = (0.35 + 0.65 * max(dot(n, toMiddle), 0.0)) * (0.35 + 0.65 * max(-n.y + 0.55, 0.0)) * exp(-height / 26.0);
        vec3 lit = vec3(6.4, 1.75, 0.46) * glow * (0.5 + glow) * uHeat + vec3(0.10, 0.15, 0.27) * (0.4 + 0.6 * max(n.y, 0.0)) * smoothstep(6.0, 45.0, height);
        vec3 toFlame = uFlameAt - vWorld; float near = length(toFlame);
        lit += uBurn * vec3(9.0, 5.6, 2.8) * max(dot(n, toFlame / near) + 0.25, 0.0) * 120.0 / (60.0 + near * near);
        float seam = smoothstep(0.007, 0.0, abs(fbm(vWorld * vec3(0.16, 0.07, 0.16) + 3.0, 4) - 0.47)) * smoothstep(9.0, 0.0, height);
        gl_FragColor = vec4(hazy(rock * lit + embers(seam * 0.85) * 0.6, vWorld), 1.0);
      }`,
  }));
}

function night() {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(400, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: fury, vertexShader: WORLD_VARYING,
    fragmentShader: `varying vec3 vWorld; ${NOISE} uniform float uFuryTime, uHeat;
      void main() {
        vec3 way = normalize(vWorld - vec3(${MIDDLE.x.toFixed(1)}, 0.0, ${MIDDLE.z.toFixed(1)}));
        vec3 cell = floor(way * 170.0); float star = hash31(cell), size = length(fract(way * 170.0) - 0.5);
        vec3 colour = vec3(0.006, 0.011, 0.026) + vec3(0.7, 0.8, 1.0) * step(0.9955, star) * smoothstep(0.34, 0.0, size) * (0.4 + 2.5 * fract(star * 977.0));
        float smoke = smoothstep(0.42, 0.75, fbm(way * 3.2 + vec3(0.0, -0.045 * uFuryTime, 0.02 * uFuryTime), 5)) * smoothstep(0.15, 0.6, way.y);
        gl_FragColor = vec4(mix(colour, vec3(0.115, 0.040, 0.022) * uHeat, smoke * 0.85), 1.0);
      }`,
  }));
  mesh.position.copy(MIDDLE).setY(0);
  mesh.renderOrder = -5;
  return mesh;
}

/** Sparks that ride the hot air up off the lake. */
function sparks() {
  const count = 900, seeds = Float32Array.from({ length: count * 4 }, () => Math.random());
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3)).setAttribute('aSeed', new THREE.BufferAttribute(seeds, 4));
  const mesh = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: fury,
    vertexShader: `attribute vec4 aSeed; varying float vLit; uniform float uFuryTime, uHeat;
      void main() {
        float age = fract(aSeed.x + uFuryTime * (0.030 + 0.045 * aSeed.y)), far = 5.0 + 36.0 * sqrt(aSeed.z), turn = 6.2831 * aSeed.w;
        vec3 spot = vec3(${MIDDLE.x.toFixed(2)} + far * cos(turn), ${LAKE.toFixed(1)} + 42.0 * age * (0.4 + aSeed.y), ${MIDDLE.z.toFixed(2)} + far * sin(turn));
        spot.xz += vec2(sin(uFuryTime * 0.9 + aSeed.x * 40.0 + age * 9.0), cos(uFuryTime * 0.7 + aSeed.z * 40.0 + age * 7.0)) * (0.4 + 2.2 * age);
        gl_Position = projectionMatrix * viewMatrix * vec4(spot, 1.0);
        float size = (26.0 + 46.0 * aSeed.y) / gl_Position.w; gl_PointSize = clamp(size, 1.3, 6.0);
        vLit = uHeat * min(size / 1.3, 1.0) * smoothstep(0.0, 0.05, age) * (1.0 - age) * (0.55 + 0.45 * sin(uFuryTime * 9.0 * aSeed.y + aSeed.x * 60.0));
      }`,
    fragmentShader: 'varying float vLit; void main() { gl_FragColor = vec4(vec3(3.2, 0.85, 0.12) * vLit * smoothstep(0.5, 0.0, length(gl_PointCoord - 0.5)), 1.0); }',
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** Painted steel out in the crater, under floodlights and over a lake of lava. */
const painted = (r, g, b, { glow = 0 } = {}) => new THREE.ShaderMaterial({
  side: THREE.DoubleSide, uniforms: { ...fury, uPaint: { value: new THREE.Vector3(r, g, b) }, uGlow: { value: glow } }, vertexShader: WORLD_VARYING,
  fragmentShader: `varying vec3 vWorld, vFacing; uniform vec3 uPaint, uFlameAt; uniform float uBurn, uHeat, uGlow; ${HAZE}
    void main() {
      vec3 n = normalize(vFacing), eye = normalize(cameraPosition - vWorld); if (dot(n, eye) < 0.0) n = -n;
      vec3 lit = vec3(2.6, 0.55, 0.10) * uHeat * max(0.45 - 0.55 * n.y, 0.0) + vec3(1.5, 1.45, 1.35) * (max(dot(n, normalize(vec3(-0.75, 0.45, -0.5))), 0.0) + 0.5 * max(dot(n, normalize(vec3(-0.35, 0.3, 0.9))), 0.0));
      vec3 toFlame = uFlameAt - vWorld; float near = length(toFlame);
      lit += uBurn * vec3(10.0, 6.0, 3.0) * max(dot(n, toFlame / near) + 0.2, 0.0) * 12.0 / (10.0 + near * near);
      gl_FragColor = vec4(hazy(uPaint * (lit + uGlow), vWorld), 1.0);
    }`,
});

const lathe = (profile, material, segments = 48) => new THREE.Mesh(new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), segments), material);

function rocket() {
  const group = new THREE.Group(), white = painted(0.62, 0.61, 0.58), black = painted(0.03, 0.03, 0.035), red = painted(0.55, 0.02, 0.015), steel = painted(0.22, 0.22, 0.24);
  const nose = Array.from({ length: 22 }, (_, k) => { const t = k / 21; return [0.98 * Math.sqrt(Math.max(0, 1 - t ** 1.9)), 11.2 + 3.8 * t]; });
  group.add(lathe([[0.55, 0.1], [1.05, 0.9], [1.05, 1.6]], black), lathe([[1.05, 1.6], [1.05, 5.2]], white), lathe([[1.055, 5.2], [1.055, 5.75]], red), lathe([[1.05, 5.75], [1.05, 8.6]], white), lathe([[1.06, 8.6], [0.99, 9.0]], black), lathe([[0.98, 9.0], [0.98, 11.2]], white), lathe(nose, red));
  for (let k = 0; k < 4; k++) {
    const fin = new THREE.Mesh(new THREE.ExtrudeGeometry(new THREE.Shape([[0.9, 0.2], [2.5, -0.5], [2.6, 0.6], [1.0, 3.2]].map((p) => new THREE.Vector2(...p))), { depth: 0.09, bevelEnabled: false }).translate(0, 0, -0.045), k % 2 ? red : white);
    fin.rotation.y = (k * Math.PI) / 2 + 0.6;
    const bell = lathe([[0.16, 0.35], [0.24, 0.0], [0.36, -0.45]], steel, 28);
    bell.position.set(0.46 * Math.cos(k * Math.PI / 2), 0, 0.46 * Math.sin(k * Math.PI / 2));
    group.add(fin, bell);
  }
  return group;
}

/** A shelf of concrete, a red tower with an arm to the rocket, and floodlights. */
function pad() {
  const group = new THREE.Group(), basalt = painted(0.030, 0.027, 0.027), concrete = painted(0.13, 0.125, 0.12), iron = painted(0.34, 0.03, 0.02), lamp = painted(1, 0.9, 0.75, { glow: 5 }), warning = painted(1, 0.02, 0.01, { glow: 4 });
  const block = (w, h, d, x, y, z, material) => { const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material); mesh.position.set(x, y, z); group.add(mesh); return mesh; };
  group.add(lathe([[0, 0], [5.4, 0], [5.6, -0.15], [5.6, -0.7], [5.1, -0.8]], concrete, 40), lathe([[5.1, -0.8], [5.3, -2.2], [6.1, -3.6], [6.3, -5.4], [7.8, -7.0], [9.6, -9.5]], basalt, 11), lathe([[1.7, 0.02], [1.7, 0.35], [2.0, 0.35], [2.0, 0.02]], iron, 40));
  const [x, z] = [3.1, 0.8], side = 0.75;
  for (const [a, b] of [[-side, -side], [side, -side], [side, side], [-side, side]]) block(0.13, 17, 0.13, x + a, 8.5, z + b, iron);
  for (let k = 0; k < 12; k++) {
    const y = 0.7 + k * 1.42;
    for (const s of [-side, side]) block(1.5, 0.08, 0.08, x, y, z + s, iron), block(0.08, 0.08, 1.5, x + s, y, z, iron);
    for (const s of [-side, side]) { const brace = block(0.06, 2.06, 0.06, x, y + 0.7, z + s, iron); brace.rotation.z = k % 2 ? 0.81 : -0.81; }
  }
  const arms = [6.2, 10.4].map((y) => { const arm = new THREE.Group(), beam = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.22, 0.5), iron); beam.position.x = -0.85; arm.add(beam), arm.position.set(x - side, y, z); group.add(arm); return arm; });
  block(0.22, 0.22, 0.22, x, 17.2, z, warning);
  for (const [a, b] of [[-4.4, 1.6], [-3.4, -3.2], [1.4, -4.6]]) block(0.1, 1.5, 0.1, a, 0.75, b, iron), block(0.55, 0.3, 0.2, a, 1.6, b, lamp);
  return Object.assign(group, { arms });
}

/** Fire and smoke under the rocket, `age` seconds after it is lit. */
class Exhaust {
  constructor() {
    const count = 420;
    this.uniforms = { ...fury, uAge: { value: -1 }, uLift: { value: 0 } };
    const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3)).setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, () => Math.random()), 4));
    this.smoke = new THREE.Points(geometry, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: this.uniforms,
      vertexShader: `attribute vec4 aSeed; varying float vThin, vLit, vTurn; uniform float uAge, uBurn; uniform vec3 uFlameAt;
        float height(float t) { return t < 1.6 ? 0.0 : 1.15 * (t - 1.6) * (t - 1.6); }
        void main() {
          float born = aSeed.x * 9.0, age = uAge - born, turn = 6.2831 * aSeed.y, out_ = (1.0 - exp(-max(age, 0.0) * 0.55)) * (4.0 + 12.0 * aSeed.z), from = height(born);
          float ground = exp(-from / 9.0);
          vec3 spot = vec3(${PAD.x.toFixed(2)}, ${PAD.y.toFixed(2)}, ${PAD.z.toFixed(2)}) + vec3(cos(turn) * out_ * mix(0.22, 1.0, ground), from + 0.6 + age * (0.5 + aSeed.w) , sin(turn) * out_ * mix(0.22, 1.0, ground));
          gl_Position = projectionMatrix * viewMatrix * vec4(spot, 1.0);
          gl_PointSize = age < 0.0 ? 0.0 : min((900.0 + 2600.0 * (1.0 - exp(-age * 0.5))) / gl_Position.w, 420.0);
          vThin = smoothstep(0.0, 0.4, age) * exp(-age * 0.17) * smoothstep(26.0, 15.0, uAge); vTurn = aSeed.w * 6.2831;
          vLit = uBurn * 60.0 / (30.0 + dot(uFlameAt - spot, uFlameAt - spot));
        }`,
      fragmentShader: `varying float vThin, vLit, vTurn; uniform float uHeat; ${NOISE}
        void main() { vec2 p = gl_PointCoord - 0.5; float d = length(p), lump = fbm(vec3(p * 5.0 + vTurn, vTurn), 4); float a = smoothstep(0.5, 0.12, d + 0.34 * (lump - 0.4)) * vThin * 0.42; if (a < 0.004) discard; gl_FragColor = vec4(mix(vec3(0.12, 0.085, 0.075), vec3(0.42, 0.10, 0.03) * uHeat, clamp(p.y + 0.4, 0.0, 1.0) * 0.6) + vec3(3.4, 1.7, 0.6) * vLit * lump, a); }`,
    }));
    this.flame = new THREE.Mesh(new THREE.ConeGeometry(1.0, 9, 40, 24, true).rotateX(Math.PI).translate(0, -4.8, 0), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: this.uniforms,
      vertexShader: 'varying float vDown, vEdge; varying vec3 vSpot; void main() { vDown = clamp(-position.y / 9.0, 0.0, 1.0); vSpot = position; vec4 seen = modelViewMatrix * vec4(position, 1.0); vEdge = abs(dot(normalize(normalMatrix * normal), normalize(-seen.xyz))); gl_Position = projectionMatrix * seen; }',
      fragmentShader: `varying float vDown, vEdge; varying vec3 vSpot; uniform float uFuryTime, uBurn; ${NOISE} void main() { float lick = fbm(vec3(vSpot.xz * 2.0, vSpot.y * 0.8 + uFuryTime * 16.0), 3); float f = pow(max(1.0 - vDown, 0.0), 1.3) * vEdge * (0.45 + 1.1 * lick) * uBurn; gl_FragColor = vec4(mix(vec3(5.0, 1.3, 0.2), vec3(9.0, 7.5, 5.5), smoothstep(0.55, 0.0, vDown)) * f, 1.0); }`,
    }));
    this.smoke.frustumCulled = this.flame.frustumCulled = false;
    this.smoke.renderOrder = 3, this.flame.renderOrder = 4;
  }
}

/** Seconds after the button at which things happen across the lake. */
export const PLAN = { ignite: 10, gone: 22, still: 38, next: 54 };

export class Caldera {
  constructor() {
    Object.assign(this, { group: new THREE.Group(), rocket: rocket(), pad: pad(), exhaust: new Exhaust() });
    this.pad.position.copy(PAD);
    this.group.add(night(), lake(), walls(), sparks(), this.pad, this.rocket, this.exhaust.smoke, this.exhaust.flame);
  }

  /** `count` is how long ago the button was pressed, or null. */
  update(time, count) {
    const lit = count === null ? -1 : count - PLAN.ignite, rise = lit < 1.6 ? 0 : 1.15 * (lit - 1.6) ** 2;
    const waiting = count !== null && count > PLAN.gone, fresh = waiting ? smoothstep(count, PLAN.still, PLAN.next - 1) : 1;
    this.rocket.position.copy(PAD);
    this.rocket.position.y += waiting ? (fresh - 1) * (ROCKET + 6) : rise;
    this.rocket.visible = !waiting || fresh > 0;
    const burn = lit < 0 || waiting ? 0 : smoothstep(lit, 0, 0.8);
    fury.uFuryTime.value = time;
    fury.uBurn.value = burn * (0.85 + 0.15 * Math.sin(time * 47) * Math.sin(time * 31));
    fury.uFlameAt.value.copy(this.rocket.position).y -= 1.5;
    this.exhaust.uniforms.uAge.value = lit;
    this.exhaust.smoke.visible = lit > 0 && lit < 26;
    this.exhaust.flame.visible = burn > 0;
    this.exhaust.flame.position.copy(this.rocket.position);
    const swung = count === null ? 0 : smoothstep(count, 6, 9.4) * (waiting ? 1 - fresh : 1);
    this.pad.arms.forEach((arm) => (arm.rotation.y = 1.7 * swung));
    return burn * Math.exp(-rise / 60);
  }
}
