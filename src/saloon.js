import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { candleFlames } from './candles.js';
import { Desert, ORIGIN, TO_SUN, UPSTAIRS, afternoon, at, ground, place } from './desert.js';
import { hangFrom, meshesOf, moving, plainGeometry } from './geometry.js';
import { NOISE } from './glsl.js';
import { steam } from './kitchen.js';
import { Partition } from './partition.js';
import { Pianola } from './pianola.js';
import { Doorway } from './threshold.js';

const STEP_UP = 0.45;
const FRONT = 9.2, PORCH = 11.95, DOORS = 9.29, STREET = -0.42, BOARDWALK = -0.2, KERB = 7.42;
/** The gallery's floor and the stair down from it, as in saloon_plan.py. */
const GALLERY = 1.5, WELL = { near: 3.05, right: -3.2 }, STAIR = { near: 1.5, far: 2.62, top: -3.2, foot: 1.74 }, BOTTOM_STEPS = 0.6;
/** The gallery goes on round the well of the stair, along the left wall at `WALK`, to the doors of the two front rooms. */
const WALK = 2.75, BEDROOM = { from: ORIGIN[0], right: -0.35, left: 4.18, to: 9.18, top: 6.35 };
const DOOR = { hinge: [4.27, 3.902], middle: 3.45, half: 0.452, tall: 2.075, swing: 1.72 };
const LIMIT = { out: 46, side: 9.28 };
const BOARDWALKS = [[14.4, 23], [25.6, 38.6], [42, 53]].map((span) => [1, ...span]).concat([[14.8, 27.2], [30.4, 44.4], [47.6, 53]].map((span) => [-1, ...span]));
const BATWINGS = { half: 0.8, wide: 0.79, tall: 2.05, swing: 1.5 };
/** The scans of polished wood are almost black; this is how much lighter each is shown. */
const WOOD = { saloonpanel: [2.1, 2.6, 2.5], barmahogany: [2.0, 2.5, 2.4], saloonbeam: [1.2, 1.3, 1.3], piano_0: [1.7, 1.9, 1.8], vintage_grandfather_clock_01: [1.8, 1.8, 1.8], peacemaker_0: [3, 3, 3] };
const SOFTER = { doorplank: [0.4, 0.27, 0.17], boots_0: [0.2, 0.085, 0.035], rosepaper: [0.95, 0.86, 0.84], lodgingceiling: [0.85, 0.82, 0.74], damask: [0.74, 0.86, 0.82], redvelvet: [0.13, 0.009, 0.012], tinceiling: [0.72, 0.7, 0.66] };
/** Polished metal shows nothing but red walls, so some of the lamplight has to reach it directly. */
const GILT = { saloonbrass: [0.86, 0.60, 0.20], agedbrass: [0.58, 0.41, 0.17], goldcoin: [1, 0.72, 0.2], giltframe: [0.62, 0.43, 0.16] };
const VAPOUR = new THREE.Color(0.62, 0.5, 0.36), SMOKE = new THREE.Color(0.5, 0.45, 0.4);
const { clamp } = THREE.MathUtils;

/** The mirror behind the bar. */
function barMirror(house) {
  let pane = null;
  house.traverse((node) => node.isMesh && node.material.name === 'mirrorglass' && (pane = node));
  const geometry = plainGeometry(pane).clone();
  geometry.computeBoundingBox();
  const middle = geometry.boundingBox.getCenter(new THREE.Vector3());
  geometry.translate(-middle.x, -middle.y, -middle.z);
  pane.visible = false;
  const mirror = new Reflector(geometry, { textureWidth: 1024, textureHeight: 640, multisample: 4, clipBias: 0.001, color: 0xd6cdbd });
  mirror.material.fragmentShader = /* glsl */ `
    uniform vec3 color; uniform sampler2D tDiffuse; varying vec4 vUv; ${NOISE}
    void main() {
      vec2 spot = vUv.xy / vUv.w; float worn = smoothstep(0.6, 0.8, fbm(vec3(spot * 9.0, 3.0), 4));
      gl_FragColor = vec4(texture2D(tDiffuse, spot).rgb * color * mix(0.95, 0.72, worn), 1.0);
    }`;
  mirror.position.copy(middle);
  return mirror;
}

