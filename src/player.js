import * as THREE from 'three';
import { EYE_HEIGHT } from './layout.js';

const RADIUS = 0.24;
const WALK = 1.9;
const RUN = 3.6;
const DRIFT = 1.15;
const HURRY = 2.1;
const GRAVITY = 9.8;
const MOVES = {
  KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1],
  KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0],
};

export class Player {
  constructor(canvas, camera, { onStep, onUse, onBump = () => {} }) {
    Object.assign(this, { canvas, camera, onStep, onUse, onBump, yaw: Math.PI, pitch: 0, stride: 0, colliders: [] });
    this.ground = () => 0;
    this.confine = () => {};
    /** What carries you along besides your own feet, and how much of your footing it takes. */
    this.current = () => ({ x: 0, z: 0, hold: 0 });
    /** Where there is no gravity, what keeps you inside. */
    this.weightless = () => null;
    this.indoors = () => true;
    this.lift = 0;
    this.roll = 0;
    this.aloft = false;
    this.clock = 0;
    this.eye = new THREE.Vector3();
    this.going = new THREE.Vector3();
    this.air = new THREE.Vector3();
    this.height = null;
    this.position = new THREE.Vector3(0, 0, -12.7);
    this.velocity = new THREE.Vector2();
    this.look = new THREE.Vector2();
    this.keys = new Set();
    /** The same as the keys, from a finger: any way within a circle of radius one. */
    this.push = { x: 0, y: 0, rushing: false };
    this.look.set(this.yaw, 0);
    this.bindInput();
  }

  get locked() {
    return document.pointerLockElement === this.canvas;
  }

  bindInput() {
    const { canvas } = this;
    let drag = null;
    canvas.addEventListener('pointerdown', (event) => {
      if (event.pointerType === 'touch') return;
      if (this.locked) return this.onUse();
      drag = { x: event.clientX, y: event.clientY, moved: 0 };
    });
    addEventListener('pointerup', () => {
      if (drag && drag.moved < 6) canvas.requestPointerLock?.()?.catch?.(() => {});
      drag = null;
    });
    addEventListener('pointermove', (event) => {
      if (this.locked) return this.turn(event.movementX, event.movementY, 0.0021);
      if (!drag) return;
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      drag = { x: event.clientX, y: event.clientY, moved: drag.moved + Math.abs(dx) + Math.abs(dy) };
      this.turn(-dx, -dy, 0.0036);
    });
    addEventListener('keydown', (event) => {
      if (event.metaKey || event.ctrlKey) return;
      if (['KeyE', 'Enter', 'Space'].includes(event.code) && !event.repeat) this.onUse();
      if (event.code in MOVES || event.code === 'Space') event.preventDefault();
      this.keys.add(event.code);
    });
    addEventListener('keyup', (event) => this.keys.delete(event.code));
    addEventListener('blur', () => this.keys.clear());
  }

  turn(dx, dy, speed) {
    this.look.x -= dx * speed;
    this.look.y = THREE.MathUtils.clamp(this.look.y - dy * speed, -1.45, 1.45);
  }

  update(delta) {
    const smoothing = 1 - Math.exp(-delta * 28);
    this.yaw += (this.look.x - this.yaw) * smoothing;
    this.pitch += (this.look.y - this.pitch) * smoothing;

    const hold = this.weightless();
    if (hold) return this.float(delta, hold);

    const [strafe, ahead] = this.heading();
    const length = Math.max(1, Math.hypot(strafe, ahead));
    const current = this.current(this.position, delta), footing = 1 - 0.55 * current.hold;
    const speed = footing * (this.hurrying ? RUN : WALK);
    const sin = Math.sin(this.yaw);
    const cos = Math.cos(this.yaw);
    const goalX = ((strafe * cos - ahead * sin) / length) * speed;
    const goalZ = ((-strafe * sin - ahead * cos) / length) * speed;
    const grip = 1 - Math.exp(-delta * 9);
    this.velocity.x += (goalX - this.velocity.x) * grip;
    this.velocity.y += (goalZ - this.velocity.y) * grip;

    const before = this.position.clone();
    const goingX = this.velocity.x + current.x, goingZ = this.velocity.y + current.z, steps = Math.ceil((Math.hypot(goingX, goingZ) * delta) / 0.1) || 1;
    for (let k = 0; k < steps; k++) {
      this.position.x += (goingX * delta) / steps;
      this.position.z += (goingZ * delta) / steps;
      this.resolve();
      this.confine(this.position);
    }
    const travelled = Math.min(before.distanceTo(this.position), this.velocity.length() * delta);
    const wasDown = Math.sin(this.stride) < 0;
    this.stride += travelled * 4.3;
    if (wasDown && Math.sin(this.stride) >= 0) this.onStep();
    const effort = Math.min(this.velocity.length() / WALK, 1.3);
    this.sway = THREE.MathUtils.lerp(this.sway ?? 0, travelled > 1e-4 ? effort : 0, 1 - Math.exp(-delta * 6));

    const floor = this.ground(this.position.x, this.position.z);
    if (!this.indoors()) this.aloft = false;
    if (this.aloft) this.land(floor, delta);
    else this.height = this.height === null ? floor : this.height + (floor - this.height) * (1 - Math.exp(-delta * 14));
    this.roll *= Math.exp(-delta * 6);
    this.camera.position.set(
      this.position.x + Math.cos(this.stride / 2) * 0.007 * this.sway * cos,
      this.height + EYE_HEIGHT + Math.sin(this.stride) * 0.013 * this.sway,
      this.position.z - Math.cos(this.stride / 2) * 0.007 * this.sway * sin,
    );
    this.camera.rotation.set(this.pitch, this.yaw, this.roll, 'YXZ');
  }

