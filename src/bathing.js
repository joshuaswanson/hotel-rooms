import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { at } from './crossing.js';
import { NOISE } from './glsl.js';
import { HANDHELD } from './handheld.js';
import { steam } from './kitchen.js';

const { degToRad } = THREE.MathUtils;
const VAPOUR = new THREE.Color(0.30, 0.26, 0.21);
const FALL = 4.6, STREAMS = 300;
/** Long enough before the start of the clock for the water to have run dry. */
const NEVER = -99;

/** Turns something so that its X runs along the wall that faces the tree at `turn`. */
export const alongWall = (turn) => Math.atan2(Math.cos(degToRad(turn)), -Math.sin(degToRad(turn)));

/** The round looking glass over the basin. */
export function lookingGlass({ at: middle, turn, radius }) {
  const size = HANDHELD ? 384 : 1024, inward = new THREE.Vector3(Math.cos(degToRad(turn)), 0, -Math.sin(degToRad(turn)));
  const glass = new Reflector(new THREE.CircleGeometry(radius, 72), { textureWidth: size, textureHeight: size, multisample: HANDHELD ? 0 : 4, clipBias: 0.001, color: 0xd9dbd6 });
  glass.position.copy(at(...middle)).addScaledVector(inward, 0.002);
  glass.rotation.y = Math.atan2(inward.x, inward.z);
  return glass;
}

/** Hot water standing in the copper bath, with a few petals adrift on it. */
export function bathWater({ at: middle, turn, size: [long, wide] }, uniforms) {
  const across = 96, places = [0, 0, 0], faces = [];
  for (let k = 0; k <= across; k++) {
    const a = (k / across) * Math.PI * 2, bent = (value) => Math.sign(value) * Math.abs(value) ** (2 / 2.35);
    places.push(long * bent(Math.cos(a)), 0, wide * bent(Math.sin(a)));
    if (k) faces.push(0, k + 1, k);
  }
  const surface = new THREE.Mesh(new THREE.BufferGeometry().setIndex(faces).setAttribute('position', new THREE.Float32BufferAttribute(places, 3)), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { ...uniforms, uSize: { value: new THREE.Vector2(long, wide) } },
    vertexShader: 'varying vec3 vAt, vWorld_; void main() { vAt = position; vec4 world_ = modelMatrix * vec4(position, 1.0); vWorld_ = world_.xyz; gl_Position = projectionMatrix * viewMatrix * world_; }',
    fragmentShader: /* glsl */ `
      varying vec3 vAt, vWorld_; uniform float uTime, uLit, uGlow; uniform vec3 uFlash; uniform vec2 uSize; ${NOISE}
      float swell(vec2 p) { return noise3(vec3(p * 9.0, uTime * 0.35)) * 0.6 + noise3(vec3(p * 21.0 + 7.0, uTime * 0.6)) * 0.25; }
      void main() {
        vec2 p = vAt.xz; float e = 0.004, here = swell(p);
        vec3 normal_ = normalize(vec3((here - swell(p + vec2(e, 0.0))) * 1.1, 1.0, (here - swell(p + vec2(0.0, e))) * 1.1));
        vec3 eye = normalize(cameraPosition - vWorld_), back = reflect(-eye, normal_);
        float skim = 0.03 + 0.97 * pow(1.0 - max(dot(eye, normal_), 0.0), 5.0), rim = length(p / uSize);
        vec3 roof_ = mix(vec3(0.16, 0.10, 0.05), vec3(0.42, 0.26, 0.13), noise3(back * vec3(5.0, 2.0, 5.0))) * uLit;
        float window_ = smoothstep(0.25, 0.05, abs(back.y - 0.22));
        vec3 mirrored = roof_ + vec3(0.12, 0.17, 0.18) * window_ + uFlash * 0.35 * window_ + vec3(0.02, 0.16, 0.20) * uGlow * (0.4 + noise3(back * 30.0));
        float spark = pow(max(noise3(vec3(back.xz * 7.0, 3.0)), 0.0), 14.0) * 16.0;
        mirrored += vec3(1.0, 0.62, 0.3) * spark * uLit;
        vec3 deep = vec3(0.085, 0.10, 0.075) * (0.12 + 0.88 * uLit);
        gl_FragColor = vec4(mix(deep, mirrored, skim) + mirrored * 0.05, mix(0.34, 0.95, skim) + 0.22 * smoothstep(0.93, 1.0, rim));
      }`,
  }));
  const petals = new THREE.InstancedMesh(petal(), new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms,
    vertexShader: 'varying vec2 vUv; varying float vOwn; void main() { vUv = uv; vOwn = fract(float(gl_InstanceID) * 0.618); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec2 vUv; varying float vOwn; uniform float uLit; uniform vec3 uFlash; void main() { vec3 colour = mix(mix(vec3(0.80, 0.30, 0.42), vec3(0.95, 0.88, 0.80), step(0.55, vOwn)), vec3(0.98, 0.86, 0.72), 0.5 * vUv.y); gl_FragColor = vec4(colour * (0.012 + 0.378 * uLit + 0.10 * uFlash) * (0.75 + 0.25 * vUv.x), 1.0); }',
  }), 22);
  const group = new THREE.Group();
  group.position.copy(at(...middle)), (group.rotation.y = alongWall(turn));
  surface.renderOrder = 6;
  group.add(surface, petals);
  const adrift = Array.from({ length: petals.count }, (_, k) => ({ a: k * 2.4, r: 0.25 + 0.62 * Math.sqrt((k + 0.5) / petals.count), spin: Math.random() * 6.28, size: 0.75 + 0.5 * Math.random() }));
  const pose = new THREE.Object3D();
  const update = (time) => {
    adrift.forEach(({ a, r, spin, size }, k) => {
      const turned = a + 0.012 * time * (k % 2 ? 1 : 0.7) + 0.08 * Math.sin(time * 0.21 + k);
      pose.position.set(long * r * 0.92 * Math.cos(turned), 0.003, wide * r * 0.88 * Math.sin(turned));
      pose.rotation.set(0.05 * Math.sin(time * 0.9 + k), spin + 0.05 * time * (k % 3 ? 1 : -1), 0.05 * Math.cos(time * 0.8 + k * 2));
      pose.scale.setScalar(size), pose.updateMatrix(), petals.setMatrixAt(k, pose.matrix);
    });
    petals.instanceMatrix.needsUpdate = true;
  };
  petals.frustumCulled = false;
  return { group, update };
}

