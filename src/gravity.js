import * as THREE from 'three';
import { hangFrom } from './geometry.js';
import { ROOMS } from './layout.js';

const REACH = 2.6, THROW = 0.62;
const { min, doorZ } = ROOMS.space, at = ([u, v, up]) => new THREE.Vector3(min[0] + u, up, doorZ - v);

/** The lever on the flight deck that gives the room its weight and takes it away. */
export class GravityLever {
  constructor({ cabin, facts, sounds, onThrow }) {
    Object.assign(this, { sounds, onThrow, on: true, angle: THROW, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
    this.lever = hangFrom(cabin.getObjectByName('gravity_lever'), at(facts.pivot));
    const grip = at(facts.grip), around = new THREE.Vector3(0.29, 0.17, 0.2);
    this.where = new THREE.Box3(grip.clone().sub(around), grip.clone().add(around));
    this.lever.rotation.x = THROW;
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  use() {
    this.on = !this.on;
    this.sounds.gravity(this.on);
    this.onThrow(this.on);
  }

  update(delta) {
    this.angle += ((this.on ? THROW : -THROW) - this.angle) * (1 - Math.exp(-delta * 11));
    this.lever.rotation.x = this.angle;
  }

  block() {}

  close() {}
}
