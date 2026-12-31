import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { WATER, shared } from './water.js';

const LAPPETS = 32;
const TENTACLES = 24;
const ARMS = 4;

/** How a sea nettle swims: a quick squeeze, a slow release, and everything below trailing behind in time. */
const SWIMMING = /* glsl */ `
attribute vec3 aHome; attribute vec4 aLife;
float cycle(float t) { return fract(t * aLife.z + aLife.x); }
float squeeze(float t) { float f = cycle(t); return smoothstep(0.0, 0.24, f) * (1.0 - smoothstep(0.24, 0.92, f)); }
vec3 centre(float t) {
  float p = aLife.x * 40.0, f = cycle(t);
  vec3 drift = vec3(0.8 * sin(t * 0.045), 0.45 * sin(t * 0.06), 1.3 * cos(t * 0.038)) + 0.2 * vec3(sin(t * 0.09 + p), sin(t * 0.11 + p * 1.7), cos(t * 0.08 + p * 0.6));
  return aHome + drift + vec3(0.0, 0.42 * aLife.y * (smoothstep(0.04, 0.5, f) - f), 0.0);
}
mat3 posture(float t) {
  float p = aLife.x * 40.0;
  vec3 up = normalize(vec3(0.42 * sin(t * 0.13 + p), 1.0, 0.42 * cos(t * 0.11 + p * 1.3)));
  vec3 right = normalize(cross(up, vec3(0.0, 0.0, 1.0)));
  return mat3(right, up, cross(right, up));
}
vec3 bell(float around, float down, float t) {
  float grip = squeeze(t - 0.16 * down);
  float scallop = 0.13 * smoothstep(0.86, 1.0, down) * (1.0 - pow(abs(sin(around * ${(LAPPETS / 2).toFixed(1)})), 0.7));
  float bend = down * 1.86 - scallop;
  float radius = sin(bend) * (1.0 + 0.012 * cos(around * 16.0) * down);
  float height = 0.60 * cos(bend) + 0.05 * exp(-bend * bend * 3.0);
  radius *= 1.0 - 0.27 * grip * smoothstep(0.1, 1.0, down);
  height += 0.13 * grip * (1.0 - down) - 0.16 * grip * down * down;
  radius += 0.02 * sin(around * 3.0 + t * 0.7) * down;
  return vec3(cos(around) * radius, height, sin(around) * radius);
}
vec3 trailing(vec3 root, float reach, float lag, float t) {
  float then = t - reach * lag;
  float spread = 1.0 - 0.55 * smoothstep(0.0, 2.4, reach);
  vec3 hung = vec3(root.x * spread, root.y - reach, root.z * spread);
  return centre(then) + posture(then) * hung * aLife.y;
}
`;

const vertexCommon = `uniform float uTime; varying vec3 vWorld, vFacing; varying vec4 vPart; varying float vHue;\n${SWIMMING}`;

const fragmentCommon = `varying vec3 vWorld, vFacing; varying vec4 vPart; varying float vHue;\n${WATER} ${NOISE}
const vec3 SUNWARD = vec3(-0.443, 0.807, 0.197);
vec3 lightInside(vec3 view) {
  float web = caustics(vWorld.xz * 0.42 + vWorld.y * 0.16, uTime * 0.7);
  return vec3(0.42, 0.66, 0.66) + vec3(0.75, 0.95, 0.88) * (0.35 + 0.8 * web) + vec3(0.8, 0.9, 0.8) * pow(max(dot(-view, SUNWARD), 0.0), 3.0);
}`;

function nettleMaterial(vertex, fragment, options = {}) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: shared, ...options,
    vertexShader: `${vertexCommon}\n${vertex}`,
    fragmentShader: `${fragmentCommon}\n${fragment}`,
  });
}

/** A sheet of (u, v) pairs, with `id` for which strand it belongs to. */
function lattice(columns, rows, copies, seed) {
  const part = [], index = [];
  for (let id = 0; id < copies; id++) {
    const first = part.length / 4;
    const own = seed();
    for (let r = 0; r <= rows; r++) for (let c = 0; c <= columns; c++) part.push(c / columns, r / rows, id, own);
    for (let r = 0; r < rows; r++) for (let c = 0; c < columns; c++) {
      const a = first + r * (columns + 1) + c;
      index.push(a, a + columns + 1, a + 1, a + 1, a + columns + 1, a + columns + 2);
    }
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((part.length / 4) * 3), 3));
  geometry.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 4));
  geometry.setIndex(index);
  return geometry;
}

const bellVertex = (scale, extent) => /* glsl */ `
  attribute vec4 aPart;
  void main() {
    float around = aPart.x * 6.2831853, down = max(aPart.y, 0.004) * ${extent.toFixed(2)};
    vec3 here = bell(around, down, uTime);
    vec3 beside = bell(around + 0.02, down, uTime) - here, below = bell(around, down + 0.01, uTime) - here;
    mat3 turn = posture(uTime);
    vFacing = turn * normalize(cross(beside, below) + vec3(0.0, 1e-5, 0.0));
    vPart = vec4(around, down, aPart.zw); vHue = aLife.w;
    vWorld = (modelMatrix * vec4(centre(uTime) + turn * here * aLife.y * ${scale.toFixed(2)}, 1.0)).xyz;
    gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
  }`;