/** How much sun reaches a point through the windows and over the batwings. p is out, left, up. Upstairs only the bedroom has its curtains open. */
const sunlight = (bedroom) => /* glsl */ `
const vec3 TO_SUN = vec3(${TO_SUN.map((x) => x.toFixed(4)).join(', ')});
float between(float low, float high, float x, float soft) { return smoothstep(low - soft, low + soft, x) * smoothstep(high + soft, high - soft, x); }
float sunIn(vec3 p) {
  float t = (9.3 - p.x) / TO_SUN.x; vec2 q = p.yz + TO_SUN.yz * t; float soft = 0.012 + 0.006 * t;
  float side = abs(q.x);
  ${bedroom ? 'return between(1.10, 2.00, q.x, soft) * between(4.20, 5.45, q.y, soft) * (1.0 - between(4.80, 4.85, q.y, soft));' : `
  float window = between(1.45, 3.65, side, soft) * between(1.38, 2.41, q.y, soft) * (1.0 - between(2.52, 2.58, side, soft) * step(q.y, 1.4));
  float gap = between(2.40, 2.70, side, soft) * between(0.9, 1.4, q.y, soft);
  float door = between(-1.0, 0.8, side, soft) * (between(1.6, 2.6, q.y, soft) + between(-0.5, 0.42, q.y, soft));
  float under = smoothstep(2.80, 2.74, p.z + TO_SUN.z * (11.95 - p.x) / TO_SUN.x);
  return clamp((window + gap + door) * under, 0.0, 1.0);`}
}`;

const fromWorld = (() => { const o = at(0, 0, 0); return `vec3 fromWorld(vec3 p) { return vec3(${o.x.toFixed(2)} - p.x, p.z - (${o.z.toFixed(2)}), p.y - (${o.y.toFixed(2)})); }`; })();
const vector = (p) => `vec3(${p.map((x) => x.toFixed(2)).join(', ')})`;
const HALL_AIR = [[0.05, -4.15, 0.05], [9.15, 4.15, 6.32]], BEDROOM_AIR = [[4.34, -0.31, 3.64], [9.14, 4.14, 6.31]];
/** The outside of the rooms over the front of the bar, where haze seen from the hall comes to an end. */
const BLOCK = [[4.16, -4.15, 3.34], [9.15, 4.15, 6.32]];

