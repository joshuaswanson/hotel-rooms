import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { MORNING, at, morning, place, sprays, surface } from './morning.js';

const { clamp } = THREE.MathUtils;
const HALL = 1.35, VERANDA = 7.45, MAT = 0.15, SOIL = -0.3;
const WATER = -0.52, BATH_WATER = -0.2;
const POND = [12.9, -0.4, 2.35, 3.7], BATH = [10, -5.7, 1.75, 1.45];
const BRIDGE = { from: [10.25, -0.75], to: [15.75, -1.75], rise: 0.62, half: 0.49 };
const LIMIT = { out: 21.1, side: 9.25 };
const GRID = { u: 5.6, v: -11, step: 0.1, wide: 215, tall: 221 };
const KOI = 9;
const BLOOMS = [[12.2, 4.6, 3.4], [15.9, -7.2, 2.6], [9.6, -8.2, 1.6], [19.6, 7.2, 2.6]];

const LONG = Math.hypot(BRIDGE.to[0] - BRIDGE.from[0], BRIDGE.to[1] - BRIDGE.from[1]);
const ALONG = [(BRIDGE.to[0] - BRIDGE.from[0]) / LONG, (BRIDGE.to[1] - BRIDGE.from[1]) / LONG];
const onBridge = (u, v) => {
  const du = u - BRIDGE.from[0], dv = v - BRIDGE.from[1];
  return [(du * ALONG[0] + dv * ALONG[1]) / LONG, dv * ALONG[0] - du * ALONG[1]];
};
const pondEdge = (u, v) => {
  const x = (u - POND[0]) / POND[2], y = (v - POND[1]) / POND[3], angle = Math.atan2(y, x);
  const rim = 1 + 0.1 * Math.sin(3 * angle + 1) + 0.06 * Math.sin(5 * angle + 0.4);
  return (Math.hypot(x, y) / rim - 1) * (POND[2] + 0.5 * (POND[3] - POND[2]) * Math.sin(angle) ** 2);
};

