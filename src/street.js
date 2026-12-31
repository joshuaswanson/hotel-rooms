import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.hideout.doorZ;
/** Hideout floor plan (in from the door, to the left, up) to world space. */
export const at = (out, across, up) => new THREE.Vector3(-WALL_BACK - out, up, DOOR_Z + across);
export const DEPTH = 7.2;

/** The street lies this much above the floor indoors. */
export const GRADE = 0.25;
export const LAMP = at(15.6, 2.9, 5 + GRADE);
const AIM = at(DEPTH, 0.12, 1.42);
const FACE_X = at(DEPTH + 0.1, 0, 0).x;

/** Looks at the boarded wall from the street lamp: whatever it sees is lit, whatever crosses it casts a shadow indoors. */
export const lampEye = new THREE.PerspectiveCamera(14.5, 2.6, 5, 24);
lampEye.position.copy(LAMP);
lampEye.lookAt(AIM);
lampEye.updateMatrixWorld();

export const beam = {
  uLampAt: { value: LAMP },
  uLampView: { value: new THREE.Matrix4().multiplyMatrices(lampEye.projectionMatrix, lampEye.matrixWorldInverse) },
  uStill: { value: null },
  uMoving: { value: null },
  uLampPower: { value: 1 },
};

export const LAMP_VIEW = /* glsl */ `
uniform mat4 uLampView; uniform vec3 uLampAt; uniform float uLampPower;
uniform highp sampler2D uStill; uniform sampler2D uMoving;
const vec3 LAMP_COLOUR = vec3(0.70, 1.0, 0.93);
const vec2 LAMP_NEAR_FAR = vec2(5.0, 24.0);
float lampRange(float z) { return LAMP_NEAR_FAR.x * LAMP_NEAR_FAR.y / (LAMP_NEAR_FAR.y - z * (LAMP_NEAR_FAR.y - LAMP_NEAR_FAR.x)); }
vec4 fromLamp(vec3 world) { vec4 clip = uLampView * vec4(world, 1.0); return vec4(clip.xyz / clip.w * 0.5 + 0.5, clip.w); }
`;

/** Lamplight on a surface indoors, softened with distance from whatever cast the shadow. */
export const STREET_LIGHT = /* glsl */ `
${LAMP_VIEW}
vec3 streetLight(vec3 world) {
  vec4 seen = fromLamp(world);
  if (any(greaterThan(abs(seen.xy - 0.5), vec2(0.5))) || world.x < ${(FACE_X - 0.05).toFixed(3)}) return vec3(0.0);
  float past = max(world.x - ${FACE_X.toFixed(3)}, 0.0);
  float spread = 0.0011 + 0.0011 * past, mist = 0.004 + 0.0022 * past;
  float turn = 6.283 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float open_ = 0.0, clear = 0.0;
  for (int k = 0; k < 14; k++) {
    float r = sqrt((float(k) + 0.5) / 14.0), a = turn + float(k) * 2.39996;
    vec2 way = vec2(cos(a), sin(a) * 2.6) * r;
    open_ += step(seen.w - 0.035, lampRange(texture2D(uStill, seen.xy + way * spread).r));
    clear += texture2D(uMoving, seen.xy + way * mist).r;
  }
  vec3 gap = uLampAt - world;
  return LAMP_COLOUR * uLampPower * 2600.0 / dot(gap, gap) * (open_ / 14.0) * (clear / 14.0);
}
`;

const night = { uLampAt: beam.uLampAt, uLampPower: beam.uLampPower, uTime: { value: 0 } };

