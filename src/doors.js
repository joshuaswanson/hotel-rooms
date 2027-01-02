import * as THREE from 'three';
import { hangFrom } from './geometry.js';
import { DOOR_WIDTH, ROOMS, STILL, WALL_BACK, settled } from './layout.js';

const OPEN_ANGLE = 1.68;
const REACH = 2.3;
const CLOSE_DISTANCE = 3.2;
const CLOSE_DELAY = 5;

const hang = (leaf, spec) => hangFrom(leaf, new THREE.Vector3(spec.side * WALL_BACK, 0, spec.z + spec.side * 0.455));

function innerLeaf(room) {
  let leaf = null;
  room.traverse((node) => (leaf ??= /^door_\d+_inner/.test(node.name) ? node : null));
  return leaf;
}

function lockLight(node) {
  let light = null;
  node.traverse((part) => (light ??= part.isMesh && part.material.name.startsWith('led_') ? part : null));
  return light;
}

const RED = new THREE.Color(1, 0.03, 0.02);
const GREEN = new THREE.Color(0.05, 1, 0.25);

const HANDLE = { across: 1.286, aside: 0.385, high: 0.985, pressed: 0.72, tried: 0.26 };

class Door {
  constructor(spec, { leaves, led, handle, audio }) {
    Object.assign(this, spec, { spec, leaves, led, handle, audio, held: 0, grip: 0, angle: 0, speed: 0, target: 0, idle: 0, shake: 0, blink: 0 });
    this.collider = { disabled: false };
    this.settle(STILL);
    led.material = Object.assign(led.material.clone(), { clippingPlanes: led.material.clippingPlanes });
    this.ledPower = led.material.emissiveIntensity;
    this.light();
  }

  settle(stance) {
    this.side = stance.turned ? -this.spec.side : this.spec.side;
    this.z = settled(stance, { x: 0, z: this.spec.z }).z;
    const x0 = this.side * 1.24, x1 = this.side * WALL_BACK;
    Object.assign(this.collider, { minX: Math.min(x0, x1), maxX: Math.max(x0, x1), minZ: this.z - 0.5, maxZ: this.z + 0.5 });
    this.box = new THREE.Box3(
      new THREE.Vector3(this.collider.minX, 0, this.z - DOOR_WIDTH / 2),
      new THREE.Vector3(this.collider.maxX, 2.1, this.z + DOOR_WIDTH / 2),
    );
    this.where = new THREE.Vector3(x1, 1.1, this.z);
  }

  /** The lock shows green only while the room behind it is ready to walk into. */
  light() {
    const refusing = this.blink > 0;
    this.led.material.emissive.copy(this.prepared && !refusing ? GREEN : RED);
    this.led.material.emissiveIntensity = this.ledPower * (!refusing ? 1 : Math.sin(this.blink * 28) > 0 ? 4 : 0);
  }

  /** Somebody has hold of the handle: it goes down and springs back. */
  press(delta) {
    this.held = Math.max(0, this.held - delta);
    const wanted = !this.held ? 0 : this.blink > 0 ? HANDLE.tried * Math.abs(Math.sin(this.blink * 11)) : HANDLE.pressed;
    this.grip += (wanted - this.grip) * (1 - Math.exp(-delta * (wanted > this.grip ? 17 : 11)));
    this.handle.rotation.x = this.spec.side * this.grip;
  }

  get openness() {
    return this.angle / OPEN_ANGLE;
  }

  use() {
    if (!this.room) {
      this.refuse();
      return;
    }
    this.onUse();
    if (this.preparing) return;
    if (this.target) {
      this.target = 0;
      return;
    }
    this.audio.unlock(this.where);
    if (this.prepared) this.open();
    else this.prepareAndOpen();
  }

  async prepareAndOpen() {
    this.preparing = true;
    try {
      await this.furnish();
      if (this.wanted()) this.open();
    } catch (error) {
      console.error(error);
      this.refuse();
    } finally {
      this.preparing = false;
    }
  }

  async furnish() {
    const leaf = innerLeaf(await this.prepare(this.room));
    if (!leaf) throw new Error(`Door ${this.number} is missing a leaf`);
    const { side, doorZ } = ROOMS[this.room];
    this.leaves.push(hang(leaf, { side, z: doorZ }));
    this.prepared = true;
    this.light();
  }

  /** Without the room behind it, until somebody wants in again. */
  strip() {
    this.leaves.length = 1;
    this.prepared = false;
    this.light();
  }

