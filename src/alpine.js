import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const { doorZ } = ROOMS.chalet;
const { degToRad, clamp } = THREE.MathUtils;
const SUN = [-130, 47.9].map(degToRad);
const NEAR = { u: 6.6, v: -14, step: 0.1 };
const TRACK = 30.5;

/** The alp is laid out in metres out from the hotel's door, to the left of it, and up. */
export const at = (u, v, z) => new THREE.Vector3(WALL_BACK + u, z, doorZ - v);
export const place = (x, z) => [x - WALL_BACK, doorZ - z];

export const trackAt = (v) => TRACK - 0.0016 * v * v - 0.0006 * v * Math.abs(v);
export const trackLevel = (v) => -7.6 + 0.022 * v;

export const june = {
  uTime: { value: 0 },
  uHotelInView: { value: false },
  uSky: { value: null },
  uTurf: { value: null },
  uTurfSpan: { value: new THREE.Vector4() },
  uSunward: { value: new THREE.Vector3(Math.cos(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1]), -Math.sin(SUN[0]) * Math.cos(SUN[1])) },
  uSunColour: { value: new THREE.Color(3.3, 2.92, 2.34) },
  uShade: { value: new THREE.Color(0.52, 0.68, 0.98) },
};

/** Light and air shared by everything on the alp that has no baked light of its own. */
export const JUNE = /* glsl */ `
uniform float uTime; uniform bool uHotelInView; uniform vec3 uSunward, uSunColour, uShade; uniform sampler2D uSky, uTurf; uniform vec4 uTurfSpan;
${NOISE}
vec3 toWorld(vec3 p) { return vec3(p.x + ${WALL_BACK.toFixed(2)}, p.z, ${doorZ.toFixed(2)} - p.y); }
vec3 fromWorld(vec3 p) { return vec3(p.x - ${WALL_BACK.toFixed(2)}, ${doorZ.toFixed(2)} - p.z, p.y); }
vec3 decoded(vec3 coded) { vec3 c = pow(coded, vec3(2.2)); return c / max(1.0 - c, 0.02); }
vec3 skyColour(vec3 ray) { return decoded(textureLod(uSky, vec2(0.5 - atan(-ray.z, ray.x) / 6.2831853, 1.0 - asin(clamp(ray.y, 0.0, 1.0)) / 1.5707963), 0.0).rgb); }
/** The hill behind the house runs where the hotel's corridor is. */
bool inHotel(vec3 world) { return uHotelInView && world.x < 1.42; }
/** Height, sun, open sky and trodden earth of the meadow, by place. */
vec2 turfSpot(vec2 p) { return (p - uTurfSpan.xy) / uTurfSpan.zw; }
vec4 turfAt(vec2 p) { return textureLod(uTurf, turfSpot(p), 0.0); }
float gustAt(vec2 p) { return 0.5 + 0.5 * sin(uTime * 0.9 - p.x * 0.32 - p.y * 0.45 + 1.8 * sin(p.y * 0.17 + uTime * 0.21)); }
vec3 aired(vec3 colour, float far) { return mix(vec3(0.62, 0.76, 0.95), colour, exp(-far * 0.0011)); }
`;

export const surface = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...june, ...options.uniforms } });

/** The surveyed part of the meadow, for shaders and for feet. */
export class Turf {
  constructor(buffer) {
    const data = new Float32Array(buffer);
    [this.wide, this.tall] = data;
    this.field = data.subarray(2);
    const texture = new THREE.DataTexture(Uint16Array.from(this.field, THREE.DataUtils.toHalfFloat), this.wide, this.tall, THREE.RGBAFormat, THREE.HalfFloatType);
    Object.assign(texture, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
    june.uTurf.value = texture;
    june.uTurfSpan.value.set(NEAR.u - NEAR.step / 2, NEAR.v - NEAR.step / 2, this.wide * NEAR.step, this.tall * NEAR.step);
  }

  height(u, v) {
    const x = clamp((u - NEAR.u) / NEAR.step, 0, this.wide - 1.001), y = clamp((v - NEAR.v) / NEAR.step, 0, this.tall - 1.001);
    const i = Math.floor(x), j = Math.floor(y), s = x - i, t = y - j, h = (a, b) => this.field[4 * ((j + b) * this.wide + i + a)];
    return (h(0, 0) * (1 - s) + h(1, 0) * s) * (1 - t) + (h(0, 1) * (1 - s) + h(1, 1) * s) * t;
  }

  trodden(u, v) {
    const i = clamp(Math.round((u - NEAR.u) / NEAR.step), 0, this.wide - 1), j = clamp(Math.round((v - NEAR.v) / NEAR.step), 0, this.tall - 1);
    return this.field[4 * (j * this.wide + i) + 3];
  }
}