/** Fog that is lit by the lamp all the way along the line of sight, and only lies outdoors. Every opening faces the street, so nothing shows the other way. */
const FOG = /* glsl */ `
uniform vec3 uLampAt; uniform float uLampPower, uTime;
${NOISE}
const float THICK = 0.075;
vec3 nightGlow(vec3 ray) { return mix(vec3(0.012, 0.024, 0.026), vec3(0.030, 0.056, 0.056), smoothstep(0.5, -0.02, ray.y)); }
vec3 throughFog(vec3 colour, vec3 world) {
  vec3 way = world - cameraPosition;
  float whole = length(way);
  vec3 ray = way / whole;
  if (ray.x >= 0.0) return vec3(0.0);
  float indoors = clamp((${FACE_X.toFixed(3)} - cameraPosition.x) / ray.x, 0.0, whole);
  float reach = max(whole - indoors - 0.8, 0.0);
  vec3 start = cameraPosition + ray * indoors;
  float clear = exp(-THICK * reach);
  float bank = noise3(vec3(ray.y * 5.0, ray.z * 3.2, uTime * 0.05) + vec3(0.0, uTime * 0.03, 3.0)) + 0.5 * noise3(vec3(ray.y * 11.0, ray.z * 7.0 + uTime * 0.09, 7.0));
  vec3 q = start - uLampAt;
  float b = dot(ray, q), s = inversesqrt(max(dot(q, q) - b * b, 2e-3));
  float air = s * (atan((reach + b) * s) - atan(b * s));
  vec3 veil = nightGlow(ray) * (1.0 - clear) * (0.62 + 0.55 * bank);
  veil += vec3(0.70, 1.0, 0.93) * uLampPower * (0.42 * air / (1.0 + 0.3 * air)) * (0.75 + 0.33 * bank);
  return colour * clear + veil;
}
vec3 outdoorLight(vec3 world, vec3 normal) {
  vec3 gap = uLampAt - world;
  float far2 = dot(gap, gap);
  return vec3(0.05, 0.075, 0.08) * (0.6 + 0.4 * normal.y) + vec3(0.70, 1.0, 0.93) * uLampPower * 26.0 * max(dot(normal, gap / sqrt(far2)), 0.0) / (far2 + 1.0);
}
`;

const VERTEX = /* glsl */ `
#include <common>
#include <skinning_pars_vertex>
varying vec3 vWorld, vNormal_; varying vec2 vUv_;
void main() {
  vUv_ = uv;
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <skinning_vertex>
  vec4 world = modelMatrix * vec4(transformed, 1.0);
  vWorld = world.xyz;
  vNormal_ = mat3(modelMatrix) * objectNormal;
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

function outdoors({ map, color, name }, lifeless) {
  return new THREE.ShaderMaterial({
    name,
    side: THREE.DoubleSide,
    defines: { ...(map && { MAPPED: '' }), ...(lifeless && { LIFELESS: '' }) },
    uniforms: { ...night, uMap: { value: map }, uTint: { value: color } },
    vertexShader: VERTEX,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vNormal_; varying vec2 vUv_; uniform sampler2D uMap; uniform vec3 uTint;
      ${FOG}
      void main() {
        vec4 skin = vec4(uTint, 1.0);
        #ifdef MAPPED
          skin *= texture2D(uMap, vUv_);
          if (skin.a < 0.4) discard;
        #endif
        #ifdef LIFELESS
          skin.rgb = mix(vec3(dot(skin.rgb, vec3(0.3, 0.59, 0.11))), skin.rgb, 0.3) * vec3(0.42, 0.40, 0.34);
        #endif
        vec3 normal = normalize(vNormal_) * (gl_FrontFacing ? 1.0 : -1.0);
        ${name === 'lampglass' ? 'vec3 lit = vec3(0.8, 1.0, 0.95) * 16.0 * uLampPower;' : 'vec3 lit = skin.rgb * outdoorLight(vWorld, normal);'}
        gl_FragColor = vec4(throughFog(lit, vWorld), 1.0);
      }`,
  });
}

function sky() {
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(70, 32, 16),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      uniforms: night,
      vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec3 vWorld;
        ${FOG}
        void main() { gl_FragColor = vec4(throughFog(nightGlow(normalize(vWorld - cameraPosition)), vWorld), 1.0); }`,
    }),
  );
  mesh.position.copy(at(12, 0, 0));
  return mesh;
}

export class Street {
  constructor(model) {
    this.group = new THREE.Group();
    this.skins = new Map();
    this.dress(model);
    model.position.y += GRADE;
    this.group.add(sky(), model);
  }

  dress(root, lifeless = false) {
    root.traverse((node) => {
      if (!node.isMesh) return;
      if (!this.skins.has(node.material)) this.skins.set(node.material, outdoors(node.material, lifeless));
      node.material = this.skins.get(node.material);
    });
  }

  /** The lamp is failing: long steady spells, then a stutter. */
  update(time) {
    night.uTime.value = time;
    const spell = Math.sin(time * 0.37) + Math.sin(time * 0.83 + 2) + Math.sin(time * 0.151 + 4);
    const stutter = spell > 1.75 ? (Math.sin(time * 41) * Math.sin(time * 23.7) > -0.1 ? 1 : 0.18) : 1;
    beam.uLampPower.value = stutter * (0.96 + 0.04 * Math.sin(time * 9.1) * Math.sin(time * 5.3));
  }
}
