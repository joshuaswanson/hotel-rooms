import * as THREE from 'three';
import { NOISE } from './glsl.js';

const vec = ({ x, y, z }) => `vec3(${[x, y, z].map((n) => n.toFixed(4)).join(', ')})`;

/** Flames marched through a box over a grate at `at`, whose open side looks along z towards `front`. `uFan` is how high they burn. */
export function blaze({ at, scale = 1, front = 1 }) {
  const size = new THREE.Vector3(0.98, 0.98, 0.42).multiplyScalar(scale), centre = at.clone().add(new THREE.Vector3(0, size.y / 2, 0));
  const low = centre.clone().addScaledVector(size, -0.5), high = centre.clone().addScaledVector(size, 0.5);
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uTime: { value: 0 }, uFan: { value: 1 } },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform float uTime, uFan;
      ${NOISE}
      const vec3 LOW = ${vec(low)}, HIGH = ${vec(high)}, GRATE = ${vec(at)};
      const float SCALE = ${scale.toFixed(3)};
      float flame(vec3 p) {
        vec3 q = (p - GRATE) / SCALE;
        float h = q.y / 0.92 / uFan;
        vec3 flow = vec3(q.x * 6.2, q.y * 3.4 - uTime * 2.7, q.z * 6.2);
        float lick = noise3(vec3(q.x * 4.6 + 3.0, uTime * 0.9, q.z * 3.0));
        q.x += (noise3(flow * 0.8 + 7.0) - 0.5) * 0.34 * h;
        q.z += (noise3(flow * 0.8 + 19.0) - 0.5) * 0.16 * h;
        float tall = (0.60 + 0.75 * lick) * exp(-pow(q.x / 0.36, 4.0));
        float body = 1.0 - length(vec2(q.x / 0.44, q.z / 0.17)) * (0.60 + 0.55 * h);
        float tongues = 1.0 - abs(noise3(vec3(q.x * 13.0, q.y * 4.6 - uTime * 3.2, q.z * 9.0)) * 2.0 - 1.0);
        return smoothstep(0.05, 0.36, body * smoothstep(tall, tall * 0.28, h) - 0.40 * fbm(flow, 3) - 0.42 * tongues * (0.25 + h) + 0.10) * smoothstep(0.0, 0.05, h);
      }
      void main() {
        vec3 ray = normalize(vWorld - cameraPosition);
        vec3 a = (LOW - cameraPosition) / ray, b = (HIGH - cameraPosition) / ray;
        vec3 near = min(a, b), far = max(a, b);
        float start = max(max(near.x, max(near.y, near.z)), 0.0), end = min(far.x, min(far.y, far.z));
        if (${front > 0 ? 'cameraPosition.z < HIGH.z' : 'cameraPosition.z > LOW.z'} || end <= start) discard;
        const int STEPS = 18;
        float pace = (end - start) / float(STEPS), jitter = hash31(vec3(gl_FragCoord.xy, uTime));
        vec3 glow = vec3(0.0);
        float thick = 0.0;
        for (int k = 0; k < STEPS; k++) {
          vec3 p = cameraPosition + ray * (start + (float(k) + jitter) * pace);
          float heat = flame(p);
          float h = (p.y - LOW.y) / (0.98 * SCALE);
          vec3 tone = mix(vec3(1.0, 0.09, 0.008), vec3(1.0, 0.32, 0.045), smoothstep(0.05, 0.6, heat));
          tone = mix(tone, vec3(1.0, 0.56, 0.16), smoothstep(0.55, 1.0, heat) * (1.0 - 0.7 * h));
          tone = mix(tone, vec3(0.10, 0.20, 0.9), 0.35 * smoothstep(0.1, 0.0, h) * (1.0 - heat));
          glow += tone * heat * pace / SCALE * 7.5;
          thick += heat * pace / SCALE;
        }
        gl_FragColor = vec4(glow, clamp(thick * 1.8, 0.0, 0.55));
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(size.x, size.y, size.z), material);
  mesh.position.copy(centre);
  mesh.renderOrder = 7;
  return mesh;
}

/** What the logs throw up. `pixel` is a uniform with the size of a pixel a metre away. */
export function sparks({ at, count, pixel, scale = 1 }) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.Float32BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uPixel: pixel },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime, uPixel; varying float vHeat;
      void main() {
        float beat = uTime * (0.32 + 0.4 * aSeed.w) + aSeed.x * 9.0, age = fract(beat), turn = floor(beat) * 1.7 + aSeed.y * 20.0;
        vec3 p = vec3((fract(turn * 0.37) - 0.5) * 0.6, 0.12 + age * (0.5 + 0.5 * aSeed.z), (fract(turn * 0.71) - 0.5) * 0.2);
        p.xz += 0.05 * vec2(sin(age * 11.0 + turn), cos(age * 9.0 + turn)) * age;
        p = ${vec(at)} + p * ${scale.toFixed(3)};
        vHeat = (1.0 - age) * step(0.55, fract(turn * 0.53)) * (0.6 + 0.4 * sin(uTime * 40.0 + turn));
        vec4 view = viewMatrix * vec4(p, 1.0);
        gl_PointSize = max(0.0035 / (uPixel * -view.z), 1.3);
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: 'varying float vHeat; void main() { gl_FragColor = vec4(vec3(1.0, 0.38, 0.07) * vHeat * 5.0 * smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5)), 1.0); }',
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 8;
  return points;
}