/** Tobacco haze that shows where the sun comes in, as far as the walls of `ends`. */
function shafts([low, high], bedroom, ends = [low, high], face = THREE.BackSide) {
  const [near, far] = ends, size = far.map((x, k) => x - near[k]), middle = far.map((x, k) => (x + near[k]) / 2);
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[2], size[1]), new THREE.ShaderMaterial({
    side: face, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: afternoon,
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform float uTime; ${NOISE} ${sunlight(bedroom)} ${fromWorld}
      void main() {
        vec3 from = fromWorld(cameraPosition), to = fromWorld(vWorld), way = to - from;
        float far = length(way); way /= far;
        vec3 safe = way + vec3(lessThan(abs(way), vec3(1e-4))) * 1e-4;
        vec3 a = (${vector(low)} - from) / safe, b = (${vector(high)} - from) / safe, near = min(a, b);
        float enter = max(max(max(near.x, near.y), near.z), 0.0), stride_ = max(far - enter, 0.0) / 22.0, sum = 0.0;
        float jitter = hash31(vec3(gl_FragCoord.xy, 1.0));
        for (int k = 0; k < 22; k++) {
          vec3 p = from + way * (enter + stride_ * (float(k) + jitter));
          float lit = sunIn(p);
          if (lit > 0.01) sum += lit * (0.45 + 1.1 * noise3(p * vec3(1.1, 1.6, 2.2) + vec3(uTime * 0.05, 0.0, -uTime * 0.04)));
        }
        float toward = max(dot(way, TO_SUN), 0.0);
        gl_FragColor = vec4(vec3(1.0, 0.62, 0.30) * sum * stride_ * (0.004 + 0.036 * toward * toward), 1.0);
      }`,
  }));
  mesh.position.copy(at(...middle));
  mesh.renderOrder = 7;
  return mesh;
}

function motes([low, high], bedroom, count) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const o = at(0, 0, 0);
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: afternoon,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime; varying float vGlow; ${sunlight(bedroom)}
      void main() {
        vec3 size = ${vector(high.map((x, k) => x - low[k]))}, p = aSeed.xyz * size;
        p.z += uTime * (0.012 * aSeed.w - 0.008);
        p += 0.2 * vec3(sin(uTime * 0.13 + aSeed.w * 40.0), sin(uTime * 0.17 + aSeed.x * 50.0), cos(uTime * 0.11 + aSeed.y * 60.0));
        p = mod(p, size) + ${vector(low)};
        vec4 seen = viewMatrix * vec4(${o.x.toFixed(2)} - p.x, p.z + (${o.y.toFixed(2)}), ${o.z.toFixed(2)} + p.y, 1.0);
        vGlow = sunIn(p) * (0.45 + 0.55 * sin(uTime * (0.7 + 1.6 * aSeed.w) + aSeed.z * 70.0)) * smoothstep(0.25, 0.8, -seen.z) * (0.4 + aSeed.w);
        gl_PointSize = max(4.0 * (0.5 + aSeed.w) / -seen.z, 1.2);
        gl_Position = projectionMatrix * seen;
      }`,
    fragmentShader: 'varying float vGlow; void main() { gl_FragColor = vec4(vec3(1.0, 0.78, 0.5) * vGlow * max(1.0 - length(gl_PointCoord - 0.5) * 2.0, 0.0) * 2.2, 1.0); }',
  }));
  points.frustumCulled = false;
  points.renderOrder = 8;
  return points;
}

/** The rebate the hotel's door shuts against. */
function doorStop() {
  const wood = new THREE.MeshBasicMaterial({ color: 0x0c0603 }), stop = new THREE.Group();
  for (const [v, z, wide, tall] of [[-0.46, 1.06, 0.05, 2.13], [0.46, 1.06, 0.05, 2.13], [0, 2.105, 0.97, 0.05], [0, 0.007, 0.97, 0.016]]) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.012, tall, wide), wood);
    bar.position.copy(at(ORIGIN[0] - 0.012, ORIGIN[1] + v, z + UPSTAIRS));
    stop.add(bar);
  }
  return stop;
}

/** The bedroom's door to the gallery, which swings into the bedroom. */
function bedroomDoor(lodging, sounds, reachable) {
  const { hinge: [out, edge], middle, half, tall, swing } = DOOR, wall = BEDROOM.from;
  const leaf = hangFrom(lodging.getObjectByName('door_lodging'), at(out, edge, UPSTAIRS));
  const box = (u0, v0, u1, v1) => new THREE.Box3().setFromPoints([at(u0, v0, UPSTAIRS), at(u1, v1, UPSTAIRS + tall)]);
  const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });
  return new Partition({
    half: 0.55,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - wall + 0.05, v - middle]; },
    move: (open) => (leaf.rotation.y = swing * open),
    targets: (open) => !reachable() ? [] : open > 0.3 ? [box(out, edge - 0.06, out + 0.95, edge + 0.18)] : [box(wall - 0.09, middle - half, wall + 0.02, middle + half)],
    shut: [footprint(box(wall - 0.1, middle - half - 0.03, wall, middle + half + 0.03))],
    ajar: [footprint(box(out, edge + 0.02, out + 0.91, edge + 0.1))],
    onMove: () => sounds.porchDoor(),
    onShut: () => sounds.latch(),
  });
}

