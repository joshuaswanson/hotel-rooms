import * as THREE from 'three';
import { FLOORS, ROOMS, WALL_BACK, doorsOf } from './layout.js';

const EDGES = [[0, -0.46], [2.11, -0.46], [2.11, 0.46], [0, 0.46]];

/** Keeps the hotel to what can be seen through the open doorway, for rooms whose windows look past where it stands. */
export class Threshold {
  constructor(corridor, interior) {
    this.interior = interior;
    this.planes = EDGES.map(() => new THREE.Plane(new THREE.Vector3(), 1));
    this.doors = new Map();
    const doorOf = (node) => node && (node.name.startsWith('door_') ? node : doorOf(node.parent));
    this.strays = [];
    corridor.traverse((node) => {
      if (!node.isMesh) return;
      const door = doorOf(node);
      if (door) node.material = this.apart(door, node.material);
      else node.material.isShaderMaterial ? this.strays.push(node) : (node.material.clippingPlanes = this.planes);
    });
  }

  /** A door has paint of its own, so that it can be cut off by the doorway of another. */
  apart(door, source) {
    if (!this.doors.has(door)) this.doors.set(door, { room: FLOORS.flatMap(doorsOf).find(({ number }) => door.name.startsWith(`door_${number}`))?.room, planes: EDGES.map(() => new THREE.Plane(new THREE.Vector3(), 1)), paints: new Map() });
    const { planes, paints } = this.doors.get(door);
    if (!paints.has(source)) paints.set(source, this.interior.twin(source, Object.assign(source.clone(), { defines: { ...source.defines }, onBeforeCompile: source.onBeforeCompile, customProgramCacheKey: source.customProgramCacheKey, clippingPlanes: planes })));
    return paints.get(source);
  }

  frame(eye, room) {
    const { doorZ, side } = ROOMS[room] ?? {};
    for (const node of this.strays) node.visible = !room;
    const wall = side * WALL_BACK, centre = new THREE.Vector3(wall, 1, doorZ);
    const corners = EDGES.map(([y, z]) => new THREE.Vector3(wall - side * 0.03, y, doorZ + z));
    this.planes.forEach((plane, k) => {
      if (!room) return plane.set(new THREE.Vector3(), 1);
      plane.setFromCoplanarPoints(eye, corners[k], corners[(k + 1) % 4]);
      if (plane.distanceToPoint(centre) < 0) plane.negate();
    });
    for (const door of this.doors.values()) door.planes.forEach((plane, k) => door.room === room ? plane.set(new THREE.Vector3(), 1) : plane.copy(this.planes[k]));
  }
}

/** For a room that reaches round behind the hotel's own wall: hides whatever of it lies where the hotel is seen instead. */
export class Doorway {
  constructor(room, parts, leaf) {
    const { side, doorZ } = ROOMS[room], x = side * WALL_BACK, spared = new Set();
    Object.assign(this, { x, side, corners: EDGES.map(([y, z]) => new THREE.Vector3(x, y, doorZ + z)), centre: new THREE.Vector3(x, 1, doorZ) });
    this.planes = [...EDGES, null].map(() => new THREE.Plane(new THREE.Vector3(), 1));
    leaf.traverse((node) => node.isMesh && spared.add(node.material));
    for (const part of parts) part.traverse((node) => node.isMesh && !spared.has(node.material) && Object.assign(node.material, { clippingPlanes: this.planes, clipIntersection: true }));
  }

  /** `within` the room, only what stands in the open doorway is hidden; from the hotel, everything on the hotel's side. */
  frame(eye, within, hidden) {
    this.planes.forEach((plane, k) => {
      if (!hidden) return plane.set(new THREE.Vector3(), 1);
      plane.set(new THREE.Vector3(this.side, 0, 0), -Math.abs(this.x));
      if (!within || k === EDGES.length) return;
      plane.setFromCoplanarPoints(eye, this.corners[k], this.corners[(k + 1) % 4]);
      if (plane.distanceToPoint(this.centre) > 0) plane.negate();
    });
  }
}
