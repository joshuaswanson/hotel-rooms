import * as THREE from 'three';
import { candleFlames } from './candles.js';
import { CloudSea, SUN_WORLD, at, place } from './cloudsea.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Curtains, Doves, Fountain, HarpStrings, Plumes } from './heavenly.js';
import { EYE_HEIGHT } from './layout.js';

const { clamp, lerp, smoothstep, damp } = THREE.MathUtils;
const CENTRE = [13.6, 0], FLOOR = 0.48, RADIUS = 6.1, TREAD = 0.42, STEPS = 3, RIM = RADIUS + TREAD * STEPS;
const BATH = { at: [13.6, 9.55], radius: 2.05, water: 0.30 }, LANDING = { at: [13.6, -10.2], radius: 1.75 };
const BED = [17.2, 0], SHRINE = { at: [118, -96], radius: 3.4, high: 34.16 };
const GATES = { u: 4.75, hinge: 1.35, swing: 1.42, near: 3.5 };
const COLUMN = { ring: 5.45, thick: 0.55, low: 5.0, high: 6.2 };
const BED_SIDE = [15.15, -0.4], ASLEEP = [17.2, -0.45, 2.02];
const FLIGHT = { cruise: 11, rush: 36, reach: 690, low: -70, high: 260 };
const ARM = 2.9;
/** How far the wings on your back are swept forward and lifted, so that you can see them out of the corner of each eye. */
const WINGS = { ahead: 0.45, raised: -0.05, tilt: -1.05, high: -0.62, size: 1.3 };

const far = (u, v, [a, b]) => Math.hypot(u - a, v - b);

/** How high the marble stands here, or null where there is only cloud. */
function marble(u, v) {
  const middle = far(u, v, CENTRE), bath = far(u, v, BATH.at);
  if (middle < RADIUS) return far(u, v, BED) < 1.6 ? FLOOR + 0.11 : FLOOR;
  if (bath < BATH.radius) return v < BATH.at[1] - BATH.radius + 0.34 && Math.abs(u - BATH.at[0]) < 0.55 ? 0.10 : -0.30;
  if (bath < BATH.radius + 0.5) return 0.45;
  if (Math.abs(u - BATH.at[0]) < 0.75 && v > 6.55 && v < 7.5) return v < 6.83 ? 0.16 : 0.31;
  if (middle < RIM) return FLOOR - (FLOOR / STEPS) * Math.ceil((middle - RADIUS) / TREAD);
  if (u > -0.4 && u < 7 && Math.abs(v) < 1.6) return 0;
  if (Math.abs(u - CENTRE[0]) < 1 && (v < 0 ? v > -9 : v < 7.6)) return 0;
  if (far(u, v, LANDING.at) < LANDING.radius + 0.05) return 0;
  return far(u, v, SHRINE.at) < SHRINE.radius ? SHRINE.high : null;
}

/** Something to be touched that is not a door. */
class Touchable {
  constructor(where, size, reach = ARM) {
    this.box = new THREE.Box3().setFromCenterAndSize(where, size);
    Object.assign(this, { reach, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.box, this.hit) && this.hit.distanceTo(camera.position) < this.reach ? this : null;
  }

  block() {}

  close() {}
}

/** The pearly gates, which open of themselves for whoever walks up to them. */
class Gates {
  constructor(suite, sounds) {
    const { u, hinge } = GATES, corner = (a, b) => at(a, b, 0), [a, b] = [corner(u - 0.06, hinge), corner(u + 0.06, -hinge)];
    this.leaves = [['gate_left', 1], ['gate_right', -1]].map(([name, side]) => ({ side, pivot: hangFrom(suite.getObjectByName(name), at(u, side * hinge, 0)) }));
    Object.assign(this, { sounds, open: 0, speed: 0, wanted: 0, colliders: [{ minX: a.x, maxX: b.x, minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z), disabled: true }] });
  }

  aimed() {
    return null;
  }

  block(present) {
    this.colliders[0].disabled = !present || this.open > 0.55;
  }

  close() {
    Object.assign(this, { open: 0, speed: 0, wanted: 0 });
    this.move();
  }

