import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';

const REACH = 2.3;
const SLIDE = 0.6;
const WALL = -14;
const DOORWAY = { minX: -0.62, maxX: 0.62, minZ: -14.24, maxZ: -14.02 };
const PER_FLOOR = 2.6;
const STAYS_OPEN = 6;
/** How long a button stays lit when pressing it asks for nothing more. */
const PRESSED = 0.7;

const around = (x, y, z, half) => new THREE.Box3(new THREE.Vector3(x - half, y - half, z - half), new THREE.Vector3(x + half, y + half, z + half));
const BUTTONS = [
  ...[1.34, 1.44, 1.54].map((height, floor) => ({ ring: `ring_${floor}`, floor, box: around(-0.844, height, -14.58, 0.042) })),
  { ring: 'ring_open', act: 'open', box: around(-0.844, 1.17, -14.635, 0.04) },
  { ring: 'ring_close', act: 'close', box: around(-0.844, 1.17, -14.525, 0.04) },
];
const CALLS = [['ring_up', 1.08, 1.2], ['ring_down', 0.96, 1.08]].map(([ring, low, high]) => ({ ring, box: new THREE.Box3(new THREE.Vector3(0.82, low, WALL - 0.02), new THREE.Vector3(0.94, high, WALL + 0.014)) }));

/** The bars of a digital clock's figure that each floor lights, lettered clockwise from the top with the middle one last. */
const FIGURES = ['acdef', 'bc', 'abdeg'];
const TALL = 104, WIDE = 56, THICK = 13, GAP = 1.6, LEAN = 0.1;
const BARS = (() => {
  const x = WIDE / 2, y = TALL / 2;
  return { a: [-x, -y, x, -y], b: [x, -y, x, 0], c: [x, 0, x, y], d: [-x, y, x, y], e: [-x, 0, -x, y], f: [-x, -y, -x, 0], g: [-x, 0, x, 0] };
})();

/** Lit bars behind black glass, showing where the car is and which way it is going. */
class Display {
  constructor(width) {
    this.canvas = Object.assign(document.createElement('canvas'), { width: 512, height: 256 });
    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.anisotropy = 8;
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, width / 2), new THREE.MeshBasicMaterial({ map: this.texture, color: new THREE.Color(2.2, 2.2, 2.2), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
  }

  /** A bar with pointed ends, a hair short of the ones it meets. */
  bar(pen, [x0, y0, x1, y1], lit) {
    const long = Math.hypot(x1 - x0, y1 - y0), [ux, uy] = [(x1 - x0) / long, (y1 - y0) / long], half = THICK / 2;
    const outline = [[GAP, 0], [GAP + half, half], [long - GAP - half, half], [long - GAP, 0], [long - GAP - half, -half], [GAP + half, -half]];
    pen.fillStyle = lit ? '#ff9a2e' : '#1d0f04';
    pen.beginPath();
    for (const [along, across] of outline) pen.lineTo(x0 + ux * along - uy * across, y0 + uy * along + ux * across);
    pen.fill();
  }

  show(floor, heading) {
    const key = `${floor}${heading}`;
    if (key === this.key) return;
    this.key = key;
    const pen = this.canvas.getContext('2d');
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.fillStyle = '#000';
    pen.fillRect(0, 0, 512, 256);
    pen.setTransform(1.75, 0, -1.75 * LEAN, 1.75, 326, 128);
    for (const [name, ends] of Object.entries(BARS)) this.bar(pen, ends, FIGURES[floor].includes(name));
    pen.setTransform(1.75, 0, 0, 1.75, 150, 128);
    for (const way of [1, -1]) for (const side of [-1, 1]) this.bar(pen, [0, -way * 38, side * 26, -way * 12], way === heading);
    this.texture.needsUpdate = true;
  }
}

function mirror(car) {
  car.traverse((node) => node.isMesh && node.material.name === 'liftmirror' && (node.visible = false));
  const pane = new Reflector(new THREE.PlaneGeometry(1.68, 1.29), { textureWidth: 1280, textureHeight: 983, multisample: 4, clipBias: 0.001, color: 0xd9dbd8 });
  pane.position.set(0, 1.605, -15.77);
  return pane;
}

const leaves = (root, names) => names.map((name, k) => {
  const node = root.getObjectByName(name);
  return { node, rest: node.position.x, way: k ? 1 : -1 };
});

function rings(root) {
  const found = {};
  root.traverse((node) => {
    if (node.isMesh && node.material.name.startsWith('ring_')) (found[node.material.name] ??= []).push(node.material);
  });
  return found;
}
/** Lamps behind the buttons warm up and cool down rather than switching. */
const glow = (materials, lit, delta) => materials?.forEach((material) => {
  const warmth = material.userData.warmth ?? 0;
  material.userData.warmth = warmth + (lit - warmth) * (1 - Math.exp(-delta * (lit ? 7 : 4.5)));
  material.emissiveIntensity = 0.12 + 5.88 * material.userData.warmth ** 1.6;
});

/**
 * One car that serves every floor. The floors take turns standing around it: `arrive(floor)` is awaited
 * while the doors are shut and has to leave that floor in place.
 */
export class Elevator {
  constructor({ building, car, audio, arrive, level }) {
    Object.assign(this, { building, car, audio, arrive, floors: {}, level, at: level, bound: null, openness: 0, wanted: 0, speed: 0, idle: 0, called: new Set(), pressed: new Map(), aboard: false, sway: 0 });
    this.ray = new THREE.Raycaster();
    this.hit = new THREE.Vector3();
    this.inverse = new THREE.Matrix4();
    this.carLeaves = leaves(car, ['car_left', 'car_right']);
    this.panel = rings(car);
    this.carDisplay = new Display(0.15);
    this.carDisplay.mesh.position.set(-0.8365, 1.72, -14.58);
    this.carDisplay.mesh.rotation.y = Math.PI / 2;
    this.wallDisplay = new Display(0.17);
    this.wallDisplay.mesh.position.set(0, 2.42, WALL + 0.0135);
    this.mirror = mirror(car);
    this.mirror.visible = false;
    building.add(this.carDisplay.mesh, this.wallDisplay.mesh, this.mirror);
    this.fittings = [car, this.carDisplay.mesh, this.wallDisplay.mesh, this.mirror];
    this.collider = { ...DOORWAY, disabled: false };
  }

