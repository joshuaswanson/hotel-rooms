import * as THREE from 'three';

const REACH = 2.3;
/** A leaf that can be aimed at wherever it has swung to is reached from a little further off. */
const ARM = 3.9;
const DOORWAY = 0.5;
const PASSABLE = 0.45;

/** The box round a hanging leaf, in its hinge's own frame. */
function extentOf(leaf) {
  leaf.updateWorldMatrix(true, true);
  const box = new THREE.Box3(), inverse = leaf.matrixWorld.clone().invert();
  leaf.traverse((mesh) => {
    if (!mesh.isMesh) return;
    mesh.geometry.computeBoundingBox();
    box.union(mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld.clone().premultiply(inverse)));
  });
  return box.expandByScalar(0.015);
}

/** A pair of doors inside a room, worked by hand like the hotel's own. `move(open)` puts the leaves where they belong. They are aimed at by the boxes `targets(open)` gives, or by the `leaf` itself, unless something `hides` it. A heavy one keeps a slower `pace`. */
export class Partition {
  constructor({ move, plane, shut, ajar, targets, leaf = null, hides = () => false, half, doorway = DOORWAY, pace = 1, onMove, onShut }) {
    Object.assign(this, { move, plane, targets, leaf, hides, half, doorway, pace, onMove, onShut, openness: 1, speed: 0, wanted: 0, last: null });
    this.shut = shut.map((box) => ({ ...box, disabled: true }));
    this.ajar = ajar.map((box) => ({ ...box, disabled: true }));
    this.colliders = [...this.shut, ...this.ajar];
    this.ray = new THREE.Raycaster();
    this.hit = new THREE.Vector3();
    if (leaf) this.extent = extentOf(leaf);
    move(1);
  }

  close() {
    Object.assign(this, { openness: 0, speed: 0, wanted: 0 });
    this.move(0);
  }

  use() {
    this.wanted = this.wanted ? 0 : 1;
    this.onMove(this.wanted);
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    if (this.leaf) return this.overLeaf(camera.position) ? this : null;
    const within = this.targets(this.openness).some((box) => this.ray.ray.intersectBox(box, this.hit) && this.hit.distanceTo(camera.position) < REACH);
    return within ? this : null;
  }

  overLeaf(eye) {
    const { ray } = this.ray, local = ray.clone().applyMatrix4(this.leaf.matrixWorld.clone().invert());
    if (!local.intersectBox(this.extent, this.hit)) return false;
    const spot = this.leaf.localToWorld(this.hit);
    return spot.distanceTo(eye) < ARM && !this.hides(eye, spot);
  }

  block(present) {
    for (const box of this.shut) box.disabled = !present || this.openness > PASSABLE;
    for (const box of this.ajar) box.disabled = !present || this.openness <= PASSABLE;
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : this.pace * THREE.MathUtils.clamp(time - this.last, 0, 0.05);
    this.last = time;
    const [out, across] = this.plane(eye);
    const goal = !this.wanted && this.openness > 0.2 && Math.abs(out) < this.doorway && Math.abs(across) < this.half ? this.openness : this.wanted;
    if (goal === this.openness && this.speed === 0) return;
    this.speed += ((goal - this.openness) * 7 - this.speed * 4.8) * delta;
    this.openness = THREE.MathUtils.clamp(this.openness + this.speed * delta, 0, 1);
    if (Math.abs(this.openness - this.wanted) < 0.004 && Math.abs(this.speed) < 0.05) {
      this.openness = this.wanted;
      this.speed = 0;
      if (!this.wanted) this.onShut();
    }
    this.move(this.openness);
  }
}