  move() {
    for (const { side, pivot } of this.leaves) pivot.rotation.y = side * GATES.swing * this.open;
  }

  update(delta, u, v, present) {
    const near = present && Math.abs(v) < 4 && Math.abs(u - GATES.u) < (this.wanted ? GATES.near + 1.5 : GATES.near) ? 1 : 0;
    if (near !== this.wanted) (this.wanted = near) ? this.sounds.pearlyGates() : this.sounds.gatesShut();
    this.speed += ((this.wanted - this.open) * 3.2 - this.speed * 3.3) * delta;
    this.open = clamp(this.open + this.speed * delta, 0, 1);
    this.move();
  }
}

/** The pair on the stand, and the same pair on your back: only their tips reach into view. */
class Wings extends Touchable {
  constructor(suite, sounds) {
    const [u, v] = [LANDING.at[0] - 1.12, LANDING.at[1] + 0.35], where = at(u, v, 1.35);
    super(where, new THREE.Vector3(1.9, 1.5, 1.9));
    this.hung = ['wing_left', 'wing_right'].map((name) => suite.getObjectByName(name));
    Object.assign(this, { sounds, worn: false, beat: 0, stroke: 0, spread: 0 });
    this.back = new THREE.Group();
    const unturn = new THREE.Matrix4().makeRotationY(Math.PI / 2 - THREE.MathUtils.degToRad(118)).multiply(new THREE.Matrix4().makeTranslation(-where.x, -where.y, -where.z));
    const white = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uSun: { value: SUN_WORLD } },
      vertexShader: 'varying vec3 vNormal_, vSpot; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vSpot = w.xyz; vNormal_ = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        varying vec3 vNormal_, vSpot; uniform vec3 uSun;
        void main() {
          vec3 n = normalize(vNormal_), eye = normalize(cameraPosition - vSpot);
          if (dot(n, eye) < 0.0) n = -n;
          float lit = dot(n, uSun), through = max(-lit, 0.0) * 0.45;
          vec3 sky = mix(vec3(0.62, 0.56, 0.60), vec3(0.52, 0.62, 0.82), n.y * 0.5 + 0.5);
          gl_FragColor = vec4(vec3(0.92, 0.90, 0.87) * (sky * 0.92 + vec3(1.0, 0.86, 0.68) * (0.95 * max(lit, 0.0) + through)), 1.0);
        }`,
    });
    this.arms = this.hung.map((node, k) => {
      const arm = new THREE.Group();
      for (const mesh of meshesOf(node)) {
        mesh.updateWorldMatrix(true, false);
        const twin = new THREE.Mesh(mesh.geometry, white);
        twin.matrixAutoUpdate = false;
        twin.matrix.multiplyMatrices(unturn, mesh.matrixWorld);
        twin.frustumCulled = false;
        arm.add(twin);
      }
      arm.userData.side = k ? 1 : -1;
      this.back.add(arm);
      return arm;
    });
    this.back.visible = false;
  }

  use() {
    this.worn = !this.worn;
    for (const node of this.hung) node.visible = !this.worn;
    this.sounds.rustle();
  }

  /** `effort` is how hard they beat, from a glide at 0. */
  update(delta, camera, aloft, effort) {
    this.spread = damp(this.spread, aloft ? 1 : 0, 3, delta);
    this.back.visible = this.worn && this.spread > 0.02;
    if (!this.back.visible) return;
    const before = this.beat;
    this.beat += delta * lerp(1.3, 6.2, effort);
    this.stroke = damp(this.stroke, 0.12 + 0.5 * effort, 4, delta);
    if (Math.floor(before / (2 * Math.PI)) !== Math.floor(this.beat / (2 * Math.PI)) && effort > 0.15) this.sounds.beatOfWings(effort);
    this.back.position.copy(camera.position);
    this.back.quaternion.copy(camera.quaternion);
    const flap = Math.sin(this.beat) * this.stroke;
    for (const arm of this.arms) {
      const { side } = arm.userData;
      arm.position.set(side * 0.30, WINGS.high - 0.6 * (1 - this.spread), -0.12);
      arm.rotation.set(WINGS.tilt, side * WINGS.ahead, side * (WINGS.raised + flap), 'ZYX');
      arm.scale.setScalar(WINGS.size);
    }
  }
}

/** A seat on two ropes that go up out of sight. */
class Swing extends Touchable {
  constructor(suite, where) {
    super(new THREE.Vector3(...where).setY(where[1] + 0.75), new THREE.Vector3(1.3, 2.2, 1.3), 5.2);
    const turn = THREE.MathUtils.degToRad(28), long = 5.9;
    this.ahead = new THREE.Vector3(Math.cos(turn), 0, Math.sin(turn));
    this.across = new THREE.Vector3().crossVectors(this.ahead, new THREE.Vector3(0, 1, 0));
    this.top = new THREE.Vector3(...where).setY(where[1] + long);
    this.pivot = hangFrom(suite.getObjectByName('swing'), this.top);
    Object.assign(this, { long, lean: 0.05, speed: 0, taken: false, seat: new THREE.Vector3() });
  }

  aimed(camera) {
    return this.taken ? this : super.aimed(camera);
  }

  use() {
    this.taken = !this.taken;
  }

  update(delta, time, push) {
    const goal = this.taken ? 0.34 : 0.05, energy = Math.hypot(this.lean, this.speed / Math.sqrt(9.81 / this.long));
    const urge = this.taken && push ? 0.34 * push * Math.sign(this.speed || 1) * (energy < 0.62 ? 1 : 0) : 0.35 * (goal - energy) * Math.sign(this.speed || 1);
    this.speed += (-9.81 / this.long * Math.sin(this.lean) + urge) * delta;
    this.lean += this.speed * delta;
    this.pivot.quaternion.setFromAxisAngle(this.across, this.lean);
    const eye = this.long - 0.92;
    this.seat.copy(this.top).addScaledVector(this.ahead, Math.sin(this.lean) * eye);
    this.seat.y -= Math.cos(this.lean) * eye;
  }
}

export class Heaven {
  constructor({ suite, files, sounds, volumes }) {
    const { facts } = files;
    this.root = suite;
    this.sounds = sounds;
    this.sea = new CloudSea(volumes, files.far);
    this.sea.photographed(new THREE.Vector3(CENTRE[0], CENTRE[1], 2.4));
    this.gates = new Gates(suite, sounds);
    this.wings = new Wings(suite, sounds);
    this.swing = new Swing(suite, facts.swing);
    this.harp = new HarpStrings(facts.strings, sounds);
    this.fountain = new Fountain(at(...BATH.at, 0), BATH.radius, BATH.water);
    this.curtains = new Curtains(facts.columns.map(([u, v]) => at(u, v, 0)), at(...CENTRE, 0), FLOOR);
    this.doves = new Doves(at(...CENTRE, 7));
    this.plumes = new Plumes();
    this.flames = candleFlames(facts.flames, 0.030);
    this.partitions = [this.gates, this.wings, this.swing, this.harp];
    this.white = Object.assign(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      transparent: true, depthTest: false, depthWrite: false, uniforms: { uWhite: { value: 0 } },
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: 'uniform float uWhite; void main() { gl_FragColor = vec4(vec3(1.0, 0.965, 0.93), uWhite); }',
    })), { frustumCulled: false, renderOrder: 900, visible: false });
    this.airy = [this.harp.mesh, this.fountain.group, this.curtains.mesh, this.doves.mesh, this.plumes.mesh, this.flames, this.white, this.wings.back, this.sea.group];
    this.group = new THREE.Group().add(...this.airy);
    for (const mesh of meshesOf(suite)) if (mesh.material.name.startsWith('glass')) this.airy.push(mesh);
    this.hall = suite.getObjectByName('portal_back');
    this.state = 'walk';
    Object.assign(this, { hotelOpen: false, eye: new THREE.Vector3(), going: new THREE.Vector3(), since: 0, last: null, lately: null, footfall: 0, bank: 0, former: 0, effort: 0, push: 0, wakes: 0 });
  }

  /** The hotel is out of sight and out of reach from anywhere but the causeway. */
  get abroad() {
    return this.state !== 'walk';
  }

  get apart() {
    return this.abroad || (this.lately?.[0] ?? 0) > 3.4;
  }

  strays(eye, within) {
    const [u, v] = place(eye.x, eye.z);
    return within && !(this.state === 'walk' && u < -0.08 && Math.abs(v) < 0.6);
  }

  floor(x, z) {
    return marble(...place(x, z)) ?? this.stood ?? 0;
  }

  underfoot(x, z) {
    return far(...place(x, z), BATH.at) < BATH.radius ? 'puddle' : 'stone';
  }

  confine(position) {
    if (this.state !== 'walk') return;
    const [u, v] = place(position.x, position.z), wall = far(u, v, BATH.at);
    if (wall < 0.72) {
      const spot = at(BATH.at[0] + ((u - BATH.at[0]) / (wall || 1)) * 0.72, BATH.at[1] + ((v - BATH.at[1]) / (wall || 1)) * 0.72, 0);
      Object.assign(position, { x: spot.x, z: spot.z });
    }
    if (far(u, v, SHRINE.at) < 1.15) {
      const q = far(u, v, SHRINE.at) || 1, spot = at(SHRINE.at[0] + ((u - SHRINE.at[0]) / q) * 1.15, SHRINE.at[1] + ((v - SHRINE.at[1]) / q) * 1.15, 0);
      Object.assign(position, { x: spot.x, z: spot.z });
    }
  }

  begin(state, camera, player) {
    this.state = state;
    this.since = 0;
    this.eye.copy(camera.position);
    if (state === 'fly') this.going.set(player.velocity.x, 2.2, player.velocity.y), this.sounds.beatOfWings(1);
    if (state === 'fall') this.going.set(player.velocity.x * 0.8, 0, player.velocity.y * 0.8), this.sounds.sink();
    if (state === 'wake') Object.assign(player, { yaw: Math.PI / 2, pitch: 1.15 }), player.look.set(Math.PI / 2, 1.15), this.sounds.bless(0.8);
  }

  stand(player, u, v, floor) {
    const spot = at(u, v, 0);
    player.position.set(spot.x, 0, spot.z);
    player.velocity.set(0, 0);
    player.height = floor;
    this.stood = floor;
    this.state = 'walk';
  }

  /** Takes the player off their feet: into the air, down into the white, or onto the swing. */
  drift(camera, player, time) {
    const delta = clamp(time - (this.moved ?? time), 0, 0.05), { eye, going, swing } = this;
    this.moved = time;
    this.since += delta;
    const [u, v] = place(player.position.x, player.position.z), here = marble(u, v), { keys } = player;
    if (this.state === 'walk') {
      if (here !== null) this.stood = here;
      if (swing.taken) this.begin('swing', camera, player);
      else if (here === null && u > -0.3) this.begin(this.wings.worn ? 'fly' : 'fall', camera, player);
    }
    const held = (...codes) => (codes.some((code) => keys.has(code)) ? 1 : 0);
    const ahead = held('KeyW', 'ArrowUp') - held('KeyS', 'ArrowDown'), aside = held('KeyD', 'ArrowRight') - held('KeyA', 'ArrowLeft');
    this.push = this.state === 'swing' ? ahead : 0;
    if (this.state === 'walk') return void (this.bank = this.effort = 0);
    player.velocity.set(0, 0);
    if (this.state === 'swing') this.sit(camera, player, delta);
    if (this.state === 'fall') this.sink(camera, player, delta);
    if (this.state === 'wake') this.rouse(camera, player);
    if (this.state === 'fly') this.soar(camera, player, delta, time, ahead, aside, held('Space'), held('ShiftLeft', 'ShiftRight'));
    player.position.set(eye.x, 0, eye.z);
  }

  sit(camera, player, delta) {
    const { swing, eye } = this;
    eye.lerpVectors(eye, swing.seat, 1 - Math.exp(-delta * (3 + 14 * smoothstep(this.since, 0.2, 1.6))));
    camera.position.copy(eye);
    camera.rotation.x += 0.10 * swing.lean * Math.sin(player.yaw + Math.PI / 2 - 0.49);
    if (swing.taken) return;
    const [u, v] = place(swing.top.x, swing.top.z), out = far(u, v, CENTRE);
    this.stand(player, CENTRE[0] + ((u - CENTRE[0]) / out) * 6.6, ((v - CENTRE[1]) / out) * 6.6, marble(CENTRE[0] + ((u - CENTRE[0]) / out) * 6.6, (v / out) * 6.6));
    const spot = at(CENTRE[0] + ((u - CENTRE[0]) / out) * 6.6, (v / out) * 6.6, 0);
    eye.set(spot.x, eye.y, spot.z);
  }

  sink(camera, player, delta) {
    const { eye, going, since } = this;
    going.y = Math.max(going.y - 5.5 * delta, -3.4 - 0.9 * since);
    going.x *= Math.exp(-delta * 0.7), going.z *= Math.exp(-delta * 0.7);
    eye.addScaledVector(going, delta);
    camera.position.copy(eye);
    camera.rotation.z = 0.14 * Math.sin(since * 1.1) * smoothstep(since, 0, 1);
    camera.rotation.x += 0.10 * smoothstep(since, 0, 1.5);
    this.white.material.uniforms.uWhite.value = smoothstep(since, 1.1, 3.0);
    if (since > 3.5) this.begin('wake', camera, player);
  }

  rouse(camera, player) {
    const t = this.since, rise = smoothstep(t, 2.4, 5.0), from = at(...ASLEEP), to = at(...BED_SIDE, FLOOR + EYE_HEIGHT);
    this.white.material.uniforms.uWhite.value = 1 - smoothstep(t, 0.3, 2.6);
    this.eye.lerpVectors(from, to, rise);
    this.eye.y += 0.25 * Math.sin(Math.PI * rise);
    camera.position.copy(this.eye);
    if (t < 5) player.look.y = player.pitch = lerp(1.15, 0.02, smoothstep(t, 1.6, 4.4)), camera.rotation.set(player.pitch, player.yaw, 0.3 * (1 - rise), 'YXZ');
    if (t > 5) this.stand(player, ...BED_SIDE, FLOOR);
  }

  soar(camera, player, delta, time, ahead, aside, lift, rush) {
    const { eye, going } = this, { yaw, pitch } = player, speed = rush ? FLIGHT.rush : FLIGHT.cruise;
    const way = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)), side = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    const goal = way.clone().multiplyScalar(ahead * speed * (ahead < 0 ? 0.4 : 1)).addScaledVector(side, aside * speed * 0.55);
    goal.y += lift * speed * 0.6 + (ahead || aside || lift ? 0 : 0.35 * Math.sin(time * 1.4));
    going.lerp(goal, 1 - Math.exp(-delta * (ahead || aside || lift ? 1.5 : 0.9)));
    const [u, v] = place(eye.x, eye.z), out = Math.hypot(u, v);
    if (out > FLIGHT.reach) going.addScaledVector(at(0, 0, eye.y).sub(eye).normalize(), (out - FLIGHT.reach) * delta * 2);
    if (eye.y < FLIGHT.low) going.y += (FLIGHT.low - eye.y) * delta * 4;
    if (eye.y > FLIGHT.high) going.y -= (eye.y - FLIGHT.high) * delta * 4;
    eye.addScaledVector(going, delta);
    this.fend(eye);
    const turning = clamp(((((yaw - this.former) % (2 * Math.PI)) + 3 * Math.PI) % (2 * Math.PI) - Math.PI) / Math.max(delta, 1e-3), -2, 2);
    this.former = yaw;
    this.bank = damp(this.bank, clamp(turning * 0.22 - aside * 0.16, -0.42, 0.42) * Math.min(going.length() / 6, 1), 2.6, delta);
    this.effort = damp(this.effort, clamp(0.22 + 0.55 * (ahead > 0 ? 1 : 0) * smoothstep(way.y, -0.35, 0.35) + 0.6 * lift + (rush && ahead ? 0.2 : 0) - (going.y < -2 ? 0.3 : 0), 0, 1), 2.5, delta);
    camera.position.copy(eye);
    camera.position.y += 0.035 * this.effort * Math.sin(this.wings.beat + 1.2);
    camera.rotation.z = this.bank;
    const [a, b] = place(eye.x, eye.z), floor = marble(a, b);
    if (floor === null || this.since < 0.5) return;
    const over = eye.y - EYE_HEIGHT - floor;
    if (over < 0.04 && over > -1.9) {
      this.stand(player, a, b, floor + over);
      this.sounds.alight();
    }
  }

  /** Keeps whoever flies out of the columns, the ring they carry, and the hotel's door. */
  fend(eye) {
    const [u, v] = place(eye.x, eye.z), out = far(u, v, CENTRE);
    if (eye.y > COLUMN.low && eye.y < COLUMN.high && Math.abs(out - COLUMN.ring) < 0.9) eye.y = eye.y > (COLUMN.low + COLUMN.high) / 2 ? COLUMN.high : COLUMN.low;
    if (eye.y > 0 && eye.y < COLUMN.high && Math.abs(out - COLUMN.ring) < 0.8) {
      const turn = Math.round((Math.atan2(v, u - CENTRE[0]) / (2 * Math.PI)) * 12 - 0.5) + 0.5, a = (turn / 12) * 2 * Math.PI, c = [CENTRE[0] + COLUMN.ring * Math.cos(a), COLUMN.ring * Math.sin(a)], gap = far(u, v, c);
      if (gap < COLUMN.thick && gap > 1e-3) {
        const spot = at(c[0] + ((u - c[0]) / gap) * COLUMN.thick, c[1] + ((v - c[1]) / gap) * COLUMN.thick, eye.y);
        eye.copy(spot);
      }
    }
    if (far(u, v, SHRINE.at) < 1.3 && eye.y > 33 && eye.y < 40.5) {
      const q = far(u, v, SHRINE.at) || 1;
      eye.copy(at(SHRINE.at[0] + ((u - SHRINE.at[0]) / q) * 1.3, SHRINE.at[1] + ((v - SHRINE.at[1]) / q) * 1.3, eye.y));
    }
  }

  /** Whatever moves by the cloud parts it for a while. */
  brush(delta, u, v, high) {
    const { value } = this.sea.uniforms.uWake;
    for (const wake of value) wake.w = Math.max(0, wake.w - delta * 0.16);
    if (this.lately) this.footfall += Math.hypot(u - this.lately[0], v - this.lately[1]);
    if (this.footfall < 0.9) return;
    this.footfall = 0;
    value[this.wakes++ % value.length].set(u, v, high, 1);
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05), [u, v] = place(eye.x, eye.z), { uniforms } = this.sea;
    this.last = time;
    const inside = u > -0.05 || this.abroad;
    uniforms.uTime.value = time;
    uniforms.uHall.value = this.hotelOpen && !this.abroad ? 1 : 0;
    this.hall.visible = !this.hotelOpen;
    this.gates.update(delta, u, v, inside && this.state === 'walk');
    this.swing.update(delta, time, this.push);
    this.harp.update(time, delta);
    this.fountain.update(time);
    this.curtains.update(time);
    this.doves.update(time);
    this.plumes.update(time, eye);
    this.flames.material.uniforms.uTime.value = time;
    this.white.visible = this.white.material.uniforms.uWhite.value > 0.002;
    this.brush(delta, u, v, eye.y - (this.state === 'fly' ? 0.3 : 1.7));
    this.lately = [u, v];
    const bath = far(u, v, BATH.at), wind = this.state === 'fly' ? clamp(this.going.length() / FLIGHT.rush, 0, 1) : 0;
    Object.assign(this.sounds, { rushing: wind, plashing: inside ? 1 / (1 + (bath / 3.2) ** 2) : 0.1, grace: this.state === 'fly' ? 1 : 0.55 + 0.35 * this.gates.open * smoothstep(Math.abs(u - GATES.u), 7, 2) });
  }

  paint(renderer, scene, camera) {
    this.wings.update(clamp(this.last - (this.beaten ?? this.last), 0, 0.05), camera, this.state === 'fly', this.effort);
    this.beaten = this.last;
    this.sea.paint(renderer, scene, camera, [this.root, this.group], this.airy);
  }

  photograph() {
    this.sea.live();
  }
}
