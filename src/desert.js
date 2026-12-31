import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';
import { plainGeometry } from './geometry.js';

const { doorZ } = ROOMS.saloon;
const turn = (degrees) => (degrees * Math.PI) / 180;
const SUN = [14, 17].map(turn);
const { clamp } = THREE.MathUtils;
const STREET = -0.42;
/** Where the hotel's door stands in the saloon: at the back of the bedroom over the front of the bar. */
export const UPSTAIRS = 3.6, ORIGIN = [4.3, 1.55, UPSTAIRS];
const BACK = WALL_BACK - ORIGIN[0], MIDDLE = doorZ - ORIGIN[1];

/** Saloon and street are laid out in metres out from the saloon's back wall, to the left, and up from its floor. */
export const at = (u, v, z) => new THREE.Vector3(-BACK - u, z - UPSTAIRS, MIDDLE + v);
export const place = (x, z) => [-BACK - x, z - MIDDLE];

export const TO_SUN = [Math.cos(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1])];
const view = { uHeaven: { value: null }, uMesa: { value: null } };
export const afternoon = {
  uTime: { value: 0 },
  uGust: { value: 0.5 },
  uSunward: { value: new THREE.Vector3(-TO_SUN[0], TO_SUN[2], TO_SUN[1]) },
  uSunColour: { value: new THREE.Color(2.7, 1.95, 1.14) },
  uShade: { value: new THREE.Color(0.5, 0.5, 0.52) },
};

/** What lies past the end of the baked ground, by direction alone. */
const HORIZON = /* glsl */ `
uniform sampler2D uHeaven, uMesa;
vec3 decoded(vec3 coded) { vec3 c = pow(coded, vec3(2.2)); return c / max(1.0 - c, 0.02); }
vec3 heaven(vec3 ray) {
  float up = asin(clamp(ray.y, 0.0, 1.0)) / 1.5707963;
  return decoded(textureLod(uHeaven, vec2(0.5 - atan(ray.z, -ray.x) / 6.2831853, 1.0 - up), 0.0).rgb);
}
vec3 landscape(vec3 ray) {
  float azimuth = degrees(atan(ray.z, -ray.x)), up = degrees(asin(clamp(ray.y, -1.0, 1.0)));
  vec2 spot = vec2(0.5 - azimuth / 360.0, (24.0 - clamp(up, -5.95, 23.95)) / 30.0);
  vec4 land = textureLod(uMesa, spot, 0.0);
  return mix(heaven(ray), decoded(land.rgb), max(land.a, step(up, -0.6)) * smoothstep(23.8, 22.8, up));
}
`;

/** Carries the baked ground over into the painted distance. */
export const DISTANCE = {
  around: /^desertsand/,
  uniforms: view,
  code: `${HORIZON}
vec3 intoTheDistance(vec3 colour, vec3 where) {
  vec3 ray = where - cameraPosition; float far = length(ray);
  vec2 out_ = vec2(${(-BACK).toFixed(2)} - where.x, where.z - (${MIDDLE.toFixed(2)}));
  float edge = max(smoothstep(70.0, 215.0, max(out_.x, abs(out_.y))), smoothstep(-18.0, -52.0, out_.x));
  return mix(colour, landscape(ray / far), edge);
}`,
  apply: 'gl_FragColor.rgb = intoTheDistance(gl_FragColor.rgb, vWorld);',
};

const AFTERNOON = /* glsl */ `
uniform float uTime, uGust; uniform vec3 uSunward, uSunColour, uShade;
${NOISE}
`;
const surface = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...afternoon, ...options.uniforms } });

