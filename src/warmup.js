import * as THREE from 'three';

const LAYER = 31;
const STEPS = 24;
/** Bytes of pictures the graphics card is given between two frames. */
const HANDFUL = 8e6;

const frame = () => new Promise(requestAnimationFrame);

/** Resolves once the graphics card has finished everything asked of it so far. */
export async function settled(gl) {
  const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
  gl.flush();
  do await frame();
  while (gl.getSyncParameter(fence, gl.SYNC_STATUS) !== gl.SIGNALED);
  gl.deleteSync(fence);
}

function drawables(roots) {
  const found = [];
  const visit = (node) => {
    if (!node.visible) return;
    if (node.isMesh || node.isPoints || node.isLine || node.isSprite) found.push(node);
    node.children.forEach(visit);
  };
  for (const root of roots) for (const child of root.children) visit(child);
  return found;
}

export function picturesOf(roots, extra = []) {
  const textures = new Set(extra);
  const collect = (value) => value?.isTexture && !value.isRenderTargetTexture && value.image && textures.add(value);
  for (const root of roots) root.traverse(({ material }) => {
    for (const surface of [material].flat()) {
      Object.values(surface ?? {}).forEach(collect);
      Object.values(surface?.uniforms ?? {}).forEach(({ value }) => collect(value));
    }
  });
  return textures;
}

const weightOf = ({ isCompressedTexture, mipmaps, image }) => (isCompressedTexture ? mipmaps.reduce((sum, { data }) => sum + (data?.length ?? 0), 0) : 4 * (image.width ?? 0) * (image.height ?? 0));

/** Hands over pictures a few at a time; a whole room's worth at once would hold up the page. */
export async function upload({ renderer, roots, extra, onProgress }) {
  const textures = picturesOf(roots, extra);
  let done = 0, owed = 0;
  for (const texture of textures) {
    owed += weightOf(texture);
    renderer.initTexture(texture);
    done++;
    if (owed < HANDFUL && done < textures.size) continue;
    owed = 0;
    await settled(renderer.getContext());
    onProgress(done / textures.size);
  }
  return textures;
}

/** Drops the page's copy of pictures the graphics card already holds, or a dozen rooms would not fit in memory. */
export function release(renderer, textures) {
  for (const texture of textures) {
    const { image } = texture;
    if (renderer.properties.get(texture).__version !== texture.version) continue;
    if (image instanceof ImageBitmap) {
      texture.source.data = { width: image.width, height: image.height };
      image.close();
    } else if (texture.isCompressedTexture) for (const level of texture.mipmaps) level.data = null;
    else if (texture.userData.baked) image.data = null;
  }
}

/** Builds shaders in the background. The kind of target decides which variant of each one is made. */
export async function compile({ renderer, scene, camera, target, roots }) {
  const before = renderer.getRenderTarget();
  renderer.setRenderTarget(target);
  const pending = roots.map((root) => renderer.compileAsync(root, camera, scene));
  renderer.setRenderTarget(before);
  await Promise.all(pending);
}

/**
 * A surface costs most the first time it is drawn. This draws a room bit by bit into a tiny copy of
 * `target`, whose format has to match the real one for the work to carry over.
 */
export async function warmUp({ renderer, scene, camera, target, roots, onProgress }) {
  const small = target.clone();
  small.setSize(32, 32);
  const eye = camera.clone();
  eye.layers.set(LAYER);
  const pieces = drawables(roots);
  const size = Math.ceil(pieces.length / STEPS);
  for (let k = 0; k < pieces.length; k += size) {
    const batch = pieces.slice(k, k + size);
    const shown = roots.map((root) => root.visible);
    const culled = batch.map((piece) => piece.frustumCulled);
    for (const root of roots) root.visible = true;
    for (const piece of batch) piece.layers.enable(LAYER), (piece.frustumCulled = false);
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(small);
    renderer.render(scene, eye);
    renderer.setRenderTarget(before);
    batch.forEach((piece, index) => (piece.layers.disable(LAYER), (piece.frustumCulled = culled[index])));
    roots.forEach((root, index) => (root.visible = shown[index]));
    await settled(renderer.getContext());
    onProgress(Math.min(1, (k + size) / pieces.length));
  }
  small.dispose();
}