function petal() {
  const geometry = new THREE.PlaneGeometry(0.036, 0.046, 6, 6), { position } = geometry.attributes;
  for (let k = 0; k < position.count; k++) {
    const x = position.getX(k), y = position.getY(k), t = y / 0.046 + 0.5, wide = Math.sin(Math.PI * Math.min(1, 0.12 + 0.88 * t) ** 1.4) * 0.95 + 0.05;
    position.setXYZ(k, x * wide, 0.25 * (x * x + y * y) * 14, y);
  }
  return geometry;
}

/** Rain from the copper rose. Each drop looks back at whether the tap was open when it left. */
export class Shower {
  constructor({ at: head, floor }, hub, uniforms) {
    this.head = at(...head), this.fall = head[2] - hub[2] - floor;
    this.open = false;
    this.uFrom = { value: NEVER }, this.uTo = { value: NEVER };
    const shared = { ...uniforms, uFrom: this.uFrom, uTo: this.uTo, uFall: { value: this.fall } };
    const seeds = Float32Array.from({ length: STREAMS * 4 }, Math.random), attribute = new THREE.InstancedBufferAttribute(seeds, 4);
    const running = 'uniform float uTime, uFrom, uTo, uFall; attribute vec4 aSeed; bool left(float when) { return when > uFrom && (uTo < uFrom || when < uTo); }';
    const instanced = (geometry, count) => Object.assign(new THREE.InstancedBufferGeometry().copy(geometry).setAttribute('aSeed', attribute), { instanceCount: count });
    const streaks = new THREE.Mesh(instanced(new THREE.PlaneGeometry(1, 1), STREAMS), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: shared,
      vertexShader: /* glsl */ `
        ${running} varying vec2 vUv;
        void main() {
          vUv = uv; float span = uFall / ${FALL.toFixed(1)}, age = fract(uTime / span + aSeed.x) * span, long_ = 0.10 + 0.16 * aSeed.w;
          float a = 6.2832 * aSeed.y, r = 0.138 * sqrt(aSeed.z) * (1.0 + 0.32 * age / span);
          vec3 spot = modelMatrix[3].xyz + vec3(r * cos(a), -age * ${FALL.toFixed(1)}, r * sin(a));
          vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - spot));
          float thin = max(0.0014, 0.0011 * distance(cameraPosition, spot));
          spot += side * position.x * thin + vec3(0.0, position.y * long_ * smoothstep(0.0, 0.05, age), 0.0);
          gl_Position = left(uTime - age) ? projectionMatrix * viewMatrix * vec4(spot, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: 'varying vec2 vUv; uniform float uLit; uniform vec3 uFlash; void main() { vec2 across = clamp(vUv, 0.0, 1.0); float body = sin(3.1415 * across.x) * sin(3.1415 * across.y); gl_FragColor = vec4(vec3(0.62, 0.56, 0.47) * (0.10 + 0.90 * uLit) + uFlash * 0.4, 0.42 * body); }',
    }));
    const drops = new THREE.Mesh(instanced(new THREE.PlaneGeometry(1, 1), 150), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: shared,
      vertexShader: /* glsl */ `
        ${running} varying vec2 vUv;
        void main() {
          vUv = uv; float life = 0.26 + 0.12 * aSeed.w, turn_ = uTime / life + aSeed.x * 7.0, age = fract(turn_) * life, round_ = floor(turn_);
          float a = 6.2832 * fract(aSeed.y + round_ * 0.618), r = 0.20 * sqrt(fract(aSeed.z + round_ * 0.377)), away = (0.30 + 0.5 * aSeed.w) * age;
          vec3 spot = modelMatrix[3].xyz + vec3((r + away) * cos(a), -uFall + 0.012 + (0.9 + 0.5 * aSeed.z) * age - 4.9 * age * age, (r + away) * sin(a));
          vec4 view = viewMatrix * vec4(spot, 1.0); view.xy += position.xy * 0.0085;
          gl_Position = left(uTime - age - uFall / ${FALL.toFixed(1)}) ? projectionMatrix * view : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: 'varying vec2 vUv; uniform float uLit; uniform vec3 uFlash; void main() { float r = length(vUv - 0.5) * 2.0; gl_FragColor = vec4(vec3(0.75, 0.68, 0.56) * (0.10 + 0.90 * uLit) + uFlash * 0.4, 0.6 * smoothstep(1.0, 0.2, r)); }',
    }));
    this.group = new THREE.Group();
    this.group.position.copy(this.head);
    for (const mesh of [streaks, drops]) mesh.frustumCulled = false, (mesh.renderOrder = 8), this.group.add(mesh);
    this.vapour = steam(new THREE.Vector3(0, -this.fall, 0), 0.62, VAPOUR.clone());
    this.group.add(this.vapour);
    this.warmth = 0;
  }

  turn(time) {
    this.open = !this.open;
    (this.open ? this.uFrom : this.uTo).value = time;
  }

  update(time, delta, lit) {
    this.warmth += ((this.open ? 1 : 0) - this.warmth) * (1 - Math.exp(-delta * (this.open ? 0.35 : 0.22)));
    tinted(this.vapour, time, lit);
    this.vapour.material.uniforms.uFade.value = this.warmth;
    this.vapour.visible = this.warmth > 0.02;
  }
}

/** The steam that stands over the bath. */
export function bathSteam({ at: middle, turn, size: [long] }) {
  const along = new THREE.Vector3(Math.cos(alongWall(turn)), 0, -Math.sin(alongWall(turn)));
  return [-0.55, 0, 0.5].map((share, k) => {
    const puff = steam(at(...middle).addScaledVector(along, long * share), 0.30 + 0.05 * (k % 2), VAPOUR.clone());
    puff.userData.lag = k * 37;
    return puff;
  });
}

export const tinted = (puff, time, lit) => {
  puff.material.uniforms.uTime.value = time + (puff.userData.lag ?? 0);
  puff.material.uniforms.uTint.value.copy(VAPOUR).multiplyScalar(0.12 + 0.88 * lit);
};
