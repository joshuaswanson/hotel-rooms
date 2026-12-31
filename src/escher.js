import * as THREE from 'three';
import { Atlas, Footing } from './atlas.js';
import { EndlessPrint, lattice } from './endless.js';
import { Falls } from './falls.js';
import { Flock } from './flock.js';
import { hangFrom } from './geometry.js';
import { ROOMS } from './layout.js';
import { Reptiles } from './reptiles.js';
import { Walkers } from './walkers.js';

const KEEP = 0.36, OVERHEAD = new THREE.Vector3(0, -1, 0);

/** Candle flames that rise towards whatever is up where the candle stands. */
function flames(spots, up) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 2, 0, -1, 2, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(new Float32Array(spots.flat()), 3));
  geometry.instanceCount = spots.length;
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uUp: { value: up } },
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; varying vec2 vUv; varying float vSeed; uniform vec3 uUp;
      void main() { vUv = position.xy; vSeed = dot(aSpot, vec3(12.3, 7.1, 31.7)); vec3 side = normalize(cross(uUp, cameraPosition - aSpot)); gl_Position = projectionMatrix * viewMatrix * vec4(aSpot + side * position.x * 0.045 + uUp * (position.y * 0.045 - 0.026), 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vSeed; uniform float uTime;
      void main() {
        float sway = 0.05 * sin(uTime * 2.7 + vSeed) * sin(uTime * 1.3 + vSeed * 2.0), h = (vUv.y - 0.56) / (0.72 + 0.05 * sin(uTime * 5.3 + vSeed)), x = vUv.x - sway * max(h, 0.0) * 1.6;
        float width = 0.29 * pow(max(h, 0.0), 0.5) * pow(max(1.0 - h, 0.0), 0.75), body = smoothstep(width, width * 0.35, abs(x)) * step(0.0, h) * step(h, 1.0);
        vec3 colour = mix(vec3(0.07, 0.15, 0.66), vec3(6.5, 4.1, 1.6), smoothstep(0.02, 0.4, h)) * body;
        float halo = exp(-6.0 * dot(vec2(x, (vUv.y - 0.95) * 0.8), vec2(x, (vUv.y - 0.95) * 0.8))) * smoothstep(1.0, 0.5, max(abs(vUv.x), abs(vUv.y - 1.0)));
        gl_FragColor = vec4(colour + halo * vec3(0.30, 0.15, 0.05), 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}

/** A house where every wall is somebody's floor. */
export class Escher {
  constructor({ files, interiors, sounds }) {
    const { facts, marble, escher } = files, part = (name) => marble.getObjectByName(name), { doorZ } = ROOMS.escher;
    this.group = new THREE.Group();
    this.sounds = sounds;
    this.atlas = new Atlas(facts);
    this.atlas.places.terrace.gates.push({ x: 0, z: 0, ax: -1, az: 0, half: 0.22 });
    this.footing = new Footing(this.atlas);
    this.centre = new THREE.Vector3(12.35, 3, doorZ);
    this.falls = new Falls({ duct: facts.duct, wheel: facts.wheel, mill: hangFrom(escher.getObjectByName('millwheel'), new THREE.Vector3(...facts.wheel.at)), interior: interiors.escher });
    this.flock = new Flock({ swans: [0, 1, 2].map((k) => part(`swan_${k}`)), plan: facts.swans, doorZ, interior: interiors.marble, onFlap: (far, near) => sounds.wingbeat(far, near) });
    this.reptiles = new Reptiles({ lizards: [0, 1, 2].map((k) => part(`reptile_${k}`)), plan: facts.reptiles, crawl: facts.crawl, interior: interiors.marble });
    this.walkers = new Walkers(this.atlas, Object.fromEntries(['pelvis', 'chest', 'head', 'upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot'].map((name) => [name, part(`figure_${name}`)])));
    this.flames = flames(facts.flames, OVERHEAD);
    this.print = new EndlessPrint(facts.picture);
    const [x, y, z, size] = facts.ball;
    this.ball = new THREE.Mesh(new THREE.SphereGeometry(size, 96, 64), new THREE.MeshBasicMaterial({ color: 0xe9e4dc }));
    this.ball.position.set(x, y, z);
    this.group.add(marble, lattice(files.lattice, files.lattice_window, this.centre), this.falls.group, this.flock.group, this.reptiles.group, this.walkers.group, this.flames, this.print.mesh, this.ball);
    this.partitions = [];
    this.last = null;
    this.player = new THREE.Vector3(0, -50, 0);
    this.turn = (angle) => this.turned(angle);
  }

  resize(height) {
    this.falls.resize(height);
  }

  /** The mirror ball and the print each show the finished room. */
  photograph(renderer, scene) {
    const cube = new THREE.WebGLCubeRenderTarget(1024, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), camera = new THREE.CubeCamera(0.02, 900, cube);
    this.ball.visible = false;
    camera.position.copy(this.ball.position);
    camera.update(renderer, scene);
    this.ball.visible = true;
    this.ball.material.envMap = cube.texture;
    this.ball.material.needsUpdate = true;
    this.print.photograph(renderer, scene, 5.2, 0.35);
  }

  /** On the other floors the hotel's own walls mean nothing. */
  get apart() {
    return this.away;
  }

  floor() {
    return 0;
  }

  /** Whoever steps onto another floor keeps looking the way they were looking, though the compass has changed under them. */
  turned(angle) {
    const { walker } = this;
    if (!walker) return;
    const { x, y } = walker.velocity, c = Math.cos(angle), s = Math.sin(angle);
    walker.yaw += angle, walker.look.x += angle;
    walker.velocity.set(x * c + y * s, y * c - x * s);
  }

  confine(position) {
    const { footing } = this;
    footing.confine(position, this.turn);
    const [x, z] = footing.local(position), { across, up, along } = footing.place.frame(x, z, _frame), here = footing.place.point(x, z, _here);
    for (const figure of this.walkers.figures) {
      const gap = here.distanceTo(figure.spot);
      if (gap > KEEP || gap < 1e-3 || figure.up.dot(up) < 0.7) continue;
      const push = _push.copy(here).sub(figure.spot).multiplyScalar((KEEP - gap) / gap), aside = Math.sign(push.dot(figure.aside)) || 1;
      push.addScaledVector(figure.aside, aside * (KEEP - gap) * 0.6);
      const pushed = footing.place.allow(x + push.dot(across), z + push.dot(along), [x, z]);
      footing.put(position, pushed);
    }
  }

  underfoot() {
    return this.footing.place.ground === 'water' ? 'water' : 'stone';
  }

  drift(camera, player) {
    this.walker = player;
    const { x, z } = player.position, { doorZ } = ROOMS.escher;
    if (this.footing.place !== this.atlas.places.terrace && Math.hypot(x, z - doorZ) < 2.2) this.footing.leave();
    this.away = this.footing.place !== this.atlas.places.terrace || x > 3 || Math.abs(z - doorZ) > 2;
    this.footing.carry(camera, player.position);
    this.player.copy(this.footing.spot);
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : Math.min(Math.max(time - this.last, 0), 0.1);
    this.last = time;
    this.flock.update(time, eye);
    this.reptiles.update(time);
    this.walkers.update(delta, this.player);
    this.falls.update(time);
    this.print.update(time);
    this.flames.material.uniforms.uTime.value = time;
    this.sounds.plunging = 1 / (1 + (this.falls.distance(eye) / 3.2) ** 2);
  }
}
const _frame = { across: new THREE.Vector3(), up: new THREE.Vector3(), along: new THREE.Vector3() }, _here = new THREE.Vector3(), _push = new THREE.Vector3();
