import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

import { SPEED } from './line.js';

const PITCH = 22.9;
const HALF = 11;
const AHEAD = 4;
const BEHIND = 4;
const BOGIE = 7.3;
const PUFFS = 26;
const PUFF_GAP = 3.4;
const CHIMNEY = 8.7;
export const FORE = PITCH * (AHEAD + 1) + HALF;
export const AFT = PITCH * BEHIND + HALF;
const PART = { side: 0, roof: 1, iron: 2, bellows: 3, lamp: 4, brass: 5, fire: 6 };

/** Collects simple solids, each remembering what it is made of. */
class Kit {
  constructor() {
    this.pieces = [];
  }

  add(geometry, part, [x, y, z] = [0, 0, 0]) {
    const piece = geometry.index ? geometry.toNonIndexed() : geometry;
    piece.translate(x, y, z).deleteAttribute('uv');
    piece.setAttribute('aPart', new THREE.Float32BufferAttribute(new Array(piece.attributes.position.count).fill(part), 1));
    this.pieces.push(piece);
  }

  box(wide, tall, deep, at, part) {
    this.add(new THREE.BoxGeometry(wide, tall, deep), part, at);
  }

  barrel(front, back, long, at, part, sides = 32) {
    this.add(new THREE.CylinderGeometry(front, back, long, sides).rotateZ(-Math.PI / 2), part, at);
  }

  post(top, bottom, tall, at, part) {
    this.add(new THREE.CylinderGeometry(top, bottom, tall, 20), part, at);
  }

  wheel(radius, at) {
    this.add(new THREE.CylinderGeometry(radius, radius, 0.12, 28).rotateX(Math.PI / 2), PART.iron, at);
    this.add(new THREE.CylinderGeometry(radius * 0.22, radius * 0.22, 0.2, 14).rotateX(Math.PI / 2), PART.brass, at);
  }

  bogie(x) {
    for (const side of [-1, 1]) {
      this.box(3.3, 0.22, 0.12, [x, 0.62, side * 0.98], PART.iron);
      for (const axle of [-1.2, 1.2]) this.wheel(0.46, [x + axle, 0.46, side * 0.75]), this.box(0.3, 0.34, 0.2, [x + axle, 0.5, side * 1.02], PART.iron);
    }
    this.box(0.5, 0.3, 2.0, [x, 0.72, 0], PART.iron);
  }

  build() {
    return mergeGeometries(this.pieces);
  }
}

/** Across and up, from one skirt over the roof to the other. */
function section(steps = 30) {
  const roof = Array.from({ length: steps + 1 }, (_, k) => {
    const v = -Math.cos((Math.PI * k) / steps);
    return [v * 1.5, 3.4 + 0.62 * (1 - Math.abs(v) ** 2.5) ** (1 / 2.5)];
  });
  return [[-1.44, 0.92], [-1.5, 1.3], ...roof, [1.5, 1.3], [1.44, 0.92]];
}

function hull(long) {
  const outline = section();
  const position = [], normal = [], part = [], index = [];
  outline.forEach(([z, y], k) => {
    const [a, b] = [outline[Math.max(k - 1, 0)], outline[Math.min(k + 1, outline.length - 1)]];
    const size = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (const end of [-1, 1]) {
      position.push((end * long) / 2, y, z);
      normal.push(0, (b[0] - a[0]) / size, -(b[1] - a[1]) / size);
      part.push(PART.side);
    }
    if (k) index.push(2 * k - 2, 2 * k, 2 * k - 1, 2 * k - 1, 2 * k, 2 * k + 1);
  });
  const body = new THREE.BufferGeometry();
  body.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  body.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  body.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 1));
  body.setIndex(index);
  const cap = new THREE.ShapeGeometry(new THREE.Shape(outline.map(([z, y]) => new THREE.Vector2(z, y)))).rotateY(-Math.PI / 2);
  return { body: body.toNonIndexed(), cap };
}

function coach() {
  const kit = new Kit();
  const { body, cap } = hull(2 * HALF);
  kit.pieces.push(body);
  for (const end of [-1, 1]) {
    kit.add(cap.clone().scale(end, 1, end), PART.roof, [end * HALF, 0, 0]);
    kit.box(0.46, 2.35, 1.5, [end * (HALF + 0.22), 2.25, 0], PART.bellows);
    kit.bogie(end * BOGIE);
  }
  kit.box(7, 0.5, 2.2, [0, 0.78, 0], PART.iron);
  for (let x = -9; x <= 9; x += 3) kit.box(0.7, 0.16, 0.36, [x, 4.06, 0], PART.roof);
  for (const side of [-1, 1]) for (const end of [-1, 1]) kit.box(0.05, 1.5, 0.05, [end * (HALF - 0.28), 2.1, side * 1.54], PART.brass);
  return kit.build();
}

