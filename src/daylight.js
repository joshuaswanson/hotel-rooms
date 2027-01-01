import * as THREE from 'three';
import { ROOMS, WALL_BACK } from './layout.js';

const { lerp, smoothstep, degToRad } = THREE.MathUtils;
const MAP = 4096;

/** One sun, one sky and one shadow shared by everything at the beach. */
export const daylight = {
  uTime: { value: 0 },
  uEvening: { value: 0 },
  uNight: { value: 0 },
  uExposure: { value: 1 },
  uSunDirection: { value: new THREE.Vector3(0.5, 0.7, 0.5) },
  uSunColour: { value: new THREE.Vector3() },
  uAmbient: { value: new THREE.Vector3() },
  uNoonSky: { value: null },
  uDuskSky: { value: null },
  uShadowMap: { value: null },
  uShadowMatrix: { value: new THREE.Matrix4() },
  uGroveMap: { value: null },
  uGroveMatrix: { value: new THREE.Matrix4() },
};

const AFTERNOON = new THREE.Vector3(5, 4.7, 4.2);
const GOLDEN = new THREE.Vector3(5.2, 3.5, 1.9);
const SUNSET = new THREE.Vector3(3.7, 1.55, 0.52);
const NOON_SKY = new THREE.Vector3(0.36, 0.46, 0.62);
const DUSK_SKY = new THREE.Vector3(0.46, 0.31, 0.42);

/** `evening` runs from 0 in the afternoon to 1 with the sun on the horizon. */
export function setEvening(evening) {
  const height = degToRad(2.3 + 45.8 * (1 - evening) ** 1.3);
  const turn = degToRad(lerp(40, 11, smoothstep(evening, 0, 1)));
  daylight.uSunDirection.value.set(Math.cos(height) * Math.cos(turn), Math.sin(height), Math.cos(height) * Math.sin(turn));
  daylight.uSunColour.value.copy(AFTERNOON).lerp(GOLDEN, smoothstep(evening, 0.2, 0.7)).lerp(SUNSET, smoothstep(evening, 0.68, 1));
  daylight.uEvening.value = smoothstep(evening, 0.3, 0.98);
  daylight.uNight.value = smoothstep(evening, 0.6, 0.95);
  daylight.uAmbient.value.copy(NOON_SKY).lerp(DUSK_SKY, daylight.uEvening.value);
}

export const SUN = /* glsl */ `
uniform vec3 uSunDirection, uSunColour, uAmbient;
uniform float uEvening, uNight, uExposure;
uniform highp sampler2DShadow uShadowMap, uGroveMap;
uniform mat4 uShadowMatrix, uGroveMatrix;
/** The beach stops at the hotel wall, whatever grows or drifts across it. */
void keepOutOfHallway(vec3 world) { if (world.x < ${(WALL_BACK - 0.01).toFixed(2)} && world.x > -3.0 && world.y > -0.2 && world.y < 3.0) discard; }
float groveShade(vec3 world, vec3 facing, float turn) {
  vec3 spot = (uGroveMatrix * vec4(world + facing * 0.09, 1.0)).xyz;
  if (any(lessThan(spot, vec3(0.002))) || any(greaterThan(spot, vec3(0.998)))) return 1.0;
  float sum = 0.0;
  for (int k = 0; k < 5; k++) {
    float r = sqrt((float(k) + 0.5) / 5.0), a = float(k) * 2.39996 + turn;
    sum += texture(uGroveMap, vec3(spot.xy + vec2(cos(a), sin(a)) * r * ${(2 / MAP).toFixed(6)}, spot.z - 0.0007));
  }
  return sum / 5.0;
}
float sunShade(vec3 world, vec3 facing) {
  float turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  float grove = groveShade(world, facing, turn);
  vec3 spot = (uShadowMatrix * vec4(world + facing * 0.035, 1.0)).xyz;
  if (any(lessThan(spot, vec3(0.002))) || any(greaterThan(spot, vec3(0.998)))) return grove;
  float sum = 0.0;
  for (int k = 0; k < 9; k++) {
    float r = sqrt((float(k) + 0.5) / 9.0), a = float(k) * 2.39996 + turn;
    sum += texture(uShadowMap, vec3(spot.xy + vec2(cos(a), sin(a)) * r * ${(2.6 / MAP).toFixed(6)}, spot.z - 0.0009));
  }
  return min(sum / 9.0, grove);
}
`;

