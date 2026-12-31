import * as THREE from 'three';

const SIZE = 256, GRAVITY = 9.81;
/** Violent storm: metres a second, over metres of open water. */
const WIND = 31, FETCH = 150e3;
/** Side of each tile of sea and the band of wave numbers it carries. Sides share no common multiple, so repeats never line up. */
const TILES = [[487, 0, 0.37], [101, 0.37, 1.85], [21.7, 1.85, 40]];
const CHOP = [1.45, 1.35, 1.0];

const COVER = 'out vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const COMPLEX = 'vec2 times(vec2 a, vec2 b) { return vec2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x); } vec2 turned(vec2 a) { return vec2(-a.y, a.x); }';

const gaussian = (random) => Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random());

/** JONSWAP energy for a wave number, spread about the wind's direction. */
function energy(kx, kz, [windX, windZ]) {
  const k = Math.hypot(kx, kz);
  if (k < 1e-4) return 0;
  const omega = Math.sqrt(GRAVITY * k), peak = 22 * (GRAVITY ** 2 / (WIND * FETCH)) ** (1 / 3);
  const alpha = 0.076 * (WIND ** 2 / (FETCH * GRAVITY)) ** 0.22, width = omega <= peak ? 0.07 : 0.09;
  const crest = 3.3 ** Math.exp(-((omega - peak) ** 2) / (2 * (width * peak) ** 2));
  const along = alpha * GRAVITY ** 2 / omega ** 5 * Math.exp(-1.25 * (peak / omega) ** 4) * crest;
  const facing = (kx * windX + kz * windZ) / k, spread = omega < peak ? 4.5 : 1.2 + 3.3 * (peak / omega) ** 1.6;
  const toward = facing > 0 ? facing ** (2 * spread) : 0.02 * facing ** 2;
  const share = Math.sqrt(spread / Math.PI) * (1 + 0.12 / spread);
  return along * (0.5 * Math.sqrt(GRAVITY / k)) / k * (toward * share + 0.012);
}

function seedTexture(side, low, high, wind, random) {
  const step = 2 * Math.PI / side, lift = low ? 1 : 1.3, waves = new Float32Array(SIZE * SIZE * 2), data = new Float32Array(SIZE * SIZE * 4);
  const signed = (n) => (n < SIZE / 2 ? n : n - SIZE);
  for (let j = 0; j < SIZE; j++) for (let i = 0; i < SIZE; i++) {
    const kx = signed(i) * step, kz = signed(j) * step, k = Math.hypot(kx, kz);
    const size = k >= low && k < high ? Math.sqrt(energy(kx, kz, wind) * step * step / 2) : 0, at = (j * SIZE + i) * 2;
    waves[at] = gaussian(random) * size * lift * Math.SQRT1_2;
    waves[at + 1] = gaussian(random) * size * lift * Math.SQRT1_2;
  }
  for (let j = 0; j < SIZE; j++) for (let i = 0; i < SIZE; i++) {
    const at = j * SIZE + i, facing = ((SIZE - j) % SIZE) * SIZE + ((SIZE - i) % SIZE);
    data.set([waves[at * 2], waves[at * 2 + 1], waves[facing * 2], -waves[facing * 2 + 1]], at * 4);
  }
  const texture = new THREE.DataTexture(data, SIZE, SIZE, THREE.RGBAFormat, THREE.FloatType);
  texture.needsUpdate = true;
  return texture;
}

const target = (options = {}) => new THREE.WebGLRenderTarget(SIZE, SIZE, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, count: 2, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, ...options });
const shader = (fragmentShader, uniforms) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms, vertexShader: COVER, fragmentShader });

