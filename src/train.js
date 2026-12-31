import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { hangFrom } from './geometry.js';
import { steam } from './kitchen.js';
import { Partition } from './partition.js';
import { SPEED } from './line.js';
import { TRACK_Z, Valley, outside } from './valley.js';
import { TRAIN, WALL_BACK } from './layout.js';

const START = 235;
const JOINT = 12.6;
const HORN = 190;
const { clamp, smoothstep } = THREE.MathUtils;
const CUP = new THREE.Vector3(WALL_BACK + 2.27, 0.765, TRAIN.doorZ + 0.86);
const DOOR = { from: 1.172, to: 1.912, across: 0.865, tall: 2, travel: 0.67 };
const VAPOUR = new THREE.Color(0.3, 0.25, 0.2);

/** The oval glass over the washstand. */
function lookingGlass() {
  const [wide, tall, round] = [0.225, 0.335, 0.216];
  const outline = new THREE.Shape();
  for (const [x, y, from] of [[wide - round, tall - round, 0], [round - wide, tall - round, 0.5], [round - wide, round - tall, 1], [wide - round, round - tall, 1.5]]) outline.absarc(x, y, round, from * Math.PI, (from + 0.5) * Math.PI);
  const mirror = new Reflector(new THREE.ShapeGeometry(outline, 24), { textureWidth: 768, textureHeight: 1024, multisample: 4, clipBias: 0.001, color: 0xe4e8e6 });
  mirror.material.fragmentShader = /* glsl */ `
    uniform vec3 color; uniform sampler2D tDiffuse; varying vec4 vUv;
    void main() { gl_FragColor = vec4(texture2DProj(tDiffuse, vUv).rgb * color, 1.0); }`;
  mirror.position.set(WALL_BACK + 0.42, 1.46, TRAIN.doorZ + 1.2575);
  mirror.rotation.y = Math.PI;
  return mirror;
}

/** The cabin's door to the hallway, which slides away inside the wall. */
function cabinDoor(carriage, sounds) {
  const { from, to, across, tall, travel } = DOOR, middle = (from + to) / 2;
  const at = (u, v, z) => new THREE.Vector3(WALL_BACK + u, z, TRAIN.doorZ - v);
  const leaf = hangFrom(carriage.getObjectByName('door_sleeper'), at(middle, across, 0));
  const box = (u0, u1) => new THREE.Box3().setFromPoints([at(u0, across - 0.05, 0), at(u1, across + 0.05, tall)]);
  const { min, max } = box(from, to);
  return new Partition({
    half: (to - from) / 2 + 0.1,
    plane: (eye) => [TRAIN.doorZ - eye.z - across, eye.x - WALL_BACK - middle],
    move: (open) => leaf.position.copy(leaf.parent.worldToLocal(at(middle + travel * open, across, 0))),
    targets: (open) => [open > 0.5 ? box(to - 0.16, to + 0.3) : box(from + travel * open, to)],
    shut: [{ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z }],
    ajar: [],
    onMove: () => sounds.screenSlide(),
    onShut: () => sounds.latch(),
  });
}

/** A sleeper on a train that never arrives. */
export class Train {
  constructor({ files, interior, sounds, onJoint, onHorn }) {
    this.group = new THREE.Group();
    this.valley = new Valley({ files });
    this.steam = steam(CUP, 0.075, VAPOUR);
    this.group.add(this.valley.group, this.steam, lookingGlass());
    Object.assign(this, { interior, onJoint, onHorn, along: START, dark: 0, last: null, shown: null });
    this.partition = cabinDoor(files.train, sounds);
    this.partitions = [this.partition];
    this.gains = { lamps: interior.uniforms.uLamps.value, window: interior.uniforms.uWindow.value };
    this.panes = new Map(interior.glass.map((glass) => [glass, glass.uniforms.uStrength.value]));
  }

  /** The sky has to exist before the room is photographed for its reflections. */
  prepare(renderer) {
    for (let k = 0; k < 24; k++) this.valley.aurora.paint(renderer);
    renderer.setRenderTarget(null);
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.partition.update(time, eye);
    const { loop, bore } = this.valley.facts;
    const before = this.along;
    this.along = (before + SPEED * delta * Math.cos(this.valley.line.heading(before))) % loop;
    outside.uTime.value = time;
    outside.uSurge.value = 1 + 0.16 * Math.sin(time * 0.31) + 0.1 * Math.sin(time * 0.83 + 1);
    this.steam.material.uniforms.uTime.value = time;

    const clatter = Math.exp(-(((this.along % JOINT) / SPEED) * 9));
    this.valley.travel(this.along, 0.007 * Math.sin(time * 5.3) + 0.005 * Math.sin(time * 8.9 + 1) + 0.006 * clatter);
    if (Math.floor(before / JOINT) !== Math.floor(this.along / JOINT)) this.onJoint(this.dark);
    if (before < loop - bore - HORN && this.along >= loop - bore - HORN) this.onHorn();

    const { depth } = this.valley;
    this.dark = smoothstep(depth, -4, 5);
    this.shine();
  }

  shine() {
    const { interior, gains } = this;
    interior.uniforms.uLamps.value = gains.lamps * (1 - 0.08 * this.dark);
    interior.uniforms.uWindow.value = gains.window * (1 - this.dark) * outside.uSurge.value;
    const shown = Math.round((0.72 + 0.28 * (1 - this.dark)) * 60) / 60;
    if (shown === this.shown) return;
    this.shown = shown;
    for (const material of [...interior.materials, ...interior.probeMaterials]) material.envMapIntensity = shown;
    for (const [glass, strongest] of this.panes) glass.uniforms.uStrength.value = strongest * shown;
    this.steam.material.uniforms.uTint.value.copy(VAPOUR).multiplyScalar(shown);
  }

  paint(renderer, scene, camera) {
    this.valley.paint(renderer, scene, camera, camera.position.z > TRACK_Z - 0.7 || camera.position.x < WALL_BACK + 3);
  }
}
