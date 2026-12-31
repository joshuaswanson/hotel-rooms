import * as THREE from 'three';
import { plainGeometry } from './geometry.js';
import { NOISE } from './glsl.js';
import { seaNettles } from './jellyfish.js';
import { kelpForest } from './kelp.js';
import { WALL_BACK } from './layout.js';
import { SHIFT, WATER, WINDOW, shared } from './water.js';

const FLOOR = -2.6;

const SWIM = {
  none: '',
  fish: /* glsl */ `
    float s = clamp(0.5 - position.z / uLength, 0.0, 1.0);
    float bend = uLength * (0.012 + uSway * s * s);
    float wave = 5.2 * s - aPhase;
    p.x += bend * sin(wave);
    n.z += n.x * cos(wave) * 5.2 * bend / uLength;`,
  ray: /* glsl */ `
    float span = abs(position.x) / uLength;
    float beat = aPhase - span * 4.2 - position.z / uLength * 1.6;
    p.y += uLength * 1.15 * pow(span, 1.5) * sin(beat) + uLength * 0.012 * sin(aPhase + 2.0);
    n.x -= sign(position.x) * 1.7 * sqrt(span) * sin(beat) * n.y;
    p.x *= 1.0 - 0.10 * span * (1.0 + sin(beat));`,
  sway: /* glsl */ `
    float h = position.y;
    p.xz += h * h * uSway * vec2(sin(uTime * 0.7 + aPhase), cos(uTime * 0.53 + aPhase * 1.3));`,
};

export function seaMaterial({ map = null, tint = [1, 1, 1], swim = 'none', length = 1, sway = 0.1, gloss = 0.25, side = THREE.FrontSide, repeat = 1, lift = 1 }) {
  return new THREE.ShaderMaterial({
    side,
    defines: { ...(map ? { USE_COLOUR_MAP: '' } : {}) },
    uniforms: { ...shared, uMap: { value: map }, uTint: { value: new THREE.Vector3(...tint) }, uLength: { value: length }, uSway: { value: sway }, uGloss: { value: gloss }, uRepeat: { value: repeat }, uLift: { value: lift } },
    vertexShader: /* glsl */ `
      uniform float uTime, uLength, uSway;
      attribute float aPhase;
      varying vec3 vWorld; varying vec3 vFacing; varying vec2 vUv;
      void main() {
        vUv = uv;
        vec3 p = position, n = normal;
        ${SWIM[swim]}
        #ifdef USE_INSTANCING
          mat4 place = modelMatrix * instanceMatrix;
        #else
          mat4 place = modelMatrix;
        #endif
        vec4 world = place * vec4(p, 1.0);
        vWorld = world.xyz;
        vFacing = normalize(mat3(place) * n);
        gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; varying vec3 vFacing; varying vec2 vUv;
      uniform sampler2D uMap; uniform vec3 uTint; uniform float uGloss, uRepeat, uLift;
      ${WATER}
      void main() {
        vec3 colour = uTint;
        #ifdef USE_COLOUR_MAP
          vec4 texel = texture2D(uMap, vUv * uRepeat);
          if (texel.a < 0.4) discard;
          colour *= pow(texel.rgb, vec3(uLift));
        #endif
        vec3 normal = normalize(vFacing) * (gl_FrontFacing ? 1.0 : -1.0);
        vec3 view = normalize(cameraPosition - vWorld);
        vec3 lit = colour * seaLight(normal, vWorld);
        float shine = pow(max(dot(normal, normalize(view + vec3(-0.3, 0.9, 0.1))), 0.0), 42.0);
        lit += vec3(0.5, 0.95, 1.0) * shine * uGloss;
        gl_FragColor = vec4(throughWater(lit, vWorld), 1.0);
      }`,
  });
}

const random = (() => {
  let seed = 77;
  return () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
})();
const between = (low, high) => low + (high - low) * random();

