import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { WATER, shared } from './water.js';

const BLADE_STEPS = 9;
const ACROSS = [-1, -0.5, 0, 0.5, 1];
const UP = new THREE.Vector3(0, 1, 0);

/** One frond of giant kelp in metres: a stem, and at every node a gas float carrying a ruffled blade. */
function frond(height, random) {
  const between = (low, high) => low + (high - low) * random();
  const position = [], normal = [], part = [], index = [];
  const vertex = (p, n, along, across, seed, kind) => {
    position.push(p.x, p.y, p.z);
    normal.push(n.x, n.y, n.z);
    part.push(along, across, seed, kind);
    return position.length / 3 - 1;
  };
  const grid = (rows, columns, first) => {
    for (let r = 0; r < rows - 1; r++) for (let c = 0; c < columns - 1; c++) {
      const a = first + r * columns + c;
      index.push(a, a + columns, a + 1, a + 1, a + columns, a + columns + 1);
    }
  };
  const bends = [between(0, 6), between(0, 6)];
  const stem = (y) => new THREE.Vector3(0.10 * Math.sin(y * 0.9 + bends[0]) + 0.03 * Math.sin(y * 3.1), y, 0.10 * Math.sin(y * 0.8 + bends[1]) + 0.03 * Math.cos(y * 2.7));

  const tube = (point, radius, rows, seed) => {
    const first = position.length / 3;
    for (let r = 0; r < rows; r++) for (let c = 0; c <= 5; c++) {
      const turn = (c / 5) * Math.PI * 2;
      const out = new THREE.Vector3(Math.cos(turn), 0, Math.sin(turn));
      vertex(point(r / (rows - 1)).addScaledVector(out, radius(r / (rows - 1))), out, r / (rows - 1), 0, seed, 0);
    }
    grid(rows, 6, first);
  };
  tube((t) => stem(t * height), (t) => 0.011 - 0.006 * t, Math.ceil(height * 3), 0);
  for (let k = 0; k < 11; k++) {
    const turn = k * 2.4, reach = between(0.14, 0.3);
    tube((t) => new THREE.Vector3(Math.cos(turn + t) * reach * t, 0.2 * (1 - t) ** 1.5 - 0.05 * t, Math.sin(turn + t) * reach * t), (t) => 0.012 - 0.007 * t, 6, 0.1);
  }

  let turn = between(0, 6);
  for (let y = 0.5; y < height; y += between(0.105, 0.17)) {
    turn += Math.PI + between(-0.7, 0.7);
    const seed = random();
    const top = y / height;
    const length = between(0.5, 0.9) * Math.min(1, 0.45 + y * 0.35) * (1 - 0.62 * top ** 5);
    const width = length * between(0.085, 0.12);
    const out = new THREE.Vector3(Math.cos(turn), 0, Math.sin(turn));
    const side = new THREE.Vector3().crossVectors(UP, out).applyAxisAngle(out, between(-0.9, 0.9));
    const root = stem(y);
    const rise = between(0.25, 0.75), droop = between(0.5, 1.25);
    const spine = (t) => root.clone().addScaledVector(out, length * (t - 0.18 * t * t)).addScaledVector(UP, length * (rise * t - droop * t * t));

    const float = 0.011 + 0.006 * seed;
    const middle = spine(0.075);
    const first = position.length / 3;
    for (let r = 0; r <= 5; r++) for (let c = 0; c <= 6; c++) {
      const polar = (r / 5) * Math.PI, around = (c / 6) * Math.PI * 2;
      const shell = new THREE.Vector3().addScaledVector(out, -Math.cos(polar) * 2.1).addScaledVector(side, Math.sin(polar) * Math.cos(around)).addScaledVector(UP, Math.sin(polar) * Math.sin(around));
      vertex(middle.clone().addScaledVector(shell, float), shell.normalize(), 0.075, 0, seed, 0.5);
    }
    grid(6, 7, first);

    const leaf = position.length / 3;
    for (let r = 0; r < BLADE_STEPS; r++) {
      const s = r / (BLADE_STEPS - 1);
      const t = 0.13 + 0.87 * s;
      const half = width * Math.min(1, Math.sqrt(s * 5) + 0.06) * (1 - s ** 2.6) + 0.0015;
      const along = spine(t + 0.02).sub(spine(t - 0.02)).normalize();
      const twisted = side.clone().applyAxisAngle(along, (seed - 0.5) * 2.4 * s);
      const facing = new THREE.Vector3().crossVectors(along, twisted).normalize();
      for (const across of ACROSS) {
        const ruffle = across * across * width * 0.42 * Math.sin(s * 21 + seed * 40 + across * 1.3);
        vertex(spine(t).addScaledVector(twisted, across * half).addScaledVector(facing, ruffle), facing, t, across, seed, 1);
      }
    }
    grid(BLADE_STEPS, ACROSS.length, leaf);
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  geometry.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 4));
  geometry.setIndex(index);
  return geometry;
}