/** The sky, and Fuji over the lake, too far off to shift as you walk. */
function distance({ sky, fuji }) {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), surface({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { uFuji: { value: fuji } },
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */ `
      varying vec3 vRay; uniform sampler2D uFuji; ${MORNING}
      void main() {
        vec3 ray = normalize(vRay); vec3 colour = skyColour(ray);
        float azimuth = degrees(atan(-ray.z, ray.x)), up = degrees(asin(ray.y));
        if (abs(azimuth) < 94.8 && up < 13.9) {
          vec2 spot = vec2((95.0 - azimuth) / 190.0, (14.0 - max(up, -19.9)) / 34.0);
          float lake = smoothstep(-2.4, -4.0, up);
          spot.x += lake * 0.00025 * sin(up * 90.0 + uTime * 0.8 + 3.0 * sin(azimuth * 0.7)) ;
          vec4 land = texture2D(uFuji, spot);
          colour = mix(colour, decoded(land.rgb), land.a * smoothstep(13.6, 12.6, up) * smoothstep(94.0, 88.0, abs(azimuth)));
        }
        colour = max(mix(vec3(dot(colour, vec3(0.21, 0.72, 0.07))), colour, 1.3), 0.0) * mix(0.92, 0.74, smoothstep(5.0, 40.0, up));
        gl_FragColor = vec4(colour, 1.0);
      }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

/** The slope that drops away towards the lake, and the trees on it. */
function hillside(buffer, trees) {
  const data = new Float32Array(buffer);
  const [wide, tall, count] = data;
  const us = data.subarray(3, 3 + wide), vs = data.subarray(3 + wide, 3 + wide + tall);
  const heights = data.subarray(3 + wide + tall, 3 + wide + tall + wide * tall), rows = data.slice(3 + wide + tall + wide * tall);
  const points = new Float32Array(wide * tall * 3), index = [];
  for (let j = 0; j < tall; j++) for (let i = 0; i < wide; i++) at(us[i], vs[j], heights[j * wide + i]).toArray(points, 3 * (j * wide + i));
  for (let j = 0; j < tall - 1; j++) for (let i = 0; i < wide - 1; i++) index.push(...[0, 1, wide + 1, 0, wide + 1, wide].map((k) => k + j * wide + i));
  const land = new THREE.BufferGeometry();
  land.setAttribute('position', new THREE.BufferAttribute(points, 3)).setIndex(index);
  land.computeVertexNormals();
  const ground = new THREE.Mesh(land, surface({
    vertexShader: 'varying vec3 vWorld, vFacing; void main() { vWorld = position; vFacing = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vFacing; ${MORNING}
      void main() {
        float far = distance(vWorld, cameraPosition);
        float patches = fbm(vWorld * 0.11, 4), blades = mix(0.5, noise3(vWorld * vec3(9.0, 3.0, 9.0)), exp(-far * 0.02));
        vec3 paint = mix(vec3(0.020, 0.034, 0.008), vec3(0.085, 0.115, 0.024), smoothstep(0.3, 0.7, patches)) * (0.6 + 0.8 * blades);
        paint = mix(paint, vec3(0.42, 0.25, 0.26), 0.22 * smoothstep(0.5, 0.85, noise3(vWorld * 2.3 + 5.0)));
        vec3 normal = normalize(vFacing); if (normal.y < 0.0) normal = -normal;
        float dapple = smoothstep(0.35, 0.65, fbm(vWorld * 0.35 + 9.0, 3));
        gl_FragColor = vec4(aired(paint * (uSunColour * max(dot(normal, uSunward), 0.0) * dapple + uShade * 0.6), far), 1.0);
      }`,
    side: THREE.DoubleSide,
  }));
  const wood = new THREE.InstancedBufferGeometry();
  wood.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  const buffered = new THREE.InstancedInterleavedBuffer(rows, 6);
  wood.setAttribute('aSpot', new THREE.InterleavedBufferAttribute(buffered, 4, 0)).setAttribute('aKind', new THREE.InterleavedBufferAttribute(buffered, 2, 4));
  wood.instanceCount = count;
  const forest = new THREE.Mesh(wood, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uTrees: { value: trees } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot; attribute vec2 aKind; varying vec2 vUv; varying vec3 vWorld, vTone; ${MORNING}
      void main() {
        vec3 root = toWorld(aSpot.xyz) + vec3(${at(0, 0, 0).x.toFixed(2)}, 0.0, ${at(0, 0, 0).z.toFixed(2)});
        vec2 toward = normalize(cameraPosition.xz - root.xz);
        vec3 right = vec3(toward.y, 0.0, -toward.x);
        float flip = fract(aKind.y * 37.0) > 0.5 ? -1.0 : 1.0;
        float bend = 0.012 * sin(uTime * 0.8 + root.x) * position.y;
        vWorld = root + right * (position.x + bend) * aSpot.w + vec3(0.0, position.y * aSpot.w, 0.0);
        vUv = (vec2(mod(aKind.x, 4.0), floor(aKind.x / 4.0)) + vec2(0.5 + position.x * flip * 0.99, 1.0 - 0.995 * position.y)) / vec2(4.0, 2.0);
        vTone = vec3(aKind.y, step(3.5, aKind.x), position.y);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld, vTone; uniform sampler2D uTrees; ${MORNING}
      void main() {
        vec2 texels = vUv * vec2(2048.0, 1024.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uTrees, vUv);
        float cover = painted.a * (1.0 + 0.22 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.25) discard;
        vec3 paint = pow(painted.rgb, vec3(2.2)) * vTone.x;
        vec3 lit = mix(paint * vec3(1.5, 1.34, 1.32), paint * vec3(2.9, 2.9, 2.2), vTone.y) * (0.55 + 0.5 * vTone.z);
        gl_FragColor = vec4(aired(lit, distance(vWorld, cameraPosition)), cover);
      }`,
  }));
  forest.frustumCulled = false;
  return [ground, forest];
}

/** Still water: ripples, what lies under it, and on top the garden upside down. */
function water({ depth, clear, murk, ripple, surfaceAt }) {
  return {
    uniforms: { uDepth: { value: depth }, uClear: { value: clear }, uMurk: { value: murk }, uRipple: { value: ripple }, uSurface: { value: surfaceAt } },
    head: /* glsl */ `
      varying vec3 vWorld; uniform sampler2D uDepth; uniform vec3 uMurk; uniform float uClear, uRipple, uSurface; ${MORNING}
      vec2 slope(vec2 p) {
        vec2 total = vec2(0.0);
        for (int k = 0; k < 4; k++) {
          float f = float(k), size = 5.0 * pow(1.75, f); vec2 way = vec2(cos(f * 2.1 + 0.6), sin(f * 2.1 + 0.6));
          total += way * cos(dot(p, way) * size + uTime * (0.9 + 0.5 * f) + 2.4 * noise3(vec3(p * 1.4, f + uTime * 0.12)) * 3.0) / (1.0 + f);
        }
        return total * uRipple;
      }
      vec4 settled(vec3 mirrored, vec2 bend, vec3 light) {
        vec3 toEye = normalize(cameraPosition - vWorld), normal = normalize(vec3(-bend.x, 1.0, -bend.y));
        vec3 spot = fromWorld(vWorld);
        float bed = texture2D(uDepth, (spot.xy - vec2(${GRID.u.toFixed(1)}, ${GRID.v.toFixed(1)}) + 0.05) / (${GRID.step.toFixed(1)} * vec2(${GRID.wide}.0, ${GRID.tall}.0))).r;
        float deep = max(uSurface - bed, 0.0) / max(toEye.y, 0.25);
        float shine = 0.02 + 0.98 * pow(1.0 - max(dot(normal, toEye), 0.0), 5.0);
        float murk = 1.0 - exp(-deep * uClear);
        vec3 glint = uSunColour * 26.0 * pow(max(dot(reflect(-toEye, normal), uSunward), 0.0), 1400.0);
        return vec4(mirrored * shine + uMurk * light * murk * (1.0 - shine) + glint, 1.0 - (1.0 - shine) * (1.0 - murk));
      }`,
    blend: { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor },
  };
}

const pool = ([u, v, across, along], margin, height) => {
  const geometry = new THREE.CircleGeometry(1, 72);
  geometry.scale(across * margin, along * margin, 1);
  return { geometry, stand: (mesh) => (mesh.rotation.x = -Math.PI / 2, mesh.position.copy(at(u, v, height)), mesh) };
};

function pond(depth) {
  const { geometry, stand } = pool(POND, 1.22, WATER);
  const mirror = new Reflector(geometry, { textureWidth: 1024, textureHeight: 1024, multisample: 2, clipBias: 0.002 });
  const { uniforms, head, blend } = water({ depth, clear: 1.25, murk: new THREE.Color(0.045, 0.075, 0.045), ripple: 0.012, surfaceAt: WATER });
  Object.assign(mirror.material, blend);
  Object.assign(mirror.material.uniforms, morning, uniforms);
  mirror.material.vertexShader = 'uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vWorld; void main() { vUv = textureMatrix * vec4(position, 1.0); vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }';
  mirror.material.fragmentShader = /* glsl */ `
    varying vec4 vUv; uniform sampler2D tDiffuse; ${head}
    void main() {
      vec2 bend = slope(vWorld.xz);
      vec2 spot = vUv.xy / vUv.w + bend * vec2(0.9, 1.6);
      gl_FragColor = settled(texture2D(tDiffuse, spot).rgb, bend, uShade);
    }`;
  mirror.renderOrder = 4;
  return stand(mirror);
}

function spring(depth) {
  const { geometry, stand } = pool(BATH, 1.12, BATH_WATER);
  const { uniforms, head, blend } = water({ depth, clear: 1.25, murk: new THREE.Color(0.21, 0.35, 0.32), ripple: 0.03, surfaceAt: BATH_WATER });
  const mesh = new THREE.Mesh(geometry, surface({
    ...blend, uniforms,
    vertexShader: 'varying vec3 vWorld; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      ${head}
      void main() {
        vec2 away = vWorld.xz - vec2(${at(10.55, 0, 0).x.toFixed(2)}, ${at(0, -6.2, 0).z.toFixed(2)});
        float from = length(away);
        vec2 bend = slope(vWorld.xz * 1.3) + 0.09 * away / max(from, 0.05) * cos(from * 26.0 - uTime * 9.0) * exp(-from * 2.6);
        vec3 toEye = normalize(cameraPosition - vWorld);
        vec3 bounced = reflect(-toEye, normalize(vec3(-bend.x, 1.0, -bend.y)));
        gl_FragColor = settled(skyColour(bounced) * mix(vec3(0.42, 0.36, 0.38), vec3(1.0), smoothstep(0.25, 0.7, bounced.y)), bend, uShade * 0.9 + 0.12 * uSunColour);
      }`,
  }));
  mesh.renderOrder = 4;
  return stand(mesh);
}