const smooth = (low, high, x) => { const t = clamp((x - low) / (high - low), 0, 1); return t * t * (3 - 2 * t); };
const wander = (u, v, scale, seed = 0) => {
  const a = u / scale + seed * 3.1, b = v / scale - seed * 1.7;
  return (Math.sin(a * 2.1 + 1.3 * Math.sin(b * 1.7)) + Math.sin(b * 2.6 + 1.1 * Math.sin(a * 1.9 + 2)) + 0.5 * Math.sin(a * 5.2 + b * 4.1)) / 2.5;
};
/** The same land as `ground` in saloon_plan.py, without the ruts. */
export const ground = (u, v) => {
  const away = smooth(14, 60, Math.max(Math.abs(v), u - 55, 6 - u));
  return STREET + 0.035 * wander(u, v, 3) + 0.9 * away * wander(u, v, 34, 1) + 0.3 * away * wander(u, v, 11, 2);
};

function distance() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: view,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 vRay; ${HORIZON} void main() { gl_FragColor = vec4(landscape(normalize(vRay)), 1.0); }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

const leaf = (map) => surface({
  side: THREE.DoubleSide,
  alphaToCoverage: true,
  uniforms: { uMap: { value: map } },
  vertexShader: /* glsl */ `
    attribute float aSun; varying vec2 vUv; varying vec3 vFacing; varying vec2 vHeld; ${AFTERNOON}
    void main() {
      vec4 world = instanceMatrix * vec4(position, 1.0);
      float phase = dot(instanceMatrix[3].xz, vec2(0.31, 0.23));
      world.xz += vec2(0.25, -1.0) * position.y * position.y * (0.05 * uGust * sin(uTime * 2.3 + phase + position.x * 3.0) + 0.05 * uGust);
      vUv = uv; vFacing = normalize(mat3(instanceMatrix) * normal);
      vHeld = vec2(aSun, position.y);
      gl_Position = projectionMatrix * viewMatrix * world;
    }`,
  fragmentShader: /* glsl */ `
    varying vec2 vUv; varying vec3 vFacing; varying vec2 vHeld; uniform sampler2D uMap; ${AFTERNOON}
    void main() {
      vec4 painted = texture2D(uMap, vUv);
      float cover = clamp((painted.a - 0.45) / max(fwidth(painted.a), 0.05) + 0.5, 0.0, 1.0);
      if (cover < 0.25) discard;
      float tone = clamp(dot(painted.rgb, vec3(0.3, 0.6, 0.1)) * 7.0, 0.3, 1.5);
      vec3 paint = mix(vec3(0.25, 0.255, 0.165), vec3(0.30, 0.25, 0.15), smoothstep(0.9, 1.4, tone)) * tone;
      float toward = dot(normalize(vFacing), uSunward), deep = smoothstep(0.0, 0.38, vHeld.y);
      vec3 light = uSunColour * vHeld.x * (0.18 + 0.55 * abs(toward)) * mix(0.35, 1.0, deep) + uShade * mix(0.45, 1.05, deep);
      gl_FragColor = vec4(paint * light, cover);
    }`,
});