const EVOLVE = /* glsl */ `
precision highp float; uniform sampler2D uSeed; uniform float uTime, uStep;
layout(location = 0) out vec4 first; layout(location = 1) out vec4 second; ${COMPLEX}
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy); vec2 n = vec2(cell); n -= step(${(SIZE / 2).toFixed(1)}, n) * ${SIZE}.0;
  vec2 k = n * uStep; float size = length(k); vec4 seed = texelFetch(uSeed, cell, 0);
  if (size < 1e-5) { first = second = vec4(0.0); return; }
  float phase = sqrt(${GRAVITY} * size) * uTime; vec2 spin = vec2(cos(phase), -sin(phase));
  vec2 h = times(seed.xy, spin) + times(seed.zw, vec2(spin.x, -spin.y)), ih = turned(h), way = k / size;
  vec2 across = ih * way.x, along = ih * way.y, slopeX = ih * k.x, slopeZ = ih * k.y;
  vec2 dxx = -h * k.x * way.x, dzz = -h * k.y * way.y, dxz = -h * k.x * way.y;
  first = vec4(across + turned(h), along + turned(dxz));
  second = vec4(slopeX + turned(slopeZ), dxx + turned(dzz));
}`;

const BUTTERFLY = /* glsl */ `
precision highp float; uniform sampler2D uFirst, uSecond; uniform float uSpan; uniform bool uAcross;
layout(location = 0) out vec4 first; layout(location = 1) out vec4 second; ${COMPLEX}
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy); float index = float(uAcross ? cell.x : cell.y);
  int even = int(floor(index / uSpan) * uSpan * 0.5 + mod(index, uSpan * 0.5)), odd = even + ${SIZE / 2};
  ivec2 a = uAcross ? ivec2(even, cell.y) : ivec2(cell.x, even), b = uAcross ? ivec2(odd, cell.y) : ivec2(cell.x, odd);
  float angle = 6.283185307 * index / uSpan; vec2 spin = vec2(cos(angle), sin(angle));
  vec4 p = texelFetch(uFirst, b, 0), q = texelFetch(uSecond, b, 0);
  first = texelFetch(uFirst, a, 0) + vec4(times(p.xy, spin), times(p.zw, spin));
  second = texelFetch(uSecond, a, 0) + vec4(times(q.xy, spin), times(q.zw, spin));
}`;

/** Shape: sideways, up, sideways, foam. Tilt: slopes, how folded the surface is, older foam. */
const GATHER = /* glsl */ `
precision highp float; uniform sampler2D uFirst, uSecond, uBefore; uniform float uChop, uDelta;
layout(location = 0) out vec4 shape; layout(location = 1) out vec4 tilt;
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy); vec4 p = texelFetch(uFirst, cell, 0), q = texelFetch(uSecond, cell, 0);
  float xx = 1.0 + uChop * q.z, zz = 1.0 + uChop * q.w, xz = uChop * p.w, fold = xx * zz - xz * xz;
  vec4 before = texelFetch(uBefore, cell, 0);
  float fresh = clamp((0.80 - fold) * 2.0, 0.0, 1.0);
  float foam = max(before.z - uDelta * 0.38, fresh), old = max(before.w - uDelta * 0.045 * (0.3 + before.w), foam * 0.85);
  shape = vec4(uChop * p.x, p.y, uChop * p.z, fold);
  tilt = vec4(q.x / max(xx, 0.25), q.y / max(zz, 0.25), foam, old);
}`;

/** The open sea, made anew every frame from the waves a real wind would raise. `maps[k]` holds a tile's shape and tilt. */
export class Waves {
  constructor(renderer, wind) {
    let seed = 90210;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    this.renderer = renderer;
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.evolve = shader(EVOLVE, { uSeed: { value: null }, uTime: { value: 0 }, uStep: { value: 0 } });
    this.butterfly = shader(BUTTERFLY, { uFirst: { value: null }, uSecond: { value: null }, uSpan: { value: 2 }, uAcross: { value: true } });
    this.gather = shader(GATHER, { uFirst: { value: null }, uSecond: { value: null }, uBefore: { value: null }, uChop: { value: 1 }, uDelta: { value: 0 } });
    this.work = [target(), target()];
    const finished = () => target({ type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 8 });
    this.tiles = TILES.map(([side, low, high], k) => ({ side, chop: CHOP[k], seed: seedTexture(side, low, high, wind, random), done: [finished(), finished()] }));
    this.maps = { uShape: { value: this.tiles.map(({ done }) => done[0].textures[0]) }, uTilt: { value: this.tiles.map(({ done }) => done[0].textures[1]) }, uSides: { value: this.tiles.map(({ side }) => side) } };
    this.last = null;
  }

