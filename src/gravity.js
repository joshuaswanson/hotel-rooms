import * as THREE from 'three';
import { ROOMS } from './layout.js';

/** Metres in from the door and to the left of it, and how far the stand is turned to face whoever comes in. */
export const STAND = { inside: 2.72, across: -2.56, half: 0.17 };
const TURN = (-3 * Math.PI) / 4, TALL = 0.98, TILT = 0.62, REACH = 2.6, THROW = 0.62;
const ON = '#58ff9a', OFF = '#ffb057', INK = '#eaf4ff';
const { min, doorZ } = ROOMS.space;

/** A dark panel with words lit from behind. */
class Plate {
  constructor(width, height) {
    this.canvas = Object.assign(document.createElement('canvas'), { width, height });
    this.texture = Object.assign(new THREE.CanvasTexture(this.canvas), { colorSpace: THREE.SRGBColorSpace, anisotropy: 8 });
  }

  words(text, x, y, size, colour, align = 'center') {
    const pen = this.canvas.getContext('2d');
    Object.assign(pen, { fillStyle: colour, font: `700 ${size}px "Helvetica Neue", Arial`, textAlign: align, textBaseline: 'middle' });
    pen.fillText(text, x, y);
  }

  title(text) {
    const pen = this.canvas.getContext('2d'), { width, height } = this.canvas;
    pen.fillStyle = '#05070a';
    pen.fillRect(0, 0, width, height);
    pen.letterSpacing = '16px';
    this.words(text, width / 2 + 8, height / 2 + 6, height * 0.62, INK);
    this.texture.needsUpdate = true;
  }

  paint(on) {
    const pen = this.canvas.getContext('2d');
    pen.fillStyle = '#05070a';
    pen.fillRect(0, 0, 768, 768);
    for (const [label, y, lit, colour] of [['ON', 170, on, ON], ['OFF', 610, !on, OFF]]) {
      this.words(label, 556, y, 96, lit ? colour : '#33414d', 'left');
      pen.fillStyle = lit ? colour : '#18212a';
      pen.beginPath();
      pen.arc(128, y, 44, 0, 7);
      pen.fill();
    }
    this.texture.needsUpdate = true;
  }
}

/** A lever that gives the room its weight and takes it away. */
export class GravityLever {
  constructor({ interior, sounds, onThrow }) {
    Object.assign(this, { sounds, onThrow, on: true, angle: THROW, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
    const surface = (colour, roughness, metalness = 0) => {
      const material = new THREE.MeshStandardMaterial({ color: new THREE.Color(...colour), roughness, metalness });
      interior.probeMaterials.add(material);
      return material;
    };
    const white = surface([0.60, 0.60, 0.58], 0.42), dark = surface([0.035, 0.04, 0.045], 0.5), steel = surface([0.62, 0.63, 0.65], 0.3, 1), orange = surface([0.85, 0.17, 0.02], 0.45);
    const glow = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 2.7, 3.2) });
    const stand = (this.group = new THREE.Group());
    stand.position.set(min[0] + STAND.inside, 0, doorZ - STAND.across);
    stand.rotation.y = TURN;
    const add = (geometry, material, parent = stand) => {
      const mesh = new THREE.Mesh(geometry, material);
      parent.add(mesh);
      return mesh;
    };

    const outline = new THREE.Shape([[-0.11, 0], [0.11, 0], [0.11, TALL - 0.13], [0.15, TALL - 0.06], [-0.15, TALL + 0.155], [-0.15, TALL - 0.12], [-0.11, TALL - 0.2]].map(([x, y]) => new THREE.Vector2(x, y)));
    add(new THREE.ExtrudeGeometry(outline, { depth: 0.27, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3 }).translate(0, 0, -0.135).rotateY(-Math.PI / 2), white);
    add(new THREE.BoxGeometry(0.34, 0.035, 0.30).translate(0, 0.0175, 0), dark);
    for (const side of [-1, 1]) add(new THREE.BoxGeometry(0.006, 0.62, 0.012).translate(side * 0.149, 0.42, 0.06), glow);
    const shadow = add(new THREE.PlaneGeometry(0.9, 0.9).rotateX(-Math.PI / 2).translate(0, 0.006, 0), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv - 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 vUv; void main() { vec2 off = max(abs(vUv) - 0.17, 0.0); gl_FragColor = vec4(0.0, 0.0, 0.0, 0.6 * pow(max(1.0 - length(off) / 0.3, 0.0), 2.0)); }',
    }));
    shadow.renderOrder = 1;

    const face = new THREE.Group();
    face.position.set(0, TALL + 0.0625, 0.01);
    face.rotation.x = TILT;
    stand.add(face);
    this.plate = new Plate(768, 768);
    const board = add(new THREE.PlaneGeometry(0.25, 0.25).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: this.plate.texture, color: new THREE.Color(1.5, 1.5, 1.5) }), face);
    board.position.y = 0.014;
    add(new THREE.BoxGeometry(0.27, 0.016, 0.27).translate(0, 0.004, 0), dark, face);
    const sign = new THREE.Group(), title = new Plate(1024, 256);
    sign.position.set(0, TALL + 0.245, -0.15);
    sign.rotation.x = -0.12;
    stand.add(sign);
    title.title('GRAVITY');
    add(new THREE.BoxGeometry(0.37, 0.105, 0.022), white, sign);
    add(new THREE.PlaneGeometry(0.35, 0.0875), new THREE.MeshBasicMaterial({ map: title.texture, color: new THREE.Color(1.7, 1.7, 1.7) }), sign).position.z = 0.0125;
    for (const side of [-1, 1]) add(new THREE.CylinderGeometry(0.007, 0.007, 0.09, 12).translate(side * 0.1, -0.075, -0.004), steel, sign);
    for (const side of [-1, 1]) add(new THREE.BoxGeometry(0.007, 0.012, 0.15).translate(side * 0.021, 0.018, 0.032), steel, face);

    const lever = (this.lever = new THREE.Group());
    lever.position.set(0, -0.005, 0.032);
    face.add(lever);
    add(new THREE.CylinderGeometry(0.03, 0.03, 0.034, 32).rotateZ(Math.PI / 2), steel, lever);
    add(new THREE.CylinderGeometry(0.0085, 0.011, 0.135, 20).translate(0, 0.0825, 0), steel, lever);
    add(new THREE.CapsuleGeometry(0.018, 0.07, 10, 24).rotateZ(Math.PI / 2).translate(0, 0.158, 0), orange, lever);

    const middle = stand.position;
    this.where = new THREE.Box3(new THREE.Vector3(middle.x - 0.22, TALL - 0.2, middle.z - 0.22), new THREE.Vector3(middle.x + 0.22, TALL + 0.32, middle.z + 0.22));
    this.colliders.push({ room: 'space', minX: middle.x - STAND.half, maxX: middle.x + STAND.half, minZ: middle.z - STAND.half, maxZ: middle.z + STAND.half });
    this.plate.paint(true);
    lever.rotation.x = -this.angle;
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  use() {
    this.on = !this.on;
    this.plate.paint(this.on);
    this.sounds.gravity(this.on);
    this.onThrow(this.on);
  }

  update(delta) {
    this.angle += ((this.on ? THROW : -THROW) - this.angle) * (1 - Math.exp(-delta * 13));
    this.lever.rotation.x = -this.angle;
  }

  block(here) {
    this.colliders[0].disabled = !here;
  }

  close() {}
}