/** The saloon's own pair, which swing out over the porch and flap a while when they fall shut. */
class Batwings extends Partition {
  constructor(house, hinges, sounds) {
    const { half, wide, tall, swing } = BATWINGS;
    const leaves = [['batwing_left', 1], ['batwing_right', -1]].map(([name, side], k) => ({ pivot: hangFrom(house.getObjectByName(name), new THREE.Vector3(...hinges[k])), side }));
    const turn = (angle) => leaves.forEach(({ pivot, side }) => (pivot.rotation.y = side * angle));
    const box = (u0, v0, u1, v1) => new THREE.Box3().setFromPoints([at(u0, v0, 0), at(u1, v1, tall)]);
    const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });
    super({
      half,
      plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - DOORS, v]; },
      move: (open) => turn(swing * open),
      targets: (open) => open > 0.3 ? [-1, 1].map((side) => box(DOORS, side * half - 0.1, DOORS + wide, side * half + 0.1)) : [box(DOORS - 0.05, -half, DOORS + 0.05, half)],
      shut: [footprint(box(DOORS - 0.04, -half, DOORS + 0.04, half))],
      ajar: [-1, 1].map((side) => footprint(box(DOORS, side * half - 0.02, DOORS + wide, side * half + 0.05))),
      onMove: () => sounds.batwing(),
      onShut: () => (this.fell = this.last),
    });
    Object.assign(this, { turn, fell: -Infinity });
  }

  update(time, eye) {
    super.update(time, eye);
    const since = time - this.fell;
    if (this.openness === 0 && since < 4) this.turn(0.2 * Math.exp(-1.5 * since) * Math.sin(6.5 * since));
  }
}

