import * as THREE from 'three';
import { Dragon } from './dragon.js';
import { hangFrom } from './geometry.js';
import { candleFlames } from './candles.js';
import { NOISE } from './glsl.js';
import { heights, twilight } from './heights.js';
import { steam } from './kitchen.js';
import { ROOMS, WALL_BACK } from './layout.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const { clamp, lerp, smoothstep, smootherstep } = THREE.MathUtils;
const CENTRE = 4.55;
const DECK = 3;
const STAIR = { top: 260, foot: 327 };
const LANES = { stair: [3.42, 4.0], gallery: [3.42, 3.7], room: [0, 4.0], shelved: [0, 3.7], beside: [0, 2.86] };
const BOOKS = 11;
const SPARKS = 420;
const WISPS = 9;
const LEATHERS = ['#6b231d', '#23402f', '#22335a', '#4a2a55', '#7c5a30', '#1f4a50'];

const glowing = (options) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, ...options });

/** Marsh lights that wandered in and never left. */
function wisps(centre) {
  const seeds = Float32Array.from({ length: WISPS * 3 }, (_, k) => (k * 0.618034 * 7.1) % 1);
  const points = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(seeds, 3)), glowing({
    uniforms: { uTime: { value: 0 }, uCentre: { value: centre } },
    vertexShader: /* glsl */ `
      uniform float uTime; uniform vec3 uCentre; varying float vPulse, vSeed;
      void main() {
        vSeed = position.x; float t = uTime * (0.05 + 0.04 * position.y) + position.z * 40.0;
        float reach = 1.1 + 1.7 * (0.5 + 0.5 * sin(t * 1.7 + position.x * 9.0));
        vec3 at = uCentre + vec3(cos(t) * reach, 1.5 + 3.6 * position.x + 0.45 * sin(t * 3.1), sin(t) * reach);
        vPulse = 0.55 + 0.45 * sin(uTime * (0.7 + position.y) + position.x * 30.0);
        vec4 view = viewMatrix * vec4(at, 1.0);
        gl_Position = projectionMatrix * view;
        gl_PointSize = min(430.0 / -view.z, 420.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vPulse, vSeed;
      void main() {
        float r = length(gl_PointCoord * 2.0 - 1.0);
        vec3 tint = mix(vec3(0.25, 0.85, 1.0), vec3(0.35, 1.0, 0.55), step(0.5, vSeed));
        gl_FragColor = vec4((tint * (0.10 * exp(-r * r * 6.0) + 0.55 * exp(-r * 17.0)) + 1.6 * exp(-r * r * 900.0)) * vPulse * smoothstep(1.0, 0.7, r), 1.0);
      }`,
  }));
  points.frustumCulled = false;
  points.renderOrder = 7;
  return points;
}

/** Gold dust shed by whatever flies past. */
class Sparks {
  constructor() {
    const geometry = new THREE.BufferGeometry();
    this.position = new THREE.BufferAttribute(new Float32Array(SPARKS * 3), 3);
    this.born = new THREE.BufferAttribute(new Float32Array(SPARKS).fill(-99), 1);
    geometry.setAttribute('position', this.position).setAttribute('aBorn', this.born);
    geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: SPARKS }, Math.random), 1));
    this.points = new THREE.Points(geometry, glowing({
      uniforms: { uTime: { value: 0 }, uSize: { value: 900 } },
      vertexShader: /* glsl */ `
        attribute float aBorn, aSeed; uniform float uTime, uSize; varying float vLeft, vSeed;
        void main() {
          float age = uTime - aBorn; vLeft = clamp(1.0 - age / (1.3 + aSeed * 1.4), 0.0, 1.0); vSeed = aSeed;
          vec3 at = position + vec3(sin(aSeed * 60.0 + age * 1.7) * 0.05, -0.10 * age * age * (0.4 + aSeed), cos(aSeed * 90.0 + age * 1.3) * 0.05) * step(0.0, age);
          vec4 view = viewMatrix * vec4(at, 1.0);
          gl_Position = projectionMatrix * view;
          gl_PointSize = vLeft > 0.0 && age >= 0.0 ? uSize * (0.008 + 0.012 * aSeed) / -view.z : 0.0;
        }`,
      fragmentShader: /* glsl */ `
        varying float vLeft, vSeed; uniform float uTime;
        void main() {
          vec2 p = gl_PointCoord * 2.0 - 1.0;
          float star = exp(-dot(p, p) * 9.0) + 0.5 * exp(-abs(p.x) * 20.0 - abs(p.y) * 3.5) + 0.5 * exp(-abs(p.y) * 20.0 - abs(p.x) * 3.5);
          gl_FragColor = vec4(vec3(1.0, 0.66, 0.24) * star * vLeft * (0.6 + 0.6 * sin(uTime * 14.0 + vSeed * 80.0)) * 2.2 * smoothstep(1.0, 0.7, length(p)), 1.0);
        }`,
    }));
    this.points.frustumCulled = false;
    this.points.renderOrder = 7;
    this.next = 0;
  }

  shed(at, time, spread = 0.09) {
    this.position.setXYZ(this.next, ...[at.x, at.y, at.z].map((c) => c + (Math.random() - 0.5) * 2 * spread));
    this.born.setX(this.next, time);
    this.next = (this.next + 1) % SPARKS;
    this.position.needsUpdate = this.born.needsUpdate = true;
  }

  update(time) {
    this.points.material.uniforms.uTime.value = time;
  }
}

