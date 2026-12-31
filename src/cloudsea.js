import * as THREE from 'three';
import { addressOf } from './whereabouts.js';

/** Everything here is told in the plan's own terms: out from the hotel's door, across to the left, and up. */
const ROOM = { x: 1.35, z: -2 };
export const place = (x, z) => [x - ROOM.x, ROOM.z - z];
export const at = (u, v, h) => new THREE.Vector3(ROOM.x + u, h, ROOM.z - v);

export const SUN = new THREE.Vector3(0.80, -0.44, 0.40).normalize();
export const SUN_WORLD = new THREE.Vector3(SUN.x, SUN.z, -SUN.y);
const NEAR = { from: new THREE.Vector3(-18.4, -32, -10), size: new THREE.Vector3(64, 64, 24), cells: [256, 256, 96] };
const MID = { from: new THREE.Vector3(-754.4, -768, -130), size: new THREE.Vector3(1536, 1536, 384), cells: [320, 320, 96] };
const GRAIN = [128, 128, 128];
const ACROSS = 16;
/** Marched at this share of the picture's width and height, and gathered up over several frames. */
const SHARE = 0.5;
const WAKE = 6;

async function sheet(path) {
  const picture = await createImageBitmap(await (await fetch(addressOf(path))).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const canvas = new OffscreenCanvas(picture.width, picture.height), context = canvas.getContext('2d', { willReadFrequently: true });
  context.drawImage(picture, 0, 0);
  picture.close();
  return context.getImageData(0, 0, canvas.width, canvas.height);
}

/** Up to four pictures of slices laid side by side, stacked into one solid texture. */
async function solid(names, [wide, tall, deep], repeat = false) {
  const channels = names.length === 2 ? 2 : 4, data = new Uint8Array(wide * tall * deep * channels);
  const sheets = await Promise.all(names.map((name) => sheet(`/heaven/${name}.webp`)));
  sheets.forEach(({ data: from, width }, channel) => {
    for (let k = 0; k < deep; k++) for (let j = 0; j < tall; j++) {
      let read = 4 * ((Math.floor(k / ACROSS) * tall + j) * width + (k % ACROSS) * wide), write = (k * tall + j) * wide * channels + channel;
      for (let i = 0; i < wide; i++, read += 4, write += channels) data[write] = from[read];
    }
  });
  const texture = new THREE.Data3DTexture(data, wide, tall, deep);
  Object.assign(texture, { format: channels === 2 ? THREE.RGFormat : THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, unpackAlignment: 1 });
  if (repeat) texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.needsUpdate = true;
  return texture;
}

export const cloudVolumes = async () => {
  const [near, mid, grain] = await Promise.all([solid(['near_shape', 'near_sun', 'near_sky'], NEAR.cells), solid(['mid_shape', 'mid_sun', 'mid_sky'], MID.cells), solid(['lumps', 'wisps'], GRAIN, true)]);
  return { near, mid, grain };
};

export const SKY = /* glsl */ `
uniform vec3 uSun;
uniform sampler2D uFar;
const vec3 SUNLIGHT = vec3(1.0, 0.86, 0.66);
/** The open air by itself, by a way given as out, across and up. */
vec3 openSky(vec3 way) {
  float up = max(way.z, 0.0), mu = dot(way, uSun);
  vec3 high = vec3(0.10, 0.27, 0.62), low = vec3(0.98, 0.80, 0.66);
  vec3 sky = mix(low, vec3(0.34, 0.56, 0.86), smoothstep(0.0, 0.30, up));
  sky = mix(sky, high, smoothstep(0.18, 0.95, up));
  float glow = max(mu, 0.0);
  sky += SUNLIGHT * (0.34 * pow(glow, 6.0) + 0.75 * pow(glow, 48.0) + 3.0 * pow(glow, 700.0));
  return sky + vec3(1.0, 0.94, 0.82) * 90.0 * smoothstep(0.99985, 0.99993, mu);
}
vec3 haze(vec3 way) {
  float glow = max(dot(way, uSun), 0.0);
  return mix(vec3(0.86, 0.80, 0.82), vec3(1.0, 0.82, 0.66), pow(glow, 2.0)) * (0.86 + 0.75 * pow(glow, 7.0));
}
/** What lies beyond the clouds that are grown in the round. */
vec3 farther(vec3 way) {
  vec3 sky = openSky(way);
  float rise = asin(clamp(way.z, -1.0, 1.0)), turn = atan(way.y, way.x) / 6.2831853;
  vec2 spot = vec2(turn, (rise + 0.35) / 0.95);
  if (spot.y > 1.0) return sky;
  vec4 far = textureLod(uFar, vec2(fract(spot.x), max(spot.y, 0.002)), 0.0);
  return mix(sky, far.rgb * far.rgb * 2.4, far.a * smoothstep(1.0, 0.92, spot.y));
}
`;

const CLOUD = /* glsl */ `
precision highp sampler3D;
uniform sampler3D uNear, uMid, uGrain;
uniform vec3 uNearFrom, uNearSize, uMidFrom, uMidSize;
uniform float uTime;
uniform vec4 uWake[${WAKE}];
vec3 bell(vec3 x) { return exp(-x * x); }
float phase(float mu, float g) { return (1.0 - g * g) / (12.566 * pow(max(1.0 + g * g - 2.0 * g * mu, 1e-3), 1.5)); }
/** How far the edge of the nearest cloud is, how clear its way to the sun, and how much sky it sees. */
vec3 known(vec3 p, out float close) {
  vec3 a = (p - uNearFrom) / uNearSize, b = (p - uMidFrom) / uMidSize;
  vec3 rim = min(a, 1.0 - a);
  close = smoothstep(0.0, 0.10, min(rim.x, rim.y)) * step(0.0, rim.z);
  vec3 far = textureLod(uMid, b, 0.0).rgb;
  far.r = (0.5 - far.r) * 96.0;
  if (close <= 0.0) return far;
  vec3 near = textureLod(uNear, a, 0.0).rgb;
  near.r = (0.5 - near.r) * 8.0;
  if (near.r > 3.9) near.r = max(3.9, far.r - 7.0);
  return mix(far, near, close);
}
/** How coarse the clouds are here: heaps to stand among by the suite, hills further out. */
float scaleAt(vec3 p) { return smoothstep(24.0, 95.0, length(p - vec3(12.0, 0.0, 0.0))); }
float worn(vec3 p, float edge, float big, float t) {
  float d = edge;
  if (big < 1.0) {
    vec3 q = p + vec3(uTime * 0.05, uTime * 0.03, 0.0);
    vec2 g = textureLod(uGrain, q / 8.0, 0.0).rg;
    float fine = textureLod(uGrain, q / 1.9 + vec3(0.0, 0.0, uTime * 0.012), 0.0).g;
    float close = smoothstep(55.0, 18.0, t);
    float gone = close * (1.15 * (0.46 - g.r) + 0.75 * (0.36 - g.g)) + 0.36 * (0.36 - fine) * smoothstep(24.0, 5.0, t);
    if (p.z < 2.2) for (int k = 0; k < ${WAKE}; k++) {
      vec3 away = p - uWake[k].xyz;
      away.z *= 0.7;
      gone += uWake[k].w * 0.55 * exp(-dot(away, away) * 1.7);
    }
    d += gone * (1.0 - big);
  }
  if (big > 0.0) {
    vec3 q = p + vec3(uTime * 0.5, uTime * 0.3, 0.0);
    vec2 g = textureLod(uGrain, q / 138.0, 0.0).rg;
    float mid = textureLod(uGrain, q / 31.0, 0.0).r;
    float gone = 18.0 * (0.44 - g.r) + 8.5 * (0.34 - g.g) + 4.2 * (0.38 - mid);
    if (t < 160.0) gone += 2.0 * (0.36 - textureLod(uGrain, q / 7.0, 0.0).r) * smoothstep(160.0, 60.0, t);
    d += gone * big;
  }
  return d;
}
/** Walks a ray through the clouds. Gives back their light and what is left of whatever is behind, and how far off they are. */
vec4 march(vec3 eye, vec3 way, float limit, float start, int steps, float nudge, out float seen) {
  vec3 inverse = 1.0 / (way + vec3(lessThan(abs(way), vec3(1e-6))) * 1e-6);
  vec3 a = (uMidFrom - eye) * inverse, b = (uMidFrom + uMidSize - eye) * inverse;
  vec3 low = min(a, b), high = max(a, b);
  float t = max(max(max(low.x, low.y), low.z), start), last = min(min(min(high.x, high.y), high.z), limit);
  vec3 light = vec3(0.0);
  float left = 1.0, mu = dot(way, uSun), weight = 0.0, glory = acos(clamp(-mu, -1.0, 1.0));
  seen = 0.0;
  t += nudge * (0.05 + t * 0.010);
  for (int k = 0; k < steps; k++) {
    if (t > last || left < 0.012) break;
    vec3 p = eye + way * t;
    float close, big = scaleAt(p);
    vec3 here = known(p, close);
    float margin = mix(1.05, 17.0, big), fine = 0.055 + t * mix(0.011, 0.0125, big);
    if (here.r > margin) { t += max((here.r - margin * 0.8) * 0.9, fine); continue; }
    float d = worn(p, here.r, big, t), soft = max(mix(0.24, 4.0, big), fine * 2.2);
    if (d > soft * 0.5) { t += max(fine, (d - soft * 0.4) * 0.45); continue; }
    float thick = clamp(0.5 - d / soft, 0.0, 1.0);
    thick *= thick * min(mix(11.0, 0.22, big), 3.0 / fine);
    if (thick > 1e-4) {
      float reach = max(mix(0.40, 5.5, big), fine * 3.0), other;
      vec3 q = p + uSun * reach;
      float ahead = worn(q, known(q, other).r, big, t + mix(6.0, 30.0, big));
      float shade = clamp(0.5 - ahead / soft, 0.0, 1.0);
      float deep = -log(max(here.g, 0.004)) / 0.22 + mix(1.5, 2.0, big) * shade;
      float sunlit = 0.0, share = 1.0, thin = 1.0, lean = 1.0;
      for (int n = 0; n < 4; n++) {
        sunlit += share * exp(-deep * thin) * mix(phase(mu, 0.62 * lean), phase(mu, -0.18 * lean), mix(0.42, 0.24, smoothstep(0.5, -0.4, mu)));
        share *= 0.47, thin *= 0.36, lean *= 0.55;
      }
      float open_ = here.b, crease = mix(0.62, 1.0, smoothstep(-1.0, 0.35, d / soft));
      vec3 sun = mix(vec3(1.0, 0.93, 0.82), SUNLIGHT, 0.35 + 0.65 * max(mu, 0.0)) * sunlit * 20.0 * mix(vec3(1.0), vec3(1.0, 0.85, 0.80), clamp(deep * 0.12, 0.0, 1.0));
      vec3 sky = mix(vec3(0.56, 0.52, 0.74), vec3(0.42, 0.56, 0.90), open_) * (0.30 + 0.36 * open_) * crease * crease;
      vec3 bounce = vec3(1.0, 0.70, 0.62) * 0.07 * (1.0 - open_);
      if (glory < 0.16 && t > 14.0) {
        vec3 ring = bell((vec3(glory) - vec3(0.066, 0.056, 0.047)) / 0.0105) + 0.45 * bell((vec3(glory) - vec3(0.118, 0.102, 0.087)) / 0.014) + 0.9 * bell(vec3(glory) / 0.018);
        sun *= 1.0 + 0.85 * ring * exp(-deep) * smoothstep(14.0, 40.0, t);
      }
      vec3 colour = mix(sun + sky + bounce, haze(way), 1.0 - exp(-t / 2600.0));
      float through = exp(-thick * fine);
      float took = left * (1.0 - through);
      light += colour * took;
      seen += t * took, weight += took;
      left *= through;
    }
    t += fine;
  }
  seen = weight > 1e-4 ? seen / weight : 3000.0;
  if (left < 0.02) left = 0.0;
  return vec4(light, left);
}
`;

const DOORWAY = /* glsl */ `
uniform float uHall;
/** Where the hotel is to be seen, there is no cloud: nothing on its side of the door, and from inside it only what shows through the doorway. */
void throughDoor(vec3 eye, vec3 way, inout float start, inout float limit) {
  if (uHall < 0.5) return;
  float t = -eye.x / (abs(way.x) < 1e-5 ? 1e-5 : way.x);
  vec3 spot = eye + way * t;
  bool within = abs(spot.y) < 0.46 && spot.z > 0.0 && spot.z < 2.11;
  if (eye.x < 0.0) { if (t > 0.0 && within) start = max(start, t); else limit = -1.0; }
  else if (t > 0.0 && within) limit = min(limit, t);
}
`;

const CORNERS = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const flatScreen = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
/** Laid at the very back of the picture, so that it shows wherever nothing solid was drawn. */
const backdrop = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.9999999, 1.0); }';
const RAY = /* glsl */ `
uniform vec3 uEye;
uniform mat4 uUnproject;
vec3 wayAt(vec2 uv) { vec4 far = uUnproject * vec4(uv * 2.0 - 1.0, 1.0, 1.0); vec3 w = normalize(far.xyz / far.w); return vec3(w.x, -w.z, w.y); }
`;

