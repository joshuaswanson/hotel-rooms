/** Packs pictures into ASTC 4×4 blocks on the graphics card: a quarter of the memory of the plain picture. */

const VERTEX = '#version 300 es\nvoid main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0, 0.0, 1.0); }';

/** Each block holds two colours and, for every texel, how far it lies between them. Opaque blocks have 16 steps, others 8. */
const FRAGMENT = /* glsl */ `#version 300 es
precision highp float; precision highp int; precision highp usampler2D;
uniform sampler2D uPicture; uniform usampler2D uTables; uniform int uLevel, uTop; uniform bool uColour;
layout(location = 0) out uvec4 bits;
uvec4 block;

vec3 encoded(vec3 c) { return mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
void put(uint value, int count, inout int at) {
  int word = at >> 5, bit = at & 31;
  block[word] |= value << bit;
  if (bit + count > 32) block[word + 1] |= value >> (32 - bit);
  at += count;
}
uint code(float value) { return texelFetch(uTables, ivec2(int(value), 0), 0).r; }
vec4 held(uvec4 codes) { return vec4(texelFetch(uTables, ivec2(codes.x, 1), 0).r, texelFetch(uTables, ivec2(codes.y, 1), 0).r, texelFetch(uTables, ivec2(codes.z, 1), 0).r, texelFetch(uTables, ivec2(codes.w, 1), 0).r); }
uvec4 codes(vec4 c) { c = floor(clamp(c, 0.0, 255.0) + 0.5); return uvec4(code(c.r), code(c.g), code(c.b), code(c.a)); }
void putTrits(uint v[10], int from, int count, inout int at) {
  int index = 0, power = 1;
  for (int k = 0; k < count; k++, power *= 3) index += int(v[from + k] >> 6) * power;
  uint trits = texelFetch(uTables, ivec2(index, 2), 0).r;
  const int widths[5] = int[5](2, 2, 1, 2, 1);
  for (int k = 0, done = 0; k < count; k++) { put(v[from + k] & 63u, 6, at); put((trits >> done) & ((1u << widths[k]) - 1u), widths[k], at); done += widths[k]; }
}
float share(float index, bool solid) { float w = solid ? index * 4.0 + floor(index / 4.0) : index * 9.0; return (w > 32.0 ? w + 1.0 : w) / 64.0; }

vec4 texel[16]; float picked[16];
float fit(vec4 low, vec4 high, bool solid) {
  float steps = solid ? 15.0 : 7.0, error = 0.0; vec4 way = high - low; float length2 = max(dot(way, way), 1e-4);
  for (int k = 0; k < 16; k++) {
    float near = clamp(floor(dot(texel[k] - low, way) / length2 * steps + 0.5), 0.0, steps);
    picked[k] = near;
    vec4 off = low + way * share(near, solid) - texel[k]; error += dot(off, off);
  }
  return error;
}

void main() {
  ivec2 corner = (ivec2(gl_FragCoord.xy) - ivec2(0, uTop)) * 4, last = textureSize(uPicture, uLevel) - 1;
  vec4 mean = vec4(0.0); float least = 255.0;
  for (int k = 0; k < 16; k++) {
    vec4 c = texelFetch(uPicture, min(corner + ivec2(k & 3, k >> 2), last), uLevel);
    if (uColour) c.rgb = encoded(c.rgb);
    texel[k] = c * 255.0; mean += texel[k] / 16.0; least = min(least, texel[k].a);
  }
  bool solid = least > 254.0;
  mat4 spread = mat4(0.0); vec4 low = vec4(255.0), high = vec4(0.0);
  for (int k = 0; k < 16; k++) { vec4 d = texel[k] - mean; spread += outerProduct(d, d); low = min(low, texel[k]); high = max(high, texel[k]); }
  vec4 axis = spread[0]; for (int k = 1; k < 4; k++) if (dot(spread[k], spread[k]) > dot(axis, axis)) axis = spread[k];
  for (int k = 0; k < 8; k++) { axis = spread * axis; axis /= max(max(abs(axis.x), abs(axis.y)), max(max(abs(axis.z), abs(axis.w)), 1e-6)); }
  float size = length(axis); axis = size > 1e-4 ? axis / size : vec4(0.5);
  float from = 0.0, to = 0.0;
  for (int k = 0; k < 16; k++) { float t = dot(texel[k] - mean, axis); from = min(from, t); to = max(to, t); }
  low = mean + axis * from; high = mean + axis * to;

  float best = 1e12; uvec4 lowCodes, highCodes; float weights[16];
  for (int pass = 0; pass < 3; pass++) {
    uvec4 a = codes(low), b = codes(high); float error = fit(held(a), held(b), solid);
    if (error < best) { best = error; lowCodes = a; highCodes = b; weights = picked; }
    float aa = 0.0, ab = 0.0, bb = 0.0; vec4 ax = vec4(0.0), bx = vec4(0.0);
    for (int k = 0; k < 16; k++) { float t = share(picked[k], solid), s = 1.0 - t; aa += s * s; ab += s * t; bb += t * t; ax += s * texel[k]; bx += t * texel[k]; }
    float area = aa * bb - ab * ab; if (area < 1e-3) break;
    low = (ax * bb - bx * ab) / area; high = (bx * aa - ax * ab) / area;
  }
  vec4 a = held(lowCodes), b = held(highCodes);
  bool turned = b.r + b.g + b.b < a.r + a.g + a.b;
  if (turned) { uvec4 swap = lowCodes; lowCodes = highCodes; highCodes = swap; }

  block = uvec4(0u); int at = 0;
  put(solid ? 0x242u : 0x53u, 11, at); put(0u, 2, at); put(solid ? 8u : 12u, 4, at);
  uint v[10]; for (int c = 0; c < 4; c++) { v[2 * c] = lowCodes[c]; v[2 * c + 1] = highCodes[c]; }
  putTrits(v, 0, 5, at); putTrits(v, 5, solid ? 1 : 3, at);
  int wide = solid ? 4 : 3;
  for (int k = 0; k < 16; k++) {
    uint w = uint(turned ? (solid ? 15.0 : 7.0) - weights[k] : weights[k]);
    for (int bit = 0; bit < wide; bit++) { int spot = 127 - k * wide - bit; block[spot >> 5] |= ((w >> bit) & 1u) << (spot & 31); }
  }
  bits = block;
}`;

