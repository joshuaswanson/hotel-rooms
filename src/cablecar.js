import * as THREE from 'three';
import { hangFrom, meshesOf } from './geometry.js';
import { steam } from './kitchen.js';
import { Partition } from './partition.js';
import { MORNING, Ropeway, at, morning, place, surface } from './ropeway.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;
const END = -4.65, EXIT = { from: 1.75, to: 2.65, tall: 2.06, travel: 0.92 };
const REACH = 2.6;
/** The car's way along its rope, in metres to the left of the river, and how it is driven. */
const RUN = { from: -770, to: 690, start: -60, fast: 9, pick: 0.55 };
/** A pendulum six metres long. */
const PULL = 9.81 / 6.3;
/** The glass in the floor, out from the door and to the left. */
const PANE = { from: [1.12, -0.61], to: [3.59, 1.75] };
/** What keeps the car rocking a little even in still air, by over a degree each way. */
const SWAY = 0.0065;
const KETTLE = { at: [0.68, -3.685, 0.88], size: 0.10 };
const VAPOUR = new THREE.Color(0.95, 0.95, 0.95);

const box = (u0, v0, z0, u1, v1, z1) => new THREE.Box3().setFromPoints([at(u0, v0, z0), at(u1, v1, z1)]);
const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });

/** Baked daylight as it is, but for the indoors, where an eye has got used to less. */
export const SHELTER = {
  uniforms: {},
  code: '',
  light: /* glsl */ `
    float outside = max(max(smoothstep(1.46, 1.40, vWorld.x), smoothstep(5.77, 5.80, vWorld.x)), max(max(smoothstep(2.63, 2.66, vWorld.y), smoothstep(-0.035, -0.06, vWorld.y)), step(2.615, vWorld.z)));
    vec3 indoors = windowLight / (1.0 + 0.50 * max(windowLight.r, max(windowLight.g, windowLight.b)));
    indoors = mix(vec3(dot(indoors, vec3(0.3, 0.6, 0.1))), indoors, 0.56);
    lampLight = mix(vec3(dot(lampLight, vec3(0.3, 0.6, 0.1))), lampLight, 0.7);
    windowLight = mix(indoors, windowLight * 0.34, outside);`,
};

/** Out to the open platform, on a rail outside the end wall. */
function wayOut(cabin, facts, sounds) {
  const { from, to, tall, travel } = EXIT, middle = (from + to) / 2;
  const leaf = hangFrom(cabin.getObjectByName('door_porch'), new THREE.Vector3(...facts.exit));
  const home = leaf.position.clone();
  return new Partition({
    half: (to - from) / 2 + 0.1,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [v - END, u - middle]; },
    move: (open) => (leaf.position.x = home.x + travel * open),
    targets: (open) => [open > 0.5 ? box(to - 0.12, END - 0.1, 0, to + 0.3, END + 0.1, tall) : box(from + travel * open, END - 0.05, 0, to, END + 0.05, tall)],
    shut: [footprint(box(from, END - 0.05, 0, to, END + 0.06, 1))],
    ajar: [],
    onMove: () => sounds.screenSlide(),
    onShut: () => sounds.latch(),
  });
}

/** The brass lever: a touch sends the car off, another stops it, and the next sends it back the other way. */
class Driver {
  constructor(lever, facts, sounds) {
    const where = new THREE.Vector3(...facts.lever);
    this.lever = hangFrom(lever, where.clone().setY(where.y - 0.05));
    Object.assign(this, { sounds, where: new THREE.Box3().setFromCenterAndSize(where.clone().setY(where.y + 0.04), new THREE.Vector3(0.34, 0.62, 0.56)), colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3(), way: 1, wanted: 0, speed: 0, along: RUN.start, lean: 0 });
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  use() {
    if (this.wanted) this.halt();
    else this.wanted = this.way;
    this.sounds.lever();
  }

  halt() {
    this.way = -this.wanted;
    this.wanted = 0;
  }

  block() {}

  close() {}

  /** Moves the car on and returns how hard it was pulled. */
  drive(delta) {
    const room = this.wanted > 0 ? RUN.to - this.along : this.along - RUN.from;
    if (this.wanted && room < 0.05 + (this.speed * this.speed) / (2 * RUN.pick)) this.halt(), this.sounds.lever();
    const former = this.speed, goal = this.wanted * RUN.fast;
    this.speed += clamp(goal - former, -RUN.pick * delta, RUN.pick * delta);
    this.along = clamp(this.along + this.speed * delta, RUN.from, RUN.to);
    this.lean += (this.wanted - this.lean) * (1 - Math.exp(-delta * 9));
    this.lever.rotation.x = -0.62 * this.lean;
    return delta ? (this.speed - former) / delta : 0;
  }
}

/** Fir logs burning behind the stove's glass. */
const flames = (where) => surface({
  uniforms: { uHearth: { value: where } },
  vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
  fragmentShader: /* glsl */ `
    varying vec3 vWorld; uniform vec3 uHearth; ${MORNING}
    void main() {
      vec2 p = vec2(vWorld.z - uHearth.z, vWorld.y - uHearth.y) / 0.135;
      vec3 ray = normalize(vWorld - cameraPosition);
      p += ray.zy / max(abs(ray.x), 0.3) * 0.55;
      float up = clamp((p.y + 0.8) / 1.7, 0.0, 1.0), logs = smoothstep(0.30, 0.22, abs(p.y + 0.52 - 0.10 * p.x)) + smoothstep(0.24, 0.17, abs(p.y + 0.22 + 0.16 * p.x)) * step(abs(p.x), 0.75);
      float lump = noise3(vec3(p * 7.0, 1.0)), crack = noise3(vec3(p * vec2(9.0, 22.0), 4.0)), breath = 0.7 + 0.3 * sin(uTime * 1.3 + 7.0 * lump);
      vec3 colour = mix(vec3(0.010, 0.004, 0.002), vec3(0.03, 0.014, 0.008) + vec3(1.3, 0.22, 0.02) * smoothstep(0.52, 0.78, 0.5 * lump + 0.6 * crack) * breath, clamp(logs, 0.0, 1.0));
      vec2 q = vec2(p.x * 1.9 + 0.35 * noise3(vec3(p * 2.0, uTime * 1.1)), p.y * 1.15 - uTime * 1.35);
      float tongue = fbm(vec3(q, uTime * 0.35), 4) * 1.06 + 0.42 - 0.72 * up - 0.45 * p.x * p.x;
      float hot = smoothstep(0.40, 0.86, tongue);
      colour += mix(vec3(1.1, 0.19, 0.015), vec3(2.3, 1.05, 0.24), hot) * smoothstep(0.38, 0.66, tongue);
      gl_FragColor = vec4(colour, 1.0);
    }`,
});

/** Whatever hangs free inside the car finds its own way down. */
class Hanging {
  constructor(node, where, long) {
    Object.assign(this, { pivot: hangFrom(node, where), stiff: 9.81 / long, x: 0, z: 0, vx: 0, vz: 0 });
  }