/** Water falling from a pipe. `run` is how far out it travels while it drops. */
function stream(from, run, drop, radius) {
  const path = new THREE.CatmullRomCurve3(Array.from({ length: 9 }, (_, k) => new THREE.Vector3((run[0] * k) / 8, -drop * (k / 8) ** 2, (run[1] * k) / 8)));
  const mesh = new THREE.Mesh(new THREE.TubeGeometry(path, 24, radius, 10), surface({
    transparent: true, depthWrite: false,
    vertexShader: `varying vec2 vUv; varying vec3 vWorld, vFacing; ${MORNING} void main() { vUv = uv; vec3 p = position + normal * ${radius.toFixed(4)} * (0.7 * sin(uv.x * 30.0 - uTime * 16.0) * uv.x - 0.25 * uv.x); vWorld = (modelMatrix * vec4(p, 1.0)).xyz; vFacing = normal; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld, vFacing; ${MORNING}
      void main() {
        vec3 toEye = normalize(cameraPosition - vWorld), normal = normalize(vFacing);
        float rim = pow(1.0 - abs(dot(normal, toEye)), 2.0), streak = noise3(vec3(vUv.y * 14.0, vUv.x * 7.0 - uTime * 6.0, 2.0));
        gl_FragColor = vec4(skyColour(reflect(-toEye, normal)) * 0.9 + 0.5 * smoothstep(0.6, 0.85, streak), 0.16 + 0.6 * rim + 0.35 * smoothstep(0.55, 0.8, streak));
      }`,
  }));
  mesh.position.copy(from);
  mesh.renderOrder = 5;
  return mesh;
}

