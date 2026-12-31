import * as THREE from 'three';
import { hangFrom } from './geometry.js';

/** As in stairwell.py, with z pointing away from the hotel. */
const DOOR = 14, HALF = 0.46, HINGE = [-HALF + 0.005, 14.1], NEAR = 14.2, EDGE = 16, TURN = 18.16, FAR = 19.4, SIDE = 1.25, SPINE = 0.06;
const STOREY = 3.3, STOREYS = 3, BODY = 0.24, STEP_UP = 0.4;
const OPEN = 1.66, REACH = 2.3, SHUTS_AFTER = 1.6;
/** The lobby's door to the stairs is beside the elevator, so down there they are met from the other side. */
const LOBBY_DOOR = 2.6;
const { clamp } = THREE.MathUtils;

const LEVELS = Array.from({ length: STOREYS }, (_, level) => level);
const poses = LEVELS.map((level) => new THREE.Matrix4().makeRotationY(level ? 0 : Math.PI).setPosition(level ? 0 : LOBBY_DOOR, -STOREY * level, 0));
const turnOf = (level) => (level ? 0 : Math.PI);

export const STAIRWELL = { box: { min: [-SIDE, 0, NEAR], max: [SIDE, (STOREYS - 1) * STOREY + 2.95, FAR] }, probe: [0.2, STOREY + 1.9, 16.4] };
/** Boxes in the building that keep people out while a fire door is shut. */
export const FIRE_DOORS = [
  { floor: 0, minX: LOBBY_DOOR - HALF, maxX: LOBBY_DOOR + HALF, minZ: -14.16, maxZ: -13.98, disabled: false },
  ...LEVELS.slice(1).map((floor) => ({ floor, minX: -HALF, maxX: HALF, minZ: 13.98, maxZ: 14.16, disabled: false })),
];

/** The inside of a doorway's frame, which no baked light reaches while its door is shut. */
function lining(storey) {
  const paint = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.14, 0.122, 0.097) }), frame = new THREE.Group(), tall = 2.1;
  for (const [from, to, inset] of [[DOOR - 0.004, DOOR + 0.05, 0.0135], [DOOR + 0.05, DOOR + 0.1, 0.0025]]) {
    const deep = to - from, middle = (from + to) / 2;
    for (const side of [-1, 1]) {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.004, tall - inset, deep), paint);
      post.position.set(side * (HALF - inset + 0.002), (tall - inset) / 2, middle);
      frame.add(post);
    }
    const head = new THREE.Mesh(new THREE.BoxGeometry(2 * (HALF - inset), 0.004, deep), paint);
    head.position.set(0, tall - inset + 0.002, middle);
    frame.add(head);
  }
  frame.position.y = storey * STOREY;
  return frame;
}

/** One leaf on each side of a doorway, turning as one. */
class FireDoor {
  constructor(level, box) {
    Object.assign(this, { level, box, pivots: [], open: 0, speed: 0, wanted: 0, idle: 0 });
  }

  get openness() {
    return this.open;
  }

  shut() {
    Object.assign(this, { open: 0, speed: 0, wanted: 0 });
    this.place();
  }

  place() {
    for (const pivot of this.pivots) pivot.rotation.y = -OPEN * this.open;
  }

  update(delta, near, inTheWay, onShut) {
    this.idle = this.wanted && !near ? this.idle + delta : 0;
    if (this.idle > SHUTS_AFTER) this.wanted = 0;
    if (this.open === this.wanted && this.speed === 0) return;
    const goal = !this.wanted && inTheWay && this.open > 0.25 ? this.open : this.wanted;
    const [stiffness, damping] = this.wanted ? [8, 5] : [3.6, 4.2];
    this.speed += ((goal - this.open) * stiffness - this.speed * damping) * delta;
    this.open = clamp(this.open + this.speed * delta, 0, 1);
    if (this.wanted ? this.open > 0.996 : this.open < 0.012) {
      if (!this.wanted) onShut();
      Object.assign(this, { open: this.wanted, speed: 0 });
    }
    this.place();
  }
}

/**
 * The hotel has one floor standing at a time, always at the same height, so the stairs are what moves:
 * while every fire door is shut they slide up or down, with whoever is on them, to meet the next floor.
 * `reach(level)` puts that floor in place.
 */
export class Stairwell {
  constructor({ building, audio, reach, player }) {
    Object.assign(this, { building, audio, reach, player, level: 0, footing: 0, inside: false, root: null });
    this.doors = LEVELS.map((level) => new FireDoor(level, FIRE_DOORS[level]));
    this.group = new THREE.Group();
    this.group.visible = false;
    building.add(this.group);
    this.ray = new THREE.Raycaster();
    this.local = new THREE.Vector3();
    this.inverse = new THREE.Matrix4();
    this.pose(0);
  }

  pose(level) {
    this.level = level;
    poses[level].decompose(this.group.position, this.group.quaternion, this.group.scale);
    this.group.updateMatrixWorld(true);
  }

  furnish(root) {
    this.root = root;
    this.group.add(root, ...this.doors.map((_, storey) => lining(storey)));
    this.group.updateWorldMatrix(true, true);
    this.doors.forEach((door, storey) => door.pivots.push(this.hang(root.getObjectByName(`door_stair_${storey}`), storey * STOREY, this.group)));
  }