/** Soft shade stretched away from the sun. Rows are [u, v, z, radius, darkness]. */
function shades(rows) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)).setIndex([0, 2, 1, 0, 3, 2]);
  const data = new Float32Array(rows.length * 5);
  const set = (k, [u, v, z, radius, dark]) => { const p = at(u, v, z); data.set([p.x, p.y, p.z, radius, dark], k * 5); };
  rows.forEach((row, k) => set(k, row));
  const buffer = new THREE.InstancedInterleavedBuffer(data, 5);
  geometry.setAttribute('aSpot', new THREE.InterleavedBufferAttribute(buffer, 3, 0)).setAttribute('aShape', new THREE.InterleavedBufferAttribute(buffer, 2, 3));
  geometry.instanceCount = rows.length;
  const mesh = new THREE.Mesh(geometry, surface({
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8,
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; attribute vec2 aShape; varying vec2 vUv; varying float vDark; ${AFTERNOON}
      void main() {
        vec2 away = -normalize(uSunward.xz), side = vec2(-away.y, away.x);
        vUv = position.xz; vDark = aShape.y;
        vec2 flat_ = away * (position.x * 2.1 + 1.45) * aShape.x + side * position.z * aShape.x * 1.15;
        gl_Position = projectionMatrix * viewMatrix * vec4(aSpot + vec3(flat_.x, 0.025, flat_.y), 1.0);
      }`,
    fragmentShader: 'varying vec2 vUv; varying float vDark; void main() { float body = smoothstep(1.0, 0.25, length(vUv)) * smoothstep(1.0, -0.6, vUv.x); gl_FragColor = vec4(vec3(0.05, 0.03, 0.03), body * vDark); }',
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  mesh.userData.move = (k, row) => (set(k, row), (buffer.needsUpdate = true));
  return mesh;
}

function sagebrush(model, rows) {
  const frame = new THREE.Object3D(), group = new THREE.Group();
  [0, 1, 2].forEach((kind) => {
    const mine = rows.filter((row) => row[5] === kind);
    const parts = [];
    model.getObjectByName(`scrub_${kind}`).traverse((node) => node.isMesh && parts.push(node));
    const sun = new THREE.InstancedBufferAttribute(Float32Array.from(mine, (row) => row[6]), 1);
    const bushes = parts.map((mesh) => new THREE.InstancedMesh(plainGeometry(mesh).setAttribute('aSun', sun), leaf(mesh.material.map), mine.length));
    mine.forEach(([u, v, z, size, angle], k) => {
      frame.position.copy(at(u, v, z));
      frame.rotation.set(0, angle, 0);
      frame.scale.set(size * 1.15, size * (0.75 + 0.2 * Math.sin(angle * 5)), size * 1.15);
      frame.updateMatrix();
      for (const part of bushes) part.setMatrixAt(k, frame.matrix);
    });
    for (const part of bushes) part.frustumCulled = false;
    group.add(...bushes);
  });
  group.add(shades(rows.map(([u, v, z, size, , , sun]) => [u, v, z + 0.03, size * 0.33, 0.25 + 0.4 * sun])));
  return group;
}

/** Ways across the street that miss everything standing in it, as [u, v] corners. */
const TRAILS = [
  [[22.6, 46], [23.4, 20], [23.45, 8], [24.4, 3.5], [27.6, -2.5], [29.55, -8], [29.6, -20], [31, -46]],
  [[39, 50], [40.3, 22], [40.3, 9], [42.5, 3], [46.4, -1.5], [46.1, -9], [46, -22], [48, -50]],
  [[70, 64], [73, 25], [70.5, 0], [75, -28], [72, -64]],
].map((corners) => new THREE.CatmullRomCurve3(corners.map(([u, v]) => new THREE.Vector3(u, 0, v)), false, 'centripetal'));

class Tumbleweeds {
  constructor(node) {
    const mesh = node.isMesh ? node : node.children[0];
    node.visible = false;
    const geometry = plainGeometry(mesh).clone();
    geometry.computeBoundingBox();
    const middle = geometry.boundingBox.getCenter(new THREE.Vector3());
    geometry.translate(-middle.x, -middle.y, -middle.z);
    this.radius = 0.32;
    const material = surface({
      side: THREE.DoubleSide,
      vertexShader: 'varying vec3 vFacing, vLocal; void main() { vFacing = mat3(modelMatrix) * normal; vLocal = mat3(modelMatrix) * position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec3 vFacing, vLocal; ${AFTERNOON}
        void main() {
          vec3 normal = normalize(vFacing); float outer = smoothstep(0.05, 0.33, length(vLocal)), sunny = 0.5 + 0.5 * dot(normalize(vLocal), uSunward);
          vec3 light = uSunColour * (0.2 + 0.8 * max(dot(normal, uSunward), 0.0)) * mix(0.35, 1.0, sunny) + uShade;
          gl_FragColor = vec4(vec3(0.36, 0.235, 0.115) * light * mix(0.55, 1.1, outer), 1.0);
        }`,
    });
    this.group = new THREE.Group();
    this.shade = shades(TRAILS.map(() => [0, 0, 0, 0, 0]));
    this.group.add(this.shade);
    this.balls = TRAILS.map((trail, k) => {
      const ball = new THREE.Mesh(geometry, material);
      this.group.add(ball);
      return { ball, trail, long: trail.getLength(), gone: [0.3, 0.72, 0.5][k] * trail.getLength(), size: [1, 0.8, 1.25][k], wait: 0 };
    });
    this.last = null;
    this.axis = new THREE.Vector3();
    this.spin = new THREE.Quaternion();
  }

  update(time, gust) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.balls.forEach((one, k) => {
      const { ball, trail, long, size } = one;
      if ((one.wait -= delta) > 0) return;
      const pace = (0.7 + 2.6 * gust + 0.5 * Math.sin(time * 0.7 + k * 2)) * delta;
      one.gone += pace;
      if (one.gone >= long) Object.assign(one, { gone: 0, wait: 4 + 14 * Math.random() });
      const share = one.gone / long, spot = trail.getPointAt(share), way = trail.getTangentAt(share);
      const hop = Math.abs(Math.sin(one.gone * 1.9 + k)) ** 1.4 * (0.05 + 0.24 * gust), radius = this.radius * size;
      const low = ground(spot.x, spot.z), fade = smooth(0, 0.03, share) * smooth(1, 0.97, share);
      ball.position.copy(at(spot.x, spot.z, low + radius * 0.93 + hop));
      ball.scale.setScalar(size * Math.max(fade, 0.001));
      this.axis.set(way.z, 0, way.x).normalize();
      ball.quaternion.premultiply(this.spin.setFromAxisAngle(this.axis, pace / radius));
      this.shade.userData.move(k, [spot.x, spot.z, low + 0.03, radius * fade, 0.5 - 0.6 * hop]);
    });
  }
}