/** A book whose covers beat like wings, hinged along its spine. */
function volume(k) {
  const thick = 0.034, tall = 0.235 + 0.012 * (k % 3), deep = 0.17;
  const leather = new THREE.Color(LEATHERS[k % LEATHERS.length]);
  const material = (paint, gilt) => new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uPaint: { value: paint }, uGilt: { value: gilt }, uSize: { value: new THREE.Vector2(deep, tall) } },
    vertexShader: 'varying vec3 vNormal, vWorld; varying vec3 vLocal; void main() { vLocal = position; vNormal = mat3(modelMatrix) * normal; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      varying vec3 vNormal, vWorld, vLocal; uniform vec3 uPaint; uniform float uGilt; uniform vec2 uSize; ${NOISE}
      void main() {
        vec3 normal = normalize(vNormal), view = normalize(cameraPosition - vWorld);
        if (dot(normal, view) < 0.0) normal = -normal;
        vec2 edge = min(vec2(vLocal.z, vLocal.y), uSize - vec2(vLocal.z, vLocal.y));
        float rim = min(edge.x, edge.y), tooling = uGilt * smoothstep(0.0022, 0.0012, abs(rim - 0.014));
        vec2 middle = vec2(vLocal.z, vLocal.y) - uSize * 0.5;
        tooling = max(tooling, uGilt * smoothstep(0.0022, 0.0012, abs(length(middle) - 0.036 - 0.008 * cos(8.0 * atan(middle.y, middle.x)))));
        vec3 paint = mix(uPaint * (0.6 + 0.8 * noise3(vLocal * 70.0)), vec3(0.85, 0.55, 0.18), tooling);
        if (uGilt < 0.5) paint *= 0.72 + 0.28 * sin(vLocal.x * 2600.0);
        vec3 light = vec3(0.36, 0.23, 0.13) + vec3(0.55, 0.36, 0.2) * max(normal.y, 0.0) + vec3(0.13, 0.08, 0.2) * max(-normal.x, 0.0);
        gl_FragColor = vec4(paint * light + vec3(0.7, 0.45, 0.2) * tooling * pow(max(dot(reflect(-view, normal), vec3(0.0, 1.0, 0.0)), 0.0), 3.0), 1.0);
      }`,
  });
  const book = new THREE.Group(), cover = material(leather, 1), page = material(new THREE.Color(0.72, 0.6, 0.42), 0);
  const slab = (wide, high, long, x, y, z, stuff) => new THREE.Mesh(new THREE.BoxGeometry(wide, high, long).translate(x, y, z), stuff);
  const wings = [-1, 1].map((side) => {
    const half = new THREE.Group();
    half.position.x = (side * thick) / 2;
    half.add(slab(0.003, tall, deep, 0, tall / 2, deep / 2, cover), slab(thick * 0.42, tall - 0.012, deep - 0.01, -side * thick * 0.25, tall / 2, deep / 2 - 0.002, page));
    book.add(half);
    return { half, side };
  });
  const back = new THREE.Mesh(new THREE.CylinderGeometry(thick / 2, thick / 2, tall, 12, 1, true, Math.PI / 2, Math.PI).translate(0, tall / 2, 0), material(leather, 1));
  book.add(back);
  book.userData = { tall, flap: (angle) => wings.forEach(({ half, side }) => (half.rotation.y = side * angle)) };
  return book;
}

/** Books that will not stay where they are put: they slip out, cross the room and shelve themselves somewhere else. */
class Library {
  constructor(slots, sparks, onFlutter) {
    this.slots = slots.map(([x, y, z, cx, , cz]) => {
      const out = V(cx - x, 0, cz - z).normalize();
      return { at: V(x, y, z), out, taken: null };
    });
    Object.assign(this, { sparks, onFlutter, last: null, rest: 1 });
    this.group = new THREE.Group();
    this.books = Array.from({ length: Math.min(BOOKS, this.slots.length - 4) }, (_, k) => {
      const book = volume(k);
      this.group.add(book);
      this.slots[k].taken = book;
      this.settle(book, this.slots[k]);
      return Object.assign(book, { slot: this.slots[k], flight: null });
    });
  }

  settle(book, slot) {
    book.position.copy(slot.at);
    book.quaternion.setFromUnitVectors(V(0, 0, -1), slot.out);
    book.userData.flap(0);
  }

  launch(book) {
    const free = this.slots.filter((slot) => !slot.taken && slot.at.distanceTo(book.position) > 2);
    if (!free.length) return;
    const goal = free[Math.floor(Math.random() * free.length)], start = book.slot;
    start.taken = null;
    goal.taken = book;
    const leave = start.at.clone().addScaledVector(start.out, 0.5), arrive = goal.at.clone().addScaledVector(goal.out, 0.5);
    const centre = start.at.clone().add(goal.at).multiplyScalar(0.5);
    const high = 2.45 + Math.random() * 1.3;
    const path = new THREE.CatmullRomCurve3([
      leave, leave.clone().addScaledVector(start.out, 0.8).setY(lerp(leave.y, high, 0.5)),
      centre.lerp(start.at.clone().addScaledVector(start.out, 3.6), 0.6).setY(high + 0.25 * Math.sin(Math.random() * 9)),
      arrive.clone().addScaledVector(goal.out, 0.9).setY(lerp(arrive.y, high, 0.5)), arrive,
    ]);
    book.flight = { path, goal, start, age: 0, length: 5 + path.getLength() * 0.55, phase: Math.random() * 6 };
  }

  update(time) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.rest -= delta;
    if (this.rest < 0) {
      const waiting = this.books.filter((book) => !book.flight);
      if (this.books.length - waiting.length < 4 && waiting.length) this.launch(waiting[Math.floor(Math.random() * waiting.length)]);
      this.rest = 1.2 + Math.random() * 2.6;
    }
    const upright = new THREE.Quaternion(), aloft = new THREE.Quaternion(), basis = new THREE.Matrix4();
    for (const book of this.books) {
      const { flight } = book;
      if (!flight) continue;
      flight.age += delta;
      const { path, goal, start, length, age } = flight, out = 1.1;
      const t = clamp((age - out) / (length - 2 * out), 0, 1), glide = smootherstep(t, 0, 1);
      const free = smoothstep(age, 0.7, out + 0.9) * smoothstep(length - age, 0.7, out + 0.9);
      if (age < out) book.position.lerpVectors(start.at, path.points[0], smoothstep(age, 0, out));
      else if (age > length - out) book.position.lerpVectors(path.points.at(-1), goal.at, smoothstep(age, length - out, length));
      else book.position.copy(path.getPointAt(glide));
      const beat = Math.sin(age * 9 + flight.phase);
      book.position.y += free * 0.05 * beat;
      const shelf = age < length / 2 ? start : goal;
      upright.setFromUnitVectors(V(0, 0, -1), shelf.out);
      const ahead = path.getTangentAt(clamp(glide, 0.001, 0.999)), side = V(0, 1, 0).cross(ahead).normalize();
      basis.makeBasis(side, ahead, side.clone().cross(ahead)).multiply(new THREE.Matrix4().makeRotationX(0.12));
      aloft.setFromRotationMatrix(basis);
      book.quaternion.slerpQuaternions(upright, aloft, free);
      book.userData.flap(free * (1.02 + 0.5 * beat));
      if (free > 0.5 && Math.random() < delta * 26) this.sparks.shed(book.position, time);
      if (free > 0.4 && Math.floor((age * 9 + flight.phase) / (2 * Math.PI)) !== Math.floor(((age - delta) * 9 + flight.phase) / (2 * Math.PI))) this.onFlutter(book.position);
      if (age >= length) {
        book.flight = null;
        book.slot = goal;
        this.settle(book, goal);
      }
    }
  }
}

function brew(at) {
  const material = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexShader: 'varying vec2 vAt; varying vec3 vWorld; void main() { vAt = position.xz; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      varying vec2 vAt; varying vec3 vWorld; uniform float uTime; ${NOISE}
      float swell(vec2 p) {
        float high = 0.30 * fbm(vec3(p * 9.0, uTime * 0.35), 4);
        for (int k = 0; k < 9; k++) {
          float seed = float(k) * 1.37, age = fract(uTime * (0.42 + 0.21 * fract(seed * 7.7)) + seed), turn = floor(uTime * (0.42 + 0.21 * fract(seed * 7.7)) + seed);
          vec2 spot = 0.25 * (vec2(hash31(vec3(turn, seed, 1.0)), hash31(vec3(turn, seed, 5.0))) * 2.0 - 1.0);
          float size = (0.018 + 0.036 * fract(seed * 3.1)) * smoothstep(0.0, 0.7, age), gap = length(p - spot);
          high += (sqrt(max(size * size - gap * gap, 0.0)) * 9.0) * smoothstep(1.0, 0.94, age) + 0.06 * exp(-pow((gap - (age - 0.94) * 1.6) * 60.0, 2.0)) * step(0.94, age);
        }
        return high;
      }
      void main() {
        vec2 q = vAt;
        float a = 1.4 * length(q) - uTime * 0.35;
        q = mat2(cos(a), -sin(a), sin(a), cos(a)) * q;
        float here = swell(q);
        vec2 slope = vec2(swell(q + vec2(0.003, 0.0)) - here, swell(q + vec2(0.0, 0.003)) - here) / 0.003;
        vec3 normal = normalize(vec3(-slope.x * 0.16, 1.0, -slope.y * 0.16)), view = normalize(cameraPosition - vWorld);
        float swirl = fbm(vec3(q * 14.0, uTime * 0.15), 4);
        vec3 colour = mix(vec3(0.01, 0.16, 0.06), vec3(0.10, 0.85, 0.25), smoothstep(0.3, 0.7, swirl) * 0.7 + here * 0.5);
        colour += vec3(0.75, 1.0, 0.45) * smoothstep(0.55, 0.75, swirl) * 0.5;
        colour += vec3(1.0, 0.85, 0.6) * pow(max(dot(reflect(-view, normal), normalize(vec3(0.3, 0.9, 0.2))), 0.0), 40.0) * 0.9;
        gl_FragColor = vec4(colour * 0.85, 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(0.334, 48).rotateX(-Math.PI / 2), material);
  mesh.position.copy(at);
  return mesh;
}

const BOTTLED = 'varying vec3 vNormal, vWorld; void main() { vNormal = mat3(modelMatrix) * normal; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }';
const potions = { uTime: { value: 0 } };

/** Liquid that glows from inside, with cloudy threads turning in it. */
function potion(tint) {
  return new THREE.ShaderMaterial({
    uniforms: { ...potions, uTint: { value: tint } },
    vertexShader: BOTTLED,
    fragmentShader: /* glsl */ `
      varying vec3 vNormal, vWorld; uniform float uTime; uniform vec3 uTint; ${NOISE}
      void main() {
        vec3 normal = normalize(vNormal), ray = normalize(vWorld - cameraPosition);
        float facing = abs(dot(normal, ray));
        vec3 p = vWorld * 30.0 + ray * 1.4;
        p.y -= uTime * 0.16;
        float cloud = fbm(p + 1.6 * fbm(p * 0.7 + uTime * 0.07, 3), 4), fizz = pow(noise3(vec3(vWorld.x * 190.0, vWorld.y * 190.0 - uTime * 2.6, vWorld.z * 190.0)), 14.0);
        vec3 colour = uTint * (0.07 + 0.95 * smoothstep(0.32, 0.78, cloud) * facing + 0.25 * facing * facing);
        colour += mix(uTint, vec3(1.0), 0.45) * (fizz * 1.6 + smoothstep(0.7, 0.9, normal.y) * 0.22);
        colour += vec3(1.0, 0.75, 0.45) * pow(max(dot(reflect(ray, normal), normalize(vec3(0.35, 0.75, 0.3))), 0.0), 60.0) * 0.8;
        gl_FragColor = vec4(colour * 0.75, 1.0);
      }`,
  });
}

const flaskGlass = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  vertexShader: BOTTLED,
  fragmentShader: /* glsl */ `
    varying vec3 vNormal, vWorld;
    void main() {
      vec3 normal = normalize(vNormal), ray = normalize(vWorld - cameraPosition), bounce = reflect(ray, normal);
      float rim = pow(1.0 - abs(dot(normal, ray)), 2.6);
      float candle = pow(max(dot(bounce, normalize(vec3(0.35, 0.8, 0.3))), 0.0), 90.0) + 0.5 * pow(max(dot(bounce, normalize(vec3(-0.5, 0.4, -0.7))), 0.0), 120.0);
      gl_FragColor = vec4(mix(vec3(0.42, 0.33, 0.24), vec3(1.0, 0.82, 0.55) * 2.0, clamp(candle, 0.0, 1.0)), clamp(rim * 0.62 + candle, 0.03, 1.0));
    }`,
});

/** Cold green flames licking up around the cauldron's belly. */
function witchfire(at) {
  const group = new THREE.Group(), uniforms = { uTime: { value: 0 } };
  for (let k = 0; k < 7; k++) {
    const a = (k / 7) * Math.PI * 2 + 0.3, reach = k ? 0.23 : 0;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.46).translate(0, 0.23, 0), glowing({
      side: THREE.DoubleSide,
      uniforms: { ...uniforms, uSeed: { value: k * 5.3 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; vec3 base = modelMatrix[3].xyz; vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - base)); gl_Position = projectionMatrix * viewMatrix * vec4(base + side * position.x + vec3(0.0, position.y, 0.0), 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; uniform float uTime, uSeed; ${NOISE}
        void main() {
          float up = vUv.y, lick = fbm(vec3(vUv.x * 3.4, up * 2.3 - uTime * 1.7, uSeed + uTime * 0.4), 4);
          float x = (vUv.x - 0.5) * 2.0 + (lick - 0.45) * up * 1.4;
          float body = smoothstep(0.75 * pow(1.0 - up, 0.65), 0.0, abs(x)) * smoothstep(0.0, 0.08, up) * smoothstep(0.25, 0.6, lick + 0.42 * (1.0 - up));
          gl_FragColor = vec4(mix(vec3(0.02, 0.55, 0.25), vec3(0.45, 1.0, 0.45), body * (1.0 - up)) * body * 1.25, 1.0);
        }`,
    }));
    mesh.position.set(at.x + Math.cos(a) * reach, 0.04, at.z + Math.sin(a) * reach);
    mesh.renderOrder = 6;
    group.add(mesh);
  }
  return { group, uniforms };
}

