import * as THREE from 'three';
import { CAUSTICS } from './glsl.js';
import { ROOMS } from './layout.js';

export const { shift: SHIFT, doorZ: DOOR_Z } = ROOMS.ocean;
/** In the sea's own coordinates, which move along the corridor with the door. */
export const WINDOW = new THREE.Vector3(ROOMS.ocean.min[0], 1.69, DOOR_Z - SHIFT);

export const shared = { uTime: { value: 0 } };

/** Light and haze common to everything in the water. */
export const WATER = /* glsl */ `
uniform float uTime;
${CAUSTICS}
vec3 waterColour(vec3 ray) {
  float up = ray.y;
  vec3 deep = vec3(0.0015, 0.017, 0.032), middle = vec3(0.006, 0.092, 0.135), bright = vec3(0.06, 0.40, 0.45);
  vec3 tone = mix(deep, middle, smoothstep(-0.55, 0.12, up));
  tone = mix(tone, bright, smoothstep(0.05, 0.95, up));
  float glow = max(dot(ray, normalize(vec3(-0.45, 0.82, 0.2))), 0.0);
  return tone + vec3(0.18, 0.55, 0.55) * (pow(glow, 5.0) * 0.32 + pow(glow, 40.0) * 0.9);
}
vec3 throughWater(vec3 colour, vec3 world) {
  vec3 ray = world - cameraPosition;
  float distance_ = length(ray);
  vec3 absorb = exp(-distance_ * vec3(0.092, 0.034, 0.029));
  return colour * absorb + waterColour(ray / distance_) * (1.0 - exp(-distance_ * 0.043));
}
vec3 seaLight(vec3 normal, vec3 world) {
  float top = clamp(normal.y * 0.62 + 0.38, 0.0, 1.0);
  float web = caustics(world.xz * 0.42 + world.y * 0.16, uTime * 0.7);
  vec3 sun = vec3(0.66, 1.12, 1.05) * max(normal.y * 0.85 + normal.x * -0.25 + 0.12, 0.0) * (0.38 + 1.9 * web);
  vec3 ambient = mix(vec3(0.02, 0.10, 0.13), vec3(0.16, 0.44, 0.48), top);
  vec3 cabin = vec3(1.0, 0.62, 0.32) * 0.5 / (1.0 + 0.32 * dot(world - vec3(${WINDOW.x.toFixed(1)}, 1.7, ${DOOR_Z.toFixed(1)}), world - vec3(${WINDOW.x.toFixed(1)}, 1.7, ${DOOR_Z.toFixed(1)})));
  return sun + ambient + cabin * max(normal.x * 0.6 + 0.4, 0.0);
}
`;
