import * as THREE from 'three';
import { DOOR_AT, PARTY, party } from './discolight.js';

/** Only somebody standing on it sees the pile; mirrors make do with the backing. */
export const PILE = 1;
const PATCH = 1.0, GAP = 0.030, STRANDS = 7, JOINTS = 3;

/** One tuft: flat strands of yarn that part and flop over. */
function tuft() {
  const position = [], index = [];
  for (let s = 0; s < STRANDS; s++) {
    const turn = (s / STRANDS) * Math.PI * 2 + 0.6 * Math.sin(s * 9.1), lean = 0.35 + 0.45 * Math.abs(Math.sin(s * 4.7)), tall = 0.75 + 0.35 * Math.abs(Math.sin(s * 7.3)), base = position.length / 3;
    const out = [Math.cos(turn), Math.sin(turn)], side = [-out[1], out[0]];
    for (let j = 0; j <= JOINTS; j++) {
      const t = j / JOINTS, reach = 0.006 + 0.030 * lean * t * t * 1.4, up = 0.036 * tall * (t - 0.28 * lean * t * t), half = 0.0030 * (1 - 0.45 * t);
      for (const w of [-1, 1]) position.push(out[0] * reach + side[0] * half * w, up, out[1] * reach + side[1] * half * w);
      if (j) index.push(base + 2 * j - 2, base + 2 * j - 1, base + 2 * j + 1, base + 2 * j - 2, base + 2 * j + 1, base + 2 * j);
    }
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3)).setIndex(index);
  return geometry;
}

/** Rust shag pile wherever `lies(u, v)` gives a height for it, lit by maps of its own. */
export function shag(files, lies) {
  const [back, front, right, left] = files.facts.room, group = new THREE.Group();
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...party, uLampPile: { value: files.pile_lamps }, uNearPile: { value: files.pile_tilesa }, uFarPile: { value: files.pile_tilesb }, uBeamPile: { value: files.pile_ball } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot;
      uniform sampler2D uLampPile, uNearPile, uFarPile, uBeamPile;
      centroid varying vec3 vLight, vWorld, vYarn; centroid varying float vUp, vBeam;
      ${PARTY}
      void main() {
        float c = cos(aSpot.w), s = sin(aSpot.w), size = 0.85 + 0.35 * speck(aSpot.xz * 7.0);
        vec3 p = vec3(position.x * c - position.z * s, position.y, position.x * s + position.z * c) * size;
        vUp = clamp(position.y / 0.036, 0.0, 1.0);
        vWorld = aSpot.xyz + p;
        vec2 uv = vec2((aSpot.x - ${(DOOR_AT.x + back).toFixed(3)}) / ${(front - back).toFixed(3)}, (${(DOOR_AT.z - right).toFixed(3)} - aSpot.z) / ${(left - right).toFixed(3)});
        vec3 beams = textureLod(uBeamPile, uv, 0.0).rgb;
        vLight = fromLamps(textureLod(uLampPile, uv, 0.0).rgb, textureLod(uNearPile, uv, 0.0).rgb, textureLod(uFarPile, uv, 0.0).rgb, beams);
        vLight /= 1.0 + 0.42 * max(vLight.r, max(vLight.g, vLight.b));
        vBeam = clamp(beams.r, 0.0, 1.4);
        float dye = speck(aSpot.xz * 3.1 + position.x);
        vYarn = mix(vec3(0.52, 0.105, 0.022), vec3(0.78, 0.225, 0.040), dye * dye);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      centroid varying vec3 vLight, vWorld, vYarn; centroid varying float vUp, vBeam;
      ${PARTY}
      void main() {
        float deep = 0.10 + 0.95 * vUp * vUp;
        gl_FragColor = vec4(vYarn * (vLight + flecks(vWorld) * vBeam) * deep, 1.0);
      }`,
  });
  let seed = 11;
  const dice = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  for (let u0 = back; u0 < front; u0 += PATCH) for (let v0 = right; v0 < left; v0 += PATCH) {
    const spots = [];
    for (let u = u0; u < Math.min(u0 + PATCH, front); u += GAP) for (let v = v0; v < Math.min(v0 + PATCH, left); v += GAP) {
      const a = u + (dice() - 0.5) * GAP * 1.2, b = v + (dice() - 0.5) * GAP * 1.2, high = lies(a, b);
      if (high !== null) spots.push(DOOR_AT.x + a, high, DOOR_AT.z - b, dice() * Math.PI * 2);
    }
    if (!spots.length) continue;
    const geometry = tuft();
    geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(new Float32Array(spots), 4));
    geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(DOOR_AT.x + u0 + PATCH / 2, 0.1, DOOR_AT.z - v0 - PATCH / 2), PATCH * 0.85);
    const mesh = new THREE.Mesh(geometry, material);
    mesh.layers.set(PILE);
    group.add(mesh);
  }
  return group;
}
