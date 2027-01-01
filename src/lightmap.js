import * as THREE from 'three';
import { HANDHELD } from './handheld.js';

const WORKERS = HANDHELD ? 2 : 5;

/** Decodes baked light off the main thread, several maps at once. */
export class LightmapLoader {
  constructor() {
    this.queue = [];
    this.active = 0;
  }

  load(url, squeezed) {
    return new Promise((resolve, reject) => {
      this.queue.push({ url, squeezed, resolve, reject });
      this.next();
    });
  }

  next() {
    if (this.active >= WORKERS || !this.queue.length) return;
    this.active++;
    const { url, squeezed, resolve, reject } = this.queue.shift();
    const worker = new Worker(new URL('./lightmap.worker.js', import.meta.url), { type: 'module' });
    const finish = (settle, value) => {
      worker.terminate();
      this.active--;
      settle(value);
      this.next();
    };
    worker.onerror = (event) => finish(reject, new Error(`${url}: ${event.message}`));
    worker.onmessage = ({ data: result }) => (result.error ? finish(reject, new Error(result.error)) : finish(resolve, toTexture(result)));
    worker.postMessage({ url: new URL(url, location.href).href, squeezed });
  }
}

function toTexture({ data, width, height }) {
  const texture = new THREE.DataTexture(data, width, height, THREE.RGBFormat, THREE.UnsignedInt5999Type);
  texture.colorSpace = THREE.LinearSRGBColorSpace;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.channel = 1;
  texture.userData.baked = true;
  texture.needsUpdate = true;
  return texture;
}
