import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HANDHELD, slimPicture, slimPictures } from './handheld.js';
import { ROOMS } from './layout.js';
import { LightmapLoader } from './lightmap.js';
import { addressOf } from './whereabouts.js';

/** Phones have their own smaller copies, made by pipeline/phone.mjs. */
const SHELF = HANDHELD ? 'phone' : 'world';
const gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
if (HANDHELD) gltf.register(slimPictures);
const lightmaps = new LightmapLoader();
const pictures = (imageOrientation) => new THREE.ImageBitmapLoader().setOptions({ imageOrientation, premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
const turned = pictures('flipY'), upright = pictures('from-image');
const shared = new Map(), scenes = new Map();

async function fetched(path) {
  const response = await fetch(addressOf(path));
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

/** A server that squeezes a file in transit gives its squeezed size as the total. */
const fetchModel = (name, report) =>
  gltf.loadAsync(addressOf(`/${SHELF}/${name}.glb`), ({ loaded, total }) => total && report(Math.min(1, loaded / total)));

/** A phone has no room to unpack several models at once. */
let turn = Promise.resolve();
const download = (name, report) => {
  if (!HANDHELD) return fetchModel(name, report);
  const mine = turn.then(() => fetchModel(name, report));
  turn = mine.catch(() => {});
  return mine;
};

/** Each kind of file is a function that starts its download and may report how far along it is. */
export const model = (name) => (report) =>
  download(name, report).then(({ scene }) => scene);

/** A model that moves: its scene together with its animations. */
export const rig = (name) => (report) =>
  download(name, report).then(({ scene, animations }) => ({ scene, animations }));

/** For models that more than one room borrows from. */
export const sharedModel = (name) => (report) => {
  if (!shared.has(name)) shared.set(name, model(name)(report).then((scene) => (scenes.set(name, scene), scene)).catch((error) => (shared.delete(name), Promise.reject(error))));
  return shared.get(name);
};

export const sharedScenes = () => [...scenes];
export const unshare = (name) => (shared.delete(name), scenes.delete(name));

export const lightmap = (name) => () => lightmaps.load(addressOf(HANDHELD ? `/phone/${name}.light` : `/world/${name}.exr`), HANDHELD);
export const json = (path) => () => fetched(path);

export const binary = (path) => async () => {
  const response = await fetch(addressOf(path));
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.arrayBuffer();
};

/** Recordings from one folder, by name. */
export const recordings = (folder, names) => async () => Object.fromEntries(await Promise.all(names.map(async (name) => [name, await binary(`/${folder}/${name}.mp3`)()])));

export const image = (path, { srgb = false, repeat = false, topFirst = false } = {}) => async () => {
  const picture = await (topFirst ? upright : turned).loadAsync(addressOf(path));
  const texture = HANDHELD ? await slimPicture(picture, srgb) : new THREE.Texture(picture);
  texture.flipY = false;
  texture.needsUpdate = true;
  if (srgb) texture.colorSpace = THREE.SRGBColorSpace;
  if (repeat) texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = 8;
  return texture;
};

export const colliders = (name, room = null) => async () => {
  const shift = ROOMS[room]?.shift ?? 0;
  const boxes = await fetched(`/world/${name}.colliders.json`);
  return boxes.map(([x0, y0, x1, y1, level = null]) => ({ room, level, minX: x0, maxX: x1, minZ: shift - y1, maxZ: shift - y0 }));
};

/** Fetches everything on a list at once and returns it under the same names. */
export async function gather(list, onProgress) {
  const names = Object.keys(list);
  const done = new Map(names.map((name) => [name, 0]));
  let failed = false;
  const report = (name, share) => {
    if (failed) return;
    done.set(name, share);
    onProgress([...done.values()].reduce((sum, value) => sum + value, 0) / names.length);
  };
  const values = await Promise.all(names.map(async (name) => {
    const value = await list[name]((share) => report(name, share));
    report(name, 1);
    return value;
  })).catch((error) => {
    failed = true;
    throw error;
  });
  return Object.fromEntries(names.map((name, index) => [name, values[index]]));
}
