import * as THREE from 'three';
import { Gayageum } from './gayageum.js';
import { hangFrom, meshesOf, moving } from './geometry.js';
import { NOISE } from './glsl.js';
import { steam } from './kitchen.js';
import { Partition } from './partition.js';
import { FROM_WORLD, Seoul, at, evening, ground, place } from './seoul.js';

const PORCH = 7.7, TERRACE = 8.5, STONE = -0.32, STEP = -0.16;
const LEAF = { out: 6.03, side: 0.986, wide: 0.98, tall: 2.27, swing: 1.62 };
const LIMIT = { out: 16.55, side: 8.2 };
const VAPOUR = new THREE.Color(0.62, 0.55, 0.47), SMOKE = new THREE.Color(0.21, 0.185, 0.23);
const { clamp } = THREE.MathUtils;

/** Mulberry paper: from the yard it holds the lamplight, from indoors it only catches it. The side window has the moon behind it. */
const paper = (ajar = { value: 0 }) => new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: { ...evening, uAjar: ajar },
  vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
  fragmentShader: /* glsl */ `
    varying vec3 vWorld; uniform float uTime, uGust, uAjar; ${NOISE} ${FROM_WORLD}
    float twig(vec2 p, vec2 from, vec2 to, float wide) {
      vec2 along = to - from; float t = clamp(dot(p - from, along) / dot(along, along), 0.0, 1.0);
      return smoothstep(wide + 0.02, wide * 0.4, length(p - from - along * t) + 0.004 * t);
    }
    float bough(vec2 p) {
      p += vec2(0.018, 0.008) * uGust * sin(uTime * 0.9 + p.x * 3.0);
      float shade = max(twig(p, vec2(-0.75, -0.42), vec2(0.05, 0.02), 0.020), twig(p, vec2(0.05, 0.02), vec2(0.62, 0.20), 0.013));
      shade = max(shade, max(twig(p, vec2(-0.25, -0.15), vec2(-0.12, 0.32), 0.010), twig(p, vec2(0.18, 0.06), vec2(0.42, -0.22), 0.009)));
      for (int k = 0; k < 13; k++) {
        float f = float(k); vec2 spot = vec2(-0.45 + 1.0 * fract(f * 0.618), -0.32 + 0.66 * fract(f * 0.387 + 0.2));
        vec2 q = p - spot - 0.012 * uGust * vec2(sin(uTime * 1.7 + f), cos(uTime * 1.3 + f)); float a = f * 1.9; q = mat2(cos(a), -sin(a), sin(a), cos(a)) * q;
        shade = max(shade, 0.85 * smoothstep(1.15, 0.75, length(q / vec2(0.075, 0.034))));
      }
      return shade;
    }
    void main() {
      vec3 p = fromWorld(vWorld), eye = fromWorld(cameraPosition);
      vec2 sheet = p.x > 5.9 ? vec2(p.y + p.x, p.z) : p.xz;
      float fibres = 0.95 + 0.07 * noise3(vec3(sheet * vec2(50.0, 170.0), 1.0)) + 0.05 * noise3(vec3(sheet * vec2(200.0, 34.0), 4.0));
      vec3 colour;
      if (p.y > 3.2) {
        vec2 q = p.xz - vec2(4.72, 1.32);
        float moon = exp(-3.0 * dot(q - vec2(0.12, 0.16), q - vec2(0.12, 0.16)));
        colour = mix(vec3(0.20, 0.25, 0.38), vec3(0.95, 0.92, 0.84), moon) * (1.0 - 0.62 * bough(q)) + vec3(0.10, 0.07, 0.04);
      } else if (eye.x > p.x) {
        float low = exp(-0.9 * dot(vec2(abs(p.y) - 2.7, p.z - 0.45), vec2(abs(p.y) - 2.7, p.z - 0.45)));
        colour = vec3(1.0, 0.50, 0.19) * (0.42 + 0.62 * low);
      } else {
        float lamp = p.y < 0.0 ? exp(-1.6 * dot(vec2(p.y + 2.95, p.z - 0.4), vec2(p.y + 2.95, p.z - 0.4))) : 0.0;
        colour = vec3(0.50, 0.37, 0.24) * (0.78 + 0.25 * smoothstep(2.3, 0.4, p.z)) + vec3(0.55, 0.32, 0.13) * lamp;
      }
      colour = mix(colour, vec3(0.42, 0.31, 0.24) * (0.8 + 0.3 * smoothstep(2.3, 0.4, p.z)), uAjar);
      gl_FragColor = vec4(colour * fibres, 1.0);
    }`,
});

