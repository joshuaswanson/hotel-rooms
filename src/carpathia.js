import * as THREE from 'three';
import { at } from './discolight.js';
import { meshesOf, plainGeometry } from './geometry.js';
import { NOISE } from './glsl.js';

const seeded = (seed) => () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const SEA = -27, CRAG = at(148, -34, -50), GROWTH = 1.32;

/** The night over the gorge, shared by everything that stands in it. */
export const night = { uNightTime: { value: 0 }, uMoonWay: { value: new THREE.Vector3(1, 0.3, 0) }, uMoonFace: { value: null }, uShine: { value: 1 } };

const SKY = /* glsl */ `
uniform float uNightTime; uniform vec3 uMoonWay; uniform sampler2D uMoonFace;
const float DISC = 0.082;
/** Cloud between here and the stars: how thick it is one way. */
float cloud(vec3 way) {
  vec2 p = way.xz / (max(way.y, 0.0) + 0.16) * 0.62 + vec2(uNightTime * 0.0085, uNightTime * 0.004);
  float large = fbm(vec3(p, uNightTime * 0.004), 6), torn = fbm(vec3(p * 3.1 + 9.0, uNightTime * 0.01), 5);
  return smoothstep(0.34, 0.72, large + 0.42 * (torn - 0.5));
}
vec3 heavens(vec3 way) {
  float toward = max(dot(way, uMoonWay), 0.0), off = acos(min(toward, 1.0)), up = max(way.y, 0.0);
  vec3 colour = mix(vec3(0.030, 0.046, 0.088), vec3(0.0035, 0.0055, 0.016), smoothstep(0.0, 0.55, up));
  colour += vec3(0.20, 0.27, 0.40) * (0.34 * exp(-off * 5.0) + 0.10 * exp(-off * 1.7));
  vec2 cell = floor(way.xy * 420.0 + way.z * 130.0);
  float star = pow(hash31(vec3(cell, floor(way.z * 420.0))), 1500.0) * smoothstep(0.05, 0.3, up);
  colour += vec3(0.8, 0.88, 1.0) * star * (0.6 + 0.4 * sin(uNightTime * 3.0 + cell.x));
  float thick = cloud(way), thin = 1.0 - 0.90 * thick;
  vec3 right = normalize(cross(uMoonWay, vec3(0.0, 1.0, 0.0))), top = cross(right, uMoonWay);
  vec2 face = vec2(dot(way, right), dot(way, top)) / sin(DISC);
  float inside = smoothstep(1.0, 0.975, length(face)) * step(0.5, toward);
  vec3 maria = texture2D(uMoonFace, face * 0.5 + 0.5).rgb;
  colour = mix(colour, vec3(1.0, 0.95, 0.84) * (0.35 + 2.6 * maria * maria), inside);
  vec3 lining = vec3(0.60, 0.68, 0.86) * (0.95 * exp(-off * 6.5) + 0.16 * exp(-off * 1.9)) + vec3(0.012, 0.017, 0.030);
  float ragged = fbm(vec3(way * 9.0 + uNightTime * 0.01), 4);
  colour = mix(colour, lining * (0.45 + 1.1 * ragged) * (1.0 - 0.55 * thick), clamp(thick * 1.05, 0.0, 0.94) * (1.0 - inside * 0.55 * thin));
  return colour;
}
/** The colour far things fade to: mist with the moon in it. */
vec3 haze(vec3 way) {
  vec2 flat_ = normalize(way.xz + 1e-5), moon = normalize(uMoonWay.xz);
  float toward = max(dot(flat_, moon), 0.0);
  return vec3(0.026, 0.038, 0.066) + vec3(0.13, 0.17, 0.245) * (0.30 * toward + 0.9 * pow(toward, 14.0));
}`;

const RIDGES = /* glsl */ `
float ridge(float turn, float seed, float rough) { return fbm(vec3(cos(turn) * rough + seed, sin(turn) * rough, seed * 1.7), 6); }
/** Spruces along a skyline: narrow teeth, no two as tall or as far apart, in stands with gaps between them. */
float spruces(float turn, float often, float seed) {
  float most = 0.0, stands = smoothstep(0.30, 0.62, fbm(vec3(turn * often * 0.045, seed, 4.0), 3));
  for (int k = 0; k < 3; k++) {
    float s = turn * often * (1.0 + 0.37 * float(k)) + float(k) * 3.7, n = floor(s), chance = hash31(vec3(n, seed, float(k))), x = abs(fract(s) - 0.3 - 0.4 * chance) * (2.2 + 2.0 * hash31(vec3(n, seed + 5.0, float(k))));
    most = max(most, (0.15 + 0.85 * chance * chance) * (1.0 - x) - 0.10 * abs(fract(s * 9.0) - 0.5));
  }
  return max(most, 0.0) * stands;
}`;