  /** The floor outside changes because somebody took the stairs. */
  leaveFor(level) {
    if (this.moving) this.at = this.bound;
    Object.assign(this, { level, bound: null, going: false, openness: 0, wanted: 0, speed: 0 });
    this.called.clear();
  }

  show(visible) {
    for (const node of this.fittings) node.visible = visible;
    this.mirror.visible = visible && (this.aboard || this.openness > 0);
  }

  serve(floor, root) {
    this.floors[floor] = { leaves: leaves(root, ['lift_left', 'lift_right']), rings: rings(root) };
  }

  get moving() {
    return this.bound !== null;
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    this.ray.ray.applyMatrix4(this.inverse.copy(this.building.matrixWorld).invert());
    const within = (box) => this.ray.ray.intersectBox(box, this.hit) && this.hit.distanceTo(this.ray.ray.origin) < REACH;
    if (this.aboard) {
      const button = BUTTONS.find(({ box }) => within(box));
      return button ? { use: () => this.press(button) } : null;
    }
    const button = CALLS.find(({ box }) => within(box));
    return button ? { use: () => this.call(button.ring) } : null;
  }

  call(ring) {
    this.audio.button();
    this.pressed.set(ring, PRESSED);
    if (this.at === this.level && !this.moving) return this.open();
    this.called.add(ring);
    if (!this.moving) this.travel(this.level);
  }

  press({ ring, floor, act }) {
    this.audio.button();
    this.pressed.set(ring, PRESSED);
    if (act === 'close') return void this.shut();
    if (act === 'open' || floor === this.at) return void (this.going || this.open());
    if (!this.moving) this.travel(floor);
  }

  open() {
    this.idle = 0;
    if (!this.wanted) this.audio.liftDoors();
    this.wanted = 1;
  }

  shut() {
    if (this.wanted) this.audio.liftDoors();
    this.wanted = 0;
  }

  /** Leaves once the doors are shut. The next floor may still be loading when the car gets there, so it waits below it. */
  travel(floor) {
    this.bound = floor;
    this.ready = false;
    this.wanted = 0;
  }

  depart() {
    this.going = true;
    this.audio.liftStart();
    if (this.level === this.bound) return void (this.ready = true);
    const { bound } = this;
    this.arrive(bound).then(() => {
      this.level = bound;
      this.ready = true;
    }).catch((error) => {
      console.error(error);
      this.bound = this.level;
      this.ready = true;
    });
  }

  land() {
    this.at = this.bound;
    this.bound = null;
    this.going = false;
    this.called.clear();
    this.audio.ding();
    this.open();
  }

  move(delta) {
    if (!this.going) {
      if (this.openness === 0) this.depart();
      return;
    }
    const away = this.bound - this.at, step = delta / PER_FLOOR;
    if (Math.abs(away) > step) {
      const next = this.at + Math.sign(away) * step;
      if (this.ready || Math.abs(this.bound - next) > 0.35) this.at = next;
    } else if (this.ready) this.land();
  }

  update(delta, player) {
    const { x, z } = this.building.worldToLocal(this.hit.copy(player.position));
    this.aboard = z < -14.2 && Math.abs(x) < 0.9;
    const between = Math.abs(x) < 0.65 && z < -13.7 && z > -14.42;
    if (between && this.openness > 0.15 && !this.wanted) this.open();
    this.idle = this.wanted && !between ? this.idle + delta : 0;
    if (this.idle > STAYS_OPEN) this.shut();
    const last = this.openness;
    this.speed += ((this.wanted - this.openness) * 9 - this.speed * 6) * delta;
    this.openness = THREE.MathUtils.clamp(this.openness + this.speed * delta, 0, 1);
    if (Math.abs(this.wanted - this.openness) < 0.004) Object.assign(this, { openness: this.wanted, speed: 0 });
    if (last > 0 && this.openness === 0) this.audio.liftShut();
    if (this.moving) this.move(delta);

    const landing = this.floors[this.level];
    for (const { node, rest, way } of [...this.carLeaves, ...landing.leaves]) node.position.x = rest + way * SLIDE * this.openness;
    this.collider.disabled = this.openness > 0.8;
    const heading = this.moving ? Math.sign(this.bound - this.at) : 0;
    this.carDisplay.show(Math.round(this.at), heading);
    this.wallDisplay.show(Math.round(this.at), heading);
    for (const [ring, left] of this.pressed) left > delta ? this.pressed.set(ring, left - delta) : this.pressed.delete(ring);
    for (const { ring, floor } of BUTTONS) glow(this.panel[ring], this.pressed.has(ring) || floor !== undefined && floor === this.bound ? 1 : 0, delta);
    for (const { ring } of CALLS) glow(landing.rings[ring], this.pressed.has(ring) || this.moving && this.called.has(ring) ? 1 : 0, delta);
    this.humming = this.going && this.aboard ? 1 : 0;
  }
}