function engine() {
  const kit = new Kit();
  kit.barrel(0.92, 1.0, 7.6, [5.4, 2.75, 0], PART.iron, 40);
  kit.barrel(0.97, 0.97, 1.7, [9.9, 2.75, 0], PART.iron, 40);
  kit.barrel(0.35, 0.93, 0.22, [10.85, 2.75, 0], PART.iron, 40);
  for (const x of [2.2, 4.2, 6.2, 8.2, 9.05]) kit.barrel(1.01, 1.01, 0.07, [x, 2.75, 0], PART.brass, 40);
  kit.post(0.34, 0.27, 0.85, [CHIMNEY + 0.9, 4.02, 0], PART.iron);
  kit.post(0.38, 0.38, 0.08, [CHIMNEY + 0.9, 4.42, 0], PART.brass);
  kit.post(0.25, 0.42, 0.55, [6.6, 3.92, 0], PART.brass);
  kit.post(0.3, 0.45, 0.45, [4.4, 3.9, 0], PART.iron);
  kit.barrel(0.24, 0.24, 0.36, [10.95, 3.85, 0], PART.brass, 24);
  kit.barrel(0.2, 0.2, 0.04, [11.15, 3.85, 0], PART.lamp, 24);
  kit.box(2.4, 1.5, 2.7, [0.5, 2.0, 0], PART.side);
  kit.box(0.12, 1.1, 2.7, [1.64, 3.2, 0], PART.iron);
  for (const side of [-1, 1]) {
    kit.box(0.5, 1.1, 0.08, [1.4, 3.2, side * 1.31], PART.iron);
    kit.box(0.5, 1.1, 0.08, [-0.45, 3.2, side * 1.31], PART.iron);
    kit.box(9.2, 0.1, 0.5, [6.3, 1.95, side * 1.12], PART.brass);
    for (const x of [2.7, 4.75, 6.8]) kit.wheel(0.95, [x, 0.95, side * 0.75]);
    for (const x of [8.7, 10.1]) kit.wheel(0.46, [x, 0.46, side * 0.75]);
    kit.box(4.5, 0.17, 0.1, [4.7, 0.72, side * 0.92], PART.brass);
    kit.barrel(0.36, 0.36, 1.2, [9.2, 1.1, side * 1.08], PART.iron, 24);
    kit.box(3.0, 0.1, 0.08, [7.4, 0.95, side * 1.02], PART.brass);
  }
  kit.box(3, 0.12, 2.9, [0.4, 3.8, 0], PART.roof);
  kit.box(9.5, 0.4, 1.3, [5.6, 1.55, 0], PART.iron);
  kit.box(0.2, 0.55, 2.5, [11.0, 1.05, 0], PART.iron);
  kit.box(0.06, 0.8, 0.9, [1.55, 2.1, 0], PART.fire);
  kit.box(7.0, 2.0, 2.7, [-7.2, 2.1, 0], PART.side);
  kit.box(6.2, 0.5, 2.2, [-7.4, 3.2, 0], PART.bellows);
  kit.bogie(-9.2), kit.bogie(-5.4);
  return kit.build();
}