function crystalBall(at) {
  const material = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uNear: { value: 0 } },
    vertexShader: 'varying vec3 vLocal, vWorld; void main() { vLocal = position; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      varying vec3 vLocal, vWorld; uniform float uTime, uNear; ${NOISE}
      void main() {
        vec3 normal = normalize(vLocal), ray = normalize(vWorld - cameraPosition), p = normal;
        vec3 bent = refract(ray, normal, 0.72);
        vec3 sum = vec3(0.0);
        for (int k = 0; k < 14; k++) {
          p += bent * 0.12;
          float r = length(p);
          if (r > 1.0) break;
          float a = uTime * 0.35 + 2.6 * r + p.y * 1.4;
          vec3 q = vec3(cos(a) * p.x - sin(a) * p.z, p.y, sin(a) * p.x + cos(a) * p.z);
          float mist = smoothstep(0.42, 0.75, fbm(q * 2.1 + vec3(0.0, uTime * 0.12, 0.0), 4));
          float spark = pow(noise3(q * 9.0 + uTime * 0.2), 30.0) * 22.0;
          sum += mix(vec3(0.10, 0.18, 0.95), vec3(0.85, 0.25, 0.95), noise3(q * 1.6 + 7.0)) * (mist * 0.34 + spark) * (1.0 - r * 0.6);
          sum += vec3(0.6, 0.85, 1.0) * exp(-r * r * 26.0) * (0.35 + 0.5 * uNear);
        }
        float rim = pow(1.0 - max(dot(-ray, normal), 0.0), 3.0);
        vec3 bounce = reflect(ray, normal);
        vec3 room = mix(vec3(0.05, 0.03, 0.02), vec3(0.55, 0.32, 0.14), smoothstep(-0.2, 0.9, bounce.y)) + vec3(0.5, 0.32, 0.75) * smoothstep(0.75, 0.95, -bounce.x);
        float glint = pow(max(dot(bounce, normalize(vec3(0.3, 0.85, 0.25))), 0.0), 220.0) * 5.0;
        gl_FragColor = vec4(sum * (0.34 + 0.4 * uNear) + room * (0.05 + 0.8 * rim) + glint, 1.0);
      }`,
  });
  const ball = new THREE.Mesh(new THREE.SphereGeometry(0.125, 48, 32), material);
  ball.position.copy(at);
  return ball;
}

/** The circle cut into the floor. It wakes when somebody stands in it. */
function runes(at, sheet) {
  const material = glowing({
    uniforms: { uTime: { value: 0 }, uAwake: { value: 0 }, uSheet: { value: sheet } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform float uTime, uAwake; uniform sampler2D uSheet;
      vec3 drawn(float turn) { float c = cos(turn), s = sin(turn); return texture2D(uSheet, mat2(c, -s, s, c) * vUv * 0.5 + 0.5).rgb; }
      void main() {
        float r = length(vUv), a = atan(vUv.y, vUv.x);
        if (r > 1.0) discard;
        float wave = 0.55 + 0.45 * sin(uTime * 1.3 - r * 7.0), chase = pow(0.5 + 0.5 * cos(a * 2.0 - uTime * 0.9), 4.0);
        float line = drawn(0.0).r, rune = drawn(-uTime * 0.07).g, star = drawn(uTime * 0.11).b;
        vec3 calm = vec3(0.10, 0.30, 0.95), awake = vec3(0.45, 0.72, 1.0);
        vec3 colour = mix(calm, awake, uAwake) * (line * (0.35 + 0.5 * wave) + rune * (0.35 + 1.3 * chase) + star * (0.22 + 0.45 * wave));
        colour += vec3(0.05, 0.14, 0.42) * exp(-pow((r - 0.86) * 7.0, 2.0)) * 0.24;
        gl_FragColor = vec4(colour * (0.55 + 2.0 * uAwake), 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(1.12, 72).rotateX(-Math.PI / 2), material);
  mesh.position.set(at.x, 0.006, at.z);
  mesh.renderOrder = 2;
  return mesh;
}

/** A goose feather left standing in the ink. */
function feather(at) {
  const outline = new THREE.Shape();
  outline.moveTo(0, 0.05);
  for (let k = 0; k <= 16; k++) outline.lineTo(0.026 * Math.sin((Math.PI * k) / 16) ** 0.6 * (1 - 0.3 * (k / 16)), 0.05 + 0.24 * (k / 16));
  for (let k = 16; k >= 0; k--) outline.lineTo(-0.017 * Math.sin((Math.PI * k) / 16) ** 0.6 * (1 + (k % 5 === 0 ? -0.35 : 0)), 0.05 + 0.24 * (k / 16));
  const vane = new THREE.ShapeGeometry(outline, 4), p = vane.attributes.position;
  for (let k = 0; k < p.count; k++) p.setZ(k, 1.1 * (p.getY(k) - 0.02) ** 2 + 2.5 * p.getX(k) ** 2);
  vane.computeVertexNormals();
  const paint = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    vertexShader: 'varying vec3 vLocal, vNormal; void main() { vLocal = position; vNormal = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec3 vLocal, vNormal; void main() { float barb = 0.8 + 0.2 * sin((vLocal.y - abs(vLocal.x) * 1.2) * 1400.0); float light = 0.45 + 0.35 * abs(normalize(vNormal).y); vec3 tone = mix(vec3(0.62, 0.55, 0.45), vec3(0.16, 0.12, 0.09), smoothstep(0.12, 0.29, vLocal.y)); gl_FragColor = vec4(tone * barb * light * vec3(1.0, 0.78, 0.55), 1.0); }',
  });
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0009, 0.0024, 0.28, 8).translate(0, 0.14, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.42, 0.33, 0.2) }));
  const pen = new THREE.Group().add(new THREE.Mesh(vane, paint), shaft);
  pen.position.copy(at);
  pen.rotation.set(0.2, 0.9, -0.3);
  return pen;
}

/** Dust in the candlelight, and a glow about the staff. */
function motes(centre) {
  const count = 260, spots = Float32Array.from({ length: count * 3 }, (_, k) => (k % 3 === 1 ? Math.random() * 6 : (Math.random() - 0.5) * 7.4));
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(spots, 3));
  const points = new THREE.Points(geometry, glowing({
    uniforms: { uTime: { value: 0 } },
    vertexShader: 'uniform float uTime; varying float vGlow; void main() { float s = dot(position, vec3(12.3, 7.7, 3.1)); vec3 p = position + 0.22 * vec3(sin(uTime * 0.11 + s), sin(uTime * 0.17 + s * 1.7), cos(uTime * 0.13 + s * 2.3)); vGlow = 0.35 + 0.65 * pow(0.5 + 0.5 * sin(uTime * 0.7 + s * 5.0), 3.0); vec4 view = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * view; gl_PointSize = clamp(5.5 / -view.z, 1.0, 7.0); }',
    fragmentShader: 'varying float vGlow; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; gl_FragColor = vec4(vec3(1.0, 0.68, 0.36) * exp(-dot(p, p) * 3.0) * vGlow * 0.32, 1.0); }',
  }));
  points.position.copy(centre);
  points.frustumCulled = false;
  points.renderOrder = 8;
  return points;
}

function halo(at, size, colour) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(size, size), glowing({
    uniforms: { uTime: { value: 0 }, uColour: { value: new THREE.Color(...colour) } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; vec4 view = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); view.xy += position.xy; gl_Position = projectionMatrix * view; }',
    fragmentShader: 'varying vec2 vUv; uniform float uTime; uniform vec3 uColour; void main() { float r = length(vUv); gl_FragColor = vec4(uColour * (exp(-r * r * 9.0) * 0.35 + exp(-r * 26.0) * 0.5) * (0.8 + 0.2 * sin(uTime * 1.7)) * smoothstep(1.0, 0.8, r), 1.0); }',
  }));
  mesh.position.copy(at);
  mesh.renderOrder = 8;
  return mesh;
}

/** A wizard's study at the top of a tower, with nobody in and everything busy. */
export class Wizard {
  constructor({ house, dragon, land, facts, circle, interior, sounds }) {
    this.group = new THREE.Group();
    this.interior = interior;
    this.gains = { lamps: interior.uniforms.uLamps.value, window: interior.uniforms.uWindow.value };
    this.level = 'floor';
    this.centre = V(...facts.centre);
    const window = V(this.centre.x - 4.4, 2.6, this.centre.z);
    this.dragon = new Dragon({ rig: dragon, window, light: twilight, onBeat: (near) => sounds.wingbeat(near), onRoar: () => sounds.dragonRoar() });
    this.sparks = new Sparks();
    this.wisps = wisps(this.centre);
    this.library = new Library(facts.slots, this.sparks, (at) => sounds.flutter(clamp(1.4 - at.distanceTo(this.eye ?? at) / 5, 0.1, 1)));
    this.pot = V(...facts.pot);
    this.brew = brew(this.pot);
    this.fire = witchfire(this.pot);
    this.vapour = steam(this.pot.clone().add(V(0, 0.02, 0)), 0.5, new THREE.Color(0.2, 0.62, 0.32));
    this.ball = crystalBall(V(...facts.orb));
    this.circle = runes(this.centre, circle);
    this.flames = candleFlames(facts.flames);
    this.dust = motes(this.centre);
    this.glows = [halo(V(...facts.staff), 0.7, [0.1, 0.6, 1.0]), halo(V(...facts.hub), 1.5, [1.0, 0.5, 0.16])];
    this.heights = heights(window, land);
    this.group.add(this.heights, this.dragon.group, this.wisps, this.library.group, feather(V(...facts.ink)), this.brew, this.fire.group, this.vapour, this.ball, this.circle, this.flames, this.dust, ...this.glows, this.sparks.points);

    const hub = V(...facts.hub), turning = [], brews = new Map();
    house.traverse((node) => {
      const { name, emissive } = node.material ?? {};
      if (/^brew\d/.test(name)) node.material = brews.get(name) ?? brews.set(name, potion(emissive.clone())).get(name);
      if (/^glass_bottle/.test(name)) node.material = flaskGlass;
    });
    house.traverse((node) => /^orrery_(\d|ring\d)$/.test(node.name) && turning.push(node));
    this.orrery = turning.map((node) => ({ name: node.name.slice(7), pivot: hangFrom(node, hub) }));
  }

  /** Where somebody stands, as a distance from the middle and a bearing in degrees from the window. */
  bearing(x, z) {
    const u = -WALL_BACK - x - CENTRE, v = z - ROOMS.wizard.doorZ;
    return { r: Math.hypot(u, v), angle: (THREE.MathUtils.radToDeg(Math.atan2(v, u)) + 360) % 360, u, v };
  }

  get aloft() {
    return this.level !== 'floor';
  }

  floor(x, z) {
    if (this.level === 'gallery') return DECK;
    if (this.level === 'floor') return 0;
    return DECK * clamp((STAIR.foot - this.bearing(x, z).angle) / (STAIR.foot - STAIR.top), 0, 1);
  }

  enter() {
    this.level = 'floor';
  }

  /** Keeps feet on the stair, the gallery or the floor, whichever they are on, and passes them from one to the next. */
  confine(position) {
    let { r, angle, u, v } = this.bearing(position.x, position.z);
    if (this.level === 'floor') {
      if (u < 0.75 - CENTRE) {
        if (u < 0.5 - CENTRE || Math.abs(v) < 0.5) position.z = ROOMS.wizard.doorZ + clamp(v, -0.25, 0.25);
        return;
      }
      if (r > 3.3 && angle > STAIR.foot - 8 && angle < STAIR.foot) this.level = 'stair';
    } else if (this.level === 'stair') {
      if (angle > STAIR.foot + 0.5 || angle < 90) this.level = 'floor';
      else if (angle < STAIR.top) this.level = 'gallery';
    } else if (angle > STAIR.top && angle < 300) this.level = 'stair';

    let lane = LANES.room;
    if (this.level === 'stair') lane = LANES.stair;
    else if (this.level === 'gallery') {
      angle = angle > 300 ? 44 : Math.max(angle, 44);
      lane = angle < 68 ? LANES.stair : LANES.gallery;
    } else if (angle > 252 && angle < STAIR.foot - (r > 3.05 ? 5 : 0)) lane = LANES.beside;
    else if ((angle > 45 && angle < 167) || (angle > 193 && angle < 211)) lane = LANES.shelved;
    r = clamp(r, ...lane);
    const a = THREE.MathUtils.degToRad(angle);
    position.x = -WALL_BACK - CENTRE - r * Math.cos(a);
    position.z = ROOMS.wizard.doorZ + r * Math.sin(a);
  }

  update(time, eye) {
    this.eye = eye;
    const { dragon, interior, gains } = this;
    twilight.uTime.value = potions.uTime.value = time;
    dragon.update(time);
    this.library.update(time);
    this.sparks.update(time);
    for (const thing of [this.brew, this.vapour, this.ball, this.circle, this.flames, this.dust, this.wisps, ...this.glows]) thing.material.uniforms.uTime.value = time;
    this.fire.uniforms.uTime.value = time;
    this.ball.material.uniforms.uNear.value = smoothstep(2.4 - eye.distanceTo(this.ball.position), 0, 1.6);
    const awake = this.circle.material.uniforms.uAwake;
    awake.value = lerp(awake.value, this.level === 'floor' && Math.hypot(eye.x - this.centre.x, eye.z - this.centre.z) < 1.12 ? 1 : 0, 0.03);
    if (awake.value > 0.3 && Math.random() < awake.value * 0.35) {
      const a = Math.random() * 7, r = 1.1 * Math.sqrt(Math.random());
      this.sparks.shed(V(this.centre.x + r * Math.cos(a), 0.1 + Math.random() * 1.1, this.centre.z + r * Math.sin(a)), time);
    }
    for (const { name, pivot } of this.orrery) {
      if (name === 'ring0') pivot.rotation.set(0.5 * Math.sin(time * 0.11), time * 0.05, 0.42);
      else if (name === 'ring1') pivot.rotation.set(1.15 + 0.3 * Math.sin(time * 0.07), -time * 0.06, 0.3);
      else pivot.rotation.y = time * [0.62, 0.4, 0.25, 0.16, 0.1][name] + name * 1.9;
    }
    interior.uniforms.uLamps.value = gains.lamps * (1 + 0.02 * Math.sin(time * 6.1) + 0.02 * Math.sin(time * 9.7 + 1));
    interior.uniforms.uWindow.value = gains.window * (1 - 0.55 * dragon.nearness + 0.7 * dragon.fire);
  }
}