/** The end colours have 192 levels, each six bits and a base-three digit. The rows are level by brightness, brightness by level, and five digits packed in a byte. */
function tables() {
  const rows = new Uint8Array(768), bright = rows.subarray(256, 512);
  for (let code = 0; code < 192; code++) {
    const bits = code & 63, all = bits & 1 ? 511 : 0, high = bits >> 1;
    const mixed = ((code >> 6) * 5 + ((high << 4) | (high >> 4))) ^ all;
    bright[code] = (all & 128) | (mixed >> 2);
  }
  for (let value = 0; value < 256; value++) for (let code = 0, least = 256; code < 192; code++) {
    const off = Math.abs(bright[code] - value);
    if (off < least) (least = off), (rows[value] = code);
  }
  for (let packed = 255; packed >= 0; packed--) {
    const bit = (k) => (packed >> k) & 1, two = (k) => (packed >> k) & 3;
    let low, t3, t4, t0, t1, t2;
    if (two(2) === 3 && bit(4)) (low = ((packed >> 5) << 2) | two(0)), (t3 = t4 = 2);
    else {
      low = packed & 31;
      if (two(5) === 3) (t4 = 2), (t3 = bit(7));
      else (t4 = bit(7)), (t3 = two(5));
    }
    const at = (k) => (low >> k) & 1;
    if ((low & 3) === 3) (t2 = 2), (t1 = at(4)), (t0 = (at(3) << 1) | (at(2) & ~at(3) & 1));
    else if (((low >> 2) & 3) === 3) (t2 = 2), (t1 = 2), (t0 = low & 3);
    else (t2 = at(4)), (t1 = (low >> 2) & 3), (t0 = (at(1) << 1) | (at(0) & ~at(1) & 1));
    rows[512 + t0 + 3 * t1 + 9 * t2 + 27 * t3 + 81 * t4] = packed;
  }
  return rows;
}