const DOME = 'varying vec3 vWay; void main() { vWay = position; vec4 spot = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = spot.xyww; }';

function dome() {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: night, vertexShader: DOME,
    fragmentShader: /* glsl */ `
      varying vec3 vWay; ${NOISE} ${SKY} ${RIDGES}
      void main() {
        vec3 way = normalize(vWay), colour = heavens(way), far = haze(way);
        float turn = atan(way.z, way.x), h = way.y / length(way.xz);
        colour = mix(colour, far, 0.55 * exp(-max(h, 0.0) * 11.0));
        for (int k = 0; k < 4; k++) {
          float n = float(k), near = n / 3.0;
          float top = mix(0.245, 0.045, near) * (0.30 + 1.15 * ridge(turn, 3.0 + n * 7.0, mix(2.2, 4.6, near))) - 0.028 * near;
          float crown = top + mix(0.0015, 0.017, near * near) * spruces(turn, mix(420.0, 120.0, near), n) * step(0.5, n);
          float inside = smoothstep(-0.0012, 0.0012, crown - h);
          float depth = clamp((top - h) / mix(0.13, 0.055, near), 0.0, 1.0);
          float lit = 0.75 + 0.5 * fbm(vec3(turn * 40.0, h * 70.0, n), 4);
          vec3 land = mix(far * 0.52, vec3(0.0045, 0.0065, 0.010), 0.30 + 0.62 * near) * lit;
          land = mix(land, far * 1.12, pow(depth, 1.5) * (0.90 - 0.10 * near));
          colour = mix(colour, land, inside);
        }
        colour = mix(colour, far * 1.05, smoothstep(0.0, -0.05, h));
        gl_FragColor = vec4(colour, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}

const STANDING = 'varying vec3 vWorld; varying vec3 vFacing; varying vec2 vUv; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * normal; vUv = uv; gl_Position = projectionMatrix * viewMatrix * world; }';
const AIR = /* glsl */ `
vec3 through(vec3 colour, vec3 spot) {
  vec3 way = normalize(spot - cameraPosition); float far = distance(spot, cameraPosition), low = exp(-max(spot.y - ${(SEA - 2).toFixed(1)}, 0.0) / 11.0);
  return mix(colour, haze(way) * 1.05, 1.0 - exp(-far * (0.0009 + 0.019 * low)));
}`;

/** Three sheets of cloud lying in the gorge, one over the other. */
function mist() {
  const group = new THREE.Group();
  [0, 1, 2].forEach((k) => {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1100, 1100).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
      transparent: true, depthWrite: k === 0, uniforms: night, vertexShader: STANDING,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; ${NOISE} ${SKY}
        float swell(vec2 p) { return fbm(vec3(p * 0.020 + vec2(uNightTime * ${(0.010 + 0.006 * k).toFixed(3)}, ${k}.3), uNightTime * 0.012), 6); }
        void main() {
          vec3 way = normalize(vWorld - cameraPosition); float far = distance(vWorld, cameraPosition);
          float here = swell(vWorld.xz), toward = swell(vWorld.xz + normalize(uMoonWay.xz) * 3.0);
          float bright = clamp(0.55 + (here - toward) * 7.0, 0.12, 1.6);
          vec3 colour = haze(way) * (0.40 + 1.05 * bright * here * 1.5);
          float cover = ${k === 0 ? '1.0' : `smoothstep(${(0.46 + 0.06 * k).toFixed(2)}, 0.80, here) * 0.8 * smoothstep(6.0, 40.0, far)`};
          colour = mix(colour, haze(way) * 1.05, smoothstep(90.0, 420.0, far));
          gl_FragColor = vec4(colour, cover);
        }`,
    }));
    mesh.position.set(120, SEA + 4.5 * k, -2);
    mesh.renderOrder = -6 + k;
    group.add(mesh);
  });
  return group;
}

