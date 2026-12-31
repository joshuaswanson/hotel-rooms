import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const { doorZ } = ROOMS.ryokan;
const turn = (degrees) => (degrees * Math.PI) / 180;
const SUN = [48, 27].map(turn);
const STRIDE = 13;

/** The garden is laid out in metres out from the door, to the left of it, and up. */
export const at = (u, v, z) => new THREE.Vector3(WALL_BACK + u, z, doorZ - v);
export const place = (x, z) => [x - WALL_BACK, doorZ - z];

export const morning = {
  uTime: { value: 0 },
  uSky: { value: null },
  uSunward: { value: new THREE.Vector3(Math.cos(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1]), -Math.sin(SUN[0]) * Math.cos(SUN[1])) },
  uSunColour: { value: new THREE.Color(2.5, 2.12, 1.62) },
  uShade: { value: new THREE.Color(0.86, 0.95, 1.12) },
  uGlow: { value: 1.25 },
};

/** Light and air shared by everything out of doors that has no baked light of its own. */
export const MORNING = /* glsl */ `
uniform float uTime, uGlow; uniform vec3 uSunward, uSunColour, uShade; uniform sampler2D uSky;
${NOISE}
vec3 toWorld(vec3 p) { return vec3(p.x, p.z, -p.y); }
vec3 fromWorld(vec3 p) { return vec3(p.x - ${WALL_BACK.toFixed(2)}, ${doorZ.toFixed(2)} - p.z, p.y); }
vec3 decoded(vec3 coded) { vec3 c = pow(coded, vec3(2.2)); return c / max(1.0 - c, 0.02); }
vec3 skyColour(vec3 ray) {
  float up = asin(clamp(ray.y, 0.0, 1.0)) / 1.5707963;
  return decoded(textureLod(uSky, vec2(0.5 - atan(-ray.z, ray.x) / 6.2831853, 1.0 - up), 0.0).rgb);
}
vec3 aired(vec3 colour, float far) { return mix(vec3(1.12, 1.16, 1.18), colour, exp(-far * 0.0021)); }
`;

export const surface = (options) => new THREE.ShaderMaterial({ ...options, uniforms: { ...morning, ...options.uniforms } });

/** Twigs of blossom, leaf and needle, each a pair of crossed pictures. */
export function sprays(rows, { sprays: sheet, spraysNormal }, { still = false } = {}) {
  const geometry = new THREE.InstancedBufferGeometry();
  const corners = [], indices = [];
  for (const crossed of [0, 1]) {
    indices.push(...[0, 1, 2, 0, 2, 3].map((k) => k + 4 * crossed));
    corners.push(...[[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]].flatMap(([x, y]) => [x, y, crossed]));
  }
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3)).setIndex(indices);
  const data = new THREE.InstancedInterleavedBuffer(rows, STRIDE);
  const part = (name, size, offset) => geometry.setAttribute(name, new THREE.InterleavedBufferAttribute(data, size, offset));
  part('aPlace', 3, 0), part('aWay', 3, 3), part('aFacing', 3, 6), part('aKind', 4, 9);
  geometry.instanceCount = rows.length / STRIDE;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uSheet: { value: sheet }, uNormals: { value: spraysNormal }, uWind: { value: still ? 0 : 1 }, ...(still && { uShade: { value: new THREE.Color(1.25, 0.98, 0.76) } }) },
    vertexShader: /* glsl */ `
      attribute vec3 aPlace, aWay, aFacing; attribute vec4 aKind; uniform float uWind;
      varying vec2 vUv; varying vec3 vRight, vUp, vOut, vWorld; varying vec3 vLight, vTint;
      ${MORNING}
      void main() {
        float kind = aKind.y; vec2 corner = position.xy;
        vec3 way = normalize(aWay), side = normalize(cross(aFacing, way)), out_ = aFacing;
        if (kind > 8.5) { side = vec3(0.0, 0.0, 1.0); if (position.z > 0.5) way = cross(side, way); out_ = cross(way, side); }
        else if (position.z > 0.5) { out_ = -side; side = aFacing; }
        vec3 middle = toWorld(aPlace) + vec3(${WALL_BACK.toFixed(2)}, 0.0, ${doorZ.toFixed(2)});
        float gust = 0.55 + 0.45 * sin(uTime * 0.31 + middle.x * 0.12);
        float phase = dot(middle, vec3(0.7, 1.3, 0.9));
        vec3 sway = vec3(sin(uTime * 1.1 + phase), 0.45 * sin(uTime * 1.7 + phase * 1.3), cos(uTime * 0.9 + phase)) * 0.016 * gust * uWind;
        sway += vec3(sin(uTime * 4.7 + phase * 9.0), cos(uTime * 5.3 + phase * 7.0), 0.0) * 0.004 * gust * uWind * (corner.x + 0.5);
        if (kind > 8.5) sway *= corner.y + 0.5;
        vRight = toWorld(way); vUp = toWorld(side); vOut = toWorld(out_);
        vWorld = middle + (vRight * corner.x + vUp * corner.y) * aKind.x + sway;
        vUv = (vec2(mod(kind, 4.0), floor(kind / 4.0)) + vec2(0.5 + corner.x, 0.5 - corner.y) * 0.996 + 0.002) / vec2(4.0, 3.0);
        vLight = vec3(aKind.z, aKind.w, fract(phase * 3.7));
        vTint = kind > 8.5 ? vec3(0.27, 0.31, 0.2) : kind > 6.5 && kind < 7.5 ? vec3(0.55, 0.62, 0.5) : kind > 4.5 && kind < 5.5 ? vec3(0.62, 0.66, 0.55) : vec3(1.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vTint; varying vec2 vUv; varying vec3 vRight, vUp, vOut, vWorld, vLight; uniform sampler2D uSheet, uNormals;
      ${MORNING}
      void main() {
        vec2 texels = vUv * vec2(2048.0, 1536.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uSheet, vUv);
        float cover = painted.a * (1.0 + 0.26 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 bend = texture2D(uNormals, vUv).rgb * 2.0 - 1.0;
        vec3 toward = dot(vOut, cameraPosition - vWorld) < 0.0 ? -vOut : vOut;
        vec3 normal = normalize(vRight * bend.x + vUp * bend.y + toward * bend.z);
        float facing = dot(normal, uSunward);
        vec3 paint = pow(painted.rgb, vec3(2.2)) * (0.9 + 0.2 * vLight.z) * vTint;
        vec3 glowing = paint * (0.55 + 0.9 * paint);
        vec3 light = uSunColour * vLight.x * (0.72 * max(facing, 0.0) + 0.12) + uShade * vLight.y * (0.62 + 0.3 * normal.y);
        vec3 through = uSunColour * vLight.x * (0.35 + 0.65 * max(-facing, 0.0)) + uShade * vLight.y * 0.45;
        gl_FragColor = vec4(paint * light + glowing * through * 0.75, cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}
