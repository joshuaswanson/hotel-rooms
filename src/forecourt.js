import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { at } from './discolight.js';
import { NOISE } from './glsl.js';

const { smoothstep } = THREE.MathUtils;
const LANES = [{ u: 23.9, way: -1 }, { u: 27.7, way: 1 }], FAR = 130, LOT_FROM = 8.2, WIDE = 150, DEEP = 80, STATION_GAIN = 1.3;
/** Which piece of ground has the station's light baked onto it: out from the hotel's door, and along the road. */
const APRON = { u0: 24, v0: -3, size: 36 };

/** What the tubes give off at this moment, and what goes by on the road. Shared by every surface that shows it. */
export const evening = {
  uEveningTime: { value: 0 }, uRose: { value: new THREE.Vector3(1, 0.1, 0.42) }, uTeal: { value: new THREE.Vector3(0.04, 0.85, 0.8) }, uAmber: { value: new THREE.Vector3(1, 0.52, 0.2) },
  uPassing: { value: [new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, 0)] },
};

/** Puts the colours back into the light map that holds the rose, the teal and the amber tubes to a channel each. */
export const neonLight = {
  uniforms: evening,
  code: 'uniform vec3 uRose, uTeal, uAmber;',
  light: 'windowLight = max(windowLight.r, 0.0) * uRose + max(windowLight.g, 0.0) * uTeal + max(windowLight.b, 0.0) * uAmber; windowLight /= 1.0 + 0.40 * max(windowLight.r, max(windowLight.g, windowLight.b));',
};

/** Takes everything that stands outside out of the suite, for it to be given reflections of its own. */
export function parted(suite) {
  const outside = new THREE.Group(), found = [];
  suite.updateMatrixWorld(true);
  suite.traverse((node) => node.isMesh && node.material.name.startsWith('lot_') && found.push(node));
  for (const mesh of found) outside.attach(mesh);
  return outside;
}

const SKY = /* glsl */ `
uniform float uEveningTime;
vec3 dusk(vec3 way) {
  float h = way.y, low = max(h, 0.0); vec2 flat_ = normalize(way.xz + 1e-5);
  float west = max(dot(flat_, normalize(vec2(1.0, -0.42))), 0.0), glow = pow(west, 2.5);
  vec3 colour = mix(mix(vec3(0.075, 0.034, 0.105), vec3(1.05, 0.27, 0.085), glow), mix(vec3(0.040, 0.030, 0.105), vec3(0.42, 0.090, 0.20), glow), smoothstep(0.0, 0.14, low));
  colour = mix(colour, vec3(0.020, 0.022, 0.082), smoothstep(0.08, 0.46, low));
  colour = mix(colour, vec3(0.0055, 0.008, 0.034), smoothstep(0.35, 1.0, low));
  return colour;
}
float ridge(float turn, float tall, float seed) { return tall * (0.35 + 0.9 * fbm(vec3(turn * 5.0, seed, 1.0), 5)); }
vec3 heavens(vec3 way) {
  vec3 colour = dusk(way); float h = way.y, turn = atan(way.z, way.x);
  vec2 deck = way.xz / (max(h, 0.0) + 0.14); vec3 drift = vec3(deck * vec2(0.42, 0.95) + vec2(0.0, 0.004 * uEveningTime), 4.0);
  float cloud = smoothstep(0.50, 0.74, fbm(drift, 6)) * smoothstep(0.02, 0.10, h) * smoothstep(0.62, 0.22, h), belly = smoothstep(0.46, 0.80, fbm(drift + vec3(0.10, 0.03, 0.0), 6));
  float west = pow(max(dot(normalize(way.xz), normalize(vec2(1.0, -0.42))), 0.0), 2.0);
  colour = mix(colour, mix(vec3(0.030, 0.022, 0.060), vec3(1.15, 0.24, 0.19) * west + vec3(0.09, 0.035, 0.11), belly * 0.8), cloud * 0.72);
  vec3 cell = floor(way * 190.0); float star = hash31(cell), spot = length(fract(way * 190.0) - 0.5);
  colour += vec3(0.75, 0.83, 1.0) * step(0.9962, star) * smoothstep(0.36, 0.0, spot) * (0.3 + 2.6 * fract(star * 977.0)) * smoothstep(0.14, 0.5, h) * (1.0 - cloud);
  vec3 head = normalize(vec3(1.0, 0.262, 0.20)), up = normalize(vec3(-0.18, 0.86, 0.50)), along = normalize(up - head * dot(up, head)), side = cross(head, along);
  float forth = dot(way, along), across = dot(way, side), ahead = step(0.0, dot(way, head));
  float core = exp(-dot(vec2(forth, across), vec2(forth, across)) * 60000.0), coma = exp(-length(vec2(forth, across)) * 85.0);
  float s = max(forth, 0.0), bend = across - 0.75 * s * s, fan = 0.0042 + 0.15 * s;
  float dust = exp(-pow(bend / fan, 2.0)) * exp(-s * 9.0) * smoothstep(-0.004, 0.006, forth), ion = exp(-pow((across + 0.05 * s) / (0.0022 + 0.034 * s), 2.0)) * exp(-s * 8.0) * smoothstep(-0.003, 0.004, forth);
  float strands = 0.72 + 0.5 * noise3(vec3(across / (fan + 0.002) * 3.0, s * 9.0, 2.0));
  colour += ahead * (vec3(5.0, 4.8, 4.2) * core + vec3(0.62, 0.78, 0.95) * coma + vec3(0.86, 0.72, 0.60) * dust * strands * 0.70 + vec3(0.22, 0.46, 1.0) * ion * (0.55 + 0.35 * strands) * 0.6);
  float back = ridge(turn, 0.052, 3.0), front = ridge(turn * 1.7, 0.030, 9.0);
  colour = mix(colour, mix(dusk(vec3(way.x, 0.01, way.z)), vec3(0.020, 0.012, 0.045), 0.72), smoothstep(0.0012, -0.0012, h - back));
  colour = mix(colour, mix(dusk(vec3(way.x, 0.01, way.z)), vec3(0.010, 0.007, 0.022), 0.90), smoothstep(0.0012, -0.0012, h - front));
  vec2 street = vec2(turn * 420.0, h * 420.0), block_ = floor(street); float lamp = hash31(vec3(block_, 5.0));
  colour += vec3(1.0, 0.62, 0.28) * step(0.93, lamp) * smoothstep(0.42, 0.1, length(fract(street) - 0.5)) * smoothstep(0.35, 0.15, abs(turn + 0.75)) * step(0.0, h) * smoothstep(0.012, 0.004, h) * (0.4 + 1.6 * fract(lamp * 317.0));
  return colour;
}`;

