import { sharedScenes, unshare } from './depot.js';

const isOpaque = (value) => value instanceof Node || value instanceof AudioNode || value instanceof BaseAudioContext || ArrayBuffer.isView(value) || value instanceof ArrayBuffer || value instanceof Promise;

/** Everything on the graphics card that can be reached from `roots`. */
function holdings(roots, bounds = []) {
  const seen = new Set(bounds), found = new Set(), queue = [...roots];
  while (queue.length) {
    const value = queue.pop();
    if (value === null || typeof value !== 'object' || seen.has(value) || isOpaque(value)) continue;
    seen.add(value);
    if (value.isTexture) {
      found.add(value.renderTarget ?? value);
      continue;
    }
    if (typeof value.dispose === 'function') found.add(value);
    if (value instanceof Map || value instanceof Set || Array.isArray(value)) queue.push(...value.values());
    else for (const [key, part] of Object.entries(value)) if (key !== 'parent') queue.push(part);
  }
  return found;
}

/** Takes a room out of the building and gives back its share of the graphics card. Models that `others` borrow too stay. */
export function vacate(room, others, bounds) {
  const wanted = new Set(others.flatMap(({ files }) => Object.values(files)));
  const lent = [];
  for (const [name, model] of sharedScenes()) {
    if (wanted.has(model)) lent.push(model);
    else unshare(name);
  }
  const kept = holdings(lent, bounds);
  room.root.removeFromParent(), room.world.group.removeFromParent();
  for (const thing of holdings([room.root, room.world, room.interiors, room.screens, room.files], bounds)) if (!kept.has(thing)) thing.dispose();
}