  refuse() {
    this.blink = this.held = 0.9;
    this.audio.locked(this.where);
  }

  open() {
    this.target = OPEN_ANGLE;
    this.held = 0.55;
    this.idle = 0;
    this.onOpen();
  }

  update(delta, player) {
    if (this.blink > 0) {
      this.blink = Math.max(0, this.blink - delta);
      this.light();
    }
    this.press(delta);
    if (!this.room) return;
    const away = Math.hypot(player.x - this.where.x, player.z - this.z);
    this.idle = this.target && away > CLOSE_DISTANCE ? this.idle + delta : 0;
    if (this.idle > CLOSE_DELAY) this.target = 0;

    const doorway = away < 0.75;
    const goal = this.target === 0 && doorway && this.angle > 0.3 ? this.angle : this.target;
    if (goal && this.angle === 0) {
      if (this.crowded()) return;
      this.onUnlatch();
    }
    const wasOpen = this.angle > 0.004;
    const [stiffness, damping] = this.target ? [7, 4.6] : this.hurried ? [60, 13] : [5, 4.6];
    this.speed += ((goal - this.angle) * stiffness - this.speed * damping) * delta;
    this.angle = THREE.MathUtils.clamp(this.angle + this.speed * delta, 0, OPEN_ANGLE + 0.02);
    if (this.target === 0 && this.angle < 0.02 && wasOpen) {
      this.angle = 0;
      this.speed = 0;
      this.audio.latch(this.where);
    }
    this.collider.disabled = this.openness > 0.45;
    for (const leaf of this.leaves) leaf.rotation.y = -this.angle;
  }
}

export class Doors {
  /** `onUnlatch` is told of a door just before it moves, while all the others are shut. */
  constructor({ corridor, audio, prepare, onUnlatch, specs }) {
    this.ray = new THREE.Raycaster();
    this.hit = new THREE.Vector3();
    this.list = specs.map((spec) => {
      const leaves = spec.room ? [corridor.getObjectByName(`door_${spec.number}`)] : [];
      const led = lockLight(leaves[0] ?? corridor.getObjectByName(`led_${spec.number}`));
      const lever = corridor.getObjectByName(`lever_${spec.number}`), { side, z } = spec;
      const pivots = leaves.map((leaf) => hang(leaf, spec));
      const handle = hangFrom(lever, new THREE.Vector3(side * HANDLE.across, HANDLE.high, z - side * HANDLE.aside));
      return new Door(spec, { leaves: pivots, led, handle, audio });
    });
    for (const door of this.list) {
      door.prepare = prepare;
      door.onUse = () => (this.latest = door);
      door.onUnlatch = () => onUnlatch(door);
      door.wanted = () => this.latest === door;
      door.onOpen = () => this.closeOthers(door);
      door.crowded = () => this.list.some((other) => other !== door && other.angle > 0);
    }
  }

  /** Every world has a sky of its own, so only one may be on show. */
  closeOthers(opened) {
    for (const door of this.list) {
      door.hurried = door !== opened;
      if (door !== opened) door.target = 0;
    }
  }

  shut() {
    this.latest = null;
    for (const door of this.list) {
      Object.assign(door, { target: 0, angle: 0, speed: 0 });
      for (const leaf of door.leaves) leaf.rotation.y = 0;
    }
  }

  settle(stance) {
    for (const door of this.list) door.settle(stance);
  }

  byRoom(room) {
    return this.list.find((door) => door.room === room);
  }

  /** From inside a room only its own door is within reach: the others are behind walls. */
  aimed(camera, place) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    let best = null;
    for (const door of this.list) {
      if (place !== 'corridor' && door.room !== place) continue;
      if (door.openness > 0.3) {
        const swung = door.where.clone().add(new THREE.Vector3(door.side * DOOR_WIDTH * 0.5, 0, door.side * DOOR_WIDTH * 0.5));
        const box = new THREE.Box3().setFromCenterAndSize(swung, new THREE.Vector3(DOOR_WIDTH, 2.1, 0.14));
        const point = this.ray.ray.intersectBox(box, this.hit);
        if (point && point.distanceTo(camera.position) < REACH) best = door;
        continue;
      }
      const point = this.ray.ray.intersectBox(door.box, this.hit);
      if (point && point.distanceTo(camera.position) < REACH) best = door;
    }
    return best;
  }

  update(delta, player) {
    for (const door of this.list) door.update(delta, player);
  }
}
