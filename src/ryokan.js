import * as THREE from 'three';
import { Garden } from './garden.js';
import { hangFrom } from './geometry.js';
import { steam } from './kitchen.js';
import { MORNING, at, morning, place, sprays } from './morning.js';
import { Partition } from './partition.js';

const TIP = { rest: -0.32, down: 0.62, fill: 6.5, pour: 1.1, back: 0.34 };
const VAPOUR = new THREE.Color(0.95, 0.92, 0.86);
const SCREENS = { track: 6.028, travel: 1.2215, wide: 1.38, tall: 2.2, dim: 0.62 };
const { smoothstep } = THREE.MathUtils;

/** Paper screens: the morning comes through them, with the shadows of a branch that moves in the wind. */
function screenPaper(sheet) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...morning, uSheet: { value: sheet } },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform sampler2D uSheet; ${MORNING}
      float branch(vec2 p, vec2 middle, float turn, float wide, float blur) {
        vec2 q = p - middle; float sway = 0.03 * sin(uTime * 0.7 + turn * 5.0) + 0.012 * sin(uTime * 1.9 + turn);
        turn += sway; q = vec2(q.x * cos(turn) + q.y * sin(turn), q.y * cos(turn) - q.x * sin(turn)) / wide + vec2(sway * 0.4, 0.0);
        if (max(abs(q.x), abs(q.y)) > 0.5) return 0.0;
        return textureLod(uSheet, (vec2(0.5 + q.x, 0.5 - q.y)) / vec2(4.0, 3.0), blur).a;
      }
      void main() {
        vec3 place = fromWorld(vWorld);
        vec2 p = vec2(place.y, place.z);
        float shade = 0.0;
        for (int k = 0; k < 7; k++) {
          float f = float(k);
          vec2 middle = vec2(-2.9 + 0.9 * f + 0.25 * sin(f * 7.0), 1.95 - 0.75 * abs(sin(f * 2.3)));
          shade = max(shade, branch(p, middle, 0.5 * sin(f * 3.1) - 0.4, 1.15 + 0.5 * fract(f * 0.37), 2.4));
        }
        float fibres = 0.96 + 0.07 * noise3(vec3(p * vec2(45.0, 160.0), 1.0)) + 0.05 * noise3(vec3(p * vec2(190.0, 30.0), 4.0));
        float glow = mix(0.82, 1.12, smoothstep(2.6, 0.4, p.y));
        vec3 through = vec3(1.0, 0.93, 0.80) * glow * (1.0 - 0.42 * shade) * fibres;
        bool outside = cameraPosition.x > vWorld.x;
        gl_FragColor = vec4(outside ? vec3(0.98, 0.95, 0.9) * (0.72 + 0.4 * smoothstep(1.5, 0.5, p.y) * (1.0 - 0.6 * shade)) * fibres : through * uGlow, 1.0);
      }`,
  });
}

const box = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, SCREENS.tall); return new THREE.Box3().setFromPoints([a, b]); };
const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });

/** The two inner screens, which slide together over the way out to the garden. */
function gardenScreens(house, sounds) {
  const { track, travel, wide } = SCREENS;
  const leaves = [['door_garden_left', 1], ['door_garden_right', -1]].map(([name, side]) => ({ leaf: hangFrom(house.getObjectByName(name), at(track, side * travel, 0)), side }));
  return new Partition({
    half: travel,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - track, v]; },
    move: (open) => leaves.forEach(({ leaf, side }) => leaf.position.copy(leaf.parent.worldToLocal(at(track, side * (0.002 + travel * open), 0)))),
    targets: (open) => [-1, 1].map((side) => box(track - 0.04, side * travel * open, track + 0.06, side * (travel * open + wide))),
    shut: [footprint(box(track - 0.05, -travel - 0.1, track + 0.05, travel + 0.1))],
    ajar: [],
    onMove: () => sounds.screenSlide(),
    onShut: () => sounds.screenShut(),
  });
}

/** A room at an inn above the lake, one morning when the cherries are out. */
export class Ryokan {
  constructor({ house, yard, files, interiors, sounds, onTock, onRing }) {
    this.group = new THREE.Group();
    this.garden = new Garden(files);
    const { facts } = files;
    this.steam = steam(new THREE.Vector3(...facts.pot), 0.09, VAPOUR);
    this.flowers = sprays(Float32Array.from(facts.flowers.flatMap(([u, v, z, a, b, c, size, kind], k) => {
      const facing = new THREE.Vector3(a, b, c).cross(new THREE.Vector3(Math.sin(k * 2.4), Math.cos(k * 2.4), 0.6)).normalize();
      return [u, v, z, a, b, c, ...facing, size, kind, 0.0, 0.34];
    })), files, { still: true });
    this.group.add(yard, this.garden.group, this.steam, this.flowers);
    this.chime = hangFrom(house.getObjectByName('chime'), new THREE.Vector3(...facts.chime));
    this.arm = hangFrom(yard.getObjectByName('scarer'), new THREE.Vector3(...facts.scarer));
    this.partition = gardenScreens(house, sounds);
    this.partitions = [this.partition];
    Object.assign(this, { daylight: interiors.ryokan.uniforms.uWindow, bright: interiors.ryokan.uniforms.uWindow.value });
    const paper = screenPaper(files.sprays);
    house.traverse((node) => node.isMesh && node.material.name === 'shojipaper' && (node.material = paper));
    Object.assign(this, { onTock, onRing, chimeAt: new THREE.Vector3(...facts.chime), armAt: new THREE.Vector3(...facts.scarer), phase: 0, rung: 0 });
  }

  floor(x, z) {
    return this.garden.floor(x, z);
  }

  underfoot(x, z) {
    const [u, v] = place(x, z);
    if (u < 1.35) return 'stone';
    if (u < 6.02) return 'tatami';
    return u < 7.45 || this.garden.onBridge(u, v) ? 'boards' : 'moss';
  }

  confine(position) {
    this.garden.confine(position);
  }

  /** Fills, tips, spills, and knocks on its stone as it falls back. */
  tip(time, eye) {
    const cycle = TIP.fill + TIP.pour + TIP.back, age = time % cycle;
    const over = smoothstep(age, TIP.fill, TIP.fill + 0.45), back = Math.max(age - TIP.fill - TIP.pour, 0) / TIP.back;
    const sag = 0.05 * smoothstep(age, TIP.fill * 0.6, TIP.fill);
    const settle = age < 0.5 ? 0.05 * Math.exp(-age * 9) * Math.abs(Math.sin(age * 26)) : 0;
    this.arm.rotation.z = THREE.MathUtils.lerp(TIP.rest + sag + settle, TIP.down, over * (1 - back ** 2));
    this.garden.pouring(over * (1 - back));
    if (age < this.phase) this.onTock(1 / (1 + 0.16 * eye.distanceTo(this.armAt)));
    this.phase = age;
  }

  update(time, eye) {
    morning.uTime.value = time;
    this.partition.update(time, eye);
    const indoors = 1 - smoothstep(place(eye.x, eye.z)[0], SCREENS.track - 0.2, SCREENS.track + 0.4);
    this.daylight.value = this.bright * (1 - (1 - SCREENS.dim) * indoors * (1 - this.partition.openness));
    this.steam.material.uniforms.uTime.value = time;
    this.tip(time, eye);
    const gust = 0.5 + 0.5 * Math.sin(time * 0.23) * Math.sin(time * 0.11 + 1);
    this.chime.rotation.set(0.16 * gust * Math.sin(time * 2.1) + 0.02 * Math.sin(time * 5.3), 0.9 * Math.sin(time * 0.37), 0.13 * gust * Math.sin(time * 1.7 + 1));
    if (gust > 0.62 && time > this.rung) {
      this.rung = time + 1.6 + Math.random() * 6;
      this.onRing(gust / (1 + 0.25 * eye.distanceTo(this.chimeAt)));
    }
    this.garden.update(time);
  }

  resize(height) {
    this.garden.resize(height);
  }
}