/** Buzzards turning over something out on the plain. */
function buzzards() {
  const points = [], index = [], lift = [];
  const strip = (rows) => rows.forEach(([x, y, z, wing], k) => { points.push(x, y, z), lift.push(wing); if (k > 1) index.push(...(k % 2 ? [k - 2, k, k - 1] : [k - 2, k - 1, k]).map((j) => j + points.length / 3 - 1 - k)); });
  for (const side of [-1, 1]) {
    strip([[0.17, 0, 0.05 * side, 0], [-0.2, 0, 0.05 * side, 0], [0.24, 0.04, 0.38 * side, 0.3], [-0.2, 0.03, 0.36 * side, 0.3], [0.16, 0.08, 0.72 * side, 0.75], [-0.17, 0.07, 0.68 * side, 0.7]]);
    for (let f = 0; f < 5; f++) { const x = 0.13 - 0.065 * f, spread = 0.09 - 0.05 * f; strip([[x + 0.024, 0.08, 0.66 * side, 0.7], [x - 0.024, 0.08, 0.66 * side, 0.7], [x + spread + 0.012, 0.15, (0.98 - 0.035 * f * f * 0.5) * side, 1], [x + spread - 0.012, 0.15, (0.98 - 0.035 * f * f * 0.5) * side, 1]]); }
  }
  strip([[0.36, -0.01, 0, 0], [0.24, 0.02, 0.055, 0], [0.24, 0.02, -0.055, 0], [-0.15, 0.02, 0.07, 0], [-0.15, 0.02, -0.07, 0], [-0.42, 0, 0.1, 0], [-0.42, 0, -0.1, 0]]);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)).setAttribute('aWing', new THREE.Float32BufferAttribute(lift, 1)).setIndex(index);
  const birds = new THREE.InstancedMesh(geometry, surface({
    side: THREE.DoubleSide,
    vertexShader: `attribute float aWing; varying float vWing; ${AFTERNOON} void main() { vWing = aWing; float id = float(gl_InstanceID), rouse = smoothstep(0.93, 1.0, sin(uTime * 0.23 + id * 2.1)); vec3 p = position; p.y += aWing * (0.05 * sin(uTime * 1.1 + id) + 0.34 * rouse * sin(uTime * 8.0)); gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(p, 1.0); }`,
    fragmentShader: 'varying float vWing; void main() { gl_FragColor = vec4(mix(vec3(0.030, 0.022, 0.020), vec3(0.14, 0.11, 0.09), smoothstep(0.5, 1.0, vWing)), 1.0); }',
  }), 5);
  birds.frustumCulled = false;
  const frame = new THREE.Object3D();
  frame.rotation.order = 'YXZ';
  birds.userData.fly = (time) => {
    for (let k = 0; k < birds.count; k++) {
      const radius = 12 + 4.5 * k, angle = time * (0.2 - 0.018 * k) + k * 1.9;
      frame.position.copy(at(72 + radius * Math.cos(angle) + 3 * Math.sin(time * 0.05 + k), -4 + radius * Math.sin(angle), 27 + 3.6 * k + 1.6 * Math.sin(time * 0.13 + k * 2)));
      frame.rotation.set(-0.34, -angle + Math.PI / 2 + Math.PI, 0);
      frame.scale.setScalar(1.35);
      frame.updateMatrix();
      birds.setMatrixAt(k, frame.matrix);
    }
    birds.instanceMatrix.needsUpdate = true;
  };
  return birds;
}