/** The doors of the middle bay, which swing out over the porch. */
function porchDoors(house, hinges, ajar, sounds) {
  const { out, side: edge, wide, tall, swing } = LEAF;
  const leaves = [['door_porch_right', -1], ['door_porch_left', 1]].map(([name, side], k) => ({ leaf: hangFrom(house.getObjectByName(name), new THREE.Vector3(...hinges[k])), side }));
  const box = (u0, v0, u1, v1) => new THREE.Box3().setFromPoints([at(u0, v0, 0), at(u1, v1, tall)]);
  const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });
  return new Partition({
    half: edge,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - out, v]; },
    move: (open) => {
      ajar.value = open;
      leaves.forEach(({ leaf, side }) => (leaf.rotation.y = side * swing * (open - 1)));
    },
    targets: (open) => open > 0.3 ? [-1, 1].map((side) => box(out, side * edge - 0.09, out + wide, side * edge + 0.09)) : [box(out - 0.04, -edge, out + 0.04, edge)],
    shut: [footprint(box(out - 0.05, -edge, out + 0.05, edge))],
    ajar: [-1, 1].map((side) => footprint(box(out, side * edge - 0.02, out + wide, side * edge + 0.06))),
    onMove: () => sounds.porchDoor(),
    onShut: () => sounds.screenShut(),
  });
}

/** Low flames in the mouths of the kitchen hearth. */
function hearthfire(spots) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(new Float32Array(spots.flat()), 3));
  geometry.instanceCount = spots.length;
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: evening,
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; varying vec2 vUv; varying float vSeed;
      void main() { vUv = position.xy; vSeed = aSpot.z * 3.1; vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - aSpot)); gl_Position = projectionMatrix * viewMatrix * vec4(aSpot + side * position.x * 0.15 + vec3(0.0, position.y * 0.30, 0.0), 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vSeed; uniform float uTime; ${NOISE}
      void main() {
        float lick = fbm(vec3(vUv.x * 2.4 + vSeed, vUv.y * 2.6 - uTime * 1.35, vSeed + uTime * 0.25), 4);
        float body = (1.0 - vUv.x * vUv.x) * (1.0 - vUv.y) + (lick - 0.52) * 1.5 * (0.3 + vUv.y);
        float heat = smoothstep(0.30, 0.95, body) * smoothstep(1.0, 0.7, abs(vUv.x)) * smoothstep(1.0, 0.8, vUv.y);
        gl_FragColor = vec4(mix(vec3(1.0, 0.16, 0.02), vec3(1.0, 0.62, 0.22), heat) * heat * 2.6, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}

/** Fills the wall around the doorway, so that no sky shows past the edges of the closed door. */
function doorLining() {
  const lining = new THREE.Group(), dark = new THREE.MeshBasicMaterial({ color: 0x0b0604 });
  for (const [v, z, wide, tall] of [[-0.51, 1.1, 0.099, 2.2], [0.51, 1.1, 0.099, 2.2], [0, 2.15, 1.1, 0.099]]) {
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.045, tall, wide), dark);
    strip.position.copy(at(-0.0235, v, z));
    lining.add(strip);
  }
  return lining;
}

