import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';
import { shared, unplaned } from './radiance.js';

const inflated = (body) => new Response(body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();

onmessage = async ({ data: { url, squeezed } }) => {
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(response.status);
    const picture = squeezed ? unplaned(new Uint8Array(await inflated(response.body))) : shared(new EXRLoader().parse(await response.arrayBuffer()));
    postMessage(picture, [picture.data.buffer]);
  } catch (error) {
    postMessage({ error: `${url}: ${error.message}` });
  }
};
