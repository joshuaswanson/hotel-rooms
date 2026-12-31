/** Parts what stands far off from the rest of a model, so that neither is stored more coarsely than it needs to be: node pipeline/part_far.mjs in.glb out.glb metres */
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { compactPrimitive, prune } from '@gltf-transform/functions';

const [from, to, metres] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), document = await io.read(from);

for (const node of document.getRoot().listNodes()) {
  const mesh = node.getMesh(), world = node.getWorldMatrix(), far = document.createMesh(`${mesh?.getName()}_far`);
  for (const primitive of mesh?.listPrimitives() ?? []) {
    const places = primitive.getAttribute('POSITION'), indices = primitive.getIndices(), heaps = [[], []], spot = [0, 0, 0];
    for (let k = 0; k < indices.getCount(); k += 3) {
      const [x, y, z] = places.getElement(indices.getScalar(k), spot);
      const across = world[0] * x + world[4] * y + world[8] * z + world[12], along = world[2] * x + world[6] * y + world[10] * z + world[14];
      heaps[Math.hypot(across, along) > metres ? 1 : 0].push(indices.getScalar(k), indices.getScalar(k + 1), indices.getScalar(k + 2));
    }
    if (!heaps[0].length || !heaps[1].length) continue;
    const list = (heap) => document.createAccessor().setType('SCALAR').setArray(new Uint32Array(heap)).setBuffer(indices.getBuffer());
    const away = primitive.clone().setIndices(list(heaps[1]));
    primitive.setIndices(list(heaps[0]));
    far.addPrimitive(away);
    for (const part of [primitive, away]) compactPrimitive(part);
  }
  if (far.listPrimitives().length) node.addChild(document.createNode(`${node.getName()}_far`).setMesh(far));
  else far.dispose();
}
await document.transform(prune({ keepAttributes: true, keepLeaves: true }));
await io.write(to, document);