export const SKY = /* glsl */ `
uniform sampler2D uNoonSky, uDuskSky;
vec3 developed(vec3 coded) { vec3 t = pow(coded, vec3(2.2)); return t / (1.02 - t); }
vec3 skyAt(vec3 ray) {
  vec2 uv = vec2(0.5 + atan(ray.z, ray.x) / 6.2831853, clamp(asin(clamp(ray.y, -1.0, 1.0)) / 1.5707963, 0.002, 0.998));
  vec3 sky = mix(developed(textureLod(uNoonSky, uv, 0.0).rgb), developed(textureLod(uDuskSky, uv, 0.0).rgb), uEvening);
  sky /= 1.0 + 0.55 * uEvening * dot(sky, vec3(0.3, 0.5, 0.2));
  sky = mix(vec3(dot(sky, vec3(0.3, 0.5, 0.2))), sky, 1.0 + 0.35 * uEvening);
  float golden = 4.0 * uEvening * (1.0 - uEvening);
  sky *= mix(vec3(1.0), vec3(1.22, 0.98, 0.72), golden * exp(-ray.y * 3.0));
  float toward = max(dot(ray, uSunDirection), 0.0);
  return max(sky, 0.0) + uSunColour * (0.10 * pow(toward, 420.0) + 0.022 * pow(toward, 36.0));
}
vec3 sunDisc(vec3 ray) {
  float edge = mix(0.99996, 0.99982, uEvening);
  return uSunColour * mix(40.0, 7.0, uEvening) * smoothstep(edge - 0.00005, edge + 0.00002, dot(ray, uSunDirection));
}
vec3 hazed(vec3 colour, vec3 world) {
  vec3 ray = world - cameraPosition;
  float far_ = length(ray);
  ray /= far_;
  vec3 air = skyAt(normalize(vec3(ray.x, 0.035, ray.z)));
  return mix(colour, air / (1.0 + 0.5 * dot(air, vec3(0.333))), 1.0 - exp(-max(far_ - 30.0, 0.0) * 0.0011));
}
`;

export function skyDome() {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: daylight,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vRay;
      ${SUN} ${SKY}
      float spark(vec3 p) {
        vec3 cell = floor(p), spot = fract(p) - 0.5;
        float seed = fract(sin(dot(cell, vec3(12.98, 78.23, 37.72))) * 43758.5);
        return step(0.985, seed) * smoothstep(0.16, 0.0, length(spot)) * fract(seed * 91.7);
      }
      void main() {
        vec3 ray = normalize(vRay);
        vec3 colour = skyAt(ray) + sunDisc(ray);
        vec3 threshold = cameraPosition + ray * (${WALL_BACK.toFixed(2)} - cameraPosition.x) / ray.x;
        if (ray.x < 0.0 && abs(threshold.z - ${ROOMS.villa.doorZ.toFixed(1)}) < 0.6 && threshold.y > -0.1 && threshold.y < 2.3) colour = vec3(0.0);
        colour += vec3(0.8, 0.85, 1.0) * spark(ray * 90.0) * smoothstep(0.25, 0.8, ray.y) * uNight * 0.7;
        gl_FragColor = vec4(colour * uExposure, 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1300, 64, 40), material);
  dome.renderOrder = -30;
  dome.frustumCulled = false;
  return dome;
}

/** The sun's own view of the beach, redrawn as it moves and the palms sway. */
export class SunShadow {
  constructor(low, high, { map = daylight.uShadowMap, matrix = daylight.uShadowMatrix, reach = 12 } = {}) {
    this.corners = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => new THREE.Vector3(k & 1 ? high[0] : low[0], k & 2 ? high[1] : low[1], k & 4 ? high[2] : low[2]));
    this.centre = this.corners[0].clone().add(this.corners[7]).multiplyScalar(0.5);
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = false;
    this.camera = new THREE.OrthographicCamera();
    this.target = new THREE.WebGLRenderTarget(MAP, MAP, { format: THREE.RedFormat, depthTexture: new THREE.DepthTexture(MAP, MAP, THREE.UnsignedIntType), generateMipmaps: false });
    this.target.depthTexture.compareFunction = THREE.LessEqualCompare;
    this.target.depthTexture.minFilter = this.target.depthTexture.magFilter = THREE.LinearFilter;
    map.value = this.target.depthTexture;
    Object.assign(this, { matrix, reach });
    this.plain = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
  }

  cast(mesh, material = this.plain) {
    const shade = mesh.isInstancedMesh ? new THREE.InstancedMesh(mesh.geometry, material, mesh.count) : new THREE.Mesh(mesh.geometry, material);
    if (mesh.isInstancedMesh) shade.instanceMatrix = mesh.instanceMatrix;
    mesh.updateWorldMatrix(true, false);
    shade.matrixAutoUpdate = false;
    shade.matrixWorld.copy(mesh.matrixWorld);
    shade.frustumCulled = false;
    this.scene.add(shade);
    return shade;
  }

  render(renderer) {
    const { camera, centre } = this;
    camera.position.copy(centre).addScaledVector(daylight.uSunDirection.value, 60);
    camera.lookAt(centre);
    camera.updateMatrixWorld();
    const box = new THREE.Box3().setFromPoints(this.corners.map((corner) => corner.clone().applyMatrix4(camera.matrixWorldInverse)));
    Object.assign(camera, { left: box.min.x, right: box.max.x, bottom: box.min.y, top: box.max.y, near: -box.max.z - this.reach, far: -box.min.z });
    camera.updateProjectionMatrix();
    this.matrix.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(camera.projectionMatrix).multiply(camera.matrixWorldInverse);
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(this.target);
    renderer.clear();
    renderer.render(this.scene, camera);
    renderer.setRenderTarget(before);
  }
}
