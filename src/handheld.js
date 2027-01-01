import * as THREE from 'three';
import { Packer } from './astc.js';

/** Phones and tablets, whose browsers close a page that takes more than a gigabyte or so of memory. */
export const HANDHELD = matchMedia('(hover: none) and (pointer: coarse)').matches;

const PICTURE_PIXELS = 1448 * 1448;
const AT_ONCE = 4;
const plain = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

async function shrunk(bitmap) {
  const { width, height } = bitmap, share = Math.sqrt(PICTURE_PIXELS / (width * height));
  if (share >= 1) return bitmap;
  const small = await createImageBitmap(bitmap, { ...plain, resizeWidth: Math.max(1, Math.round(width * share)), resizeHeight: Math.max(1, Math.round(height * share)), resizeQuality: 'high' });
  bitmap.close();
  return small;
}

let packer = null;
/** The picture as a texture that stays packed on the graphics card, if the card can read it so. */
async function packed(bitmap, colour) {
  packer ??= new Packer();
  if (!packer.able) return Object.assign(new THREE.Texture(bitmap), { needsUpdate: true });
  const { width, height } = bitmap, levels = await packer.pack(bitmap, colour);
  bitmap.close();
  return Object.assign(new THREE.CompressedTexture(levels, width, height, THREE.RGBA_ASTC_4x4_Format), { minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
}

/** Pictures that hold numbers rather than colours are left exactly as they are. */
export async function slimPicture(bitmap, colour) {
  const small = await shrunk(bitmap);
  return colour ? packed(small, true) : new THREE.Texture(small);
}

const queue = [];
let busy = 0;
async function work() {
  if (busy >= AT_ONCE || !queue.length) return;
  busy++;
  const { url, colour, onLoad, onError } = queue.shift();
  try {
    onLoad(await packed(await createImageBitmap(await (await fetch(url)).blob(), plain), colour));
  } catch (error) {
    onError?.(error);
  }
  busy--;
  work();
}

/** Unpacks pictures a few at a time and packs each one at once. */
const loaderOf = (colour) => ({
  load(url, onLoad, onProgress, onError) {
    queue.push({ url, colour, onLoad, onError });
    work();
  },
});
const colours = loaderOf(true), surfaces = loaderOf(false);

/** Takes over the pictures of a model. */
export function slimPictures(parser) {
  const { textures, materials = [] } = parser.json;
  const seen = new Set(materials.flatMap(({ pbrMetallicRoughness, emissiveTexture }) => [pbrMetallicRoughness?.baseColorTexture?.index, emissiveTexture?.index]));
  return {
    name: 'EXT_texture_webp',
    loadTexture(index) {
      const { source, extensions } = textures[index];
      return parser.loadTextureImage(index, extensions?.EXT_texture_webp?.source ?? source, seen.has(index) ? colours : surfaces);
    },
  };
}