const WORLD_VARYING = 'varying vec3 vWorld, vFacing; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * world; }';
const HAZE = 'vec3 hazed(vec3 colour, vec3 spot) { vec3 way = spot - cameraPosition; float far = length(way); return mix(colour, dusk(normalize(vec3(way.x, 0.05 * far, way.z))) * 0.13, 1.0 - exp(-far * 0.0045)); }';

function sky() {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(600, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: evening,
    vertexShader: 'varying vec3 vWay; void main() { vWay = position; vec4 seen = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = seen; }',
    fragmentShader: `varying vec3 vWay; ${NOISE} ${SKY} void main() { gl_FragColor = vec4(heavens(normalize(vWay)), 1.0); }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}

/** Things too far off to have light maps: lit by what is left of the day. */
const plain = (r, g, b, { glow = 0, tinted = false } = {}) => new THREE.ShaderMaterial({
  vertexColors: tinted, side: THREE.DoubleSide, uniforms: { ...evening, uPaint: { value: new THREE.Vector3(r, g, b) }, uGlow: { value: glow } },
  vertexShader: `varying vec3 vWorld, vFacing, vTint; void main() { vTint = ${tinted ? 'color.rgb' : 'vec3(1.0)'}; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * world; }`,
  fragmentShader: `varying vec3 vWorld, vFacing, vTint; uniform vec3 uPaint; uniform float uGlow; ${NOISE} ${SKY} ${HAZE}
    void main() {
      vec3 n = normalize(vFacing), eye = normalize(cameraPosition - vWorld); if (dot(n, eye) < 0.0) n = -n;
      vec3 lit = vec3(0.16, 0.13, 0.30) * (0.6 + 0.4 * n.y) + vec3(0.95, 0.30, 0.16) * max(dot(n, normalize(vec3(1.0, 0.18, -0.42))), 0.0) + vec3(0.40, 0.12, 0.20) * max(-n.x, 0.0) * 0.5;
      vec3 colour = uPaint * vTint * (lit + uGlow);
      ${tinted ? 'vec3 away = reflect(-eye, n); float edge = pow(1.0 - max(dot(n, eye), 0.0), 4.0); colour += dusk(vec3(away.x, abs(away.y), away.z)) * (0.06 + 0.7 * edge);' : ''}
      gl_FragColor = vec4(hazed(colour, vWorld), 1.0);
    }`,
});

/** Scrub and dust, as far as the hills. */
function desert(level) {
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(420, 64).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: evening, vertexShader: WORLD_VARYING,
    fragmentShader: `varying vec3 vWorld, vFacing; ${NOISE} ${SKY} ${HAZE} void main() { float grit = fbm(vWorld * 0.9, 5), scrub = smoothstep(0.52, 0.62, fbm(vWorld * 0.35 + 9.0, 5)); gl_FragColor = vec4(hazed(mix(vec3(0.028, 0.017, 0.020), vec3(0.008, 0.009, 0.013), scrub) * (0.4 + 1.2 * grit), vWorld), 1.0); }`,
  }));
  mesh.position.copy(at(20, 0, level - 0.04));
  return mesh;
}

/** Wet tarmac: a mirror where there are puddles, and streaks of light everywhere else. */
function tarmac({ lot, ground: [u0, u1, v0, v1] }, lamps, neon, apron) {
  const pane = new Reflector(new THREE.PlaneGeometry(DEEP, WIDE), {
    textureWidth: 1024, textureHeight: 640, multisample: 0, clipBias: 0.002,
    shader: {
      name: 'tarmac', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } },
      vertexShader: 'uniform mat4 textureMatrix; varying vec4 vSeen; varying vec3 vWorld; void main() { vSeen = textureMatrix * vec4(position, 1.0); vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec4 vSeen; varying vec3 vWorld; uniform sampler2D tDiffuse, uLampLot, uNeonLot, uApronLot; uniform vec3 uRose, uTeal, uAmber, uPassing[2]; ${NOISE} ${SKY} ${HAZE}
        float stripe(float x, float wide) { float soft = min(fwidth(x), 0.2) + 0.006; return smoothstep(wide + soft, wide - soft, abs(x)) * step(abs(x), 1.2); }
        void main() {
          vec2 p = vec2(vWorld.x - ${at(0, 0, 0).x.toFixed(3)}, ${at(0, 0, 0).z.toFixed(3)} - vWorld.z);
          float far = distance(vWorld, cameraPosition), near = smoothstep(26.0, 5.0, far);
          float grit = noise3(vec3(p * 95.0, 1.0)) * near + 0.5 * (1.0 - near), patch_ = fbm(vec3(p * 0.55, 2.0), 5), worn = fbm(vec3(p * 2.4, 6.0), 4);
          vec3 stone = mix(vec3(0.018, 0.018, 0.021), vec3(0.055, 0.052, 0.055), grit * grit) * (0.65 + 0.75 * patch_);
          float road = smoothstep(21.7, 21.9, p.x) * smoothstep(30.1, 29.9, p.x), verge = max(smoothstep(20.1, 20.7, p.x + worn) * (1.0 - road), smoothstep(30.0, 30.8, p.x));
          float ragged = 0.25 * (worn - 0.5), yard = smoothstep(32.6, 32.7, p.x) * smoothstep(58.6, 58.4, p.x + ragged) * smoothstep(3.0, 3.2, p.y + ragged) * smoothstep(27.6, 27.4, p.y + ragged);
          yard = max(yard, smoothstep(29.95, 30.05, p.x) * step(p.x, 32.8) * max(smoothstep(3.9, 0.0, abs(p.y - 10.4) - 0.35 * (32.7 - p.x)), smoothstep(3.9, 0.0, abs(p.y - 21.8) - 0.35 * (32.7 - p.x))) * 40.0); yard = clamp(yard, 0.0, 1.0);
          verge *= 1.0 - yard;
          float crack = smoothstep(0.012, 0.0, abs(fbm(vec3(p * 0.42, 8.0), 5) - 0.47)) * near; stone *= 1.0 - 0.65 * crack * (1.0 - verge);
          float bay = p.y + 7.75, row = bay - 2.9 * floor(bay / 2.9 + 0.5), line = stripe(row, 0.050) * smoothstep(8.9, 8.95, p.x) * smoothstep(13.7, 13.65, p.x) * step(abs(p.y), 8.3);
          line = max(line, stripe(p.x - 21.98, 0.055)), line = max(line, stripe(p.x - 29.7, 0.055));
          float middle = max(stripe(p.x - 25.72, 0.05), stripe(p.x - 25.94, 0.05));
          float chipped = smoothstep(0.30, 0.46, worn + 0.25 * grit);
          stone = mix(stone, vec3(0.42, 0.41, 0.38), line * chipped * 0.8), stone = mix(stone, vec3(0.50, 0.27, 0.03), middle * chipped * 0.85);
          stone = mix(stone, vec3(0.034, 0.022, 0.022) * (0.5 + grit), verge);
          vec2 cut = abs(fract((p - vec2(32.7, 3.2)) / 3.05) - 0.5) * 3.05; float seam = smoothstep(1.525 - 0.03 - fwidth(p.x) - fwidth(p.y), 1.525, max(cut.x, cut.y));
          float oil = smoothstep(0.55, 0.75, fbm(vec3(p * 0.9, 21.0), 4)) * smoothstep(5.5, 1.5, abs(p.x - 44.0));
          stone = mix(stone, vec3(0.155, 0.148, 0.138) * (0.55 + 0.75 * patch_) * (1.0 - 0.45 * seam) * (1.0 - 0.55 * oil), yard);
          vec2 baked = vec2((p.x - ${u0.toFixed(2)}) / ${(u1 - u0).toFixed(2)}, (p.y - ${v0.toFixed(2)}) / ${(v1 - v0).toFixed(2)});
          vec2 rim = smoothstep(vec2(0.5), vec2(0.36), abs(clamp(baked, 0.0, 1.0) - 0.5)); float mapped = smoothstep(0.5, 0.40, abs(baked.y - 0.5)) * smoothstep(1.0, 0.72, baked.x);
          vec3 coded = max(texture2D(uNeonLot, clamp(baked, 0.002, 0.998)).rgb, 0.0), day = vec3(0.17, 0.13, 0.26);
          vec3 light = mix(day, max(texture2D(uLampLot, clamp(baked, 0.002, 0.998)).rgb, 0.0) * 1.2, mapped) + mapped * 1.6 * (coded.r * uRose + coded.g * uTeal + coded.b * uAmber);
          vec2 there = (p - vec2(${APRON.u0.toFixed(1)}, ${APRON.v0.toFixed(1)})) / ${APRON.size.toFixed(1)}, within = smoothstep(vec2(0.0), vec2(0.12), there) * smoothstep(vec2(1.0), vec2(0.88), there);
          light = mix(light, max(texture2D(uApronLot, clamp(there, 0.002, 0.998)).rgb, 0.0) * ${STATION_GAIN.toFixed(2)} + day * 0.35, within.x * within.y);
          for (int k = 0; k < 2; k++) {
            float ahead = (vWorld.z - uPassing[k].y) * uPassing[k].z - 2.0, off = vWorld.x - uPassing[k].x;
            light += vec3(1.5, 1.25, 0.85) * step(0.001, abs(uPassing[k].z)) * smoothstep(0.0, 1.5, ahead) * exp(-ahead * 0.085) * exp(-pow(off / (0.9 + 0.13 * max(ahead, 0.0)), 2.0)) * 2.2;
          }
          float pool = smoothstep(0.50, 0.565, fbm(vec3(p * vec2(0.42, 0.26), 12.0), 4)) * (1.0 - verge) * mix(1.0, 0.6, road), rough = mix(1.0, 0.03, pool);
          vec3 eye = normalize(cameraPosition - vWorld); vec2 seen = vSeen.xy / vSeen.w, jitter = (vec2(noise3(vec3(p * 38.0, 3.0)), noise3(vec3(p * 38.0, 7.0))) - 0.5);
          float reach = rough * (0.010 + 0.055 / (1.0 + 0.12 * far)); vec3 shine = vec3(0.0); float sum = 0.0;
          float dither = hash31(vec3(gl_FragCoord.xy, 1.0)) - 0.5;
          for (int k = -4; k <= 4; k++) { float s = (float(k) + dither) / 4.0, w = exp(-2.2 * s * s); shine += w * min(texture2D(tDiffuse, clamp(seen + jitter * rough * vec2(0.020, 0.012) + vec2(0.0, s * reach * 1.6), 0.001, 0.999)).rgb, 6.0); sum += w; }
          shine /= sum;
          float graze = pow(1.0 - max(eye.y, 0.0), 5.0), gloss = mix(0.05 + 0.55 * graze, 0.06 + 0.94 * graze, pool) * mix(1.0, 0.10, verge);
          vec3 colour = stone * light * mix(1.0, 0.45, pool) + shine * gloss;
          gl_FragColor = vec4(hazed(colour, vWorld), 1.0);
        }`,
    },
  });
  Object.assign(pane.material.uniforms, evening, { uLampLot: { value: lamps }, uNeonLot: { value: neon }, uApronLot: { value: apron } });
  pane.rotation.x = -Math.PI / 2;
  pane.position.copy(at(LOT_FROM + DEEP / 2, 0, lot));
  const { onBeforeRender: reflect } = pane;
  pane.onBeforeRender = (...given) => { const [, , camera] = given; pane.getReflectionCamera(camera).layers.mask = camera.layers.mask, reflect.apply(pane, given); };
  return pane;
}