const dune = (x, z) => {
  const away = Math.hypot(x - WINDOW.x, z - WINDOW.z);
  const hills = 0.55 * Math.sin(x * 0.17 + 1.3) * Math.cos(z * 0.13) + 0.3 * Math.sin(x * 0.41 + z * 0.33) + 0.16 * Math.sin(z * 0.9 - x * 0.5);
  const rise = 1.5 * Math.exp(-(((x + 24) / 6) ** 2) - ((z + 12) / 7) ** 2) + 1.8 * Math.exp(-(((x + 21) / 5) ** 2) - ((z - 10) / 6) ** 2);
  return FLOOR + (hills + rise) * THREE.MathUtils.smoothstep(away, 1.5, 9);
};

function phases(count, make = () => between(0, Math.PI * 2)) {
  return new THREE.InstancedBufferAttribute(Float32Array.from({ length: count }, make), 1);
}

/** A closed route sampled by distance, so animals keep an even speed. */
class Route {
  constructor(points) {
    this.curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p)), true, 'centripetal');
    this.curve.arcLengthDivisions = 400;
    this.length = this.curve.getLength();
  }

  at(distance, target) {
    return this.curve.getPointAt((((distance / this.length) % 1) + 1) % 1, target);
  }
}

/** `parts` are pieces of one body, such as skin, teeth and eyes, and always move as one. */
class Herd {
  constructor(parts, { route, count = 1, speed, spread = [0, 0, 0], trail = 0, beat, start = 0, sizes = [1, 1], roll = 0.5, wander = 0.25 }) {
    Object.assign(this, { route, speed, beat, start, roll, wander });
    this.phase = phases(count);
    this.phase.setUsage(THREE.DynamicDrawUsage);
    this.meshes = parts.map(({ geometry, material }) => {
      const mesh = new THREE.InstancedMesh(geometry.clone(), material, count);
      mesh.frustumCulled = false;
      mesh.geometry.setAttribute('aPhase', this.phase);
      return mesh;
    });
    this.members = Array.from({ length: count }, (_, k) => ({
      lag: (trail * (k + between(0, 0.6))) / count,
      offset: new THREE.Vector3(between(-1, 1) * spread[0], between(-1, 1) * spread[1], between(-1, 1) * spread[2]),
      seed: between(0, 100),
      size: between(...sizes),
    }));
  }

  update(time) {
    const { matrix, position, ahead, forward, right, up, basis, scale, before } = Herd.scratch;
    this.members.forEach((member, index) => {
      const travelled = this.start + time * this.speed - member.lag + Math.sin(time * 0.21 + member.seed) * this.wander;
      this.route.at(travelled, position);
      this.route.at(travelled + 0.6, ahead);
      this.route.at(travelled - 0.6, before);
      const sway = (k) => Math.sin(time * (0.23 + 0.05 * k) + member.seed * (k + 1)) * this.wander;
      const drift = { x: member.offset.x + sway(0), y: member.offset.y + sway(1) * 0.6, z: member.offset.z + sway(2) };
      forward.subVectors(ahead, before).normalize();
      const turning = forward.clone().cross(ahead.clone().sub(position)).y;
      forward.y += Math.cos(time * 0.28 + member.seed * 2) * 0.05;
      forward.normalize();
      right.set(0, 1, 0).cross(forward).normalize();
      up.crossVectors(forward, right);
      up.addScaledVector(right, THREE.MathUtils.clamp(turning * 8, -1, 1) * this.roll).normalize();
      right.crossVectors(up, forward).normalize();
      position.x += drift.x;
      position.y += drift.y;
      position.z += drift.z;
      basis.makeBasis(right, up, forward);
      matrix.copy(basis).scale(scale.setScalar(member.size)).setPosition(position);
      for (const mesh of this.meshes) mesh.setMatrixAt(index, matrix);
      this.phase.array[index] = time * this.beat + member.seed;
    });
    this.phase.needsUpdate = true;
    for (const mesh of this.meshes) mesh.instanceMatrix.needsUpdate = true;
  }
}
Herd.scratch = Object.fromEntries(
  ['position', 'ahead', 'before', 'forward', 'right', 'up', 'scale'].map((key) => [key, new THREE.Vector3()]),
);
Herd.scratch.matrix = new THREE.Matrix4();
Herd.scratch.basis = new THREE.Matrix4();