function program(gl) {
  const made = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(made, shader);
  }
  gl.linkProgram(made);
  return made;
}

const plainTexture = (gl, unit) => {
  const texture = gl.createTexture();
  gl.activeTexture(gl.TEXTURE0 + unit);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  return texture;
};
const unfiltered = (gl) => [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach((which) => gl.texParameteri(gl.TEXTURE_2D, which, gl.NEAREST));

export class Packer {
  constructor() {
    const gl = (this.gl = document.createElement('canvas').getContext('webgl2', { antialias: false, depth: false, powerPreference: 'high-performance' }));
    this.able = Boolean(gl?.getExtension('WEBGL_compressed_texture_astc'));
    if (!this.able) return;
    this.program = program(gl);
    gl.useProgram(this.program);
    this.at = Object.fromEntries(['uPicture', 'uTables', 'uLevel', 'uTop', 'uColour'].map((name) => [name, gl.getUniformLocation(this.program, name)]));
    plainTexture(gl, 1);
    unfiltered(gl);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8UI, 256, 3, 0, gl.RED_INTEGER, gl.UNSIGNED_BYTE, tables());
    gl.uniform1i(this.at.uTables, 1);
    gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());
  }

  /** Every size of the picture down to a single texel, as blocks. Light is averaged, rather than numbers, in a picture of `colour`. */
  async pack(bitmap, colour) {
    const { gl, at } = this, { width, height } = bitmap;
    const sizes = Array.from({ length: Math.floor(Math.log2(Math.max(width, height))) + 1 }, (_, level) => [Math.max(1, width >> level), Math.max(1, height >> level)]);
    const wide = Math.ceil(width / 4), tops = [];
    let tall = 0;
    for (const [, high] of sizes) tops.push(tall), (tall += Math.ceil(high / 4));

    const picture = plainTexture(gl, 0);
    gl.texStorage2D(gl.TEXTURE_2D, sizes.length, colour ? gl.SRGB8_ALPHA8 : gl.RGBA8, width, height);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, bitmap);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST);
    const sheet = plainTexture(gl, 2);
    unfiltered(gl);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32UI, wide, tall);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, sheet, 0);
    gl.uniform1i(at.uColour, colour);
    sizes.forEach(([across, high], level) => {
      gl.viewport(0, tops[level], Math.ceil(across / 4), Math.ceil(high / 4));
      gl.uniform1i(at.uLevel, level);
      gl.uniform1i(at.uTop, tops[level]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    });
    const shelf = gl.createBuffer();
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, shelf);
    gl.bufferData(gl.PIXEL_PACK_BUFFER, wide * tall * 16, gl.STREAM_READ);
    gl.readPixels(0, 0, wide, tall, gl.RGBA_INTEGER, gl.UNSIGNED_INT, 0);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteTexture(picture);
    gl.deleteTexture(sheet);
    const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    do await new Promise((resolve) => setTimeout(resolve, 2));
    while (gl.getSyncParameter(fence, gl.SYNC_STATUS) !== gl.SIGNALED && !gl.isContextLost());
    gl.deleteSync(fence);

    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, shelf);
    const levels = sizes.map(([across, high], level) => {
      const row = Math.ceil(across / 4) * 16, rows = Math.ceil(high / 4), data = new Uint8Array(row * rows);
      if (row === wide * 16) gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, tops[level] * row, data);
      else for (let y = 0; y < rows; y++) gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, (tops[level] + y) * wide * 16, data, y * row, row);
      return { data, width: across, height: high };
    });
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteBuffer(shelf);
    return levels;
  }
}