  pass(material, into) {
    this.quad.material = material;
    this.renderer.setRenderTarget(into);
    this.renderer.render(this.quad, this.camera);
  }

  update(time) {
    const { renderer, evolve, butterfly, gather } = this, delta = this.last === null ? 0.5 : THREE.MathUtils.clamp(time - this.last, 0, 0.1);
    if (this.last === time) return;
    this.last = time;
    const former = renderer.getRenderTarget(), clearing = renderer.autoClear;
    renderer.autoClear = false;
    this.tiles.forEach((tile, k) => {
      evolve.uniforms.uSeed.value = tile.seed;
      evolve.uniforms.uTime.value = time;
      evolve.uniforms.uStep.value = 2 * Math.PI / tile.side;
      let [from, to] = this.work;
      this.pass(evolve, from);
      for (const across of [true, false]) for (let span = 2; span <= SIZE; span *= 2) {
        Object.assign(butterfly.uniforms, { uFirst: { value: from.textures[0] }, uSecond: { value: from.textures[1] }, uSpan: { value: span }, uAcross: { value: across } });
        this.pass(butterfly, to);
        [from, to] = [to, from];
      }
      tile.done.reverse();
      Object.assign(gather.uniforms, { uFirst: { value: from.textures[0] }, uSecond: { value: from.textures[1] }, uBefore: { value: tile.done[1].textures[1] }, uChop: { value: tile.chop }, uDelta: { value: delta } });
      this.pass(gather, tile.done[0]);
      this.maps.uShape.value[k] = tile.done[0].textures[0];
      this.maps.uTilt.value[k] = tile.done[0].textures[1];
    });
    renderer.setRenderTarget(former);
    renderer.autoClear = clearing;
  }
}

/** A tile of froth that repeats without a seam. Red: bubbles and threads. Green: soft patches. Blue: fine grain. */
export function froth(renderer, size = 1024) {
  const sheet = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8 });
  const paint = new THREE.ShaderMaterial({
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: /* glsl */ `
      precision highp float; varying vec2 vUv;
      float hash(vec2 p, float layer) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973) + layer * 0.137); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float lattice(vec2 p, float period, float layer) { vec2 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); vec2 j = mod(i + 1.0, period); i = mod(i, period); return mix(mix(hash(i, layer), hash(vec2(j.x, i.y), layer), f.x), mix(hash(vec2(i.x, j.y), layer), hash(j, layer), f.x), f.y); }
      float heap(vec2 p, float period, int octaves, float layer) { float sum = 0.0, weight = 0.5; for (int k = 0; k < 8; k++) { if (k >= octaves) break; sum += weight * lattice(p * period, period, layer + float(k)); period *= 2.0; weight *= 0.5; } return sum; }
      void main() {
        float soft = heap(vUv, 5.0, 6, 1.0); vec2 bent = vUv + 0.10 * vec2(soft, heap(vUv, 5.0, 4, 11.0));
        float threads = 1.0 - abs(2.0 * heap(bent, 12.0, 6, 21.0) - 0.97), webs = 1.0 - abs(2.0 * heap(bent + 0.03 * threads, 26.0, 5, 31.0) - 0.97);
        gl_FragColor = vec4(clamp(0.40 * threads * threads + 0.28 * webs * webs + 0.42 * soft, 0.0, 1.0), clamp((soft - 0.2) * 1.6, 0.0, 1.0), heap(vUv, 48.0, 5, 41.0), 1.0);
      }`,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), paint), former = renderer.getRenderTarget();
  quad.frustumCulled = false;
  renderer.setRenderTarget(sheet);
  renderer.render(quad, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1));
  renderer.setRenderTarget(former);
  return sheet.texture;
}