/** The filling station over the road, open and empty, in the light that was baked for it. */
function station(model, lamps) {
  const blank = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  blank.needsUpdate = true;
  model.traverse((node) => {
    if (!node.isMesh) return;
    const { name, color, map, emissive, emissiveMap, emissiveIntensity, metalness } = node.material, pane = name.startsWith('glass_'), smooth = /^(fill(?!kerb|brick|roof|rubber|bill)|pickup_|cola_)/.test(name);
    node.material = new THREE.ShaderMaterial({
      transparent: pane, depthWrite: !pane, side: pane ? THREE.DoubleSide : THREE.FrontSide, defines: pane ? { PANE: 1 } : {},
      uniforms: {
        ...evening, uLamps: { value: lamps }, uPaint: { value: color }, uPicture: { value: map ?? blank }, uGlowing: { value: emissiveMap ?? blank },
        uGlow: { value: new THREE.Vector3(emissive.r, emissive.g, emissive.b).multiplyScalar(Math.min(emissiveIntensity * (emissiveMap ? 0.42 : 0.62), 3.4)) }, uCaught: { value: STATION_GAIN * (emissiveMap ? 0.25 : 1) }, uSheen: { value: /^fillsteel/.test(name) || (metalness > 0.5 && !map) ? 0.5 : smooth ? 0.045 : 0.01 },
      },
      vertexShader: `${pane ? '' : 'attribute vec2 uv1;'} varying vec2 vUv, vBaked; varying vec3 vWorld, vFacing; void main() { vUv = uv; vBaked = ${pane ? 'vec2(0.0)' : 'vec2(uv1.x, 1.0 - uv1.y)'}; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * world; }`,
      fragmentShader: /* glsl */ `varying vec2 vUv, vBaked; varying vec3 vWorld, vFacing; uniform sampler2D uLamps, uPicture, uGlowing; uniform vec3 uPaint, uGlow; uniform float uSheen, uCaught; ${NOISE} ${SKY} ${HAZE}
        void main() {
          vec3 n = normalize(vFacing), eye = normalize(cameraPosition - vWorld); if (dot(n, eye) < 0.0) n = -n;
          vec3 away = reflect(-eye, n), mirrored = dusk(normalize(vec3(away.x, abs(away.y), away.z))); float edge = pow(1.0 - max(dot(n, eye), 0.0), 5.0);
          #ifdef PANE
            gl_FragColor = vec4(mirrored, 0.05 + 0.6 * edge);
          #else
            vec3 light = max(texture2D(uLamps, vBaked).rgb, 0.0) * uCaught;
            vec3 colour = uPaint * texture2D(uPicture, vUv).rgb * light * (1.0 - 0.5 * uSheen) + uGlow * texture2D(uGlowing, vUv).rgb + mirrored * (uSheen + (1.0 - uSheen) * edge * step(0.02, uSheen)) * min(0.35 + light, 1.0);
            gl_FragColor = vec4(hazed(colour, vWorld), 1.0);
          #endif
        }`,
    });
  });
  return model;
}