const SHADE = /* glsl */ `
  varying vec3 vLocal, vNormal, vRay; varying float vPart, vWhich;
  /** What a lit compartment shows through its window: panelling, a lamp and drawn-back curtains. */
  vec3 compartment(vec2 pane, vec3 ray, float seed) {
    vec2 back = pane + ray.xy / max(abs(ray.z), 0.12) * 0.9;
    float asleep = step(0.74, fract(seed * 7.31));
    vec3 wall = mix(vec3(0.30, 0.10, 0.03), vec3(0.85, 0.40, 0.13), smoothstep(-0.7, 0.75, back.y)) * (0.8 + 0.2 * step(0.06, abs(fract(back.x * 0.9 + seed) - 0.5)));
    float lamp = exp(-dot(back - vec2(0.25, 0.1), back - vec2(0.25, 0.1)) * 16.0);
    wall += vec3(1.0, 0.66, 0.3) * lamp * 2.6;
    float folds = 0.6 + 0.4 * sin(pane.x * 70.0);
    float drawn = mix(0.42, 0.02, asleep);
    float cloth = smoothstep(drawn - 0.02, drawn + 0.02, abs(pane.x) + 0.05 * pane.y);
    return mix(wall, vec3(0.36, 0.13, 0.035) * folds * mix(0.8, 0.5, asleep), cloth);
  }
  void main() {
    keepOut();
    vec3 normal = normalize(vNormal), there = normalize(toValley(normal)), ray = normalize(vWorld - cameraPosition);
    if (dot(normal, ray) > 0.0 && vPart != 0.0) there = -there;
    vec3 mirrored = toValley(reflect(ray, normal));
    float glancing = pow(1.0 - clamp(dot(-ray, normal), 0.0, 1.0), 4.0);
    vec3 paint = vec3(0.035, 0.036, 0.04), glow = vec3(0.0);
    float gloss = 0.25;
    if (vPart < 0.5) {
      float y = vLocal.y;
      paint = y > 3.42 ? vec3(0.17, 0.175, 0.18) : vec3(0.010, 0.026, 0.075);
      gloss = y > 3.42 ? 0.2 : 0.75;
      float line = max(max(smoothstep(0.03, 0.018, abs(y - 1.86)), smoothstep(0.03, 0.018, abs(y - 3.40))), smoothstep(0.022, 0.012, abs(y - 1.42)));
      if (vWhich < 0.5 && y < 3.42) {
        float slot = floor(vLocal.x / 1.9 + 0.5);
        vec2 pane = vec2(vLocal.x - slot * 1.9, y - 2.64);
        vec2 edge = abs(pane) - vec2(0.56, 0.60) + 0.09;
        float round_ = length(max(edge, 0.0)) + min(max(edge.x, edge.y), 0.0) - 0.09;
        float inside = smoothstep(0.008, -0.008, round_) * step(abs(slot), 5.0);
        line = max(line, smoothstep(0.05, 0.04, abs(round_ - 0.03)) * step(abs(slot), 5.0));
        glow = compartment(pane, vRay, hash31(vec3(slot, floor(vPlace.z), floor(vWhich * 9.0) + slot * 3.0))) * inside * 1.55;
        paint *= 1.0 - inside;
        line *= 1.0 - inside;
      }
      paint = mix(paint, vec3(0.62, 0.40, 0.13), line);
    } else if (vPart < 1.5) { paint = vec3(0.10, 0.105, 0.11); }
    else if (vPart < 2.5) { paint = vec3(0.022, 0.024, 0.027); gloss = 0.55; }
    else if (vPart < 3.5) { paint = vec3(0.012); gloss = 0.05; }
    else if (vPart < 4.5) { glow = vec3(1.0, 0.86, 0.6) * 22.0; }
    else if (vPart < 5.5) { paint = vec3(0.55, 0.34, 0.12); gloss = 0.8; }
    else { glow = vec3(1.0, 0.36, 0.08) * 5.0; }
    vec3 colour = paint * lit(there, 1.0, 0.85) + (nightSky(vec3(mirrored.x, abs(mirrored.y), mirrored.z)) + aurora(vec3(mirrored.x, abs(mirrored.y), mirrored.z)) * 0.5) * (0.05 + 0.95 * glancing) * gloss * step(0.0, mirrored.y);
    gl_FragColor = vec4(air(colour + glow, vWorld, vPlace), 1.0);
  }`;

