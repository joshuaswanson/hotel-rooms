import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.bunker.doorZ;

/** Bunker floor plan (out, across, up) to world space, and back. */
export const at = (u, v, z) => new THREE.Vector3(-WALL_BACK - u, z, DOOR_Z + v);
export const place = (x, z) => [-WALL_BACK - x, z - DOOR_Z];

/** How far out the outer face of the headwall is. */
export const FACE = 20.2;
const FACE_X = (-WALL_BACK - FACE).toFixed(3);

/** What the air is doing. `uSpill` is how much of it has come in with the door open, `uDay` how much daylight has. */
export const grey = { uGreyTime: { value: 0 }, uSpill: { value: 0 }, uDay: { value: 0 } };

export const ASH = /* glsl */ `
${NOISE}
uniform float uGreyTime, uSpill;
vec3 fogColour(vec3 way) {
  float up = clamp(way.y, -0.2, 1.0), sun = max(dot(way, normalize(vec3(-0.80, 0.34, 0.50))), 0.0);
  vec3 low = vec3(0.250, 0.243, 0.226), high = vec3(0.325, 0.322, 0.308);
  float cloud = noise3(vec3(way.xz / (0.35 + abs(way.y)) * 1.1, uGreyTime * 0.012));
  return mix(low, high, smoothstep(-0.05, 0.75, up)) * (0.94 + 0.12 * cloud) + vec3(0.115, 0.100, 0.074) * sun * sun * sun * sun * sun + vec3(0.10, 0.095, 0.08) * smoothstep(0.9988, 0.9996, sun);
}
vec3 throughAsh(vec3 colour, vec3 world) {
  vec3 ray = world - cameraPosition;
  float far = length(ray), a = ${FACE_X} - cameraPosition.x, b = ${FACE_X} - world.x;
  float share = a > 0.0 ? (b > 0.0 ? 1.0 : a / max(a - b, 1e-3)) : (b > 0.0 ? b / max(b - a, 1e-3) : 0.0);
  vec3 middle = mix(cameraPosition, world, 0.6);
  float bank = noise3(vec3(middle.xz * 0.075 + vec2(uGreyTime * 0.045, uGreyTime * 0.02), middle.y * 0.10));
  float wisp = noise3(vec3(world.xz * 0.35 + vec2(uGreyTime * 0.16, -uGreyTime * 0.05), world.y * 0.9 - uGreyTime * 0.05));
  float low = 1.0 + 0.7 * smoothstep(6.4, 4.0, world.y) * wisp;
  float amount = 1.0 - exp(-share * far * 0.052 * (0.62 + 0.80 * bank) * low);
  vec3 grey = fogColour(ray / max(far, 1e-3));
  colour = mix(colour, grey, amount);
  float inside = 1.0 - share, crept = uSpill * smoothstep(12.5, 1.5, world.x - (${FACE_X})) * smoothstep(1.9, 0.0, world.y - 4.2 - 0.62 * min(${FACE_X} + 3.0 - world.x, 0.0));
  return mix(colour, grey * 0.55, clamp(inside * crept * (0.20 + 0.75 * wisp) * min(far * 0.4, 1.0), 0.0, 0.85));
}
`;

export const FOG_AIR = { around: /./, uniforms: grey, code: ASH, apply: 'gl_FragColor.rgb = throughAsh(gl_FragColor.rgb, vWorld);' };

const drawn = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...grey, ...options.uniforms } });

export function sky() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(400, 48, 32), drawn({
    side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vWay; void main() { vWay = position; vec4 seen = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); gl_Position = seen.xyww; }',
    fragmentShader: `varying vec3 vWay; ${ASH} void main() { gl_FragColor = vec4(fogColour(normalize(vWay)), 1.0); }`,
  }));
  return Object.assign(dome, { frustumCulled: false, renderOrder: -5 });
}

/** The straw is finer than a light map pixel, so it is lit by the same even sky everywhere. */
export const straw = () => drawn({
  side: THREE.DoubleSide,
  vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; vWorld.xz += 0.012 * sin(uGreyTime * 1.7 + vWorld.x * 3.0 + vWorld.z * 2.0) * vec2(1.0, 0.6); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }'.replace('varying', 'uniform float uGreyTime; varying'),
  fragmentShader: `varying vec3 vWorld; ${ASH} void main() { float shade = 0.5 + noise3(vWorld * vec3(9.0, 1.0, 9.0)); gl_FragColor = vec4(throughAsh(vec3(0.105, 0.094, 0.074) * shade, vWorld), 1.0); }`,
});

