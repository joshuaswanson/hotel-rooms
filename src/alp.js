import * as THREE from 'three';
import { meshesOf, plainGeometry } from './geometry.js';
import { JUNE, Turf, at, june, surface, trackAt, trackLevel } from './alpine.js';

const { clamp, smoothstep, degToRad, lerp } = THREE.MathUtils;
const WORLDLY = 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }';
/** Falls on the wall across the valley: bearing, top and foot in degrees, and width. */
const FALLS = [[-8.6, -2.2, -14.6, 0.10], [14.4, -13.0, -24.5, 0.08], [-27.5, -9.5, -19.0, 0.07]];
const PASSING = { every: 84, first: 14, pace: 5.4, reach: 66, gap: 10.43 * 1.85 };
const QUAD = [-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0];

/** The sky, and the mountains far enough off never to shift as you walk. */
function distance({ view }) {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), surface({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: { uView: { value: view }, uFalls: { value: FALLS.map((fall) => new THREE.Vector4(...fall)) } },
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */ `
      varying vec3 vRay; uniform sampler2D uView; uniform vec4 uFalls[${FALLS.length}]; ${JUNE}
      void main() {
        vec3 ray = normalize(vRay); vec3 colour = skyColour(ray);
        float azimuth = degrees(atan(-ray.z, ray.x)), up = degrees(asin(ray.y));
        if (abs(azimuth) < 101.8 && up < 29.8) {
          vec2 spot = vec2((102.0 - azimuth) / 204.0, (30.0 - max(up, -43.8)) / 74.0);
          vec4 land = texture2D(uView, spot);
          vec3 ground = decoded(land.rgb);
          float cloud = smoothstep(0.52, 0.70, fbm(vec3(azimuth * 0.055 + uTime * 0.0065, up * 0.10, uTime * 0.002), 4));
          ground *= mix(vec3(1.0), vec3(0.56, 0.62, 0.74), cloud * smoothstep(24.0, 8.0, up));
          for (int k = 0; k < ${FALLS.length}; k++) {
            vec4 fall = uFalls[k];
            float down = (fall.y - up) / (fall.y - fall.z);
            if (down < 0.0 || down > 1.0) continue;
            float drift = 0.05 * sin(down * 7.0 + uTime * 0.25) * down;
            float wide = fall.w * (0.55 + 1.3 * down), off = (azimuth - fall.x - drift) / wide;
            float threads = 0.55 + 0.75 * fbm(vec3(off * 1.7, up * 2.4 + uTime * 0.55, float(k) * 9.0), 3);
            ground = mix(ground, vec3(1.25, 1.35, 1.5), clamp(exp(-off * off * 1.6) * threads * (1.0 - 0.55 * down) * smoothstep(0.0, 0.03, down) * smoothstep(1.0, 0.75, down), 0.0, 0.92));
          }
          colour = mix(colour, ground, land.a * smoothstep(101.5, 98.0, abs(azimuth)));
        }
        gl_FragColor = vec4(colour, 1.0);
      }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

const EARTH = /* glsl */ `
  vec3 pasture(vec2 p, float far) {
    float patches = fbm(vec3(p * 0.17, 3.0), 4), tufts = noise3(vec3(p * 5.0, 1.0)), fine = noise3(vec3(p * 38.0, 2.0));
    vec3 paint = mix(vec3(0.052, 0.112, 0.016), vec3(0.150, 0.205, 0.042), smoothstep(0.30, 0.68, patches));
    paint = mix(paint, vec3(0.19, 0.19, 0.07), 0.45 * smoothstep(0.62, 0.8, noise3(vec3(p * 0.6, 7.0))));
    paint *= mix(1.0, 0.62 + 0.45 * tufts + 0.35 * fine, exp(-far * 0.03));
    float bloom = noise3(vec3(p * 21.0, 4.0)), drift = noise3(vec3(p * 0.33, 9.0));
    vec3 petal = drift < 0.42 ? vec3(0.62, 0.42, 0.02) : drift < 0.58 ? vec3(0.62, 0.60, 0.54) : vec3(0.42, 0.13, 0.26);
    return mix(paint, petal, 0.55 * smoothstep(0.80, 0.90, bloom) * smoothstep(0.32, 0.6, noise3(vec3(p * 0.9, 5.0))));
  }`;

/** The slope from the woods behind down to the lip of the valley. */
function slope({ us, vs, heights }) {
  const wide = us.length, tall = vs.length, points = new Float32Array(wide * tall * 3), index = [];
  for (let j = 0; j < tall; j++) for (let i = 0; i < wide; i++) at(us[i], vs[j], heights[j * wide + i]).toArray(points, 3 * (j * wide + i));
  for (let j = 0; j < tall - 1; j++) for (let i = 0; i < wide - 1; i++) index.push(...[0, 1, wide + 1, 0, wide + 1, wide].map((k) => k + j * wide + i));
  const land = new THREE.BufferGeometry();
  land.setAttribute('position', new THREE.BufferAttribute(points, 3)).setIndex(index);
  land.computeVertexNormals();
  return new THREE.Mesh(land, surface({
    side: THREE.DoubleSide,
    vertexShader: 'varying vec3 vWorld, vFacing; void main() { vWorld = position; vFacing = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld, vFacing; ${JUNE} ${EARTH}
      void main() {
        if (inHotel(vWorld)) discard;
        float far = distance(vWorld, cameraPosition);
        vec3 p = fromWorld(vWorld);
        vec2 spot = turfSpot(p.xy);
        float inside = smoothstep(0.0, 0.03, min(min(spot.x, 1.0 - spot.x), min(spot.y, 1.0 - spot.y)));
        vec4 turf = mix(vec4(0.0, 0.92, 0.85, 0.0), texture2D(uTurf, clamp(spot, 0.001, 0.999)), inside);
        vec3 paint = pasture(p.xy, far);
        float grit = noise3(vec3(p.xy * 60.0, 3.0)), clods = noise3(vec3(p.xy * 9.0, 5.0));
        vec3 earth = vec3(0.185, 0.138, 0.088) * (0.55 + 0.5 * grit + 0.4 * clods);
        paint = mix(paint, earth, smoothstep(0.35, 0.75, turf.a + 0.35 * (clods - 0.5)));
        vec3 normal = normalize(vFacing); if (normal.y < 0.0) normal = -normal;
        float wood = smoothstep(0.55, 0.35, fbm(vec3(p.xy * 0.12, 2.0), 3)) * (1.0 - inside);
        vec3 light = uSunColour * max(dot(normal, uSunward), 0.0) * turf.g * (1.0 - 0.6 * wood) + uShade * turf.b * (0.8 - 0.3 * wood);
        gl_FragColor = vec4(aired(paint * light, far), 1.0);
      }`,
  }));
}

