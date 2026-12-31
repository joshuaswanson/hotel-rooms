/** Phones and tablets, whose browsers close a page that takes more than a gigabyte or so of memory. */
export const HANDHELD = matchMedia('(hover: none) and (pointer: coarse)').matches;

const COLOUR_PIXELS = 724 * 724;
const SURFACE_PIXELS = 512 * 512;
const PICTURE_PIXELS = 1448 * 1448;
const AT_ONCE = 3;
const plain = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

async function shrunk(bitmap, most) {
  const { width, height } = bitmap, share = Math.sqrt(most / (width * height));
  if (share >= 1) return bitmap;
  const small = await createImageBitmap(bitmap, { ...plain, resizeWidth: Math.max(1, Math.round(width * share)), resizeHeight: Math.max(1, Math.round(height * share)), resizeQuality: 'high' });
  bitmap.close();
  return small;
}

export const shrunkPicture = (bitmap) => shrunk(bitmap, PICTURE_PIXELS);

const queue = [];
let busy = 0;
async function work() {
  if (busy >= AT_ONCE || !queue.length) return;
  busy++;
  const { url, most, onLoad, onError } = queue.shift();
  try {
    onLoad(await shrunk(await createImageBitmap(await (await fetch(url)).blob(), plain), most));
  } catch (error) {
    onError?.(error);
  }
  busy--;
  work();
}

/** Unpacks pictures a few at a time and makes each one small at once. */
const loaderTo = (most) => ({
  isImageBitmapLoader: true,
  load(url, onLoad, onProgress, onError) {
    queue.push({ url, most, onLoad, onError });
    work();
  },
});
const colours = loaderTo(COLOUR_PIXELS), surfaces = loaderTo(SURFACE_PIXELS);

/** Takes over the pictures of a model. What is seen as it is stays sharper than what only shapes the light. */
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