function kelpMaterial() {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: shared,
    vertexShader: /* glsl */ `
      uniform float uTime;
      attribute vec4 aPart; attribute float aPhase;
      varying vec3 vWorld, vFacing; varying vec4 vPart;
      void main() {
        vPart = aPart;
        vec3 n = normalize(mat3(instanceMatrix) * normal);
        vec4 world = modelMatrix * instanceMatrix * vec4(position, 1.0);
        float h = position.y;
        float loose = h * h / (h + 3.0);
        float swell = sin(uTime * 0.62 - h * 0.22 + aPhase * 0.25);
        vec2 drift = vec2(0.05, 0.16) * loose + vec2(0.04, 0.11) * loose * swell;
        drift += 0.02 * loose * vec2(sin(uTime * 0.9 - h * 0.7 + aPhase), cos(uTime * 0.77 - h * 0.6 + aPhase * 1.7));
        world.xz += drift;
        world.y -= dot(drift, drift) / max(2.0 * h, 1.0);
        float tip = aPart.w > 0.9 ? aPart.x * aPart.x : 0.0;
        float beat = uTime * 1.25 - h * 0.5 + aPart.z * 6.3 + aPhase;
        world.xyz += tip * vec3(0.05 * sin(beat * 0.8), 0.07 * sin(beat) + 0.05 * swell, 0.09 + 0.10 * swell);
        world.xyz += tip * n * 0.022 * sin(aPart.x * 13.0 - uTime * 2.6 + aPart.z * 20.0);
        n = normalize(n + 0.35 * tip * vec3(0.0, cos(beat), sin(beat)));
        vWorld = world.xyz; vFacing = n;
        gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vFacing; varying vec4 vPart;
      ${WATER} ${NOISE}
      void main() {
        float blade = step(0.9, vPart.w), bulb = step(0.4, vPart.w) - blade;
        vec3 view = normalize(cameraPosition - vWorld);
        vec3 normal = normalize(vFacing) * (gl_FrontFacing ? 1.0 : -1.0);
        float edge = abs(vPart.y);
        vec2 skin = vec2(vPart.x * 34.0, vPart.y * 2.6);
        float crease = noise3(vec3(skin + vPart.z * 50.0, 1.0)) - 0.5;
        float fine = noise3(vec3(skin * vec2(2.6, 3.0) + vPart.z * 90.0, 4.0)) - 0.5;
        normal = normalize(normal + blade * (dFdx(crease) + dFdy(crease)) * 0.9 * normalize(cross(normal, view) + 0.001));
        vec3 olive = mix(vec3(0.18, 0.115, 0.022), vec3(0.36, 0.20, 0.034), vPart.z);
        vec3 colour = olive * (1.0 + blade * (0.75 * crease + 0.45 * fine));
        colour = mix(colour, vec3(0.42, 0.33, 0.09), blade * smoothstep(0.8, 1.0, edge) * 0.55);
        colour = mix(colour, vec3(0.11, 0.085, 0.03), blade * smoothstep(0.62, 0.74, noise3(vec3(vPart.x * 9.0, vPart.y * 1.7, vPart.z * 70.0))) * smoothstep(0.35, 0.9, vPart.x) * 0.7);
        colour = mix(colour, vec3(0.30, 0.22, 0.05), bulb * 0.7);
        vec3 lit = colour * seaLight(normal, vWorld);
        float web = caustics(vWorld.xz * 0.42 + vWorld.y * 0.16, uTime * 0.7);
        float through = pow(max(dot(-view, normalize(vec3(-0.45, 0.82, 0.2))), 0.0), 2.0);
        vec3 glow = vec3(0.66, 0.37, 0.04) * (0.8 + 0.7 * crease) * (0.10 + 0.55 * through + 0.22 * max(-normal.y, 0.0)) * (0.5 + 1.0 * web);
        lit += glow * (blade * (1.0 - 0.35 * (1.0 - smoothstep(0.0, 0.12, edge))) + 0.5 * bulb);
        float shine = pow(max(dot(normal, normalize(view + vec3(-0.3, 0.9, 0.1))), 0.0), 36.0);
        lit += vec3(0.5, 0.9, 0.9) * shine * (0.16 * blade + 0.35 * bulb);
        gl_FragColor = vec4(throughWater(lit, vWorld), 1.0);
      }`,
  });
}

/** Several fronds rise from each holdfast, as giant kelp grows. */
export function kelpForest(holdfasts, random) {
  const material = kelpMaterial();
  const heights = [6.2, 8.4, 10.6, 12.4];
  const groups = heights.map(() => []);
  holdfasts.forEach((holdfast, k) => {
    for (let n = 0; n < 2; n++) groups[(k * 3 + n * 2 + Math.floor(random() * 2)) % heights.length].push(holdfast.clone().add(new THREE.Vector3((random() - 0.5) * 0.3, 0, (random() - 0.5) * 0.3)));
  });
  return groups.map((spots, k) => {
    const geometry = frond(heights[k], random);
    geometry.setAttribute('aPhase', new THREE.InstancedBufferAttribute(Float32Array.from(spots, () => random() * 6.28), 1));
    const mesh = new THREE.InstancedMesh(geometry, material, spots.length);
    const turn = new THREE.Quaternion();
    spots.forEach((spot, index) => mesh.setMatrixAt(index, new THREE.Matrix4().compose(spot, turn.setFromAxisAngle(UP, random() * 6.28), new THREE.Vector3(1, 1, 1).multiplyScalar(0.88 + random() * 0.24))));
    mesh.frustumCulled = false;
    return mesh;
  });
}