export class CloudSea {
  constructor({ near, mid, grain }, far) {
    far.wrapS = THREE.RepeatWrapping;
    this.uniforms = {
      uSun: { value: SUN }, uFar: { value: far }, uNear: { value: near }, uMid: { value: mid }, uGrain: { value: grain },
      uNearFrom: { value: NEAR.from }, uNearSize: { value: NEAR.size }, uMidFrom: { value: MID.from }, uMidSize: { value: MID.size },
      uTime: { value: 0 }, uWake: { value: Array.from({ length: WAKE }, () => new THREE.Vector4(0, 0, -99, 0)) }, uHall: { value: 0 },
      uEye: { value: new THREE.Vector3() }, uUnproject: { value: new THREE.Matrix4() }, uFormer: { value: new THREE.Matrix4() },
      uDepth: { value: null }, uFresh: { value: null }, uSeen: { value: null }, uHistory: { value: null }, uClouds: { value: null }, uFrame: { value: 0 }, uKeep: { value: 0 }, uSize: { value: new THREE.Vector2(1, 1) },
    };
    const paint = (fragmentShader, options = {}) => new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: flatScreen, fragmentShader, depthTest: false, depthWrite: false, ...options });
    this.marching = paint(/* glsl */ `
      precision highp float;
      varying vec2 vUv; uniform sampler2D uDepth; uniform float uFrame; uniform vec2 uSize;
      layout(location = 1) out vec4 oSeen;
      ${SKY}${CLOUD}${RAY}${DOORWAY}
      void main() {
        vec3 way = wayAt(vUv);
        float stands = texelFetch(uDepth, ivec2(vUv * vec2(textureSize(uDepth, 0))), 0).r, limit = stands > 0.0 ? stands : 1e5, start = 0.0, seen;
        throughDoor(uEye, way, start, limit);
        float nudge = fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))) + uFrame * 0.61803399);
        gl_FragColor = march(uEye, way, limit, start, 120, nudge, seen);
        oSeen = vec4(seen, stands, 0.0, 1.0);
      }`);
    this.gathering = paint(/* glsl */ `
      precision highp float;
      varying vec2 vUv; uniform sampler2D uFresh, uSeen, uHistory; uniform mat4 uFormer; uniform float uKeep;
      ${RAY}
      void main() {
        ivec2 here = ivec2(gl_FragCoord.xy), last = textureSize(uFresh, 0) - 1;
        vec4 now = texelFetch(uFresh, here, 0), low = now, high = now, mean = vec4(0.0), square = vec4(0.0);
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
          vec4 c = texelFetch(uFresh, clamp(here + ivec2(i, j), ivec2(0), last), 0);
          mean += c / 9.0; square += c * c / 9.0;
        }
        vec4 spread = sqrt(max(square - mean * mean, 0.0)) * 1.35 + 0.004;
        vec3 way = wayAt(vUv), spot = uEye + way * texelFetch(uSeen, here, 0).r;
        vec4 before = uFormer * vec4(spot.x + ${ROOM.x.toFixed(2)}, spot.z, ${ROOM.z.toFixed(1)} - spot.y, 1.0);
        vec2 uv = before.xy / before.w * 0.5 + 0.5;
        vec4 old = clamp(textureLod(uHistory, uv, 0.0), mean - spread, mean + spread);
        float keep = before.w > 0.0 && uv == clamp(uv, 0.0, 1.0) ? uKeep : 0.0;
        gl_FragColor = mix(now, old, keep);
        if (any(isnan(gl_FragColor)) || any(isinf(gl_FragColor))) gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);
      }`);
    const shown = (behind) => /* glsl */ `
      precision highp float;
      varying vec2 vUv; uniform sampler2D uClouds, uSeen, uDepth;
      ${SKY}${RAY}${DOORWAY}
      void main() {
        vec2 size = vec2(textureSize(uClouds, 0)), spot = vUv * size - 0.5, part = fract(spot);
        ivec2 corner = ivec2(floor(spot)), last = ivec2(size) - 1;
        vec3 way = wayAt(vUv);
        ${behind ? '' : 'float stands = texelFetch(uDepth, ivec2(gl_FragCoord.xy), 0).r; if (stands <= 0.0 && uHall < 0.5) stands = 40.0; if (uHall > 0.5) { float from = 0.0, to = 1e5; throughDoor(uEye, way, from, to); if (to < 0.0) discard; }'}
        vec4 sum = vec4(0.0); float whole = 0.0;
        for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
          ivec2 one = clamp(corner + ivec2(i, j), ivec2(0), last);
          vec2 known = texelFetch(uSeen, one, 0).rg;
          float w = (i == 0 ? 1.0 - part.x : part.x) * (j == 0 ? 1.0 - part.y : part.y) + 1e-3;
          ${behind ? 'w *= known.g > 0.0 ? 1e-5 : 1.0;' : 'w *= known.g > 0.0 ? exp(-14.0 * abs(known.g - stands) / max(stands, 0.1)) + 1e-6 : 1e-6;'}
          vec4 c = texelFetch(uClouds, one, 0);
          ${behind ? '' : 'if (known.r > stands) c = vec4(0.0, 0.0, 0.0, 1.0);'}
          sum += c * w; whole += w;
        }
        sum /= whole;
        ${behind ? 'gl_FragColor = vec4(farther(way) * sum.a + sum.rgb, 1.0);' : 'gl_FragColor = sum;'}
      }`;
    const layer = (material, order) => Object.assign(new THREE.Mesh(CORNERS, material), { frustumCulled: false, renderOrder: order });
    this.sky = layer(paint(shown(true), { vertexShader: backdrop, depthTest: true, depthFunc: THREE.LessEqualDepth, transparent: true, blending: THREE.NoBlending }), -20);
    this.veil = layer(paint(shown(false), { vertexShader: backdrop, depthTest: true, depthFunc: THREE.GreaterDepth, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.SrcAlphaFactor }), -19);
    /** For pictures taken in every direction at once, which nothing can be prepared for. */
    this.still = new THREE.Mesh(new THREE.SphereGeometry(9000, 48, 32), paint(/* glsl */ `
      precision highp float;
      varying vec3 vWay; ${SKY}${CLOUD}
      uniform vec3 uFrom;
      void main() { float seen; vec3 way = normalize(vWay); vec4 cloud = march(uFrom, way, 1e5, 0.0, 90, 0.5, seen); gl_FragColor = vec4(min(farther(way), vec3(24.0)) * cloud.a + cloud.rgb, 1.0); }`, {
      vertexShader: 'varying vec3 vWay; void main() { vWay = vec3(position.x, -position.z, position.y); gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position.z = gl_Position.w * 0.9999999; }',
      side: THREE.BackSide, depthTest: true, depthFunc: THREE.LessEqualDepth, transparent: true, uniforms: { ...this.uniforms, uFrom: { value: new THREE.Vector3() } },
    }));
    this.still.renderOrder = -20;
    this.still.frustumCulled = false;
    this.group = new THREE.Group().add(this.sky, this.veil, this.still);
    this.screen = new THREE.Scene().add(this.pane = new THREE.Mesh(CORNERS, this.marching));
    this.pane.frustumCulled = false;
    this.flat = new THREE.Camera();
    this.ruler = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      vertexShader: 'varying vec3 vSpot; void main() { vec4 s = modelViewMatrix * vec4(position, 1.0); vSpot = s.xyz; gl_Position = projectionMatrix * s; }',
      fragmentShader: 'varying vec3 vSpot; void main() { gl_FragColor = vec4(length(vSpot), 0.0, 0.0, 1.0); }',
    });
    this.former = new THREE.Matrix4();
    this.photographed(new THREE.Vector3(13.6, 0, 2));
  }

  /** For a while, shows the clouds as seen from one spot to whichever way anyone looks. */
  photographed(from) {
    this.still.material.uniforms.uFrom.value.copy(from);
    this.live(false);
  }

  live(on = true) {
    this.sky.visible = this.veil.visible = on;
    this.still.visible = !on;
  }

  prepare(renderer) {
    const size = renderer.getDrawingBufferSize(_size), wide = Math.ceil(size.x * SHARE), tall = Math.ceil(size.y * SHARE);
    if (this.depth && this.depth.width === size.x && this.depth.height === size.y) return;
    for (const old of [this.depth, this.fresh, ...(this.past ?? [])]) old?.dispose();
    const flat = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false };
    this.depth = new THREE.WebGLRenderTarget(size.x, size.y, { ...flat, depthBuffer: true, type: THREE.FloatType, format: THREE.RedFormat });
    this.fresh = new THREE.WebGLRenderTarget(wide, tall, { ...flat, type: THREE.HalfFloatType, count: 2 });
    this.past = [0, 1].map(() => new THREE.WebGLRenderTarget(wide, tall, { depthBuffer: false, type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
    this.uniforms.uSize.value.set(wide, tall);
    this.settled = 0;
  }

  /** Measures how far off everything solid is, then draws the clouds in front of it into a picture of their own. `parts` are the only things looked at. */
  paint(renderer, scene, camera, parts, hidden) {
    const { uniforms } = this, before = renderer.getRenderTarget();
    this.prepare(renderer);
    camera.updateMatrixWorld();
    const [u, v] = place(camera.position.x, camera.position.z);
    uniforms.uEye.value.set(u, v, camera.position.y);
    const seen = scene.children.map((child) => child.visible), kept = hidden.map((node) => node.visible), colour = renderer.getClearColor(_clear), alpha = renderer.getClearAlpha(), { background } = scene;
    for (const child of scene.children) child.visible = parts.includes(child);
    for (const node of hidden) node.visible = false;
    scene.background = null;
    scene.overrideMaterial = this.ruler;
    renderer.setClearColor(0, 0);
    renderer.setRenderTarget(this.depth);
    renderer.clear();
    renderer.render(scene, camera);
    scene.overrideMaterial = null;
    scene.background = background;
    renderer.setClearColor(colour, alpha);
    scene.children.forEach((child, k) => (child.visible = seen[k]));
    hidden.forEach((node, k) => (node.visible = kept[k]));

    _view.copy(camera.matrixWorldInverse).setPosition(0, 0, 0);
    uniforms.uUnproject.value.multiplyMatrices(camera.projectionMatrix, _view).invert();
    uniforms.uDepth.value = this.depth.texture;
    uniforms.uFrame.value = (uniforms.uFrame.value + 1) % 256;
    uniforms.uFormer.value.copy(this.former);
    uniforms.uKeep.value = this.settled++ ? 0.90 : 0;
    this.draw(renderer, this.marching, this.fresh);
    [uniforms.uFresh.value, uniforms.uSeen.value] = this.fresh.textures;
    uniforms.uHistory.value = this.past[0].texture;
    this.draw(renderer, this.gathering, this.past[1]);
    this.past.reverse();
    uniforms.uClouds.value = this.past[0].texture;
    this.former.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    renderer.setRenderTarget(before);
  }

  draw(renderer, material, target) {
    this.pane.material = material;
    renderer.setRenderTarget(target);
    renderer.render(this.screen, this.flat);
  }
}
const _size = new THREE.Vector2(), _clear = new THREE.Color(), _view = new THREE.Matrix4();
