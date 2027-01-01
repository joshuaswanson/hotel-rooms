import { DataUtils } from 'three';

const halves = () => Float32Array.from({ length: 65536 }, (_, bits) => DataUtils.fromHalfFloat(bits));

/** Half as wide and half as tall, every texel the mean of four. */
export function halved({ data, width, height }) {
  const wide = width >> 1, tall = height >> 1, channels = data.length / (width * height), row = width * channels, small = new Uint16Array(wide * tall * channels);
  const value = halves();
  for (let y = 0, to = 0; y < tall; y++) for (let x = 0; x < wide; x++) for (let c = 0; c < channels; c++) {
    const from = 2 * y * row + 2 * x * channels + c;
    small[to++] = DataUtils.toHalfFloat((value[data[from]] + value[data[from + channels]] + value[data[from + row]] + value[data[from + row + channels]]) / 4);
  }
  return { data: small, width: wide, height: tall };
}

/** Three colours that share one exponent: half the size, and as fine as the eye can tell. */
export function shared({ data, width, height }) {
  const channels = data.length / (width * height), value = halves().map((light) => Math.min(Math.max(light, 0), 65408) || 0), small = new Uint32Array(width * height);
  for (let k = 0, from = 0; k < small.length; k++, from += channels) {
    const r = value[data[from]], g = value[data[from + 1]], b = value[data[from + 2]], most = Math.max(r, g, b);
    let exponent = Math.max(-16, Math.floor(Math.log2(most)));
    if (Math.round(most * 2 ** (8 - exponent)) > 511) exponent++;
    const scale = 2 ** (8 - exponent);
    small[k] = (Math.round(r * scale) | (Math.round(g * scale) << 9) | (Math.round(b * scale) << 18) | ((exponent + 16) << 27)) >>> 0;
  }
  return { data: small, width, height };
}

/** Neighbours in a row are much alike, so each texel is kept as its difference from the last, one byte of them all after another. */
export function planed({ data, width, height }) {
  const count = data.length, bytes = new Uint8Array(8 + 4 * count);
  new DataView(bytes.buffer).setUint32(0, width, true), new DataView(bytes.buffer).setUint32(4, height, true);
  for (let k = 0, last = 0; k < count; k++) {
    const step = (data[k] - last) >>> 0;
    last = data[k];
    for (let plane = 0; plane < 4; plane++) bytes[8 + plane * count + k] = step >>> (8 * plane);
  }
  return bytes;
}

export function unplaned(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset), width = view.getUint32(0, true), height = view.getUint32(4, true), count = width * height, data = new Uint32Array(count);
  const a = 8, b = a + count, c = b + count, d = c + count;
  for (let k = 0, last = 0; k < count; k++) data[k] = last = (last + (bytes[a + k] | (bytes[b + k] << 8) | (bytes[c + k] << 16) | (bytes[d + k] << 24))) >>> 0;
  return { data, width, height };
}