/** The Silver Spur, late one afternoon, at the head of Main Street. */
export class Saloon {
  constructor({ house, lodging, town, files, interiors, sounds }) {
    this.group = new THREE.Group();
    this.desert = new Desert({ files, town });
    const { facts, townFacts } = files, spot = (p) => new THREE.Vector3(...p);
    this.vapours = [steam(spot(facts.stove), 0.055, VAPOUR), steam(spot(facts.mug), 0.05, SMOKE)];
    this.mirror = barMirror(house);
    this.air = { hall: [shafts(HALL_AIR, false), shafts(HALL_AIR, false, BLOCK, THREE.FrontSide), motes(HALL_AIR.map(([u, v, z], k) => [u, v, k ? 4.7 : z]), false, 2000)], bedroom: [shafts(BEDROOM_AIR, true), motes(BEDROOM_AIR, true, 700)] };
    this.flames = { hall: candleFlames(facts.flames, 0.075), bedroom: candleFlames(files.lodgingFacts.flames, 0.075) };
    this.bedroom = bedroomDoor(lodging, sounds, () => this.footing > UPSTAIRS - 0.5);
    const entrance = lodging.getObjectByName('door_203_inner');
    house.attach(entrance);
    this.doorway = new Doorway('saloon', [house, lodging, town], entrance);
    this.abroad = true;
    this.level = 'upstairs';
    this.footing = UPSTAIRS;
    this.group.add(town, lodging, this.desert.group, this.mirror, ...this.vapours, ...this.air.hall, ...this.air.bedroom, ...Object.values(this.flames), doorStop());
    this.partitions = [this.bedroom, new Batwings(house, facts.hinges, sounds)];
    this.sign = hangFrom(town.getObjectByName('swingsign'), spot(townFacts.swingsign));
    this.wheel = hangFrom(town.getObjectByName('windwheel'), spot(townFacts.windwheel));
    this.piano = new Pianola((note, held, loud, delay) => sounds.hammer(note, held, loud * this.near, delay));
    Object.assign(this, { sounds, near: 0, turned: 0, last: null, snort: 0, inside: true, lamps: [interiors.saloon, interiors.lodging].map(({ uniforms }) => uniforms.uLamps), bright: interiors.saloon.uniforms.uLamps.value });
    const shown = { ...WOOD, ...SOFTER, ...GILT };
    for (const part of [house, lodging]) part.traverse((node) => {
      if (!node.isMesh || !shown[node.material.name]) return;
      node.material.color.setRGB(...shown[node.material.name]);
      if (GILT[node.material.name]) node.material.metalness = 0.55;
    });
    house.traverse((node) => {
      if (node.material?.name !== 'windowgilding') return;
      node.material.emissive.setRGB(0.75, 0.6, 0.38);
      node.material.emissiveMap = node.material.map;
      node.material.depthWrite = true;
    });
    this.keyboard = spot(facts.keyfront);
    town.traverse((node) => {
      if (node.material?.name?.startsWith('sign_')) Object.assign(node.material, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -60 });
    });
    this.horseAt = spot(townFacts.horse).setY(1.5 - UPSTAIRS);
    this.layKeys(house, interiors.saloon, facts.keys);
    this.rouse(town, interiors.town, spot(townFacts.horse));
    const draw = this.mirror.onBeforeRender;
    this.mirror.onBeforeRender = (...given) => {
      if (!this.inside) return;
      const clutter = [...this.desert.outside, ...this.air.hall, ...this.air.bedroom], shown = clutter.map((node) => node.visible);
      for (const node of clutter) node.visible = false;
      draw.apply(this.mirror, given);
      clutter.forEach((node, k) => (node.visible = shown[k]));
    };
  }

  layKeys(house, interior, [low, high]) {
    for (const mesh of meshesOf(house.getObjectByName('pianokeys'))) {
      const black = mesh.material.name === 'ebonykeys';
      moving(mesh, interior, 'uniform float uKeys[88];', /* glsl */ `
        float along = (spot.x - ${low[0].toFixed(4)}) / ${(high[0] - low[0]).toFixed(4)} * 52.0;
        int white = int(clamp(${black ? 'floor(along + 0.5) - 1.0' : 'floor(along)'}, 0.0, 51.0)), step_ = white % 7;
        int key = 12 * (white / 7) + (step_ == 0 ? 0 : step_ == 1 ? 2 : step_ == 2 ? 3 : step_ == 3 ? 5 : step_ == 4 ? 7 : step_ == 5 ? 8 : 10)${black ? ' + 1' : ''};
        shift.y -= 0.0095 * uKeys[clamp(key, 0, 87)] * smoothstep(${low[2].toFixed(4)}, ${(low[2] - 0.17).toFixed(4)}, spot.z);`, { uKeys: { value: this.piano.keys } });
    }
  }

  /** The horse nods, and its tail keeps the flies off. */
  rouse(town, interior, foot) {
    const angle = (187 * Math.PI) / 180, ahead = [-Math.cos(angle), Math.sin(angle)];
    const head = 'uniform float uTime;';
    const own = `vec3 off = spot - vec3(${foot.toArray().map((x) => x.toFixed(3)).join(', ')}); vec2 ahead = vec2(${ahead.map((x) => x.toFixed(4)).join(', ')}); float along = dot(off.xz, ahead);`;
    const nod = `${own} float neck = smoothstep(0.3, 1.0, along) * smoothstep(1.2, 1.5, off.y); shift.y += neck * (0.011 * sin(uTime * 0.9) + 0.006 * sin(uTime * 0.37 + 1.0)); shift.xz += vec2(-ahead.y, ahead.x) * neck * 0.012 * sin(uTime * 0.43);`;
    const swish = `${own} float low = smoothstep(1.36, 0.45, off.y); float flick = smoothstep(0.55, 1.0, sin(uTime * 0.42)) ; shift.xz += vec2(-ahead.y, ahead.x) * low * (0.05 * sin(uTime * 1.1 - low * 1.4) + 0.24 * flick * sin(uTime * 3.4 - low * 1.8)); shift.y += 0.10 * low * flick * abs(sin(uTime * 3.4 - low * 1.8));`;
    for (const [name, code] of [['horse', nod], ['mane', nod], ['tail', swish]]) for (const mesh of meshesOf(town.getObjectByName(name))) moving(mesh, interior, head, code, { uTime: afternoon.uTime });
  }

  underfoot(x, z) {
    return this.boarded(...place(x, z)) ? 'boards' : 'dirt';
  }

  boarded(u, v) {
    return u < PORCH + 0.68 && Math.abs(v) < 6.7 || Math.abs(v) > KERB && BOARDWALKS.some(([side, from, to]) => side * v > 0 && u > from && u < to);
  }

  /** Of the floors above one another you stand on the highest that your feet can step up to. */
  floor(x, z) {
    const [u, v] = place(x, z), floors = [];
    const landing = u < BEDROOM.from + 0.1 && (v < WELL.right || u > WELL.near), stair = u > STAIR.near && u < STAIR.far && v >= STAIR.top && v < STAIR.foot;
    if (u >= 0) floors.push(this.outdoors(u, v));
    const walk = u < BEDROOM.from + 0.1 && v > WALK, bedroom = u >= BEDROOM.from - 0.15 && u < FRONT && v > BEDROOM.right - 0.1;
    if (u < GALLERY || landing || walk || bedroom) floors.push(UPSTAIRS);
    if (stair) floors.push(UPSTAIRS * (STAIR.foot - v) / (STAIR.foot - STAIR.top));
    const within = floors.filter((height) => height < this.footing + STEP_UP);
    this.footing = within.length ? Math.max(...within) : Math.min(...floors);
    this.level = this.footing > BOTTOM_STEPS ? 'upstairs' : 'downstairs';
    return this.footing - UPSTAIRS;
  }

  /** The gallery and the bar lie where the hotel's corridor runs, so only the way you came says which of them you are in. */
  strays(eye, within) {
    const [u, v] = place(eye.x, eye.z), upstairs = this.footing > UPSTAIRS - 0.5;
    this.abroad = within && !(upstairs && u > BEDROOM.from) && (this.abroad || v > ORIGIN[1] + 1);
    this.apart = this.abroad || within && upstairs && v > ORIGIN[1] + 0.75;
    return this.abroad;
  }

  outdoors(u, v) {
    if (u < PORCH) return 0;
    if (u < PORCH + 0.68 && Math.abs(v) < 1.35) return u < PORCH + 0.38 ? -0.14 : -0.28;
    return this.boarded(u, v) ? BOARDWALK : ground(u, v);
  }

  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (u < PORCH - 0.3 && Math.abs(v) < 6.7) return;
    u = Math.min(u, LIMIT.out);
    if (Math.abs(v) > 6.6) u = Math.max(u, PORCH + 0.55);
    v = clamp(v, -LIMIT.side, LIMIT.side);
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.desert.update(time);
    const { gust } = this.desert, u = place(eye.x, eye.z)[0], { abroad } = this, shutIn = !abroad && this.bedroom.openness < 0.01;
    for (const doors of this.partitions) doors.update(time, eye);
    this.inside = u < FRONT + 0.05 && !shutIn;
    for (const node of this.air.hall) node.visible = abroad && u < PORCH;
    for (const node of this.air.bedroom) node.visible = !abroad;
    this.flames.hall.visible = abroad || !shutIn && !this.hotelOpen;
    this.mirror.visible = !shutIn;
    for (const vapour of this.vapours) vapour.material.uniforms.uTime.value = time;
    for (const { material } of Object.values(this.flames)) material.uniforms.uTime.value = time;
    const lamplight = this.bright * (1 + 0.012 * Math.sin(time * 6.1) * Math.sin(time * 2.3) + 0.008 * Math.sin(time * 11.7));
    for (const lamps of this.lamps) lamps.value = lamplight;
    this.near = 1 / (1 + 0.28 * eye.distanceTo(this.keyboard)) * (shutIn ? 0.45 : this.inside ? 1 : 0.6);
    this.piano.update(time);
    this.sign.rotation.z = 0.05 * gust * Math.sin(time * 1.7) + 0.03 * gust * Math.sin(time * 2.9 + 1);
    this.turned += delta * (0.25 + 1.7 * gust);
    this.wheel.rotation.x = this.turned;
    if (time > this.snort) {
      if (this.snort) this.sounds.snort(1 / (1 + 0.22 * eye.distanceTo(this.horseAt)));
      this.snort = time + 16 + 22 * Math.random();
    }
  }

  resize(height) {
    this.mirror.getRenderTarget().setSize(Math.round(height * 0.9), Math.round(height * 0.56));
  }
}