/** Ash coming down as slowly as it can. It stays outside until there is a way in. */
export function flakes(count = 3800) {
  const span = new THREE.Vector3(20, 9, 20), geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  geometry.instanceCount = count;
  const mesh = new THREE.Mesh(geometry, drawn({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: { uSpan: { value: span } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uGreyTime, uSpill; uniform vec3 uSpan; varying vec2 vSpot; varying float vFade, vTone;
      void main() {
        float t = uGreyTime;
        vec3 fall = vec3(0.22, -0.16 - 0.16 * aSeed.w, 0.10) * t + vec3(sin(t * 0.7 + aSeed.x * 40.0), 0.3 * sin(t * 1.1 + aSeed.y * 40.0), cos(t * 0.6 + aSeed.z * 40.0)) * 0.16;
        vec3 p = mod(aSeed.xyz * uSpan + fall - cameraPosition, uSpan) - 0.5 * uSpan + cameraPosition;
        float turn = t * (0.6 + aSeed.w) + aSeed.x * 30.0, size = mix(0.0035, 0.0125, aSeed.w * aSeed.w * aSeed.w), far = distance(p, cameraPosition);
        vec2 flat_ = vec2(position.x * cos(turn) - position.y * sin(turn), (position.x * sin(turn) + position.y * cos(turn)) * (0.35 + 0.65 * abs(sin(turn * 0.8))));
        vec4 seen = viewMatrix * vec4(p, 1.0);
        seen.xy += flat_ * max(size, far * 0.0011);
        float out_ = step(p.x, ${FACE_X}) + uSpill * step(${FACE_X}, p.x) * step(p.x, ${FACE_X} + 4.5) * step(abs(p.z - (${DOOR_Z.toFixed(1)})), 1.5) * step(p.y, 6.6);
        vFade = clamp(out_, 0.0, 1.0) * smoothstep(0.35, 1.0, far) * smoothstep(10.0, 6.0, far); vSpot = position.xy; vTone = aSeed.z;
        gl_Position = vFade > 0.0 ? projectionMatrix * seen : vec4(2.0, 2.0, 2.0, 1.0);
      }`,
    fragmentShader: 'varying vec2 vSpot; varying float vFade, vTone; void main() { float edge = smoothstep(1.0, 0.45, length(vSpot) + 0.28 * sin(vSpot.x * 7.0 + vTone * 20.0) * sin(vSpot.y * 6.0)); gl_FragColor = vec4(mix(vec3(0.10), vec3(0.46, 0.45, 0.43), vTone), edge * vFade * 0.8); }',
  }));
  return Object.assign(mesh, { frustumCulled: false, renderOrder: 6 });
}

/** Banks of mist that slide between the trees. */
export function mist(ground, count = 26) {
  const group = new THREE.Group(), sheet = new THREE.PlaneGeometry(1, 1);
  const material = drawn({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; varying vec3 vWorld; varying float vSeed; void main() { vUv = uv; vec4 heart = modelMatrix * vec4(0.0, 0.0, 0.0, 1.0); vSeed = heart.x * 3.7 + heart.z; vec3 size = vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), 1.0); vec4 seen = viewMatrix * heart; seen.xy += position.xy * size.xy; vWorld = (inverse(viewMatrix) * seen).xyz; gl_Position = projectionMatrix * seen; }',
    fragmentShader: `varying vec2 vUv; varying vec3 vWorld; varying float vSeed; ${ASH}
      void main() {
        vec2 p = vUv * 2.0 - 1.0; float round_ = max(1.0 - dot(p, p), 0.0);
        float cloud = fbm(vec3(vWorld.xz * 0.30 + vec2(uGreyTime * 0.12, vSeed), vWorld.y * 0.65 - uGreyTime * 0.05), 4), far = distance(vWorld, cameraPosition);
        float body = round_ * round_ * smoothstep(0.34, 0.72, cloud) * smoothstep(1.5, 6.0, far) * smoothstep(34.0, 14.0, far);
        gl_FragColor = vec4(fogColour(normalize(vWorld - cameraPosition)) * 1.06, body * 0.55);
      }`,
  });
  for (let k = 0; k < count; k++) {
    const a = k * 2.399, r = 5 + 20 * Math.sqrt((k + 0.5) / count), u = 24 + r * Math.abs(Math.cos(a)), v = r * Math.sin(a), bank = new THREE.Mesh(sheet, material);
    bank.scale.set(8 + 5 * Math.sin(k * 7.1), 2.2 + 0.9 * Math.sin(k * 3.3), 1);
    Object.assign(bank, { frustumCulled: false, renderOrder: 4, home: [u, v], pace: 0.10 + 0.05 * Math.sin(k * 5.7) });
    bank.position.copy(at(u, v, ground(u, v) + 0.8));
    group.add(bank);
  }
  group.update = (time) => {
    for (const bank of group.children) {
      const [u, v] = bank.home, drifted = ((v + 30 + time * bank.pace) % 60) - 30;
      bank.position.copy(at(u, drifted, ground(u, drifted) + 0.9));
    }
  };
  return group;
}

/** Two people and a cart, seen from behind, always about as far off as anything can be seen. */
export class Travellers {
  constructor({ road, height }) {
    Object.assign(this, { road, height, along: 9, next: 0, phase: 0, last: null });
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(3.0, 2.25), drawn({
      transparent: true, depthWrite: false,
      uniforms: { uStep: { value: 0 }, uThere: { value: 0 } },
      vertexShader: 'varying vec2 vSpot; varying vec3 vWorld; void main() { vSpot = vec2(position.x, position.y + 1.125); vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vSpot; varying vec3 vWorld; uniform float uStep, uThere; ${ASH}
        float limb(vec2 p, vec2 a, vec2 b, float r, float s) { vec2 d = b - a; float t = clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0); return length(p - a - d * t) - mix(r, s, t); }
        float person(vec2 p, float gait, float bulk) {
          float swing = sin(gait) * 0.055, lift = max(sin(gait), 0.0) * 0.05, drop = max(-sin(gait), 0.0) * 0.05, bob = 0.016 * abs(cos(gait));
          p.y -= bob;
          float d = limb(p, vec2(-0.075, 0.82), vec2(-0.10 - swing * 0.3, 0.05 + lift), 0.095, 0.060);
          d = min(d, limb(p, vec2(0.075, 0.82), vec2(0.10 - swing * 0.3, 0.05 + drop), 0.095, 0.060));
          d = min(d, limb(p, vec2(0.0, 0.72), vec2(0.0, 1.38), 0.17, 0.16));
          d = min(d, limb(p, vec2(-0.03, 1.02), vec2(-0.02, 1.42), 0.19 * bulk, 0.17 * bulk));
          d = min(d, limb(p, vec2(-0.20, 1.40), vec2(-0.29, 0.92), 0.068, 0.050)); d = min(d, limb(p, vec2(0.20, 1.40), vec2(0.30, 0.95), 0.068, 0.050));
          d = min(d, limb(p, vec2(0.0, 1.60), vec2(0.012, 1.67), 0.108, 0.115));
          return d;
        }
        void main() {
          float d = person(vSpot + vec2(0.35, 0.0), uStep, 1.0), small = 0.66;
          d = min(d, person((vSpot - vec2(0.36, 0.0)) / small, uStep * 1.45 + 1.0, 0.72) * small);
          vec2 cart = vSpot + vec2(0.35, 0.0);
          vec2 box = abs(cart - vec2(0.02, 0.82)) - vec2(0.33, 0.24); d = min(d, length(max(box, 0.0)) + min(max(box.x, box.y), 0.0) - 0.04);
          d = min(d, limb(cart, vec2(-0.30, 0.55), vec2(-0.33, 0.07), 0.02, 0.04)); d = min(d, limb(cart, vec2(0.33, 0.55), vec2(0.36, 0.07), 0.02, 0.04));
          float wide = max(fwidth(vSpot.y) * 1.5, 0.012);
          gl_FragColor = vec4(throughAsh(vec3(0.012, 0.012, 0.013), vWorld), smoothstep(wide, -wide, d) * uThere);
        }`,
    }));
    this.mesh.frustumCulled = false;
  }

  update(time, u, v) {
    const { road, mesh } = this, [s, t] = road.along, delta = this.last === null ? 0 : Math.min(Math.max(time - this.last, 0), 0.1);
    this.last = time;
    const mine = (u - road.at[0]) * s + (v - road.at[1]) * t, near = mine + 19, far = mine + 37;
    if (time > this.next && this.along > far) Object.assign(this, { along: near + 3 });
    if (this.along > far && this.next < time) this.next = time + 20;
    this.along = Math.max(this.along + 0.55 * delta, near);
    this.phase += delta * 3.4;
    const across = 0.9, x = road.at[0] + this.along * s - across * t, y = road.at[1] + this.along * t + across * s;
    mesh.position.copy(at(x, y, this.height(x, y) + 1.15));
    mesh.rotation.y = Math.atan2(at(u, v, 0).x - mesh.position.x, at(u, v, 0).z - mesh.position.z);
    mesh.material.uniforms.uStep.value = this.phase;
    mesh.material.uniforms.uThere.value = THREE.MathUtils.smoothstep(far - this.along, 0, 5) * THREE.MathUtils.smoothstep(this.along - near, -0.01, 1);
  }
}