const bellFragment = /* glsl */ `
  void main() {
    vec3 view = normalize(cameraPosition - vWorld);
    vec3 normal = normalize(vFacing);
    if (dot(normal, view) < 0.0) normal = -normal;
    float around = vPart.x, down = vPart.y;
    float rim = pow(1.0 - max(dot(normal, view), 0.0), 2.2);
    float ray = abs(fract(around * 16.0 / 6.2831853) - 0.5) * 2.0;
    float speck = noise3(vec3(cos(around) * down * 34.0, sin(around) * down * 34.0, vHue * 30.0));
    float grain = noise3(vec3(cos(around) * down * 90.0, sin(around) * down * 90.0, vHue * 70.0));
    float stripe = smoothstep(1.02 - 0.62 * smoothstep(0.2, 0.95, down), 1.08 - 0.42 * smoothstep(0.2, 0.95, down), ray + 0.22 * (speck - 0.5)) * smoothstep(0.16, 0.42, down);
    float canal = smoothstep(0.10, 0.0, ray) * smoothstep(0.35, 0.7, down) * 0.35;
    float margin = smoothstep(0.84, 0.97, down);
    vec3 honey = mix(vec3(1.0, 0.50, 0.12), vec3(1.0, 0.38, 0.14), vHue);
    vec3 rust = vec3(0.50, 0.095, 0.02);
    vec3 colour = mix(honey, rust, clamp(stripe * 0.9 + margin * 0.45, 0.0, 1.0));
    colour *= 0.86 + 0.28 * grain;
    colour = mix(colour, vec3(1.0, 0.72, 0.42), rim * 0.4);
    float alpha = 0.26 + 0.12 * smoothstep(0.55, 0.0, down) + 0.42 * rim + 0.42 * stripe + 0.22 * margin + canal * 0.3 + 0.08 * (speck - 0.5);
    vec3 lit = colour * lightInside(view) * (0.50 + 0.40 * margin + 0.40 * rim);
    float shine = pow(max(dot(normal, normalize(view + SUNWARD)), 0.0), 60.0);
    lit += vec3(0.7, 0.95, 0.95) * shine * 0.5;
    gl_FragColor = vec4(throughWater(lit, vWorld), clamp(alpha + shine * 0.3, 0.0, 0.94));
  }`;

const stomachFragment = /* glsl */ `
  void main() {
    vec3 view = normalize(cameraPosition - vWorld);
    float around = vPart.x, down = vPart.y;
    float lobe = pow(abs(cos(around * 2.0)), 0.6);
    float folds = 0.5 + 0.5 * sin(around * 46.0 + 5.0 * noise3(vec3(around * 6.0, down * 22.0, vHue * 9.0)) + down * 24.0);
    float pouch = smoothstep(0.0, 0.10, down) * smoothstep(0.30 + 0.26 * lobe, 0.20 + 0.20 * lobe, down);
    vec3 colour = mix(vec3(0.95, 0.50, 0.24), vec3(1.0, 0.80, 0.58), folds);
    gl_FragColor = vec4(throughWater(colour * lightInside(view) * 0.75, vWorld), pouch * (0.42 + 0.34 * folds));
  }`;

const armVertex = /* glsl */ `
  attribute vec4 aPart;
  void main() {
    float across = aPart.x * 2.0 - 1.0, reach = aPart.y * (4.6 + 1.6 * aPart.w), turn = aPart.z * ${(Math.PI / 2).toFixed(5)} + 0.4;
    float twist = turn + reach * 0.55 + 0.5 * sin(reach * 0.9 + aPart.w * 9.0 - uTime * 0.25);
    float taper = pow(1.0 - aPart.y, 0.75);
    float width = (0.05 + 0.36 * smoothstep(0.0, 0.9, reach)) * taper;
    float frill = abs(across);
    vec3 side = vec3(cos(twist), 0.0, sin(twist)), out_ = vec3(-side.z, 0.0, side.x);
    vec3 root = vec3(cos(turn) * 0.13, 0.30, sin(turn) * 0.13);
    vec3 p = trailing(root, reach, 0.34, uTime);
    float wave = sin(reach * 8.5 + across * 1.7 + aPart.w * 30.0 - uTime * 0.9) + 0.6 * sin(reach * 19.0 - across * 3.0 + aPart.w * 50.0 + uTime * 0.6);
    p += (side * across * width * (1.0 + 0.16 * sin(reach * 11.0 + aPart.w * 12.0)) + out_ * wave * frill * frill * 0.13 * taper) * aLife.y;
    p += 0.10 * aLife.y * reach * 0.4 * vec3(sin(uTime * 0.5 - reach * 1.1 + aPart.w * 6.0), 0.0, cos(uTime * 0.43 - reach * 1.3 + aPart.w * 8.0));
    p.y += 0.05 * wave * frill * taper * aLife.y;
    vPart = vec4(across, aPart.y, aPart.w, wave); vHue = aLife.w; vFacing = out_;
    vWorld = (modelMatrix * vec4(p, 1.0)).xyz;
    gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
  }`;

