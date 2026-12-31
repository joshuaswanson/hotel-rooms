import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';

const loader = new EXRLoader();

onmessage = async ({ data: url }) => {
  try {
    const { data, width, height, format, type } = loader.parse(await (await fetch(url)).arrayBuffer());
    postMessage({ data, width, height, format, type }, [data.buffer]);
  } catch (error) {
    postMessage({ error: `${url}: ${error.message}` });
  }
};
