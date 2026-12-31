import * as THREE from 'three';
import { AIR, storm } from './gale.js';

const HEART = /* glsl */ `
  uniform vec3 uHeart;
  /** How squarely one of the two beams points at you. */
  float dazzle() { vec3 away = cameraPosition - uHeart; float far = length(away.xz), square = abs(dot(away.xz / max(far, 1e-3), uBeam)); return (0.75 * pow(square, 90.0) + 0.25 * pow(square, 14.0)) * mix(0.30, 1.0, smoothstep(0.9, 0.25, abs(away.y) / max(far, 1e-3))); }`;

/** Cut glass around a burning lamp: every ring bends its own picture of the flame, the floor and the sky. */
export function cutGlass(heart) {
  return new THREE.ShaderMaterial({
    name: 'lens', side: THREE.DoubleSide, transparent: true,
    uniforms: { ...storm, uHeart: { value: heart } },
    vertexShader: 'varying vec3 vWorld, vNormal_; void main() { vec4 p = modelMatrix * vec4(position, 1.0); vWorld = p.xyz; vNormal_ = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * p; }',
    fragmentShader: /* glsl */ `
      precision highp float; varying vec3 vWorld, vNormal_; ${AIR} ${HEART}
      vec3 beyond(vec3 from, vec3 ray) {
        vec3 way = uHeart - from; float along = max(dot(way, ray), 0.0), miss = length(way - ray * along);
        vec3 room = mix(vec3(0.075, 0.045, 0.022), dimSky(vec3(ray.x, max(ray.y, 0.02), ray.z)), smoothstep(-0.32, -0.12, ray.y));
        room = mix(room, vec3(0.16, 0.135, 0.10), smoothstep(0.42, 0.6, ray.y));
        return room + vec3(1.0, 0.70, 0.36) * (7.5 * exp(-miss * miss * 150.0) + 1.15 * exp(-miss * 4.6)) * step(0.001, along);
      }
      void main() {
        vec3 ray = normalize(vWorld - cameraPosition), normal = normalize(vNormal_); normal *= -sign(dot(normal, ray));
        float facing = clamp(-dot(normal, ray), 0.0, 1.0), sheen = 0.04 + 0.96 * pow(1.0 - facing, 5.0);
        vec3 seen; for (int k = 0; k < 3; k++) seen[k] = beyond(vWorld, normalize(ray * 0.55 - normal * (0.72 + 0.05 * float(k)) * (1.0 - 0.5 * facing)))[k];
        vec3 colour = seen * vec3(0.74, 0.93, 0.84) + beyond(vWorld, reflect(ray, normal)) * sheen;
        colour += vec3(1.0, 0.84, 0.58) * dazzle() * (0.9 + 4.2 * facing * facing);
        gl_FragColor = vec4(colour, 0.80 + 0.20 * sheen);
      }`,
  });
}

/** The burning mantle, with the glow and the long rays that fill your eye as a beam comes round. */
export function mantle(heart) {
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...storm, uHeart: { value: heart } },
    vertexShader: /* glsl */ `
      varying vec2 vUv; varying float vFlare; uniform vec2 uBeam; ${HEART}
      void main() {
        vec4 centre = viewMatrix * vec4(uHeart, 1.0); vFlare = dazzle(); vUv = position.xy * (1.6 + 0.16 * length(centre.xyz) + 1.6 * vFlare);
        gl_Position = projectionMatrix * (centre + vec4(vUv, 0.0, 0.0));
      }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying vec2 vUv; varying float vFlare; uniform vec3 uHeart;
      void main() {
        float reach = 1.6 + 0.16 * distance(cameraPosition, uHeart) + 1.6 * vFlare, r = length(vUv), flame = smoothstep(1.0, 0.35, length(vUv / vec2(0.045, 0.085)));
        float edge = max(1.0 - r / reach, 0.0), halo = edge * edge * (0.55 * exp(-r * 4.5) + 0.10 * exp(-r * 1.3)), turn = atan(vUv.y, vUv.x);
        float rays = pow(abs(cos(turn * 3.0 + 0.4)), 60.0) * 0.6 + pow(abs(cos(turn * 7.0 + 1.9)), 40.0) * 0.25;
        gl_FragColor = vec4(vec3(1.0, 0.80, 0.50) * (flame * 7.0 + halo * (1.0 + 7.0 * vFlare) + rays * edge * edge * exp(-r * 1.5) * vFlare * 0.9), 1.0);
      }`,
  }));
  glow.frustumCulled = false;
  glow.position.copy(heart);
  glow.renderOrder = 11;
  return glow;
}