function smoke({ surface, common, outside, line, rail }) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  const spots = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS * 4), 4);
  spots.setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute('aSpot', spots);
  const seeds = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS), 1);
  geometry.setAttribute('aSeed', seeds);
  geometry.instanceCount = PUFFS;
  const material = surface({
    transparent: true,
    depthWrite: false,
    vertexShader: /* glsl */ `
      varying vec3 vWorld, vPlace; varying float vTurn, vAge, vSeed; varying vec2 vUv; attribute vec4 aSpot; attribute float aSeed;
      void main() {
        vAge = aSpot.w; vUv = position.xy; vSeed = aSeed; vTurn = 0.0;
        float size = 0.55 + 1.25 * vAge;
        vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        vWorld = aSpot.xyz + (right * position.x + up * position.y) * size;
        vPlace = vec3(0.0, 80.0, 0.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      ${common} varying float vAge, vSeed; varying vec2 vUv;
      void main() {
        keepOut();
        float body = fbm(vec3(vUv * 1.5 + vSeed * 3.7, vSeed + uTime * 0.3), 4);
        float cover = smoothstep(1.0, 0.25, length(vUv) + 0.75 * (body - 0.45)) * exp(-vAge * 0.42) * smoothstep(5.4, 3.0, vAge) * smoothstep(0.0, 0.12, vAge);
        vec3 light = lit(normalize(vec3(vUv.x, 0.4 + vUv.y, 0.6)), 0.9, 1.0) * (0.6 + 0.8 * body) + vec3(1.0, 0.42, 0.12) * 0.5 * exp(-vAge * 4.0);
        gl_FragColor = vec4(light * 0.85, cover * 0.7);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = 3;
  mesh.frustumCulled = false;
  return {
    mesh,
    follow(front, toWagon) {
      const base = Math.floor(front / PUFF_GAP);
      for (let k = 0; k < PUFFS; k++) {
        const x = (base - k) * PUFF_GAP, age = (front - x) / SPEED;
        const [wx, wz] = toWagon(x, line.offset(x));
        seeds.setX(k, (((base - k) * 0.61803) % 1) * 40);
        spots.setXYZW(k, wx, outside.uRide.value.y + rail + 4.5 + 7 * (1 - Math.exp(-age * 0.55)), wz - age * 0.6, age);
      }
      spots.needsUpdate = seeds.needsUpdate = true;
    },
  };
}

/** The rest of the train: coaches before and behind, and the engine, each on its own two bogies. */
export function rollingStock({ surface, common, line, rail, mirrored, wagon, outside }) {
  const group = new THREE.Group();
  const material = surface({
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      varying vec3 vWorld, vPlace, vLocal, vNormal, vRay; varying float vTurn, vPart, vWhich;
      attribute vec4 aPose; attribute vec2 aWhere; attribute float aPart; uniform vec3 uRide;
      vec3 swing(vec3 v) { return vec3(aPose.z * v.x - aPose.w * v.z, v.y, aPose.w * v.x + aPose.z * v.z); }
      void main() {
        vLocal = position; vPart = aPart; vWhich = aWhere.y; vTurn = 0.0;
        vWorld = swing(position) + vec3(aPose.x, uRide.y + uRail, aPose.y);
        vPlace = vec3(aWhere.x + position.x, position.y + uRail, position.z);
        vNormal = swing(normal);
        vec3 ray = normalize(vWorld - cameraPosition);
        vRay = vec3(aPose.z * ray.x + aPose.w * ray.z, ray.y, aPose.z * ray.z - aPose.w * ray.x);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`.replaceAll('uRail', rail.toFixed(1)),
    fragmentShader: `${common} ${SHADE}`,
  });
  const places = Array.from({ length: BEHIND + AHEAD + 1 }, (_, k) => k - BEHIND + (k >= BEHIND));
  const formation = [[coach(), places.slice(0, -1), 0], [engine(), places.slice(-1), 1]].map(([shape, slots, kind]) => {
    const geometry = new THREE.InstancedBufferGeometry().copy(shape);
    geometry.instanceCount = slots.length;
    const pose = new THREE.InstancedBufferAttribute(new Float32Array(slots.length * 4), 4), where = new THREE.InstancedBufferAttribute(new Float32Array(slots.length * 2), 2);
    geometry.setAttribute('aPose', pose).setAttribute('aWhere', where);
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.layers.enable(mirrored);
    group.add(mesh);
    return { slots, pose, where, kind };
  });
  const plume = smoke({ surface, common, outside, line, rail });
  group.add(plume.mesh);

  const toWagon = (x, z) => {
    const { x: hx, y: hz, z: cos, w: sin } = outside.uHere.value;
    return [wagon[0] + cos * (x - hx) + sin * (z - hz), wagon[1] + cos * (z - hz) - sin * (x - hx)];
  };
  return {
    group,
    follow(along) {
      for (const { slots, pose, where, kind } of formation) {
        slots.forEach((slot, k) => {
          const middle = line.onward(along, slot * PITCH);
          const [rear, front] = [-BOGIE, BOGIE].map((reach) => line.onward(middle, reach)).map((x) => toWagon(x, line.offset(x)));
          const angle = Math.atan2(front[1] - rear[1], front[0] - rear[0]);
          pose.setXYZW(k, (front[0] + rear[0]) / 2, (front[1] + rear[1]) / 2, Math.cos(angle), Math.sin(angle));
          where.setXY(k, middle, kind);
        });
        pose.needsUpdate = where.needsUpdate = true;
      }
      plume.follow(line.onward(along, PITCH * (AHEAD + 1) + CHIMNEY), toWagon);
    },
  };
}