  /** A floor's own side of the door, hung on the hinge that the stairs' side turns on. */
  serve(level, root) {
    root.updateWorldMatrix(true, true);
    const [x, z] = HINGE, hinge = new THREE.Vector3(x, STOREY * level, z).applyMatrix4(poses[level]);
    this.doors[level].pivots.push(hangFrom(root.getObjectByName('door_fire'), this.building.localToWorld(hinge)));
  }

  hang(leaf, height) {
    return hangFrom(leaf, this.group.localToWorld(new THREE.Vector3(HINGE[0], height, HINGE[1])));
  }

  /** Where something in the world is on the stairs. */
  find(position) {
    return this.group.worldToLocal(this.local.set(position.x, 0, position.z));
  }

  get storey() {
    return Math.round(this.footing / STOREY);
  }

  get door() {
    return this.inside ? this.doors[this.storey] : this.doors[this.level];
  }

  get openness() {
    return this.doors[this.level].open;
  }

  aimed(camera) {
    if (this.inside && Math.abs(this.footing - this.storey * STOREY) > 0.3) return null;
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    const { door } = this, { ray } = this.ray, floor = door.level * STOREY;
    ray.applyMatrix4(this.inverse.copy(this.group.matrixWorld).invert());
    const leaf = door.open > 0.3 ? [[-HALF - 0.16, NEAR - 0.1], [-HALF + 0.08, HINGE[1] + 0.92]] : [[-HALF, DOOR - 0.02], [HALF, NEAR - 0.05]];
    const box = new THREE.Box3(new THREE.Vector3(leaf[0][0], floor, leaf[0][1]), new THREE.Vector3(leaf[1][0], floor + 2.1, leaf[1][1]));
    const point = ray.intersectBox(box, new THREE.Vector3());
    return point && point.distanceTo(ray.origin) < REACH ? { use: () => this.use(door) } : null;
  }

  async use(door) {
    if (this.busy) return;
    if (door.wanted) return void (door.wanted = 0);
    this.audio.crashBar();
    if (!this.root || door.level !== this.level) {
      this.busy = true;
      try {
        await this.reach(door.level);
        this.meet(door.level);
      } catch (error) {
        console.error(error);
        return;
      } finally {
        this.busy = false;
      }
    }
    door.wanted = 1;
    door.idle = 0;
  }

  /** Brings the stairs to a floor, carrying along anyone who is on them. */
  meet(level) {
    if (level === this.level) return;
    for (const door of this.doors) door.shut();
    const { player } = this, former = this.level, on = this.find(player.position).clone();
    this.pose(level);
    if (!this.inside) return;
    const half = turnOf(level) - turnOf(former), spot = this.group.localToWorld(on);
    player.position.set(spot.x, 0, spot.z);
    player.height += STOREY * (former - level);
    player.yaw += half;
    player.look.x += half;
    if (half) player.velocity.negate();
  }

  ground() {
    const { x, z } = this.find(this.player.position), climb = (z - EDGE) / (TURN - EDGE), floors = [];
    for (let storey = 0; storey < STOREYS; storey++) {
      const base = storey * STOREY;
      if (z < EDGE) floors.push(base);
      if (storey === STOREYS - 1) break;
      if (z > TURN) floors.push(base + STOREY / 2);
      else if (z >= EDGE) floors.push(base + (STOREY / 2) * (x > 0 ? climb : 2 - climb));
    }
    const within = floors.filter((height) => height < this.footing + STEP_UP);
    this.footing = within.length ? Math.max(...within) : Math.min(...floors);
    return this.footing - this.level * STOREY;
  }

  confine(position) {
    const spot = this.find(position), room = SIDE - BODY;
    if (spot.z < NEAR + 0.12) return;
    spot.x = clamp(spot.x, -room, room);
    spot.z = Math.min(spot.z, FAR - BODY);
    if (spot.z > EDGE && spot.z < TURN) spot.x = Math.max(Math.abs(spot.x), SPINE + BODY) * (spot.x < 0 ? -1 : 1);
    else if (Math.abs(spot.x) < SPINE + BODY) {
      if (spot.z > EDGE - BODY && spot.z <= EDGE) spot.z = EDGE - BODY;
      if (spot.z < TURN + BODY && spot.z >= TURN) spot.z = TURN + BODY;
    }
    const top = this.footing > (STOREYS - 1) * STOREY - 0.05 && spot.x > 0, bottom = this.footing < 0.05 && spot.x < 0;
    if ((top || bottom) && spot.z < TURN) spot.z = Math.min(spot.z, EDGE - BODY);
    const door = this.doors[this.storey];
    if (door.open > 0.45 && spot.z < HINGE[1] + 0.92 && spot.z > NEAR && spot.x < -HALF + 0.2) spot.x = spot.x > -HALF - 0.08 ? -HALF + 0.2 : Math.min(spot.x, -HALF - 0.35);
    this.group.localToWorld(spot.setY(0));
    position.x = spot.x;
    position.z = spot.z;
  }

  update(delta, player) {
    const { x, z } = this.find(player.position);
    this.inside = Boolean(this.root) && z > DOOR + 0.06 && z < FAR && Math.abs(x) < SIDE;
    if (!this.inside) this.footing = this.level * STOREY;
    for (const door of this.doors) {
      const here = !this.inside || this.storey === door.level;
      const away = here ? Math.hypot(x, z - HINGE[1]) : Infinity;
      door.update(delta, away < 1.5, away < 0.75, () => this.audio.slam());
    }
    for (const { box, level, open } of this.doors) box.disabled = level !== this.level || open > 0.45;
    this.group.visible = this.inside || this.openness > 0;
  }
}