const armFragment = /* glsl */ `
  void main() {
    vec3 view = normalize(cameraPosition - vWorld);
    vec3 normal = normalize(cross(dFdx(vWorld), dFdy(vWorld)) + 1e-9);
    float facing = abs(dot(normal, view)), edge = abs(vPart.x);
    float lace = noise3(vec3(vPart.x * 5.0, vPart.y * 70.0, vPart.z * 40.0));
    vec3 colour = mix(vec3(1.0, 0.66, 0.44), vec3(1.0, 0.86, 0.72), edge);
    colour = mix(colour, vec3(0.92, 0.50, 0.30), smoothstep(0.22, 0.0, edge) * 0.55);
    float alpha = (0.09 + 0.34 * pow(1.0 - facing, 1.6) + 0.26 * smoothstep(0.7, 1.0, edge)) * (0.45 + 0.9 * lace);
    alpha *= smoothstep(1.0, 0.72, vPart.y) * smoothstep(0.0, 0.03, vPart.y);
    gl_FragColor = vec4(throughWater(colour * lightInside(view) * (0.44 + 0.22 * abs(normal.y)), vWorld), clamp(alpha, 0.0, 0.9));
  }`;

const tentacleVertex = /* glsl */ `
  attribute vec4 aPart;
  vec3 strand(float along) {
    float around = (aPart.z + 0.5) * ${((Math.PI * 2) / TENTACLES).toFixed(6)}, reach = along * (5.4 + 3.6 * aPart.w);
    vec3 root = bell(around, 0.95, uTime - reach * 0.30);
    vec3 p = trailing(root, reach, 0.30, uTime);
    float own = aPart.w * 40.0;
    float curl = smoothstep(0.0, 1.6, reach);
    p += aLife.y * curl * (0.13 * vec3(sin(reach * 1.5 - uTime * 0.55 + own), 0.0, cos(reach * 1.3 - uTime * 0.5 + own * 1.4)) + 0.035 * vec3(sin(reach * 5.0 - uTime * 0.9 + own * 2.0), 0.0, cos(reach * 4.4 - uTime * 0.8 + own)));
    return (modelMatrix * vec4(p, 1.0)).xyz;
  }
  void main() {
    vec3 here = strand(aPart.y), onward = strand(aPart.y + 0.008) - here;
    vec3 view = cameraPosition - here;
    vec3 side = normalize(cross(onward, view) + 1e-6);
    float width = max(0.024 * aLife.y * (1.0 - 0.75 * aPart.y), 0.0007 * length(view));
    vPart = vec4(aPart.x * 2.0 - 1.0, aPart.y, aPart.w, 0.024 * aLife.y * (1.0 - 0.75 * aPart.y) / width); vHue = aLife.w; vFacing = side;
    vWorld = here + side * (aPart.x - 0.5) * 2.0 * width;
    gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
  }`;

const tentacleFragment = /* glsl */ `
  void main() {
    vec3 view = normalize(cameraPosition - vWorld);
    float round_ = sqrt(max(1.0 - vPart.x * vPart.x, 0.0));
    float bead = 0.92 + 0.08 * sin(vPart.y * 420.0);
    vec3 colour = mix(vec3(0.72, 0.22, 0.09), vec3(0.98, 0.58, 0.36), 1.0 - round_ * 0.8) * bead;
    float alpha = round_ * 0.85 * clamp(vPart.w, 0.25, 1.0) * smoothstep(1.0, 0.55, vPart.y);
    gl_FragColor = vec4(throughWater(colour * lightInside(view) * 0.62, vWorld), alpha);
  }`;

export function seaNettles(homes, random) {
  const where = new THREE.InstancedBufferAttribute(Float32Array.from(homes.flat()), 3);
  const life = new THREE.InstancedBufferAttribute(Float32Array.from(homes.flatMap(() => {
    const radius = 0.17 + 0.13 * random();
    return [random(), radius, 0.075 / radius, random()];
  })), 4);
  const pieces = [
    [lattice(1, 90, TENTACLES, random), nettleMaterial(tentacleVertex, tentacleFragment)],
    [lattice(10, 150, ARMS, random), nettleMaterial(armVertex, armFragment)],
    [lattice(128, 24, 1, random), nettleMaterial(bellVertex(0.86, 0.62), stomachFragment)],
    [lattice(256, 48, 1, random), nettleMaterial(bellVertex(1, 1), bellFragment, { side: THREE.BackSide })],
    [lattice(256, 48, 1, random), nettleMaterial(bellVertex(1, 1), bellFragment, { side: THREE.FrontSide })],
  ];
  return pieces.map(([geometry, material], order) => {
    geometry.instanceCount = homes.length;
    geometry.setAttribute('aHome', where);
    geometry.setAttribute('aLife', life);
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = 1 + order * 0.1;
    return mesh;
  });
}
