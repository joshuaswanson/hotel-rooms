import { DataUtils } from 'three';
import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';

const loader = new EXRLoader();

/** Half as wide and half as tall, every texel the mean of four. */
function halved({ data, width, height, ...rest }) {
  const wide = width >> 1, tall = height >> 1, channels = data.length / (width * height), row = width * channels, small = new Uint16Array(wide * tall * channels);
  const { fromHalfFloat, toHalfFloat } = DataUtils, value = Float32Array.from({ length: 65536 }, (_, bits) => fromHalfFloat(bits));
  for (let y = 0, to = 0; y < tall; y++) for (let x = 0; x < wide; x++) for (let c = 0; c < channels; c++) {
    const from = 2 * y * row + 2 * x * channels + c;
    small[to++] = toHalfFloat((value[data[from]] + value[data[from + channels]] + value[data[from + row]] + value[data[from + row + channels]]) / 4);
  }
  return { data: small, width: wide, height: tall, ...rest };
}

onmessage = async ({ data: { url, halve } }) => {
  try {
    const full = loader.parse(await (await fetch(url)).arrayBuffer());
    const { data, width, height, format, type } = halve ? halved(full) : full;
    postMessage({ data, width, height, format, type }, [data.buffer]);
  } catch (error) {
    postMessage({ error: `${url}: ${error.message}` });
  }
};