  swing(delta, tilt, push) {
    this.vx += (-this.stiff * (this.x - tilt.x) - 0.55 * this.vx + push) * delta;
    this.vz += (-this.stiff * (this.z - tilt.z) - 0.55 * this.vz + 0.6 * push) * delta;
    this.x = clamp(this.x + this.vx * delta, -0.5, 0.5);
    this.z = clamp(this.z + this.vz * delta, -0.5, 0.5);
    this.pivot.rotation.set(this.x, 0, this.z);
  }
}

/** Where a hanging thing's top is: the middle of it, as high as it goes. */
function hookOf(node) {
  const { min, max } = new THREE.Box3().setFromObject(node);
  return new THREE.Vector3((min.x + max.x) / 2, max.y - 0.01, (min.z + max.z) / 2);
}

/** A hotel room on a rope between two mountains. */
export class CableCar {
  constructor({ cabin, files, sounds }) {
    const { facts } = files, rooted = (name) => cabin.getObjectByName(name);
    Object.assign(this, { sounds, group: new THREE.Group(), tilt: new THREE.Euler(), pitch: 0, pitching: 0, roll: 0, rolling: 0, last: null });
    this.ropeway = new Ropeway(files);
    this.driver = new Driver(rooted('lever'), facts, sounds);
    this.exit = wayOut(cabin, facts, sounds);
    this.partitions = [this.exit, this.driver];
    this.hung = [];
    cabin.traverse((node) => /^sway_[a-z]+\d+$/.test(node.name) && this.hung.push(node));
    this.hung = this.hung.map((node) => new Hanging(node, hookOf(node), node.name.includes('strap') ? 0.27 : 0.45));
    for (const mesh of meshesOf(cabin)) if (mesh.material.name === 'stovefire') mesh.material = flames(new THREE.Vector3(...facts.stove));
    this.steam = steam(at(...KETTLE.at), KETTLE.size, VAPOUR);
    this.group.add(this.ropeway.group, this.steam);
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (v < END) return 'grating';
    return u > PANE.from[0] && u < PANE.to[0] && v > PANE.from[1] && v < PANE.to[1] ? 'glass' : 'boards';
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05), [u, v] = place(eye.x, eye.z), { driver, exit, sounds, tilt } = this;
    this.last = time;
    exit.update(time, eye);
    const pull = driver.drive(delta), gust = 0.55 + 0.45 * Math.sin(time * 0.13) * Math.sin(time * 0.071 + 2), brisk = Math.abs(driver.speed) / RUN.fast;
    const rough = gust * (Math.sin(time * 1.31) + 0.7 * Math.sin(time * 0.83 + 1)) + brisk * 0.9 * Math.sin(time * 1.21 + 0.5);
    this.pitching += (-PULL * this.pitch - 0.34 * this.pitching - pull / 6.3 + 0.0022 * Math.sin(time * 1.17 + 0.8)) * delta;
    this.pitch += this.pitching * delta;
    this.rolling += (-PULL * this.roll - 0.30 * this.rolling + SWAY * Math.sin(time * 1.25) + 0.0042 * rough) * delta;
    this.roll += this.rolling * delta;
    tilt.set(-this.pitch, 0.0018 * Math.sin(time * 0.21) * gust, -this.roll);
    morning.uTime.value = time;
    morning.uHotelInView.value = Boolean(this.hotelOpen) && u < 0;
    this.ropeway.hang(driver.along, tilt);
    const out = smoothstep(-v, -END - 0.35, -END + 0.35), draught = Math.max(out, exit.openness * 0.35);
    for (const [k, thing] of this.hung.entries()) thing.swing(delta, tilt, draught * 0.35 * Math.sin(time * 2.3 + k * 1.7) * gust);
    this.steam.material.uniforms.uTime.value = time;
    Object.assign(sounds, { aloft: lerp(exit.openness * 0.45, 1, out), hauling: brisk, gusting: gust });
  }
}