  get hurrying() {
    return this.push.rushing || this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
  }

  heading() {
    let { x: strafe, y: ahead } = this.push;
    for (const key of this.keys) if (MOVES[key]) (strafe += MOVES[key][0]), (ahead += MOVES[key][1]);
    return [strafe, ahead];
  }

  /** Swims through the air whichever way you look, and carries on after you stop. */
  float(delta, hold) {
    const { eye, going, air } = this;
    if (!this.aloft) Object.assign(this, { aloft: true, lift: 0.22, clock: 0 });
    this.clock += delta;
    eye.set(this.position.x, (this.height ?? 0) + EYE_HEIGHT, this.position.z);
    going.set(this.velocity.x, this.lift, this.velocity.y);

    const [strafe, ahead] = this.heading();
    const climb = (this.keys.has('Space') ? 1 : 0) - (this.keys.has('KeyC') ? 1 : 0);
    const pushing = Boolean(strafe || ahead || climb);
    if (pushing) {
      const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw), level = Math.cos(this.pitch);
      air.set(strafe * cos - ahead * sin * level, ahead * Math.sin(this.pitch) + climb, -strafe * sin - ahead * cos * level);
      air.clampLength(0, 1).multiplyScalar(this.hurrying ? HURRY : DRIFT);
      hold.usher(eye, air);
    } else hold.breeze(eye, this.clock, air);
    going.lerp(air, 1 - Math.exp(-delta * (pushing ? 1.5 : 0.32)));

    const steps = Math.ceil((going.length() * delta) / 0.05) || 1;
    let blow = 0;
    for (let k = 0; k < steps; k++) {
      eye.addScaledVector(going, delta / steps);
      this.position.set(eye.x, 0, eye.z);
      this.resolve();
      eye.set(this.position.x, eye.y, this.position.z);
      blow = Math.max(blow, hold.contain(eye, going));
    }
    if (blow > 0.3) this.onBump(Math.min(blow / HURRY, 1));

    this.position.set(eye.x, 0, eye.z);
    this.height = eye.y - EYE_HEIGHT;
    this.velocity.set(going.x, going.z);
    this.lift = going.y;
    this.sway = 0;
    const settledIn = THREE.MathUtils.smoothstep(this.clock, 0, 4);
    const list = settledIn * (0.075 * Math.sin(this.clock * 0.27) + 0.035 * Math.sin(this.clock * 0.47 + 1)) - strafe * 0.07;
    this.roll += (list - this.roll) * (1 - Math.exp(-delta * 1.4));
    this.camera.position.copy(eye);
    this.camera.rotation.set(this.pitch + settledIn * 0.018 * Math.sin(this.clock * 0.36), this.yaw + settledIn * 0.022 * Math.sin(this.clock * 0.29), this.roll, 'YXZ');
  }

  /** Gives you your weight back: you drop to your feet, or get up onto them. */
  land(floor, delta) {
    if (this.height < floor) {
      this.height += (floor - this.height) * (1 - Math.exp(-delta * 5));
      this.lift = 0;
      this.aloft = floor - this.height > 0.005;
      return;
    }
    this.lift -= GRAVITY * delta;
    this.height += this.lift * delta;
    if (this.height > floor) return;
    this.height = floor;
    this.aloft = false;
    this.onStep();
  }

  resolve() {
    const { position } = this;
    for (const box of this.colliders) {
      if (box.disabled) continue;
      const nearX = THREE.MathUtils.clamp(position.x, box.minX, box.maxX);
      const nearZ = THREE.MathUtils.clamp(position.z, box.minZ, box.maxZ);
      const dx = position.x - nearX;
      const dz = position.z - nearZ;
      const gap = Math.hypot(dx, dz);
      if (gap >= RADIUS) continue;
      if (gap > 1e-6) {
        position.x += (dx / gap) * (RADIUS - gap);
        position.z += (dz / gap) * (RADIUS - gap);
        continue;
      }
      const exits = [
        [box.minX - RADIUS - position.x, 0], [box.maxX + RADIUS - position.x, 0],
        [0, box.minZ - RADIUS - position.z], [0, box.maxZ + RADIUS - position.z],
      ].sort((a, b) => Math.hypot(...a) - Math.hypot(...b));
      position.x += exits[0][0];
      position.z += exits[0][1];
    }
  }
}