/** Moonlight Hall, on the hill above Seoul, the night of the harvest moon. */
export class Hanok {
  constructor({ house, yard, files, interiors, sounds }) {
    this.group = new THREE.Group();
    this.seoul = new Seoul(files);
    const { facts, yardFacts } = files, spot = (p) => new THREE.Vector3(...p);
    this.vapours = [steam(spot(facts.spout), 0.05, VAPOUR), ...facts.lids.map((lid) => steam(spot(lid), 0.26, SMOKE)), steam(spot(yardFacts.chimney), 0.8, SMOKE)];
    this.group.add(yard, this.seoul.group, ...this.vapours, hearthfire(facts.fires), doorLining());
    const sheet = paper(), ajar = { value: 1 }, swinging = paper(ajar);
    for (const name of ['door_porch_left', 'door_porch_right']) for (const mesh of meshesOf(house.getObjectByName(name))) if (mesh.material.name === 'hanjipaper') mesh.material = swinging;
    this.partition = porchDoors(house, facts.porch_hinges, ajar, sounds);
    this.partitions = [this.partition];
    house.traverse((node) => node.isMesh && node.material.name === 'hanjipaper' && (node.material = sheet));
    for (const mesh of [...meshesOf(house), ...meshesOf(yard)]) if (mesh.material.name === 'hanjiglow') mesh.material.emissiveIntensity = 1.15, mesh.material.emissive.setRGB(1, 0.56, 0.24);
    const board = meshesOf(house).find((mesh) => mesh.material.name === 'nameboard').material;
    Object.assign(board, { emissiveMap: board.map, emissive: new THREE.Color(0.42, 0.34, 0.26) });
    this.lanterns = ['lantern_left', 'lantern_right'].map((name) => hangFrom(house.getObjectByName(name), spot(facts[name])));
    this.zither = new Gayageum((note, loud, delay) => sounds.pluck(note, loud * this.near, delay));
    this.string(house, interiors.hanok, facts.strings);
    Object.assign(this, { near: 0, zitherAt: spot(facts.strings[0]).lerp(spot(facts.strings[1]), 0.5), lamps: interiors.hanok.uniforms.uLamps, bright: interiors.hanok.uniforms.uLamps.value });
  }

  string(house, interior, [low, high]) {
    for (const mesh of meshesOf(house.getObjectByName('strings'))) {
      moving(mesh, interior, 'uniform float uShake[12]; uniform float uTime;', /* glsl */ `
        float along = clamp((spot.x - ${low[0].toFixed(4)}) / ${(high[0] - low[0]).toFixed(4)}, 0.0, 1.0);
        int which = int(clamp(floor((spot.z - ${low[2].toFixed(4)}) / ${(high[2] - low[2]).toFixed(4)} * 11.0 + 0.5), 0.0, 11.0));
        float bridge = (0.36 + 0.075 * float(which)) / 1.57;
        float free = along > bridge ? sin(3.14159 * (along - bridge) / (1.0 - bridge)) : 0.0;
        shift.y += 0.0042 * uShake[which] * free * sin(uTime * (71.0 + 7.0 * float(which)));`, { uShake: { value: this.zither.shake }, uTime: evening.uTime });
    }
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (u < 6.02) return 'tatami';
    if (u < PORCH) return 'boards';
    return u < TERRACE && Math.abs(v) < 5.9 ? 'stone' : 'pebbles';
  }

  floor(x, z) {
    const [u, v] = place(x, z);
    if (u < PORCH && Math.abs(v) < 3.45) return 0;
    if (u < PORCH + 0.54 && Math.abs(v) < 0.675) return STEP;
    return u < TERRACE && Math.abs(v) < 5.9 ? STONE : ground(u, v);
  }

  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (u < PORCH - 0.3 && Math.abs(v) < 3.5) return;
    u = Math.min(u, LIMIT.out);
    v = clamp(v, -LIMIT.side, LIMIT.side);
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  update(time, eye) {
    this.seoul.update(time);
    this.partition.update(time, eye);
    for (const vapour of this.vapours) vapour.material.uniforms.uTime.value = time;
    this.near = 1 / (1 + 0.16 * eye.distanceTo(this.zitherAt));
    this.zither.update(time);
    const gust = evening.uGust.value;
    this.lanterns.forEach((lantern, k) => lantern.rotation.set(0.05 * gust * Math.sin(time * 1.5 + k * 1.3), 0.25 * Math.sin(time * 0.31 + k), 0.06 * gust * Math.sin(time * 1.25 + k * 2)));
    this.lamps.value = this.bright * (1 + 0.010 * Math.sin(time * 6.1) * Math.sin(time * 2.3));
  }
}