function mist() {
  const count = 26, seeds = Float32Array.from({ length: count * 4 }, (_, k) => (Math.sin(k * 91.7 + 3) * 43758.5453) % 1).map(Math.abs);
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
  geometry.instanceCount = count;
  const middle = at(BATH[0], BATH[1], BATH_WATER);
  const mesh = new THREE.Mesh(geometry, surface({
    transparent: true, depthWrite: false,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; varying vec2 vUv; varying float vFade, vSeed; ${MORNING}
      void main() {
        float age = fract(uTime * (0.045 + 0.03 * aSeed.w) + aSeed.z), a = aSeed.x * 6.2831853;
        vec3 middle = vec3(${middle.x.toFixed(2)}, ${middle.y.toFixed(2)}, ${middle.z.toFixed(2)}) + vec3(cos(a) * 1.35, 0.0, sin(a) * 1.1) * sqrt(aSeed.y);
        middle += vec3(0.35 * age + 0.12 * sin(age * 5.0 + a), 0.12 + 1.35 * age, 0.25 * age);
        vec3 toEye = normalize(cameraPosition - middle), right = normalize(cross(vec3(0.0, 1.0, 0.0), toEye)), up = cross(toEye, right);
        float size = 0.55 + 1.15 * age;
        vUv = position.xy; vSeed = aSeed.x * 40.0;
        vFade = smoothstep(0.0, 0.2, age) * smoothstep(1.0, 0.35, age) * smoothstep(0.5, 1.6, distance(cameraPosition, middle));
        gl_Position = projectionMatrix * viewMatrix * vec4(middle + (right * position.x + up * position.y) * size, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vFade, vSeed; ${MORNING}
      void main() {
        float body = smoothstep(0.5, 0.05, length(vUv)) * smoothstep(0.32, 0.72, fbm(vec3(vUv * 3.2 + vSeed, uTime * 0.16 + vSeed), 4));
        gl_FragColor = vec4(vec3(1.02, 1.0, 0.98), body * vFade * 0.42);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}

const PETAL = /* glsl */ `
  float outline(vec2 p) { float r = length(p * vec2(1.25, 1.0)); return 0.92 - 0.3 * smoothstep(0.32, 0.0, abs(p.x)) * smoothstep(0.4, 1.0, p.y) - r; }`;

/** Loose petals: in the air, on the pond, and where they came to rest. */
function petals({ ground, falling = 460, floating = 230, fallen = 2600 }) {
  const random = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
  const rows = [];
  for (let k = 0; k < falling; k++) rows.push(8.7 + 12.5 * random(), -9 + 18 * random(), 0, 0, random(), random(), random(), 0.7 + 0.5 * random());
  while (rows.length < 8 * (falling + floating)) {
    const a = random() * 7, r = Math.sqrt(random()) * 1.05, u = POND[0] + POND[2] * r * Math.cos(a), v = POND[1] + POND[3] * r * Math.sin(a);
    if (pondEdge(u, v) < -0.16) rows.push(u, v, WATER + 0.004, 1, random(), random(), random(), 0.8 + 0.4 * random());
  }
  while (rows.length < 8 * (falling + floating + fallen)) {
    const [cu, cv, reach] = BLOOMS[Math.floor(random() ** 1.6 * BLOOMS.length)], a = random() * 7, r = reach * Math.sqrt(-1.1 * Math.log(random() + 1e-4));
    const u = cu + r * Math.cos(a), v = cv + r * Math.sin(a);
    if (u < 8.2 || u > 21.4 || Math.abs(v) > 9.5 || pondEdge(u, v) < 0.5 || Math.hypot(u - BATH[0], v - BATH[1]) < 2) continue;
    rows.push(u, v, ground(u, v) + 0.012, 2, random(), random(), random(), 0.8 + 0.4 * random());
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  const data = new THREE.InstancedInterleavedBuffer(new Float32Array(rows), 8);
  geometry.setAttribute('aPlace', new THREE.InterleavedBufferAttribute(data, 4, 0)).setAttribute('aSeed', new THREE.InterleavedBufferAttribute(data, 4, 4));
  geometry.instanceCount = rows.length / 8;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    vertexShader: /* glsl */ `
      attribute vec4 aPlace, aSeed; varying vec2 vUv; varying vec3 vFacing; varying float vTone; ${MORNING}
      mat3 spun(vec3 axis, float a) { float c = cos(a), s = sin(a); vec3 t = (1.0 - c) * axis; return mat3(t.x * axis + vec3(c, s * axis.z, -s * axis.y), t.y * axis + vec3(-s * axis.z, c, s * axis.x), t.z * axis + vec3(s * axis.y, -s * axis.x, c)); }
      void main() {
        vec3 spot = aPlace.xyz; float size = 0.0085 * aSeed.w; mat3 lie;
        if (aPlace.w < 0.5) {
          float age = fract(uTime * (0.055 + 0.03 * aSeed.y) + aSeed.x), t = uTime + aSeed.z * 60.0;
          spot.z = mix(5.4, -0.32, age);
          spot.x += 2.4 * age - 1.2 + 0.32 * sin(t * 0.9) + 0.12 * sin(t * 2.3); spot.y += -1.9 * age + 0.9 + 0.32 * cos(t * 0.7);
          spot.x = max(spot.x, 8.0);
          size *= smoothstep(0.0, 0.05, age) * smoothstep(1.0, 0.985, age);
          lie = spun(normalize(aSeed.xyz - 0.5), t * (1.5 + 2.0 * aSeed.y));
        } else {
          float turn = aSeed.x * 6.2831853;
          if (aPlace.w < 1.5) { spot.xy += 0.12 * vec2(sin(uTime * 0.11 + aSeed.y * 20.0), cos(uTime * 0.09 + aSeed.z * 20.0)); turn += 0.3 * sin(uTime * 0.13 + aSeed.y * 9.0); }
          lie = spun(vec3(0.0, 1.0, 0.0), turn) * spun(vec3(1.0, 0.0, 0.0), -1.5707963 + (aPlace.w > 1.5 ? 0.5 * (aSeed.y - 0.5) : 0.0));
        }
        vec3 middle = toWorld(spot) + vec3(${at(0, 0, 0).x.toFixed(2)}, 0.0, ${at(0, 0, 0).z.toFixed(2)});
        size = max(size, 0.0011 * distance(cameraPosition, middle) * step(0.0001, size));
        vec2 p = position.xy;
        vUv = p; vTone = aSeed.y; vFacing = lie * normalize(vec3(-0.7 * p.x, 0.0, 1.0));
        gl_Position = projectionMatrix * viewMatrix * vec4(middle + lie * vec3(p, 0.22 * p.x * p.x) * size, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vFacing; varying float vTone; ${MORNING} ${PETAL}
      void main() {
        float edge = outline(vUv), cover = clamp(edge / max(fwidth(edge), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 paint = mix(vec3(0.86, 0.56, 0.60), vec3(0.90, 0.74, 0.74), smoothstep(-0.8, 0.7, vUv.y) * (0.6 + 0.4 * vTone));
        gl_FragColor = vec4(paint * (uSunColour * (0.12 + 0.34 * abs(dot(normalize(vFacing), uSunward))) + uShade * 0.55), cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** Carp that wander the pond. */
class Koi {
  constructor() {
    const rings = 26, around = 12, points = [], index = [], parts = [];
    const outline = (t) => 0.105 * Math.sin(Math.PI * Math.min(t * 0.92 + 0.05, 1)) ** 0.75 * (1 - 0.55 * t) + 0.006;
    for (let j = 0; j <= rings; j++) for (let k = 0; k <= around; k++) {
      const t = j / rings, a = (k / around) * 2 * Math.PI, r = outline(t);
      points.push(0.5 - t * 0.86, Math.sin(a) * r * 1.02, Math.cos(a) * r * 0.86), parts.push(0);
    }
    for (let j = 0; j < rings; j++) for (let k = 0; k < around; k++) { const a = j * (around + 1) + k; index.push(a, a + 1, a + around + 2, a, a + around + 2, a + around + 1); }
    const fin = (corners) => { const base = points.length / 3; corners.forEach((c) => (points.push(...c), parts.push(1))); for (let k = 1; k < corners.length - 1; k++) index.push(base, base + k, base + k + 1); };
    fin([[-0.32, 0, 0], [-0.42, 0.085, 0.012], [-0.6, 0.12, 0.02], [-0.5, 0.01, 0], [-0.58, -0.09, -0.02], [-0.42, -0.07, -0.012]]);
    for (const side of [-1, 1]) fin([[0.24, -0.03, side * 0.075], [0.21, -0.045, side * 0.17], [0.13, -0.05, side * 0.215], [0.09, -0.045, side * 0.16], [0.15, -0.035, side * 0.075]]), fin([[-0.06, -0.06, side * 0.05], [-0.1, -0.075, side * 0.12], [-0.17, -0.075, side * 0.12], [-0.14, -0.06, side * 0.045]]);
    fin([[0.14, 0.09, 0], [0.07, 0.145, 0], [-0.1, 0.1, 0], [-0.13, 0.055, 0]]);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)).setAttribute('aFin', new THREE.Float32BufferAttribute(parts, 1)).setIndex(index);
    geometry.computeVertexNormals();
    this.phase = new THREE.InstancedBufferAttribute(new Float32Array(KOI * 2), 2);
    geometry.setAttribute('aSwim', this.phase);
    this.mesh = new THREE.InstancedMesh(geometry, surface({
      side: THREE.DoubleSide,
      vertexShader: /* glsl */ `
        attribute vec2 aSwim; attribute float aFin; varying vec3 vLocal, vNormal, vWorld; varying float vKind, vFin; ${MORNING}
        void main() {
          vLocal = position; vKind = aSwim.y; vFin = aFin;
          float back = 0.5 - position.x, wave = 0.062 * back * back * sin(aSwim.x - back * 4.6);
          vec3 p = position + vec3(0.0, 0.0, wave);
          mat4 stand = modelMatrix * instanceMatrix; vec4 world = stand * vec4(p, 1.0);
          vWorld = world.xyz; vNormal = mat3(stand) * normal; gl_Position = projectionMatrix * viewMatrix * world;
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vLocal, vNormal, vWorld; varying float vKind, vFin; ${MORNING}
        void main() {
          float patches = noise3(vec3(vLocal.xz * vec2(5.5, 7.0), vKind * 7.3) + 2.0), small = noise3(vec3(vLocal.xz * vec2(11.0, 13.0), vKind * 3.1));
          vec3 white = vec3(0.82, 0.78, 0.70), red = vec3(0.72, 0.10, 0.015), black = vec3(0.02, 0.02, 0.025), gold = vec3(0.80, 0.42, 0.05);
          float kind = mod(vKind, 5.0);
          vec3 paint = kind < 2.0 ? mix(white, red, smoothstep(0.50, 0.54, patches)) : kind < 3.0 ? mix(mix(white, red, smoothstep(0.52, 0.56, patches)), black, smoothstep(0.66, 0.69, small)) : kind < 4.0 ? gold * (0.85 + 0.3 * small) : mix(red * 1.1, black, smoothstep(0.62, 0.66, small));
          vec2 scale = vec2(vLocal.x * 46.0, atan(vLocal.y, vLocal.z) * 6.0); scale.y += 0.5 * mod(floor(scale.x), 2.0);
          paint *= mix(0.86 + 0.2 * smoothstep(0.5, 0.2, length(fract(scale) - 0.5)), 1.0, vFin);
          if (length(vec2(vLocal.x - 0.405, vLocal.y - 0.018)) < 0.012 && vFin < 0.5) paint = black;
          vec3 normal = normalize(vNormal); if (dot(normal, cameraPosition - vWorld) < 0.0) normal = -normal;
          float web = 0.6 + 0.9 * smoothstep(0.5, 0.8, noise3(vec3(vWorld.xz * 6.0, uTime * 0.8)));
          float deep = ${WATER.toFixed(2)} - vWorld.y;
          gl_FragColor = vec4(paint * (uSunColour * 0.34 * max(normal.y, 0.0) * web + uShade * (0.45 + 0.35 * normal.y)) * exp(-deep * vec3(1.3, 0.8, 1.0)) * mix(1.0, 0.8, vFin), 1.0);
        }`,
    }), KOI);
    this.mesh.frustumCulled = false;
    this.frame = new THREE.Object3D();
  }

  update(time) {
    const { frame } = this;
    for (let k = 0; k < KOI; k++) {
      const pace = (k % 2 ? -1 : 1) * (0.085 + 0.02 * ((k * 7) % 4)), size = 0.42 + 0.05 * ((k * 5) % 4);
      const where = (t) => {
        const a = t * pace + k * 2.4, r = 0.31 + 0.13 * Math.sin(t * 0.06 + k * 1.7);
        return [POND[0] - 0.12 + POND[2] * r * 1.25 * Math.cos(a) + 0.12 * Math.sin(t * 0.21 + k), POND[1] + 0.15 + POND[3] * r * 1.3 * Math.sin(a) + 0.18 * Math.sin(t * 0.17 + 2 * k)];
      };
      const [u, v] = where(time), [nu, nv] = where(time + 0.05);
      frame.position.copy(at(u, v, WATER - 0.115 - 0.045 * (k % 3) - 0.02 * Math.sin(time * 0.3 + k)));
      frame.rotation.set(0, Math.atan2(nv - v, nu - u), 0);
      frame.scale.setScalar(size);
      frame.updateMatrix();
      this.mesh.setMatrixAt(k, frame.matrix);
      this.phase.setXY(k, time * (4.2 + (k % 3) * 0.6) + k * 2, k * 1.37);
    }
    this.mesh.instanceMatrix.needsUpdate = this.phase.needsUpdate = true;
  }
}

/** Everything beyond the veranda that moves, and how you move through it. */
export class Garden {
  constructor(files) {
    morning.uSky.value = files.sky;
    this.group = new THREE.Group();
    this.heights = new Float32Array(files.lie);
    const depth = new THREE.DataTexture(Uint16Array.from(this.heights, THREE.DataUtils.toHalfFloat), GRID.wide, GRID.tall, THREE.RedFormat, THREE.HalfFloatType);
    Object.assign(depth, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
    this.koi = new Koi();
    this.pond = pond(depth);
    const { facts } = files, from = (p) => new THREE.Vector3(...p);
    const hot = stream(from(facts.hotspout), [-0.12, 0.09], from(facts.hotspout).y - BATH_WATER, 0.028);
    const cold = stream(from(facts.spout), [0, 0.02], 0.31, 0.0075);
    this.spill = stream(from(facts.scarer).add(new THREE.Vector3(-0.37, -0.26, 0)), [-0.1, 0], 0.16, 0.017);
    const basin = new THREE.Mesh(new THREE.CircleGeometry(0.22, 40).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial());
    basin.material = surface({
      vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: `varying vec3 vWorld; ${MORNING} void main() { vec3 toEye = normalize(cameraPosition - vWorld); float ripple = 0.05 * sin(noise3(vec3(vWorld.xz * 24.0, uTime * 1.4)) * 14.0); vec3 normal = normalize(vec3(ripple, 1.0, ripple)); float shine = 0.03 + 0.97 * pow(1.0 - max(dot(normal, toEye), 0.0), 5.0); gl_FragColor = vec4(mix(vec3(0.03, 0.04, 0.03), skyColour(reflect(-toEye, normal)) * 0.8, shine), 1.0); }`,
    });
    basin.position.copy(from(facts.basin));
    this.foliage = sprays(new Float32Array(files.foliage), files);
    this.group.add(distance(files), ...hillside(files.hill, files.trees), this.foliage, petals({ ground: (u, v) => this.lie(u, v) }), this.koi.mesh, this.pond, spring(depth), hot, cold, this.spill, basin, mist());
    this.hidden = [this.koi.mesh];
    const draw = this.pond.onBeforeRender;
    this.pond.onBeforeRender = (...given) => {
      for (const node of this.hidden) node.visible = false;
      draw.apply(this.pond, given);
      for (const node of this.hidden) node.visible = true;
    };
  }

  lie(u, v) {
    const x = clamp((u - GRID.u) / GRID.step, 0, GRID.wide - 1.001), y = clamp((v - GRID.v) / GRID.step, 0, GRID.tall - 1.001);
    const i = Math.floor(x), j = Math.floor(y), s = x - i, t = y - j, h = (a, b) => this.heights[(j + b) * GRID.wide + i + a];
    return (h(0, 0) * (1 - s) + h(1, 0) * s) * (1 - t) + (h(0, 1) * (1 - s) + h(1, 1) * s) * t;
  }

  floor(x, z) {
    const [u, v] = place(x, z);
    if (u < HALL) return 0;
    if (u < VERANDA) return MAT;
    if (u < 8.17 && Math.abs(v) < 0.78) return SOIL + 0.22;
    if (!this.onBridge(u, v)) return this.lie(u, v);
    return Math.max(this.lie(u, v), SOIL + 0.05 + BRIDGE.rise * (1 - (2 * onBridge(u, v)[0] - 1) ** 2));
  }

  onBridge(u, v) {
    const [t, side] = onBridge(u, v);
    return t > 0 && t < 1 && Math.abs(side) < 0.6;
  }

  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (u < VERANDA) return;
    u = Math.min(u, LIMIT.out);
    v = clamp(v, -LIMIT.side, LIMIT.side);
    const [t, side] = onBridge(u, v);
    const kept = BRIDGE.half - 0.2;
    if (t > -0.06 && t < 1.06 && Math.abs(side) < kept + 0.12) {
      const over = clamp(side, -kept, kept) - side;
      u -= ALONG[1] * over;
      v += ALONG[0] * over;
    } else {
      for (let k = 0; k < 4; k++) {
        const short = 0.55 - pondEdge(u, v);
        if (short <= 0) break;
        const du = pondEdge(u + 0.01, v) - pondEdge(u - 0.01, v), dv = pondEdge(u, v + 0.01) - pondEdge(u, v - 0.01), size = Math.hypot(du, dv) || 1;
        u += (du / size) * short;
        v += (dv / size) * short;
      }
    }
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  pouring(share) {
    this.spill.visible = share > 0.25;
  }

  update(time) {
    this.koi.update(time);
  }

  resize(height) {
    this.pond.getRenderTarget().setSize(Math.round(height * 0.9), Math.round(height * 0.6));
  }
}