/** Poles along the far side of the road, and what they carry. */
function wires(level) {
  const group = new THREE.Group(), wood = plain(0.055, 0.040, 0.036), spots = [-4, -3, -2, -1, 0, 1, 2, 3, 4].map((k) => at(32.6 + 0.3 * Math.sin(k * 5), 6 + k * 34, level)), points = [];
  spots.forEach((spot, k) => {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.16, 9.4, 12), wood), arm = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.12, 0.10), wood), lean = 0.012 * Math.sin(k * 9);
    pole.position.copy(spot).y += 4.7, arm.position.copy(spot).y += 8.7;
    pole.rotation.z = arm.rotation.z = lean;
    group.add(pole, arm);
    const next = spots[k + 1];
    if (next) for (const off of [-1.05, -0.45, 0.45, 1.05]) for (let s = 0; s < 18; s++) for (const t of [s / 18, (s + 1) / 18]) points.push(THREE.MathUtils.lerp(spot.x, next.x, t) + off, spot.y + 8.82 - 4 * 0.85 * t * (1 - t), THREE.MathUtils.lerp(spot.z, next.z, t));
  });
  group.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(points, 3)), new THREE.LineBasicMaterial({ color: 0x07050a })));
  return group;
}

/** Somebody going home. */
class Passer {
  constructor(body, { u, way }, level, index) {
    Object.assign(this, { way, index, group: new THREE.Group(), due: 4 + 7 * index, from: null, lane: at(u, 0, level) });
    body.material = plain(1, 1, 1, { tinted: true });
    this.group.add(body);
    for (const [colour, x, size, facing] of [[[9, 7.6, 5.0], 2.18, 0.55, 1], [[4.6, 0.10, 0.05], -2.18, 0.34, -1]]) for (const z of [-0.62, 0.62]) {
      const lamp = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uInk: { value: new THREE.Vector3(...colour) }, uSize: { value: size }, uFacing: { value: facing } },
        vertexShader: 'varying vec2 vUv; varying float vShow; uniform float uSize, uFacing; void main() { vUv = uv - 0.5; vec4 middle = modelMatrix * vec4(0.0, 0.0, 0.0, 1.0); vec3 eye = normalize(cameraPosition - middle.xyz), ahead = normalize(mat3(modelMatrix) * vec3(uFacing, 0.0, 0.0)); vShow = smoothstep(-0.10, 0.45, dot(eye, ahead)); vec4 seen = viewMatrix * middle; seen.xyz += vec3(position.xy * uSize * (0.35 + 2.6 * vShow), 0.12); gl_Position = projectionMatrix * seen; }',
        fragmentShader: 'varying vec2 vUv; varying float vShow; uniform vec3 uInk; void main() { float d = length(vUv) * 2.0; gl_FragColor = vec4(uInk * (0.10 + vShow) * (exp(-d * d * 34.0) + 0.045 * smoothstep(1.0, 0.0, d)), 1.0); }',
      }));
      lamp.position.set(x, 0.62, z);
      this.group.add(lamp);
    }
    this.group.rotation.y = way > 0 ? Math.PI / 2 : -Math.PI / 2;
    this.group.position.copy(this.lane);
    this.group.visible = false;
  }

  update(time, sounds) {
    if (this.from === null) this.due += time, (this.from = 0);
    const gone = time - this.due, pace = 17 + 3 * this.index, spot = -FAR + gone * pace, seen = evening.uPassing.value[this.index];
    this.group.visible = gone > 0 && spot < FAR;
    seen.set(this.lane.x, 0, 0);
    if (gone > 0 && gone < 0.1) this.heard = false;
    if (spot > -46 && !this.heard && gone > 0) this.heard = true, sounds.carPasses(46 / pace, this.way);
    if (spot > FAR) this.due = time + 5 + 16 * Math.random();
    if (!this.group.visible) return;
    this.group.position.z = this.lane.z - this.way * spot;
    seen.set(this.lane.x, this.group.position.z, -this.way * smoothstep(FAR - Math.abs(spot), 0, 40));
  }
}

/** Everything beyond the diner's windows that nobody can walk up to. */
export class Evening {
  constructor(facts, { traffic, lamps, neon, filling }) {
    this.group = new THREE.Group();
    this.passers = ['coupe', 'saloon'].map((name, k) => new Passer(traffic.getObjectByName(name).clone(), LANES[k], facts.lot, k));
    this.group.add(sky(), desert(facts.lot), tarmac(facts, lamps, neon, filling.lot), station(filling.model, filling.lamps), wires(facts.lot), ...this.passers.map(({ group }) => group));
  }

  update(time, sounds) {
    evening.uEveningTime.value = time;
    for (const passer of this.passers) passer.update(time, sounds);
  }
}
