/** Looks once, all the way about, at the clouds make_clouds.py grew too far off to be flown to: node pipeline/paint_horizon.mjs */
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright';
import sharp from 'sharp';

const ROOT = new URL('..', import.meta.url);
const WIDE = 3072, TALL = 640, STRIP = 64;
const PICTURES = { shape: 'build/vast_shape.webp', sun: 'build/vast_sun.webp', sky: 'build/vast_sky.webp', lumps: 'public/heaven/lumps.webp', wisps: 'public/heaven/wisps.webp' };

const SHADER = /* glsl */ `#version 300 es
precision highp float; precision highp sampler3D;
uniform sampler3D uVast, uGrain; uniform vec2 uSize; uniform float uFirst; out vec4 painted;
const vec3 FROM = vec3(-9000.0, -9000.0, -400.0), SIZE = vec3(18000.0, 18000.0, 2400.0), EYE = vec3(13.6, 0.0, 3.0), SUNLIGHT = vec3(1.0, 0.86, 0.66);
const vec3 SUN = vec3(0.80257, -0.44141, 0.40128);
float phase(float mu, float g) { return (1.0 - g * g) / (12.566 * pow(max(1.0 + g * g - 2.0 * g * mu, 1e-3), 1.5)); }
vec3 haze(vec3 way) {
  float glow = max(dot(way, SUN), 0.0);
  return mix(vec3(0.86, 0.80, 0.82), vec3(1.0, 0.82, 0.66), pow(glow, 2.0)) * (0.86 + 0.75 * pow(glow, 7.0));
}
vec3 known(vec3 p) { vec3 k = textureLod(uVast, (p - FROM) / SIZE, 0.0).rgb; k.r = (0.5 - k.r) * 800.0; return k; }
float worn(vec3 p, float edge, float t) {
  vec2 g = textureLod(uGrain, p / 1500.0, 0.0).rg;
  float mid = textureLod(uGrain, p / 420.0, 0.0).r, fine = textureLod(uGrain, p / 130.0, 0.0).r, least = textureLod(uGrain, p / 47.0, 0.0).r;
  return edge + 150.0 * (0.46 - g.r) + 80.0 * (0.36 - g.g) + 62.0 * (0.44 - mid) + 24.0 * (0.44 - fine) + 9.0 * (0.44 - least) * smoothstep(6000.0, 1500.0, t);
}
void main() {
  vec2 uv = (gl_FragCoord.xy + vec2(uFirst, 0.0)) / uSize;
  float turn = uv.x * 6.2831853, rise = -0.35 + 0.95 * uv.y;
  vec3 way = vec3(cos(turn) * cos(rise), sin(turn) * cos(rise), sin(rise)), light = vec3(0.0);
  float t = 760.0 / cos(rise), left = 1.0, mu = dot(way, SUN);
  for (int k = 0; k < 1400; k++) {
    vec3 p = EYE + way * t;
    if (left < 0.01 || any(greaterThan(abs(p.xy), vec2(8950.0))) || p.z > 1980.0 || p.z < -395.0) break;
    vec3 here = known(p);
    float fine = 1.5 + t * 0.0016;
    if (here.r > 260.0) { t += max((here.r - 200.0) * 0.8, fine); continue; }
    float d = worn(p, here.r, t), soft = max(16.0, fine * 2.5);
    if (d > soft * 0.5) { t += max(fine, (d - soft * 0.4) * 0.35); continue; }
    float thick = clamp(0.5 - d / soft, 0.0, 1.0);
    thick *= thick * min(0.10, 3.0 / fine);
    vec3 q = p + SUN * 34.0;
    float shade = clamp(0.5 - worn(q, known(q).r, t) / 40.0, 0.0, 1.0), deep = -log(max(here.g, 0.004)) / 0.22 + 2.2 * shade;
    float sunlit = 0.0, share = 1.0, thin = 1.0, lean = 1.0;
    for (int n = 0; n < 4; n++) {
      sunlit += share * exp(-deep * thin) * mix(phase(mu, 0.62 * lean), phase(mu, -0.18 * lean), mix(0.42, 0.24, smoothstep(0.5, -0.4, mu)));
      share *= 0.47; thin *= 0.36; lean *= 0.55;
    }
    float crease = mix(0.60, 1.0, smoothstep(-26.0, 9.0, d));
    vec3 sun = mix(vec3(1.0, 0.93, 0.82), SUNLIGHT, 0.35 + 0.65 * max(mu, 0.0)) * sunlit * 27.0 * mix(vec3(1.0), vec3(1.0, 0.85, 0.80), clamp(deep * 0.12, 0.0, 1.0));
    vec3 sky = mix(vec3(0.44, 0.42, 0.62), vec3(0.36, 0.50, 0.86), here.b) * (0.13 + 0.40 * here.b) * crease * crease + vec3(1.0, 0.70, 0.62) * 0.07 * (1.0 - here.b);
    vec3 colour = mix(sun + sky, haze(way), 1.0 - exp(-t / 6200.0));
    float through = exp(-thick * fine);
    light += colour * left * (1.0 - through);
    left *= through;
    t += fine;
  }
  float cover = 1.0 - left;
  painted = vec4(sqrt(clamp(light / max(cover, 1e-3) / 2.4, 0.0, 1.0)), cover);
}`;

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
page.on('pageerror', (error) => console.log(error.message));
await page.route('http://horizon/**', (route) => {
  const path = PICTURES[new URL(route.request().url()).pathname.slice(1)];
  return route.fulfill(path ? { body: readFileSync(new URL(path, ROOT)), contentType: 'image/webp' } : { body: '<html></html>', contentType: 'text/html' });
});
await page.goto('http://horizon/');
const strips = await page.evaluate(async ({ shader, wide, tall, strip }) => {
  const gl = new OffscreenCanvas(strip, tall).getContext('webgl2');
  const solid = async (unit, names, [across, deep, high]) => {
    const data = new Uint8Array(across * deep * high * 4);
    for (const [channel, name] of names.entries()) {
      const picture = await createImageBitmap(await (await fetch(`/${name}`)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
      const pen = new OffscreenCanvas(picture.width, picture.height).getContext('2d');
      pen.drawImage(picture, 0, 0);
      const { data: from, width } = pen.getImageData(0, 0, picture.width, picture.height);
      for (let k = 0; k < high; k++) for (let j = 0; j < deep; j++) for (let i = 0; i < across; i++) data[4 * ((k * deep + j) * across + i) + channel] = from[4 * ((Math.floor(k / 16) * deep + j) * width + (k % 16) * across + i)];
    }
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_3D, gl.createTexture());
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, across, deep, high, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
    for (const filter of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_3D, filter, gl.LINEAR);
  };
  await solid(0, ['shape', 'sun', 'sky'], [384, 384, 80]);
  await solid(1, ['lumps', 'wisps'], [128, 128, 128]);
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, '#version 300 es\nvoid main() { gl_Position = vec4(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0); }'], [gl.FRAGMENT_SHADER, shader]]) {
    const part = gl.createShader(kind);
    gl.shaderSource(part, source);
    gl.compileShader(part);
    if (!gl.getShaderParameter(part, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(part));
    gl.attachShader(program, part);
  }
  gl.linkProgram(program);
  gl.useProgram(program);
  const spot = (name) => gl.getUniformLocation(program, name);
  gl.uniform1i(spot('uVast'), 0), gl.uniform1i(spot('uGrain'), 1), gl.uniform2f(spot('uSize'), wide, tall);
  const strips = [], pixels = new Uint8Array(strip * tall * 4);
  for (let first = 0; first < wide; first += strip) {
    gl.uniform1f(spot('uFirst'), first);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.readPixels(0, 0, strip, tall, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let text = '';
    for (let k = 0; k < pixels.length; k += 32768) text += String.fromCharCode(...pixels.subarray(k, k + 32768));
    strips.push(btoa(text));
  }
  return strips;
}, { shader: SHADER, wide: WIDE, tall: TALL, strip: STRIP });
await browser.close();

const whole = Buffer.alloc(WIDE * TALL * 4);
for (const [n, text] of strips.entries()) {
  const strip = Buffer.from(text, 'base64');
  for (let row = 0; row < TALL; row++) strip.copy(whole, 4 * (row * WIDE + n * STRIP), 4 * row * STRIP, 4 * (row + 1) * STRIP);
}
await sharp(whole, { raw: { width: WIDE, height: TALL, channels: 4 } }).webp({ quality: 88, alphaQuality: 95, exact: true }).toFile(new URL('public/heaven/far.webp', ROOT).pathname);