/** Grass, blade by blade, on a square that goes along with you. */
function blades({ count, span, wide, tall, inner = 0 }) {
  const geometry = new THREE.InstancedBufferGeometry(), rungs = 4, points = [], index = [];
  for (let k = 0; k <= rungs; k++) points.push(-1, k / rungs, 0, 1, k / rungs, 0);
  for (let k = 0; k < rungs; k++) index.push(2 * k, 2 * k + 1, 2 * k + 3, 2 * k, 2 * k + 3, 2 * k + 2);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)).setIndex(index);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  geometry.instanceCount = count;
  const middle = { value: new THREE.Vector2(20, 0) };
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    uniforms: { uMiddle: middle },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform vec2 uMiddle; centroid varying vec3 vNormal, vWorld, vPaint; centroid varying vec4 vLight; ${JUNE} ${EARTH}
      const float SPAN = ${span.toFixed(1)};
      void main() {
        vec2 root = uMiddle + mod(aSeed.xy * SPAN - uMiddle, SPAN) - SPAN * 0.5;
        vec2 spot = turfSpot(root), eye = fromWorld(cameraPosition).xy;
        vec4 turf = turfAt(root);
        float far = length(root - uMiddle), up = position.y;
        float clump = noise3(vec3(root * 1.7, 4.0)), kept = step(0.0, min(min(spot.x, 1.0 - spot.x), min(spot.y, 1.0 - spot.y)));
        kept *= smoothstep(SPAN * 0.5, SPAN * 0.42, far) * step(${inner.toFixed(1)}, far + 1.5 * aSeed.w);
        kept *= step(turf.a + 0.25 * (aSeed.z - 0.5), 0.42);
        if (root.x < 8.7 && root.y < 7.0) kept *= step(4.6, abs(root.y)) * step(8.6, root.x + step(root.y, 0.0) * 9.0);
        float tall = ${tall.toFixed(3)} * (0.45 + 0.75 * clump + 0.45 * aSeed.z) * kept;
        float a = aSeed.w * 6.2831853, gust = gustAt(root);
        vec2 lean = vec2(cos(a), sin(a)) * (0.18 + 0.5 * aSeed.z) + vec2(0.35, 0.22) * gust + 0.06 * vec2(sin(uTime * 3.1 + a * 5.0), cos(uTime * 2.7 + a * 7.0));
        vec2 push = root - eye; float close = length(push);
        lean += push / max(close, 0.05) * 1.3 * smoothstep(0.55, 0.15, close) * step(abs(cameraPosition.y - turf.r - 1.64), 0.5);
        vec2 side = normalize(vec2(eye.y - root.y, root.x - eye.x) + 0.6 * vec2(cos(a), sin(a)));
        float thin = ${wide.toFixed(4)} * (1.0 - up * up * 0.92) * (0.7 + 0.6 * aSeed.x) * (1.0 + 0.05 * far);
        vec3 p = vec3(root + side * position.x * thin + lean * tall * up * up, turf.r - 0.01 + tall * up * (1.0 - 0.22 * up * dot(lean, lean)));
        vWorld = toWorld(p);
        vec3 out_ = normalize(vec3(-lean * 0.7 * up + side.yx * vec2(1.0, -1.0) * 0.35, 1.0));
        vNormal = vec3(out_.x, out_.z, -out_.y);
        vLight = vec4(turf.g, turf.b, up, gust);
        vPaint = pasture(root, 60.0) * mix(vec3(0.80, 1.0, 0.65), vec3(1.55, 1.25, 1.0), aSeed.z * aSeed.z);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      centroid varying vec3 vNormal, vWorld, vPaint; centroid varying vec4 vLight; ${JUNE}
      void main() {
        vec3 normal = normalize(vNormal), toEye = normalize(cameraPosition - vWorld);
        float deep = mix(0.30, 1.0, vLight.z);
        float through = pow(max(dot(-toEye, uSunward), 0.0), 3.0);
        vec3 paint = vPaint * mix(0.85, 1.5, vLight.z);
        vec3 light = uSunColour * vLight.x * (0.30 + 0.62 * max(dot(normal, uSunward), 0.0)) * deep + uShade * vLight.y * deep * 0.85;
        vec3 colour = paint * light + paint * vec3(1.5, 1.6, 0.5) * uSunColour * vLight.x * vLight.z * (0.16 + 0.8 * through);
        colour += uSunColour * vLight.x * 0.035 * pow(max(dot(normal, normalize(toEye + uSunward)), 0.0), 18.0) * vLight.z;
        gl_FragColor = vec4(colour, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  return { mesh, follow: (u, v) => middle.value.set(Math.max(u, 7 + span / 2), v) };
}

/** Everything in flower, each a pair of crossed pictures. */
function blooms(buffer, flowers) {
  const geometry = new THREE.InstancedBufferGeometry(), corners = [], indices = [];
  for (const crossed of [0, 1]) {
    indices.push(...[0, 1, 2, 0, 2, 3].map((k) => k + 4 * crossed));
    corners.push(...[[-0.5, 0], [0.5, 0], [0.5, 1], [-0.5, 1]].flatMap(([x, y]) => [x, y, crossed]));
  }
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3)).setIndex(indices);
  const rows = new Float32Array(buffer), data = new THREE.InstancedInterleavedBuffer(rows, 8);
  geometry.setAttribute('aSpot', new THREE.InterleavedBufferAttribute(data, 4, 0)).setAttribute('aKind', new THREE.InterleavedBufferAttribute(data, 4, 4));
  geometry.instanceCount = rows.length / 8;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uFlowers: { value: flowers } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot, aKind; centroid varying vec2 vUv; centroid varying vec3 vWorld; centroid varying vec4 vLight; ${JUNE}
      void main() {
        float potted = step(7.5, aKind.x) * step(aKind.x, 10.5), turn = aKind.w + position.z * mix(1.5707963, 0.9, potted), up = position.y;
        vec2 along = vec2(cos(turn), sin(turn));
        vec3 p = aSpot.xyz + vec3(along * position.x, up) * aSpot.w;
        float phase = dot(aSpot.xy, vec2(3.1, 5.7));
        vec2 sway = vec2(0.35, 0.22) * gustAt(aSpot.xy) * 0.16 + 0.012 * vec2(sin(uTime * 2.3 + phase), cos(uTime * 2.9 + phase));
        p.xy += sway * mix(up * up, 0.12 * up, potted) * aSpot.w * 2.0;
        vWorld = toWorld(p);
        vUv = (vec2(mod(aKind.x, 4.0), floor(aKind.x / 4.0)) + vec2(0.5 + position.x * 0.985, 1.0 - up * 0.99 - 0.004)) / vec2(4.0, 3.0);
        vLight = vec4(aKind.yz, mix(up, 1.0, potted), fract(phase));
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      centroid varying vec2 vUv; centroid varying vec3 vWorld; centroid varying vec4 vLight; uniform sampler2D uFlowers; ${JUNE}
      void main() {
        vec2 texels = vUv * vec2(2048.0, 1536.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uFlowers, vUv);
        float cover = painted.a * (1.0 + 0.34 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.2) discard;
        vec3 paint = pow(painted.rgb, vec3(2.2)) * vec3(1.9, 1.85, 1.75) * (0.88 + 0.24 * vLight.w);
        float deep = mix(0.45, 1.0, vLight.z), through = pow(max(dot(normalize(vWorld - cameraPosition), uSunward), 0.0), 3.0);
        gl_FragColor = vec4(paint * (uSunColour * vLight.x * (0.62 + 0.5 * through) + uShade * vLight.y * 0.95) * deep, cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** Spruces behind the house, down its sides and below the line. */
function forest(rows, { spruces, sprucesNormal }) {
  const geometry = new THREE.InstancedBufferGeometry(), data = new THREE.InstancedInterleavedBuffer(rows, 6);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(QUAD, 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InterleavedBufferAttribute(data, 4, 0)).setAttribute('aKind', new THREE.InterleavedBufferAttribute(data, 2, 4));
  geometry.instanceCount = rows.length / 6;
  const mesh = new THREE.Mesh(geometry, surface({
    side: THREE.DoubleSide,
    alphaToCoverage: true,
    uniforms: { uSheet: { value: spruces }, uFacing: { value: sprucesNormal } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot; attribute vec2 aKind; varying vec2 vUv; varying vec3 vWorld, vRight, vTone; ${JUNE}
      void main() {
        vec3 root = toWorld(aSpot.xyz);
        vec2 toward = normalize(cameraPosition.xz - root.xz);
        vRight = vec3(toward.y, 0.0, -toward.x);
        float bole = aKind.x < 3.5 ? 0.33 : aKind.x < 7.5 ? 0.27 : 0.0;
        float sway = 0.006 * sin(uTime * 0.9 + root.x * 0.7) * position.y * position.y;
        vWorld = root + vRight * (position.x * 0.6 / (1.0 - bole) + sway) * aSpot.w + vec3(0.0, position.y * aSpot.w, 0.0);
        vUv = (vec2(mod(aKind.x, 5.0), floor(aKind.x / 5.0 + 0.01)) + vec2(0.5 + position.x * 0.99, 1.0 - 0.995 * mix(bole, 1.0, position.y))) / vec2(5.0, 4.0);
        vTone = vec3(aKind.y, position.y, position.x);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld, vRight, vTone; uniform sampler2D uSheet, uFacing; ${JUNE}
      void main() {
        if (inHotel(vWorld)) discard;
        vec2 texels = vUv * vec2(3000.0, 4000.0);
        float level = max(0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))), 0.0);
        vec4 painted = texture2D(uSheet, vUv);
        float cover = painted.a * (1.0 + 0.24 * level);
        cover = clamp((cover - 0.5) / max(fwidth(cover), 0.02) + 0.5, 0.0, 1.0);
        if (cover < 0.25) discard;
        vec3 bend = texture2D(uFacing, vUv).rgb * 2.0 - 1.0;
        vec3 out_ = vec3(-vRight.z, 0.0, vRight.x); if (dot(out_, cameraPosition - vWorld) < 0.0) out_ = -out_;
        vec3 normal = normalize(vRight * (bend.x + 1.6 * vTone.z) + vec3(0.0, bend.y + 0.25, 0.0) + out_ * bend.z);
        vec3 paint = pow(painted.rgb, vec3(2.2)) * vTone.x * vec3(1.05, 1.18, 0.85);
        float facing = dot(normal, uSunward), depth = 0.45 + 0.55 * vTone.y;
        vec3 light = uSunColour * (0.95 * max(facing, 0.0) + 0.10) * depth + uShade * (0.55 + 0.25 * normal.y) * depth;
        gl_FragColor = vec4(aired(paint * light * 1.25, distance(vWorld, cameraPosition)), cover);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** What stands in the open air and moves: textured, lit by the June sun. `bend` is GLSL that moves `p` and `n` in the thing's own frame. */
function outOfDoors(source, count, { head = '', bend = '', gloss = 0 } = {}) {
  const { color, map, name, metalness = 0 } = source.material;
  const pane = /pane|glass/.test(name), metal = metalness > 0.5 && !map;
  return new THREE.InstancedMesh(plainGeometry(source), surface({
    uniforms: { uMap: { value: map }, uTint: { value: color } },
    defines: { ...(map && { MAPPED: 1 }), ...((pane || metal || gloss) && { SHINY: pane ? '1.0' : metal ? '0.8' : gloss.toFixed(2) }) },
    vertexShader: /* glsl */ `
      ${head} varying vec2 vUv; varying vec3 vWorld, vNormal, vLocal; ${JUNE}
      void main() {
        vec3 p = position, n = normal; vUv = uv; vLocal = position;
        ${bend}
        mat4 stand = modelMatrix * instanceMatrix;
        vWorld = (stand * vec4(p, 1.0)).xyz; vNormal = mat3(stand) * n;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld, vNormal, vLocal; uniform sampler2D uMap; uniform vec3 uTint; ${JUNE}
      void main() {
        vec3 paint = uTint;
        #ifdef MAPPED
        paint *= texture2D(uMap, vUv).rgb;
        #endif
        vec3 normal = normalize(vNormal), toEye = normalize(cameraPosition - vWorld);
        if (dot(normal, toEye) < -0.2) normal = -normal;
        float under = mix(0.45, 1.0, smoothstep(0.1, 1.0, vLocal.y));
        vec3 light = uSunColour * max(dot(normal, uSunward), 0.0) + uShade * (0.62 + 0.38 * normal.y) * under + vec3(0.055, 0.07, 0.025) * uSunColour * (0.5 - 0.5 * normal.y);
        vec3 colour = paint * light;
        #ifdef SHINY
        vec3 bounced = reflect(-toEye, normal);
        vec3 mirrored = bounced.y > 0.0 ? skyColour(bounced) : vec3(0.13, 0.14, 0.09);
        float rim = 0.04 + 0.96 * pow(1.0 - max(dot(normal, toEye), 0.0), 5.0);
        ${metal ? 'colour = paint * mirrored * 1.1 + paint * uSunColour * 6.0 * pow(max(dot(bounced, uSunward), 0.0), 60.0);' : 'colour = mix(colour, mirrored, rim * SHINY) + uSunColour * SHINY * 5.0 * pow(max(dot(bounced, uSunward), 0.0), 400.0);'}
        #endif
        gl_FragColor = vec4(aired(colour, distance(vWorld, cameraPosition)), 1.0);
      }`,
    side: THREE.DoubleSide,
  }), count);
}

const GRAZE = /* glsl */ `
  vec2 stance = clamp(vec2(p.x * 1.18 + 0.5, p.z / 0.32 + 0.5), 0.0, 1.0);
  float footing = mix(mix(aHooves.x, aHooves.y, stance.y), mix(aHooves.z, aHooves.w, stance.y), stance.x) * smoothstep(0.86, 0.10, p.y);
  float neck = smoothstep(0.42, 1.10, p.x) * smoothstep(0.35, 0.75, p.y + max(p.x - 0.55, 0.0) * 2.0);
  float down = aMood.x * neck, turn = aMood.y * neck * neck;
  vec2 q = p.xy - vec2(0.56, 1.10); float c = cos(down), s = sin(down);
  p.xy = vec2(c * q.x + s * q.y, c * q.y - s * q.x) + vec2(0.56, 1.10); n.xy = vec2(c * n.x + s * n.y, c * n.y - s * n.x);
  vec2 w = vec2(p.x - 0.56, p.z); c = cos(turn); s = sin(turn);
  p.xz = vec2(c * w.x + s * w.y, c * w.y - s * w.x) + vec2(0.56, 0.0); n.xz = vec2(c * n.x + s * n.z, c * n.z - s * n.x);
  float tail = smoothstep(-0.98, -1.12, p.x) * smoothstep(1.36, 0.75, p.y);
  p.z += 0.30 * tail * sin(aMood.z) * step(0.3, sin(aMood.z * 0.21)); p.x += 0.05 * tail * sin(aMood.z * 1.3);
  p.z += 0.004 * sin(uTime * 1.3 + aMood.w) * smoothstep(0.6, 1.1, p.y);
  p.y += footing;
`;

/** Cows at grass. Each lifts her head now and then to look about, and her bell knocks as she pulls. */
class Herd {
  constructor(model, cows, onBell) {
    this.group = new THREE.Group();
    this.onBell = onBell;
    this.cows = cows.map(([u, v, z, turn], k) => ({ at: at(u, v, z), turn: degToRad(turn), head: 0.9, aim: 0.9, next: 21 + 3.1 * k, ring: 20 + Math.random() * 3, seed: 2.4 * k, pitch: 420 * 2 ** ([0, -5, 3, 7, -2, 5, -7, 2][k % 8] / 12), size: 0.94 + 0.04 * (k % 4) }));
    this.mood = new THREE.InstancedBufferAttribute(new Float32Array(4 * cows.length), 4);
    this.hooves = new THREE.InstancedBufferAttribute(new Float32Array(4 * cows.length), 4);
    const parts = meshesOf(model);
    for (const part of parts) {
      const mesh = outOfDoors(part, cows.length, { head: 'attribute vec4 aMood, aHooves;', bend: GRAZE });
      mesh.geometry.setAttribute('aMood', this.mood).setAttribute('aHooves', this.hooves);
      mesh.frustumCulled = false;
      this.group.add(mesh);
    }
  }

  /** Half of the slope goes into how she stands, the rest into her legs, so that every hoof is on the ground. */
  stand(lie) {
    const matrix = new THREE.Matrix4(), size = new THREE.Vector3();
    this.cows.forEach((cow, k) => {
      const ahead = new THREE.Vector3(Math.cos(cow.turn), 0, -Math.sin(cow.turn)), side = new THREE.Vector3(-ahead.z, 0, ahead.x);
      const rise = (way, reach) => (lie(cow.at.clone().addScaledVector(way, reach)) - lie(cow.at.clone().addScaledVector(way, -reach))) / (2 * reach);
      ahead.y = rise(ahead, 0.42) * 0.55, side.y = rise(side, 0.16) * 0.4;
      ahead.normalize();
      const up = new THREE.Vector3().crossVectors(side, ahead).normalize();
      side.crossVectors(ahead, up);
      matrix.makeBasis(ahead, up, side).setPosition(cow.at.setY(lie(cow.at))).scale(size.setScalar(cow.size));
      const feet = [[-0.424, -0.16], [-0.424, 0.16], [0.424, -0.16], [0.424, 0.16]].map(([x, z]) => { const foot = new THREE.Vector3(x, 0, z).applyMatrix4(matrix); return (lie(foot) - foot.y) / cow.size; });
      this.hooves.setXYZW(k, ...feet);
      this.group.children.forEach((mesh) => mesh.setMatrixAt(k, matrix));
    });
  }

  update(time, delta, eye) {
    this.cows.forEach((cow, k) => {
      if (time > cow.next) {
        const grazing = cow.aim > 0.5;
        cow.aim = grazing ? 0.02 : 1.12;
        cow.next = time + (grazing ? 3.5 + 5 * Math.random() : 12 + 22 * Math.random());
      }
      const from = cow.head;
      cow.head += (cow.aim - cow.head) * Math.min(1, delta * 1.7);
      const tearing = cow.aim > 0.5 ? 0.05 * Math.sin(time * 2.3 + cow.seed) * Math.sin(time * 0.7 + cow.seed) : 0.012 * Math.sin(time * 6.5);
      this.mood.setXYZW(k, cow.head + tearing, (cow.aim > 0.5 ? 0.22 : 0.55) * Math.sin(time * 0.23 + cow.seed), time * 2.6 + cow.seed * 3, cow.seed);
      if (time > cow.ring) {
        cow.ring = time + (Math.abs(cow.head - from) > 0.004 ? 0.22 : 0.7 + 3.8 * Math.random() ** 1.5);
        this.onBell(cow.pitch, 1 / (1 + 0.10 * eye.distanceTo(cow.at)));
      }
    });
    this.mood.needsUpdate = true;
  }
}

/** The red and white train, which climbs past every minute or so: an end, a middle, and the other end facing back. */
class Mountain {
  constructor(model) {
    this.group = new THREE.Group();
    for (const [name, cars] of [['car_end', [0, 2]], ['car_middle', [1]]]) for (const part of meshesOf(model.getObjectByName(name))) this.group.add(Object.assign(outOfDoors(part, cars.length, { gloss: 0.55 }), { frustumCulled: false, cars }));
    this.matrix = new THREE.Matrix4();
    this.near = 0;
  }

  update(time, eye) {
    const age = (time - PASSING.first) % PASSING.every, front = -PASSING.reach + age * PASSING.pace;
    this.group.visible = front < PASSING.reach + 2 * PASSING.gap;
    this.near = 0;
    if (!this.group.visible) return;
    const spot = (v) => at(trackAt(v), v, trackLevel(v) + 0.15);
    for (const k of [0, 1, 2]) {
      const v = front - k * PASSING.gap, middle = spot(v), ahead = spot(v + 6).sub(spot(v - 6)).normalize();
      middle.copy(spot(v + 6)).add(spot(v - 6)).multiplyScalar(0.5);
      if (k === 2) ahead.negate();
      const side = new THREE.Vector3().crossVectors(ahead, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(side, ahead);
      this.matrix.makeBasis(ahead, up, side).setPosition(middle);
      for (const mesh of this.group.children) if (mesh.cars.includes(k)) mesh.setMatrixAt(mesh.cars.indexOf(k), this.matrix), (mesh.instanceMatrix.needsUpdate = true);
      this.near = Math.max(this.near, 1 / (1 + (middle.distanceTo(eye) / 17) ** 2));
    }
  }
}

/** Water from the spout into the trough, and the trough itself. */
function water({ spout, pool, turn, size }) {
  const top = new THREE.Vector3(...spout), level = new THREE.Vector3(...pool), group = new THREE.Group();
  const run = at(Math.cos(degToRad(turn)), Math.sin(degToRad(turn)), 0).sub(at(0, 0, 0)).multiplyScalar(0.16);
  const path = new THREE.CatmullRomCurve3(Array.from({ length: 9 }, (_, k) => new THREE.Vector3((run.x * k) / 8, (level.y - top.y) * (k / 8) ** 2, (run.z * k) / 8)));
  const stream = new THREE.Mesh(new THREE.TubeGeometry(path, 24, 0.013, 10), surface({
    transparent: true, depthWrite: false,
    vertexShader: `varying vec2 vUv; varying vec3 vWorld, vFacing; ${JUNE} void main() { vUv = uv; vec3 p = position + normal * 0.013 * (0.6 * sin(uv.x * 26.0 - uTime * 17.0) * uv.x - 0.2 * uv.x); vWorld = (modelMatrix * vec4(p, 1.0)).xyz; vFacing = normal; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld, vFacing; ${JUNE}
      void main() {
        vec3 toEye = normalize(cameraPosition - vWorld), normal = normalize(vFacing);
        float rim = pow(1.0 - abs(dot(normal, toEye)), 2.0), streak = noise3(vec3(vUv.y * 14.0, vUv.x * 7.0 - uTime * 6.0, 2.0));
        gl_FragColor = vec4(skyColour(abs(reflect(-toEye, normal))) * 1.1 + 0.9 * smoothstep(0.6, 0.85, streak), 0.22 + 0.55 * rim + 0.4 * smoothstep(0.55, 0.8, streak));
      }`,
  }));
  stream.position.copy(top);
  const foot = top.clone().add(run);
  const still = new THREE.Mesh(new THREE.PlaneGeometry(...size, 1, 1).rotateX(-Math.PI / 2), surface({
    transparent: true,
    uniforms: { uFoot: { value: foot } },
    vertexShader: WORLDLY,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform vec3 uFoot; ${JUNE}
      void main() {
        vec2 away = vWorld.xz - uFoot.xz; float from = length(away);
        vec2 bend = 0.14 * away / max(from, 0.03) * cos(from * 58.0 - uTime * 13.0) * exp(-from * 3.4);
        for (int k = 0; k < 3; k++) { float f = float(k); vec2 way = vec2(cos(f * 2.1 + 0.6), sin(f * 2.1 + 0.6)); bend += 0.018 * way * cos(dot(vWorld.xz, way) * (17.0 + 9.0 * f) + uTime * (2.1 + f) + 4.0 * noise3(vec3(vWorld.xz * 5.0, f + uTime * 0.4))); }
        vec3 toEye = normalize(cameraPosition - vWorld), normal = normalize(vec3(-bend.x, 1.0, -bend.y));
        float shine = 0.03 + 0.97 * pow(1.0 - max(dot(normal, toEye), 0.0), 5.0);
        vec3 glint = uSunColour * 30.0 * pow(max(dot(reflect(-toEye, normal), uSunward), 0.0), 900.0);
        float froth = smoothstep(0.13, 0.02, from) * smoothstep(0.35, 0.7, noise3(vec3(vWorld.xz * 60.0, uTime * 6.0)));
        gl_FragColor = vec4(mix(vec3(0.045, 0.06, 0.035), skyColour(reflect(-toEye, normal)), shine) + glint + 0.9 * froth, 0.72 + 0.28 * max(shine, froth));
      }`,
  }));
  still.position.copy(level);
  still.rotation.y = degToRad(turn);
  still.renderOrder = 4, stream.renderOrder = 5;
  group.add(still, stream);
  return group;
}

/** A white cross on a red square, lifting in the wind. */
function flag() {
  const group = new THREE.Group(), foot = at(8.72, 4.42, 0.9), pole = new THREE.Vector3(1.55, 1.55, 0).applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.25);
  const cylinder = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.018, pole.length() + 0.3, 12), surface({
    vertexShader: 'varying vec3 vNormal; void main() { vNormal = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 vNormal; ${JUNE} void main() { vec3 n = normalize(vNormal); gl_FragColor = vec4(vec3(0.75, 0.72, 0.66) * (uSunColour * 0.8 * max(dot(n, uSunward), 0.0) + uShade * 0.6), 1.0); }`,
  }));
  cylinder.position.copy(foot).addScaledVector(pole, 0.5);
  cylinder.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), pole.clone().normalize());
  const cloth = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 40, 40).translate(0.5, -0.5, 0), surface({
    side: THREE.DoubleSide,
    uniforms: { uTop: { value: foot.clone().add(pole) }, uPole: { value: pole.clone().normalize() } },
    vertexShader: /* glsl */ `
      uniform vec3 uTop, uPole; varying vec2 vUv; varying vec3 vWorld; ${JUNE}
      void main() {
        vUv = vec2(position.x, -position.y);
        float out_ = vUv.x, wind = 0.5 + 0.2 * sin(uTime * 0.31) * sin(uTime * 0.17 + 1.0);
        vec3 fly = normalize(vec3(0.74, -0.75 + 0.55 * wind, -0.42));
        vec3 p = uTop - uPole * vUv.y * 1.05 + fly * out_ * 1.05;
        float wave = 0.075 * out_ * sin(out_ * 5.2 - uTime * 1.5 + vUv.y * 1.4) + 0.016 * out_ * sin(out_ * 9.0 - uTime * 2.3 + vUv.y * 3.0);
        p += normalize(cross(uPole, fly)) * wave;
        vWorld = p;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld; ${JUNE}
      void main() {
        vec3 normal = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
        vec2 q = abs(vUv - 0.5); float edge = fwidth(vUv.x);
        float arm = max(smoothstep(0.3125 + edge, 0.3125, q.x) * smoothstep(0.09375 + edge, 0.09375, q.y), smoothstep(0.3125 + edge, 0.3125, q.y) * smoothstep(0.09375 + edge, 0.09375, q.x));
        vec3 paint = mix(vec3(0.66, 0.012, 0.018), vec3(0.84), arm) * (0.94 + 0.06 * sin(vUv.x * 900.0) * sin(vUv.y * 900.0));
        float facing = dot(normal, uSunward) * sign(dot(normal, cameraPosition - vWorld));
        gl_FragColor = vec4(paint * (uSunColour * (0.55 * max(facing, 0.0) + 0.34 * max(-facing, 0.0) + 0.05) + uShade * 0.6), 1.0);
      }`,
  }));
  cloth.frustumCulled = false;
  group.add(cylinder, cloth);
  return group;
}

/** Paragliders turning in the warm air over the valley. */
class Gliders {
  constructor() {
    const wing = [], tint = [], index = [], cells = 26, chord = [[-1.1, 0], [-0.7, 0.24], [0.1, 0.27], [1.5, 0.0]];
    for (let i = 0; i <= cells; i++) for (const [x, y] of chord) {
      const a = ((i / cells) * 2 - 1) * 1.02, taper = 1 - 0.55 * Math.abs(a / 1.02) ** 3;
      wing.push(x * taper, 6.6 * Math.cos(a) + y, 5.6 * Math.sin(a)), tint.push(Math.abs(a / 1.02));
    }
    for (let i = 0; i < cells; i++) for (let j = 0; j < 3; j++) index.push(...[0, 1, 5, 0, 5, 4].map((k) => 4 * i + j + k));
    const line = (from, to) => { const base = wing.length / 3, w = 0.02; wing.push(from[0], from[1], from[2] - w, from[0], from[1], from[2] + w, to[0], to[1], to[2]); tint.push(3, 3, 3); index.push(base, base + 1, base + 2); };
    for (const z of [-4.2, -2.4, -0.8, 0.8, 2.4, 4.2]) line([0, 6.6 * Math.cos(Math.asin(z / 5.6)) + 0.05, z], [0, 0.45, Math.sign(z) * 0.2]);
    const body = new THREE.CapsuleGeometry(0.27, 0.9, 4, 10).rotateZ(1.15), base = wing.length / 3;
    wing.push(...body.attributes.position.array), index.push(...[...body.index.array].map((k) => k + base));
    for (let k = 0; k < body.attributes.position.count; k++) tint.push(4);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(wing, 3)).setAttribute('aTint', new THREE.Float32BufferAttribute(tint, 1)).setIndex(index);
    geometry.computeVertexNormals();
    this.hues = [[0.80, 0.20, 0.02], [0.03, 0.22, 0.62], [0.75, 0.55, 0.02]];
    this.mesh = new THREE.InstancedMesh(geometry, surface({
      side: THREE.DoubleSide,
      vertexShader: 'attribute vec3 aHue; attribute float aTint; varying vec3 vHue, vWorld, vNormal; varying float vTint; void main() { vHue = aHue; vTint = aTint; mat4 stand = modelMatrix * instanceMatrix; vWorld = (stand * vec4(position, 1.0)).xyz; vNormal = mat3(stand) * normal; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: `varying vec3 vHue, vWorld, vNormal; varying float vTint; ${JUNE} void main() { vec3 paint = vTint > 2.5 ? vec3(0.05) : mix(vHue, vec3(0.8), smoothstep(0.62, 0.64, vTint)); vec3 n = normalize(vNormal); gl_FragColor = vec4(aired(paint * (uSunColour * (0.3 + 0.7 * abs(dot(n, uSunward))) + uShade * 0.5), distance(vWorld, cameraPosition)), 1.0); }`,
    }), this.hues.length);
    geometry.setAttribute('aHue', new THREE.InstancedBufferAttribute(new Float32Array(this.hues.flat()), 3));
    this.mesh.frustumCulled = false;
    this.frame = new THREE.Object3D();
    this.frame.rotation.order = 'YXZ';
  }

  update(time) {
    const { frame } = this;
    this.hues.forEach((_, k) => {
      const a = time * (0.062 + 0.012 * k) + k * 2.2, r = 42 + 14 * k;
      const middle = at([150, 210, 265][k] + r * Math.cos(a), [34, -52, 105][k] + r * Math.sin(a), [6, 20, -8][k] + 7 * Math.sin(time * 0.05 + k * 2));
      frame.position.copy(middle);
      frame.rotation.set(-0.35, a + Math.PI / 2, 0);
      frame.updateMatrix();
      this.mesh.setMatrixAt(k, frame.matrix);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

/** Everything beyond the balcony that moves or grows. */
export class Alp {
  constructor(files, { onBell }) {
    june.uSky.value = files.heaven;
    this.group = new THREE.Group();
    this.turf = new Turf(files.turf);
    const data = new Float32Array(files.land), [wide, tall, count] = data;
    const cut = (from, long) => data.subarray(3 + from, 3 + from + long);
    const us = cut(0, wide), vs = cut(wide, tall), heights = cut(wide + tall, wide * tall), trees = data.slice(3 + wide + tall + wide * tall);
    this.grass = [blades({ count: 95000, span: 13, wide: 0.0032, tall: 0.24 }), blades({ count: 85000, span: 30, wide: 0.0068, tall: 0.27, inner: 5 })];
    this.herd = new Herd(files.herd.getObjectByName('cow'), files.yardFacts.cows, onBell);
    const find = (list, x) => { let k = 0; while (k < list.length - 2 && list[k + 1] < x) k++; return [k, (x - list[k]) / (list[k + 1] - list[k])]; };
    const lie = ({ x, z }) => {
      const [i, s] = find(us, x - at(0, 0, 0).x), [j, t] = find(vs, at(0, 0, 0).z - z), h = (a, b) => heights[(j + b) * wide + i + a];
      return lerp(lerp(h(0, 0), h(1, 0), s), lerp(h(0, 1), h(1, 1), s), t);
    };
    this.herd.stand(lie);
    this.train = new Mountain(files.herd);
    this.gliders = new Gliders();
    this.spout = new THREE.Vector3(...files.yardFacts.spout);
    this.group.add(distance(files), slope({ us, vs, heights }), ...this.grass.map(({ mesh }) => mesh), blooms(files.blooms, files.flowers), forest(trees.slice(0, 6 * count), files), this.herd.group, this.train.group, this.gliders.mesh, water(files.yardFacts), flag());
    this.last = null;
  }

  update(time, eye, [u, v]) {
    june.uTime.value = time;
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05);
    this.last = time;
    for (const { follow } of this.grass) follow(u, v);
    this.herd.update(time, delta, eye);
    this.train.update(time, eye);
    this.gliders.update(time);
    this.splash = 1 / (1 + (eye.distanceTo(this.spout) / 2.2) ** 2);
    this.near = smoothstep(this.train.near, 0.02, 0.8);
  }
}