/** Dust the wind lifts off the street. */
function dust(count = 22) {
  const seeds = Float32Array.from({ length: count * 4 }, (_, k) => Math.abs((Math.sin(k * 78.2 + 5) * 43758.5453) % 1));
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
  geometry.instanceCount = count;
  const middle = at(0, 0, STREET);
  const mesh = new THREE.Mesh(geometry, surface({
    transparent: true, depthWrite: false,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; varying vec2 vUv; varying vec2 vMood; ${AFTERNOON}
      void main() {
        float age = fract(uTime * (0.035 + 0.03 * aSeed.w) + aSeed.z);
        vec3 spot = vec3(${middle.x.toFixed(2)}, ${middle.y.toFixed(2)}, ${middle.z.toFixed(2)}) + vec3(-(17.0 + 48.0 * aSeed.x + 3.0 * age), 0.0, mix(7.0, -7.0, age) + 3.0 * (aSeed.y - 0.5));
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - spot));
        float size = 2.2 + 3.6 * age;
        vUv = position.xy;
        vMood = vec2(smoothstep(0.0, 0.25, age) * smoothstep(1.0, 0.6, age) * uGust * smoothstep(2.0, 6.0, distance(cameraPosition, spot)), aSeed.x * 60.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(spot + side * position.x * size * 1.7 + vec3(0.0, position.y * size * 0.42, 0.0), 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec2 vMood; ${AFTERNOON}
      void main() {
        float body = smoothstep(0.5, 0.1, abs(vUv.x)) * smoothstep(1.0, 0.1, vUv.y) * smoothstep(0.0, 0.12, vUv.y);
        body *= smoothstep(0.32, 0.75, fbm(vec3(vUv * vec2(3.4, 1.8) + vMood.y, uTime * 0.25 + vMood.y), 4));
        gl_FragColor = vec4(vec3(1.25, 0.84, 0.52), body * vMood.x * 0.34);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 6;
  return mesh;
}

/** Everything past the porch that is not baked. */
export class Desert {
  constructor({ files, town }) {
    view.uHeaven.value = files.heaven;
    view.uMesa.value = files.mesa;
    this.weeds = new Tumbleweeds(town.getObjectByName('tumbleweed'));
    this.birds = buzzards();
    this.group = new THREE.Group();
    this.outside = [sagebrush(files.scrub, files.townFacts.scrub), this.weeds.group, this.birds, dust()];
    this.group.add(distance(), ...this.outside);
    this.gust = 0.5;
  }

  update(time) {
    this.gust = 0.45 + 0.35 * Math.sin(time * 0.31) * Math.sin(time * 0.13 + 1) + 0.2 * Math.sin(time * 0.67 + 2) ** 2;
    afternoon.uTime.value = time;
    afternoon.uGust.value = this.gust;
    this.weeds.update(time, this.gust);
    this.birds.userData.fly(time);
  }
}