function merged(node) {
  const meshes = [];
  node.traverse((child) => child.isMesh && meshes.push(child));
  return meshes
    .sort((a, b) => b.geometry.attributes.position.count - a.geometry.attributes.position.count)
    .map((mesh) => ({ geometry: plainGeometry(mesh), material: mesh.material }));
}

export class Ocean {
  constructor({ creatures, reef, textures }) {
    this.group = new THREE.Group();
    this.group.position.z = SHIFT;
    this.herds = [];
    this.creatures = creatures;
    this.addBackdrop();
    this.addSeabed(textures);
    this.addReef(reef, creatures);
    this.addAnimals();
    this.addJellyfish();
    this.addShafts();
    this.addParticles();
  }

  addBackdrop() {
    const material = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      depthWrite: false,
      uniforms: shared,
      vertexShader: `varying vec3 vWorld; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; ${WATER} ${NOISE}
        void main() {
          vec3 ray = normalize(vWorld - cameraPosition);
          vec3 colour = waterColour(ray);
          if (ray.y > 0.02) {
            vec2 surface = cameraPosition.xz + ray.xz / ray.y * 15.0;
            float ripple = noise3(vec3(surface * 0.5, uTime * 0.6)) * 0.6 + noise3(vec3(surface * 1.4 + 7.0, uTime * 0.9)) * 0.4;
            float glitter = pow(caustics(surface * 0.13, uTime * 0.8), 1.4);
            float windowed = smoothstep(0.35, 0.95, ray.y);
            colour += vec3(0.30, 0.85, 0.85) * windowed * (0.12 + 0.5 * smoothstep(0.42, 0.75, ripple) + 1.3 * glitter);
          }
          gl_FragColor = vec4(colour, 1.0);
        }`,
    });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(400, 48, 32, -Math.PI / 2, Math.PI), material);
    this.dome.renderOrder = -60;
    this.dome.frustumCulled = false;
    this.group.add(this.dome);

    const cliff = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      uniforms: shared,
      vertexShader: `varying vec3 vWorld; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; ${WATER} ${NOISE}
        float relief(vec3 p) { return fbm(vec3(p.z * 0.5, p.y * 0.8, 1.0), 6) + 0.35 * abs(noise3(vec3(p.z * 1.3 + p.y * 0.4, p.y * 0.35, 7.0)) - 0.5); }
        void main() {
          float here = relief(vWorld);
          vec3 slope = vec3(0.0, relief(vWorld + vec3(0.0, 0.06, 0.0)) - here, relief(vWorld + vec3(0.0, 0.0, 0.06)) - here) / 0.06;
          vec3 normal = normalize(vec3(-1.0, -slope.y * 1.6, -slope.z * 1.6));
          vec3 rock = mix(vec3(0.05, 0.06, 0.055), vec3(0.30, 0.27, 0.22), smoothstep(0.3, 0.75, here));
          rock = mix(rock, vec3(0.16, 0.22, 0.08), smoothstep(0.55, 0.7, noise3(vWorld * 1.7)) * 0.7);
          gl_FragColor = vec4(throughWater(rock * seaLight(normal, vWorld), vWorld), 1.0);
        }`,
    });
    const door = WINDOW.z;
    for (const [z0, z1, y0, y1] of [[-420, door - 0.7, -40, 160], [door + 0.7, 420, -40, 160], [door - 0.7, door + 0.7, 2.3, 160], [door - 0.7, door + 0.7, -40, -0.1]]) {
      const sheet = new THREE.Mesh(new THREE.PlaneGeometry(z1 - z0, y1 - y0), cliff);
      sheet.rotation.y = Math.PI / 2;
      sheet.position.set(-WALL_BACK - 0.012, (y0 + y1) / 2, (z0 + z1) / 2);
      this.group.add(sheet);
    }
  }

  addSeabed({ sand, sandNormal }) {
    const geometry = new THREE.PlaneGeometry(104, 120, 208, 240).rotateX(-Math.PI / 2);
    const position = geometry.attributes.position;
    for (let k = 0; k < position.count; k++) {
      const x = position.getX(k) - 52 - WALL_BACK - 0.05;
      const z = position.getZ(k) - 2;
      position.setXYZ(k, x, dune(x, z), z);
    }
    geometry.computeVertexNormals();
    const material = new THREE.ShaderMaterial({
      uniforms: { ...shared, uMap: { value: sand }, uNormal: { value: sandNormal } },
      vertexShader: `varying vec3 vWorld; varying vec3 vFacing; void main() { vWorld = position; vFacing = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `
        varying vec3 vWorld; varying vec3 vFacing; uniform sampler2D uMap, uNormal;
        ${WATER} ${NOISE}
        void main() {
          vec2 uv = vWorld.xz * 0.36;
          vec3 bump = texture2D(uNormal, uv).xyz * 2.0 - 1.0;
          float warp = noise3(vec3(vWorld.xz * 0.35, 2.0)) * 5.0;
          float ridge = cos(vWorld.x * 11.0 + vWorld.z * 3.0 + warp);
          vec3 normal = normalize(vFacing + vec3(bump.x + ridge * 0.24, 0.0, -bump.y + ridge * 0.07) * 0.85);
          vec3 colour = texture2D(uMap, uv).rgb * mix(0.75, 1.15, noise3(vec3(vWorld.xz * 0.8, 9.0))) * vec3(1.25, 1.14, 0.92);
          gl_FragColor = vec4(throughWater(colour * seaLight(normal, vWorld) * 1.25, vWorld), 1.0);
        }`,
    });
    const bed = new THREE.Mesh(geometry, material);
    bed.frustumCulled = false;
    this.group.add(bed);
  }

  scatter(source, spots, options) {
    const geometry = source.geometry.clone();
    geometry.setAttribute('aPhase', phases(spots.length));
    const colour = source.material.color;
    const material = seaMaterial({ map: source.material.map, tint: [colour.r, colour.g, colour.b], side: THREE.DoubleSide, gloss: 0.03, ...options });
    const mesh = new THREE.InstancedMesh(geometry, material, spots.length);
    const matrix = new THREE.Matrix4();
    const rotation = new THREE.Quaternion();
    spots.forEach(({ x, z, size, turn = between(0, Math.PI * 2), sink = 0, lean = 0.12, lift = 0 }, index) => {
      rotation.setFromEuler(new THREE.Euler(between(-lean, lean), turn, between(-lean, lean)));
      matrix.compose(new THREE.Vector3(x, dune(x, z) - sink * size + lift, z), rotation, new THREE.Vector3(size, size, size));
      mesh.setMatrixAt(index, matrix);
    });
    mesh.frustumCulled = false;
    this.group.add(mesh);
    return mesh;
  }

  addReef(reef, creatures) {
    const beds = [[-15.2, -6.2, 2.3], [-14.2, 1.6, 1.9], [-19.5, -2.6, 2.4], [-22, -11.5, 4], [-21, 9, 4], [-13.5, -12, 2.5], [-12.6, 7, 2.2], [-6, -11.5, 2.6], [-7, 7.2, 2.4], [-28, 0, 4]];
    const around = (count, [low, high], extra = {}, tightness = 1) =>
      Array.from({ length: count }, (_, index) => {
        const [x, z, radius] = beds[index % beds.length];
        const angle = between(0, Math.PI * 2);
        const reach = radius * Math.sqrt(random()) * tightness;
        return { x: x + Math.cos(angle) * reach, z: z + Math.sin(angle) * reach, size: between(low, high), ...extra };
      });
    const piece = (name) => merged(reef.getObjectByName(name))[0];
    this.scatter(piece('rock0'), around(12, [0.4, 0.95], { sink: 0.35 }, 0.7), { tint: [0.6, 0.62, 0.58] });
    this.scatter(piece('rock1'), around(14, [0.35, 0.8], { sink: 0.3 }), { tint: [0.6, 0.6, 0.6] });
    this.scatter(piece('rock2'), [...around(9, [0.35, 0.8], { sink: 0.25 }, 0.6), { x: -30, z: -16, size: 3.4, sink: 0.2 }, { x: -32, z: 15, size: 3, sink: 0.2 }], { tint: [0.55, 0.5, 0.48] });
    this.scatter(piece('rock3'), around(12, [0.4, 1.1], { sink: 0.2 }), { tint: [0.6, 0.55, 0.52] });
    this.scatter(piece('brain'), around(26, [0.45, 1.4], { sink: 0.05 }, 1.1), { tint: [0.95, 0.72, 0.3] });
    this.scatter(piece('staghorn'), around(34, [0.8, 1.9]), { tint: [1.5, 0.78, 0.6] });
    this.scatter(piece('table'), around(20, [0.7, 1.7]), { tint: [0.62, 0.5, 0.95] });
    this.scatter(piece('sponge'), around(28, [0.6, 1.5]), { tint: [1.5, 0.75, 0.16] });
    this.scatter(piece('fan'), around(30, [0.8, 1.9], { lean: 0.2 }), { tint: [1.4, 0.2, 0.55], swim: 'sway', sway: 0.03 });
    this.scatter(merged(creatures.getObjectByName('starfish'))[0], around(18, [0.7, 1.4], { lean: 0.05, lift: 0.05 }, 1.35), {});

    const blade = new THREE.PlaneGeometry(0.1, 1, 1, 12).translate(0, 0.5, 0);
    const spots = blade.attributes.position;
    for (let k = 0; k < spots.count; k++) {
      const h = spots.getY(k);
      spots.setX(k, spots.getX(k) * (1 - h ** 3) * (0.8 + 0.3 * Math.sin(h * 30)) + 0.05 * Math.sin(h * 7));
      spots.setZ(k, 0.06 * Math.cos(h * 9));
    }
    blade.computeVertexNormals();
    const grass = { geometry: blade, material: { map: null, color: new THREE.Color(1, 1, 1) } };
    this.scatter(grass, around(900, [0.35, 1.1], { lean: 0.2 }, 1.5), { tint: [0.13, 0.32, 0.07], swim: 'sway', sway: 0.22 });
    const groves = [[-17.4, -8.6, 1.3, 9], [-17.6, 6.6, 1.3, 9], [-24, -16, 2.2, 12], [-19.5, 14, 2, 11], [-27, 5, 2.2, 12], [-11.5, -15, 1.6, 8], [-10.5, 11.5, 1.6, 8]];
    const holdfasts = groves.flatMap(([x, z, radius, count]) => Array.from({ length: count }, (_, k) => {
      const angle = k * 2.4 + between(-0.3, 0.3);
      const reach = radius * Math.sqrt((k + 0.5) / count);
      return { x: x + Math.cos(angle) * reach, z: z + Math.sin(angle) * reach };
    }));
    this.scatter(piece('rock0'), holdfasts.map((spot) => ({ ...spot, size: between(0.35, 0.6), sink: 0.45 })), { tint: [0.5, 0.52, 0.46] });
    this.group.add(...kelpForest(holdfasts.map(({ x, z }) => new THREE.Vector3(x, dune(x, z) + 0.05, z)), random));

    const wreck = creatures.getObjectByName('wreck');
    for (const mesh of merged(wreck)) {
      const hull = new THREE.Mesh(mesh.geometry, seaMaterial({ map: mesh.material.map, tint: [0.8, 0.78, 0.62], gloss: 0, side: THREE.DoubleSide }));
      hull.position.set(-35, FLOOR + 4.2, -9);
      hull.rotation.set(0.1, 0.62, -0.42);
      hull.frustumCulled = false;
      this.group.add(hull);
    }
  }

  herd(name, material, options) {
    const node = this.creatures.getObjectByName(name);
    const box = new THREE.Box3().setFromObject(node);
    const length = box.max.z - box.min.z;
    const eyes = { tint: [0.012, 0.014, 0.018], gloss: 0.9 };
    const parts = merged(node).map(({ geometry, material: { map } }) => ({ geometry, material: seaMaterial({ map, length, ...material, ...(!map && eyes) }) }));
    this.addHerd(new Herd(parts, options));
  }

  addHerd(herd) {
    this.herds.push(herd);
    this.group.add(...herd.meshes);
  }

  addAnimals() {
    this.herd('great_white', { swim: 'fish', sway: 0.055, tint: [1.15, 1.2, 1.25], gloss: 0.2 }, { route: new Route([[-14.5, 2.4, -16], [-12.9, 1.9, -4], [-13.8, 2.2, 6], [-19, 3, 13], [-25, 3.6, 2], [-21, 3.2, -14]]), speed: 1.35, beat: 2.6, start: 4, wander: 0.1 });
    this.herd('great_white', { swim: 'fish', sway: 0.055, tint: [1.0, 1.05, 1.1], gloss: 0.2 }, { route: new Route([[-24, 6, 14], [-14, 7.2, 5], [-7, 6.2, 0], [-6, 6.4, -10], [-16, 7, -18], [-27, 6, -6]]), speed: 1.5, beat: 2.7, start: 30, sizes: [0.72, 0.72], wander: 0.1 });
    this.herd('manta', { swim: 'ray', tint: [0.95, 1.0, 1.05], gloss: 0.1 }, { route: new Route([[-12.6, 3.6, 13], [-12.4, 2.7, 1], [-13.4, 3.1, -9], [-7, 6, -13], [-6.2, 5.6, -2], [-6.5, 5.8, 9]]), count: 3, speed: 0.95, beat: 1.7, trail: 24, spread: [0.7, 0.5, 0], sizes: [0.62, 0.95], roll: 0.7, wander: 0.2 });

    const reefLoop = (x, y, z, r) => new Route(Array.from({ length: 7 }, (_, k) => {
      const a = (k / 7) * Math.PI * 2;
      return [x + Math.cos(a) * r * between(0.75, 1.2), y + between(-0.4, 0.5), z + Math.sin(a) * r * between(0.75, 1.2)];
    }));
    const pane = new Route([[-10.6, 1.4, -7.5], [-10.4, 1.9, -3], [-10.5, 1.3, 0.5], [-11.2, 1.8, 4.5], [-13.2, 1, 3], [-13.6, 1.4, -3], [-12.6, 0.8, -8]]);
    this.herd('blue_tang', { swim: 'fish', sway: 0.11 }, { route: pane, count: 12, speed: 0.55, beat: 8, trail: 9, spread: [0.8, 0.75, 0.6], sizes: [0.7, 1.15] });
    this.herd('clownfish', { swim: 'fish', sway: 0.12 }, { route: reefLoop(-12, -1.2, 0.4, 0.9), count: 22, speed: 0.22, beat: 9, trail: 5, spread: [0.5, 0.35, 0.5], sizes: [0.9, 1.5] });
    this.herd('sheephead', { swim: 'fish', sway: 0.09 }, { route: reefLoop(-14.5, -0.9, -3, 3.4), count: 9, speed: 0.45, beat: 4.4, trail: 18, spread: [0.8, 0.3, 0.8], sizes: [0.7, 1.15] });
    this.herd('pufferfish', { swim: 'fish', sway: 0.05 }, { route: reefLoop(-11.9, 0.3, -3.2, 1.2), count: 3, speed: 0.16, beat: 6, trail: 5, spread: [0.3, 0.4, 0.3], sizes: [0.8, 1.1] });
    this.herd('blue_tang', { swim: 'fish', sway: 0.11 }, { route: reefLoop(-6.2, 4.9, -2, 2.8), count: 6, speed: 0.5, beat: 8, trail: 7, spread: [0.5, 0.35, 0.5], sizes: [0.7, 1.2] });

    const sliver = new THREE.SphereGeometry(1, 8, 22).rotateX(Math.PI / 2);
    const spots = sliver.attributes.position;
    for (let k = 0; k < spots.count; k++) {
      const z = spots.getZ(k);
      const round = Math.max(Math.hypot(spots.getX(k), spots.getY(k)), 1e-5);
      const along = Math.acos(THREE.MathUtils.clamp(-z, -1, 1)) / Math.PI;
      const body = 0.06 + 0.94 * Math.sin(Math.PI * THREE.MathUtils.clamp((along - 0.12) / 0.88, 0, 1) ** 0.8) ** 0.85;
      const fork = THREE.MathUtils.smoothstep(0.17 - along, 0, 0.17);
      const high = spots.getY(k) / round;
      spots.setXYZ(k, (spots.getX(k) / round) * 0.0095 * body * (1 - 0.9 * fork), high * (0.0215 * body + 0.026 * fork), -0.095 + 0.19 * along - 0.022 * fork * (Math.abs(high) - 0.5));
    }
    sliver.computeVertexNormals();
    const silver = seaMaterial({ swim: 'fish', sway: 0.12, length: 0.19, tint: [0.62, 0.78, 0.82], gloss: 1.3 });
    this.addHerd(new Herd([{ geometry: sliver, material: silver }], { route: new Route([[-16, 3.2, -11], [-14.6, 2.6, -3], [-15.5, 3.6, 5], [-19, 5, 8], [-23, 4.4, 0], [-20, 3.8, -10]]), count: 900, speed: 0.95, beat: 13, trail: 12, spread: [1.1, 0.95, 1.1], sizes: [0.8, 1.25], wander: 0.5 }));
  }

  addJellyfish() {
    const homes = [[-14.6, 3.0, -0.5], [-15.7, 3.9, 0.3], [-15.4, 2.5, 1.0], [-16.5, 3.2, -0.9]];
    this.group.add(...seaNettles(homes, random));
  }

  addShafts() {
    const count = 26;
    const geometry = new THREE.PlaneGeometry(1, 1).translate(0, -0.5, 0);
    geometry.setAttribute('aPhase', phases(count));
    const material = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      uniforms: shared,
      vertexShader: `uniform float uTime; attribute float aPhase; varying vec2 vUv; varying float vPhase; varying vec3 vWorld;
        void main() { vUv = uv; vPhase = aPhase; vec4 w = instanceMatrix * vec4(position, 1.0); w.x += sin(uTime * 0.09 + aPhase) * 0.8; vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float uTime; varying vec2 vUv; varying float vPhase; varying vec3 vWorld;
        void main() {
          float across = vUv.x * 2.0 - 1.0;
          float beam = pow(1.0 - across * across, 2.0) * (0.55 + 0.45 * sin(across * 9.0 + vPhase * 7.0 + uTime * 0.35));
          float fade = smoothstep(0.0, 0.55, vUv.y) * smoothstep(1.0, 0.8, vUv.y);
          float flicker = 0.55 + 0.45 * sin(uTime * 0.4 + vPhase * 3.0);
          float near = smoothstep(1.5, 6.0, length(vWorld - cameraPosition));
          gl_FragColor = vec4(vec3(0.16, 0.52, 0.52) * beam * fade * flicker * near * 0.17, 1.0);
        }`,
    });
    const shafts = new THREE.InstancedMesh(geometry, material, count);
    const matrix = new THREE.Matrix4();
    for (let k = 0; k < count; k++) {
      const spot = new THREE.Vector3(between(-30, -12), 15.5, between(-20, 17));
      const rotation = new THREE.Quaternion().setFromEuler(new THREE.Euler(between(0.1, 0.22), Math.PI / 2 + between(-0.35, 0.35), between(0.12, 0.3)));
      shafts.setMatrixAt(k, matrix.compose(spot, rotation, new THREE.Vector3(between(0.8, 3.4), between(14, 19), 1)));
    }
    shafts.frustumCulled = false;
    this.group.add(shafts);
  }

  addParticles() {
    const make = (count, bubbles) => {
      const seeds = new Float32Array(count * 4).map(() => random());
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
      geometry.setAttribute('aSeed', new THREE.BufferAttribute(seeds, 4));
      const material = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { ...shared, uScale: { value: 900 } },
        vertexShader: /* glsl */ `
          uniform float uTime, uScale; attribute vec4 aSeed; varying float vFade;
          void main() {
            vec3 p;
            ${bubbles ? `
              float column = floor(aSeed.w * 5.0);
              float rise = fract(aSeed.y + uTime * (0.05 + 0.03 * aSeed.x));
              p = vec3(-10.6 - column * 1.7, -2.4 + rise * 13.0, -7.4 + fract(column * 0.39) * 12.0);
              p.xz += vec2(sin(uTime * 2.6 + aSeed.x * 40.0), cos(uTime * 2.2 + aSeed.z * 40.0)) * 0.06 * (0.4 + rise * 2.0) + (aSeed.xz - 0.5) * 0.16;
              float size = 0.006 + 0.02 * aSeed.x * aSeed.x;` : `
              vec3 range = vec3(18.0, 11.0, 26.0);
              p = vec3(-27.4, -2.4, -15.0) + mod(aSeed.xyz * range + vec3(0.05, -0.035, 0.09) * uTime * (0.5 + aSeed.w) + 0.25 * sin(uTime * 0.3 + aSeed.w * 40.0), range);
              float size = 0.0045 + 0.007 * aSeed.w;`}
            vec4 view = viewMatrix * vec4(p, 1.0);
            gl_Position = projectionMatrix * view;
            gl_PointSize = min(uScale * size / -view.z, 26.0);
            vFade = exp(view.z * 0.12) * smoothstep(0.3, 1.0, -view.z);
          }`,
        fragmentShader: bubbles
          ? `varying float vFade; void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; float r = length(q); if (r > 1.0) discard; float rim = smoothstep(0.55, 0.95, r) * smoothstep(1.0, 0.95, r); float glint = smoothstep(0.3, 0.0, length(q - vec2(-0.35, -0.4))); gl_FragColor = vec4(vec3(0.45, 0.9, 0.95) * (rim * 0.55 + glint * 1.2 + 0.03) * vFade, 1.0); }`
          : `varying float vFade; void main() { float r = length(gl_PointCoord * 2.0 - 1.0); gl_FragColor = vec4(vec3(0.42, 0.72, 0.7) * smoothstep(1.0, 0.1, r) * 0.42 * vFade, 1.0); }`,
      });
      const points = new THREE.Points(geometry, material);
      points.frustumCulled = false;
      this.group.add(points);
      return material;
    };
    this.pointMaterials = [make(2600, false), make(420, true)];
  }

  resize(height, fov) {
    const scale = height / Math.tan(THREE.MathUtils.degToRad(fov) / 2);
    for (const material of this.pointMaterials) material.uniforms.uScale.value = scale;
  }

  update(time, camera) {
    shared.uTime.value = time;
    this.dome.position.set(Math.max(camera.x, -WALL_BACK), camera.y, camera.z);
    for (const herd of this.herds) herd.update(time);
  }
}