/** The other castle, on its rock, with somebody up late. */
function stronghold(source) {
  const group = new THREE.Group(), meshes = meshesOf(source);
  const windows = [], chance = seeded(41), ray = new THREE.Raycaster(), eye = at(11, 0, 1.6), aim = new THREE.Vector3();
  for (const mesh of meshes) {
    const { map } = mesh.material, geometry = plainGeometry(mesh);
    const stone = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      uniforms: { ...night, uSkin: { value: map } }, side: THREE.DoubleSide,
      vertexShader: STANDING,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; varying vec3 vFacing; varying vec2 vUv; uniform sampler2D uSkin; ${NOISE} ${SKY} ${AIR}
        void main() {
          vec3 n = normalize(vFacing), toEye = normalize(cameraPosition - vWorld); if (dot(n, toEye) < 0.0) n = -n;
          vec3 skin = texture2D(uSkin, vUv).rgb; skin = mix(vec3(dot(skin, vec3(0.3, 0.6, 0.1))), skin, 0.35);
          vec3 light = vec3(0.42, 0.54, 0.80) * max(dot(n, uMoonWay), 0.0) * 1.1 + vec3(0.045, 0.060, 0.095) * (0.6 + 0.4 * n.y) + haze(-toEye) * 0.22;
          float rim = pow(1.0 - max(dot(n, toEye), 0.0), 3.0) * max(dot(-toEye, uMoonWay), 0.0);
          gl_FragColor = vec4(through(skin * light + vec3(0.30, 0.38, 0.55) * rim * 0.16, vWorld), 1.0);
        }`,
    }));
    stone.scale.setScalar(GROWTH);
    stone.position.copy(CRAG);
    stone.rotation.y = 2.5;
    group.add(stone);
  }
  group.updateMatrixWorld(true);
  for (let tries = 0; windows.length < 17 && tries < 500; tries++) {
    aim.set(CRAG.x + (chance() - 0.5) * 60, CRAG.y + 36 + chance() * 34, CRAG.z + (chance() - 0.5) * 60);
    ray.set(eye, aim.clone().sub(eye).normalize());
    const [hit] = ray.intersectObjects(group.children, false);
    if (!hit) continue;
    const normal = hit.face.normal.clone().transformDirection(hit.object.matrixWorld);
    if (normal.dot(ray.ray.direction) > 0) normal.negate();
    if (Math.abs(normal.y) > 0.25 || windows.some(({ point }) => point.distanceTo(hit.point) < 4)) continue;
    windows.push({ point: hit.point.addScaledVector(normal, 0.25), normal });
  }
  const pane = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.0, 1.9), new THREE.ShaderMaterial({
    uniforms: night, transparent: true, depthWrite: false,
    vertexShader: 'varying vec2 vUv; varying float vSeed; void main() { vUv = uv; vSeed = float(gl_InstanceID); gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `varying vec2 vUv; varying float vSeed; uniform float uNightTime;
      void main() {
        vec2 p = (vUv - 0.5) * vec2(1.0, 1.9); float arch = p.y < 0.35 ? abs(p.x) - 0.36 : length(vec2(abs(p.x) + 0.18, p.y - 0.35)) - 0.54;
        float lead = smoothstep(0.02, 0.05, abs(p.x)) * smoothstep(0.02, 0.05, abs(fract(p.y * 2.2) - 0.5) / 2.2), waver = 0.85 + 0.15 * sin(uNightTime * (2.0 + vSeed) + vSeed * 4.0);
        gl_FragColor = vec4(vec3(1.5, 0.66, 0.20) * waver * (0.45 + 0.55 * lead), smoothstep(0.06, 0.0, arch));
      }`,
  }), windows.length);
  const turn = new THREE.Object3D();
  windows.forEach(({ point, normal }, k) => { turn.position.copy(point), turn.lookAt(point.clone().add(normal)), turn.updateMatrix(), pane.setMatrixAt(k, turn.matrix); });
  pane.frustumCulled = false;
  group.add(pane);
  return group;
}

/** One spruce, drawn branch by branch. */
function spruceTexture() {
  const canvas = Object.assign(document.createElement('canvas'), { width: 256, height: 512 }), pen = canvas.getContext('2d'), chance = seeded(7);
  pen.strokeStyle = pen.fillStyle = '#fff';
  pen.fillRect(125, 40, 6, 472);
  for (let y = 14; y < 486; y += 7) {
    const reach = 6 + 104 * ((y - 14) / 472) ** 0.85;
    for (const side of [-1, 1]) {
      const long = reach * (0.62 + 0.45 * chance()), drop = 10 + 22 * chance();
      pen.lineWidth = 5 + 4 * chance();
      pen.beginPath(), pen.moveTo(128, y), pen.quadraticCurveTo(128 + side * long * 0.6, y + drop * 0.3, 128 + side * long, y + drop), pen.stroke();
      pen.lineWidth = 2;
      for (let s = 0.25; s < 1; s += 0.13) pen.beginPath(), pen.moveTo(128 + side * long * s, y + drop * s * s), pen.lineTo(128 + side * long * (s + 0.05), y + drop * s * s + 9 + 10 * chance()), pen.stroke();
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.anisotropy = 8;
  return texture;
}

/** The near sides of the gorge: two shoulders of rock with spruces on them, going down into the mist. */
function shoulders() {
  const group = new THREE.Group(), chance = seeded(23), spots = [];
  const rise = (x, side) => SEA - 3 + (side > 0 ? 25 : 31) * Math.exp(-(((x - (side > 0 ? 34 : 62)) / 40) ** 2));
  for (const side of [1, -1]) {
    const geometry = new THREE.PlaneGeometry(190, 90, 70, 34).rotateX(-Math.PI / 2), place_ = geometry.attributes.position;
    const height = (x, off) => (rise(x, side) - SEA + 8) * THREE.MathUtils.smoothstep(off, 2, 52) + SEA - 8 + 3.2 * Math.sin(x * 0.23 + off * 0.1) * Math.sin(off * 0.19) + 1.4 * Math.sin(x * 0.7 + off * 0.5);
    for (let k = 0; k < place_.count; k++) {
      const x = place_.getX(k) + 95, off = place_.getZ(k) * 1 + 45;
      place_.setXYZ(k, x, height(x, off), -2 - side * (26 + off));
    }
    geometry.computeVertexNormals();
    const land = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      uniforms: night, side: THREE.DoubleSide, vertexShader: STANDING,
      fragmentShader: `varying vec3 vWorld; varying vec3 vFacing; ${NOISE} ${SKY} ${AIR}
        void main() { vec3 n = normalize(vFacing); if (n.y < 0.0) n = -n; float rough = fbm(vWorld * 0.6, 5); gl_FragColor = vec4(through(vec3(0.050, 0.060, 0.068) * (0.35 + rough) * (vec3(0.20, 0.26, 0.38) + vec3(0.7, 0.9, 1.3) * max(dot(n, uMoonWay), 0.0)), vWorld), 1.0); }`,
    }));
    group.add(land);
    for (let k = 0; k < 520; k++) {
      const x = chance() * 175, off = 6 + chance() * 76;
      spots.push([x, height(x, off) - 0.6, -2 - side * (26 + off), 7 + 9 * chance()]);
    }
  }
  const cross = new THREE.BufferGeometry();
  cross.setAttribute('position', new THREE.Float32BufferAttribute([-0.25, 0, 0, 0.25, 0, 0, 0.25, 1, 0, -0.25, 1, 0, 0, 0, -0.25, 0, 0, 0.25, 0, 1, 0.25, 0, 1, -0.25], 3));
  cross.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 1, 0, 1], 2));
  cross.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
  const wood = new THREE.InstancedMesh(cross, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...night, uTree: { value: spruceTexture() } },
    vertexShader: 'varying vec3 vWorld; varying vec2 vUv; void main() { vUv = uv; vec4 world = instanceMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: `varying vec3 vWorld; varying vec2 vUv; uniform sampler2D uTree; ${NOISE} ${SKY} ${AIR}
      void main() { if (texture2D(uTree, vUv).a < 0.45) discard; float edge = abs(vUv.x - 0.5) * 2.0; vec3 leaf = vec3(0.0075, 0.0115, 0.0135) + vec3(0.030, 0.040, 0.058) * edge * (0.4 + vUv.y); gl_FragColor = vec4(through(leaf, vWorld), 1.0); }`,
  }), spots.length);
  const stand = new THREE.Object3D();
  spots.forEach(([x, y, z, tall], k) => { stand.position.set(x, y, z), (stand.rotation.y = k * 1.7), stand.scale.setScalar(tall), stand.updateMatrix(), wood.setMatrixAt(k, stand.matrix); });
  wood.frustumCulled = false;
  group.add(wood);
  return group;
}

/** Bats, all beating out of time. `aBeat` is where one is in its wingbeat and how far its wings are open; closed, it hangs. */
export class Bats {
  constructor(source, count, size) {
    const geometry = source.clone();
    this.beat = new THREE.InstancedBufferAttribute(new Float32Array(count * 2), 2).setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('aBeat', this.beat);
    this.size = size;
    this.mesh = new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uSkin: { value: null }, uGlow: { value: new THREE.Vector3(0.20, 0.13, 0.08) } },
      vertexShader: /* glsl */ `
        attribute vec2 aBeat; varying vec2 vUv; varying vec3 vFacing; varying vec3 vToEye;
        void main() {
          float side = sign(position.x), w = abs(position.x), wing = smoothstep(0.03, 0.12, w), open_ = aBeat.y;
          float lift = (0.12 + 0.95 * sin(aBeat.x - 1.5 * w)) * open_ - 1.25 * (1.0 - open_), tip = lift + (0.55 * sin(aBeat.x - 1.2)) * smoothstep(0.2, 0.5, w) * open_ - 1.1 * (1.0 - open_) * smoothstep(0.15, 0.4, w);
          float run = max(w - 0.05, 0.0) * wing;
          vec3 spot = position; vec3 n = normal;
          spot.x = side * (min(w, 0.05) + run * cos(tip)), spot.y += run * sin(tip);
          float c = cos(tip * side * wing), s = sin(tip * side * wing); n.xy = mat2(c, s, -s, c) * n.xy;
          vec4 world = modelMatrix * instanceMatrix * vec4(spot, 1.0);
          vUv = uv, vFacing = mat3(modelMatrix * instanceMatrix) * n, vToEye = cameraPosition - world.xyz;
          gl_Position = projectionMatrix * viewMatrix * world;
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vFacing; varying vec3 vToEye; uniform sampler2D uSkin; uniform vec3 uGlow;
        void main() {
          vec3 n = normalize(vFacing), eye = normalize(vToEye); if (dot(n, eye) < 0.0) n = -n;
          vec3 skin = texture2D(uSkin, vUv).rgb;
          gl_FragColor = vec4((skin + 0.02) * uGlow * (1.1 + 0.9 * n.y) + uGlow * 0.10 * pow(1.0 - max(dot(n, eye), 0.0), 3.0), 1.0);
        }`,
    }), count);
    this.mesh.frustumCulled = false;
  }

  /** Puts one bat somewhere, looking `ahead`; `hang` turns it upside down. */
  set(k, spot, ahead, phase, open, hang = 0, size = this.size) {
    frame.up.set(0, 1 - 2 * hang, 0.001);
    frame.position.copy(spot);
    frame.lookAt(aim.copy(spot).add(ahead));
    frame.scale.setScalar(size);
    frame.updateMatrix();
    this.mesh.setMatrixAt(k, frame.matrix);
    this.beat.setXY(k, phase, open);
  }

  done() {
    this.beat.needsUpdate = this.mesh.instanceMatrix.needsUpdate = true;
  }
}
const frame = new THREE.Object3D(), aim = new THREE.Vector3(), here = new THREE.Vector3(), next = new THREE.Vector3();

/** The gorge below the Count's balcony at full moon. */
export class Carpathia {
  constructor({ far, moonFace, moon: [left, up] }) {
    moonFace.colorSpace = THREE.SRGBColorSpace;
    night.uMoonFace.value = moonFace;
    night.uMoonWay.value.set(Math.cos(left) * Math.cos(up), Math.sin(up), -Math.sin(left) * Math.cos(up));
    const bat = far.getObjectByName('bat'), [hide] = meshesOf(bat);
    this.bat = { geometry: plainGeometry(hide), skin: hide.material.map };
    this.swarm = this.bats(38, 1.25);
    this.swarm.mesh.material.uniforms.uGlow.value.set(0.030, 0.038, 0.055);
    this.wander = Array.from({ length: 38 }, (_, k) => ({ round: 14 + 34 * hash(k), high: 4 + 16 * hash(k + 40), pace: (0.10 + 0.10 * hash(k + 80)) * (k % 2 ? 1 : -1), turn: 6.28 * hash(k + 120), beat: 11 + 4 * hash(k + 160), out: 34 + 40 * hash(k + 200), across: -26 + 40 * hash(k + 240) }));
    this.group = new THREE.Group().add(dome(), mist(), stronghold(far.getObjectByName('bran')), shoulders(), this.swarm.mesh);
  }

  /** A flight of the same bats, for whoever has a use for one. */
  bats(count, size) {
    const flight = new Bats(this.bat.geometry, count, size);
    flight.mesh.material.uniforms.uSkin.value = this.bat.skin;
    return flight;
  }

  update(time) {
    night.uNightTime.value = time;
    this.wander.forEach((bat, k) => {
      const spot = (t, target) => { const a = bat.turn + t * bat.pace; return target.set(1.35 + bat.out + bat.round * Math.cos(a), bat.high + 2.4 * Math.sin(t * 0.7 + k) + 0.5 * Math.sin(t * 2.3 + k * 2), -2 - bat.across + bat.round * Math.sin(a)); };
      spot(time, here), spot(time + 0.1, next).sub(here).normalize();
      this.swarm.set(k, here, next, time * bat.beat + k, 0.75 + 0.25 * Math.sin(time * 0.9 + k));
    });
    this.swarm.done();
  }
}
function hash(n) { const x = Math.sin(n * 127.1 + 3.7) * 43758.5453; return x - Math.floor(x); }
