// Smaller copies for phones of what is in public/world: models with smaller pictures, and light at half the width. Usage: node pipeline/phone.mjs [name ...]
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { deflateSync } from 'node:zlib';
import sharp from 'sharp';
import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';
import { halved, planed, shared } from '../src/radiance.js';

const WORLD = join(import.meta.dirname, '../public/world'), PHONE = join(import.meta.dirname, '../public/phone');
/** What is seen as it is stays sharper than what only shapes the light. */
const COLOUR_PIXELS = 724 * 724, SURFACE_PIXELS = 512 * 512;
const JSON_CHUNK = 0x4e4f534a, BIN_CHUNK = 0x004e4942;

async function smaller(picture, most) {
  const { width, height } = await sharp(picture).metadata(), share = Math.sqrt(most / (width * height));
  if (share >= 1) return picture;
  return sharp(picture).resize(Math.round(width * share), Math.round(height * share), { fit: 'fill', kernel: 'lanczos3' }).webp({ quality: 92, smartSubsample: true, effort: 5 }).toBuffer();
}

const padded = (bytes, filler) => Buffer.concat([bytes, Buffer.alloc((4 - (bytes.length % 4)) % 4, filler)]);

async function model(name) {
  const file = readFileSync(join(WORLD, `${name}.glb`)), head = file.readUInt32LE(12), json = JSON.parse(file.subarray(20, 20 + head)), body = file.subarray(28 + head);
  const { images = [], textures = [], materials = [], bufferViews } = json;
  const sourceOf = (texture) => texture && (textures[texture.index].extensions?.EXT_texture_webp?.source ?? textures[texture.index].source);
  const seen = new Set(materials.flatMap(({ pbrMetallicRoughness, emissiveTexture }) => [pbrMetallicRoughness?.baseColorTexture, emissiveTexture].map(sourceOf)));
  const pictureAt = new Map(images.map(({ bufferView }, index) => [bufferView, index]));
  const parts = await Promise.all(bufferViews.map((view, index) => {
    if (!pictureAt.has(index) && view.buffer !== 0 && view.extensions?.EXT_meshopt_compression === undefined) return null;
    const { byteOffset = 0, byteLength } = view.extensions?.EXT_meshopt_compression ?? view, bytes = body.subarray(byteOffset, byteOffset + byteLength);
    return pictureAt.has(index) ? smaller(bytes, seen.has(pictureAt.get(index)) ? COLOUR_PIXELS : SURFACE_PIXELS) : bytes;
  }));
  let at = 0;
  const pieces = [];
  bufferViews.forEach((view, index) => {
    if (!parts[index]) return;
    const place = view.extensions?.EXT_meshopt_compression ?? view;
    Object.assign(place, { byteOffset: at, byteLength: parts[index].length });
    const piece = padded(parts[index], 0);
    pieces.push(piece);
    at += piece.length;
  });
  json.buffers[0].byteLength = at;
  for (const image of images) image.mimeType = 'image/webp';
  const text = padded(Buffer.from(JSON.stringify(json)), 0x20), lead = Buffer.alloc(20), middle = Buffer.alloc(8);
  lead.write('glTF'), lead.writeUInt32LE(2, 4), lead.writeUInt32LE(28 + text.length + at, 8), lead.writeUInt32LE(text.length, 12), lead.writeUInt32LE(JSON_CHUNK, 16);
  middle.writeUInt32LE(at), middle.writeUInt32LE(BIN_CHUNK, 4);
  writeFileSync(join(PHONE, `${name}.glb`), Buffer.concat([lead, text, middle, ...pieces]));
}

function light(name) {
  const file = readFileSync(join(WORLD, `${name}.exr`));
  writeFileSync(join(PHONE, `${name}.light`), deflateSync(planed(shared(halved(new EXRLoader().parse(file.buffer.slice(file.byteOffset, file.byteOffset + file.length))))), { level: 9 }));
}

mkdirSync(PHONE, { recursive: true });
const wanted = process.argv.slice(2), belongs = (file) => !wanted.length || wanted.includes(file.split('.')[0]);
for (const file of readdirSync(WORLD).filter(belongs)) {
  if (file.endsWith('.glb')) await model(file.slice(0, -4));
  if (file.endsWith('.exr')) light(file.slice(0, -4));
}
