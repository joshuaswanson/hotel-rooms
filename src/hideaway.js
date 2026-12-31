import * as THREE from 'three';
import { at, place } from './crossing.js';
import { hangFrom, meshesOf } from './geometry.js';
import { NOISE } from './glsl.js';
import { Moths } from './moths.js';

const REACH = 2.6;
const { clamp, smoothstep, lerp, degToRad } = THREE.MathUtils;
const LAMPS = /^(lantern_pane|moth_lamp|desk_lamp_bulb|oil_flame)$/, FUNGI = /^glow_/;
/** Seconds the blinds take to come down, and eyes take to get used to the dark. */
const BLINDS = 2.4, DARK = 5.5;
const BARE = 0.035, GLOW = 1.8;

/** Something that answers when it is touched. */
class Touched {
  constructor(where, use) {
    Object.assign(this, { where, use, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3() });
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}
}

/** What the lamp switch does to the baked light of the round room; its outside is left alone. */
export const nightfall = (glowMap, { hub, wall, roof }) => {
  const [crown, slope] = roof, tree = at(...hub);
  const uniforms = { uGlowMap: { value: glowMap }, uGlow: { value: 0 }, uShaded: { value: 1 }, uTree: { value: tree } };
  return {
    uniforms,
    code: 'uniform sampler2D uGlowMap; uniform float uGlow, uShaded; uniform vec3 uTree;',
    light: /* glsl */ `
      vec3 fromTree = vWorld - uTree; float bole = length(fromTree.xz);
      float indoors = (1.0 - smoothstep(${(wall - 0.03).toFixed(3)}, ${(wall + 0.03).toFixed(3)}, bole)) * step(-0.06, fromTree.y) * step(fromTree.y, ${(crown + 0.012).toFixed(3)} - ${slope.toFixed(4)} * (bole - 1.0));
      shade = mix(1.0, uShaded, indoors);
      windowLight *= shade;
      lampLight += texture2D(uGlowMap, bakedUv).rgb * uGlow;`,
    apply: /* glsl */ `
      if (uGlow > 0.001 && bole < 1.2 && fromTree.y > 0.06 && indoors > 0.5) {
        float turn_ = atan(fromTree.z, fromTree.x);
        vec3 grain = vec3(cos(turn_) * 1.1, fromTree.y * 0.9, sin(turn_) * 1.1) * 2.6 + 0.35 * noise3(vWorld * 6.0);
        float first = abs(noise3(grain) - 0.5), second = abs(noise3(grain * 2.7 + 9.0) - 0.5);
        float vein = (1.0 - smoothstep(0.0, 0.014, first)) + 0.55 * (1.0 - smoothstep(0.0, 0.020, second)) * (1.0 - smoothstep(0.05, 0.16, first)) + 0.10 * (1.0 - smoothstep(0.0, 0.09, first));
        float patch_ = smoothstep(0.34, 0.6, noise3(vWorld * vec3(1.6, 0.9, 1.6) + 5.0)) * (0.35 + 0.65 * noise3(vWorld * 38.0));
        float pulse = 0.8 + 0.2 * sin(uTime * 0.5 + fromTree.y * 2.0 + turn_ * 2.0);
        gl_FragColor.rgb += vec3(0.04, 0.46, 0.22) * vein * patch_ * pulse * uGlow * 0.15;
      }`,
  };
};

/** A roll of split cane at the head of a window, let down as far as `drop` of the way. */
class Blind {
  constructor({ at: head, turn, wide, tall }, uniforms) {
    this.tall = tall;
    this.uDrop = { value: 0 };
    const cane = (length) => new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { ...uniforms, uDrop: length },
      vertexShader: 'varying vec2 vAt; varying vec3 vNormal; uniform float uDrop; void main() { vAt = vec2(position.x, uv.y * uDrop); vNormal = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vAt; varying vec3 vNormal; uniform float uLit, uGlow; uniform vec3 uFlash; ${NOISE}
        void main() {
          float slat = vAt.y / 0.0085, row = floor(slat), over = fract(slat) - 0.5;
          float own = hash31(vec3(row, 3.0, 7.0)), streak = noise3(vec3(vAt.x * 9.0, row * 3.7, 1.0));
          vec3 colour = mix(vec3(0.30, 0.17, 0.07), vec3(0.52, 0.36, 0.17), 0.65 * own + 0.35 * streak);
          float round_ = 0.55 + 0.45 * sqrt(max(1.0 - 3.4 * over * over, 0.0)), chink = smoothstep(0.44, 0.5, abs(over)) * step(0.35, own);
          float blur = fwidth(slat); round_ = mix(round_, 0.86, smoothstep(0.3, 1.0, blur)); chink *= 1.0 - smoothstep(0.15, 0.6, blur);
          float string = min(abs(abs(vAt.x) - 0.36), abs(vAt.x)); if (string < 0.004) colour = vec3(0.45, 0.38, 0.26);
          vec3 light_ = vec3(1.0, 0.62, 0.32) * 0.16 * uLit + vec3(0.1, 0.6, 0.35) * 0.012 * uGlow;
          gl_FragColor = vec4(colour * round_ * light_ + chink * (vec3(0.016, 0.022, 0.026) + uFlash * vec3(0.10, 0.13, 0.17)), 1.0);
        }`,
    });
    this.group = new THREE.Group();
    this.group.position.copy(at(...head));
    this.group.rotation.y = Math.atan2(Math.cos(degToRad(turn)), -Math.sin(degToRad(turn)));
    this.leaf = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall).translate(0, -tall / 2, 0), cane(this.uDrop));
    this.roll = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, wide, 20).rotateZ(Math.PI / 2), cane({ value: 0.35 }));
    this.group.add(this.leaf, this.roll);
    this.hang(0);
  }

  hang(share) {
    const drop = lerp(0.05, this.tall, share), thick = Math.sqrt(0.018 ** 2 + ((this.tall - drop) * 0.0045) / Math.PI);
    this.uDrop.value = drop;
    this.leaf.scale.y = drop / this.tall;
    this.roll.position.set(0, -drop, 0);
    this.roll.scale.set(1, thick, thick);
  }
}

/** Fungus gnats' larvae under the thatch, each with its sticky thread hanging in the dark. */
function glowworms(tree, [crown, slope], uniforms, count = 900) {
  const spots = [], seeds = [], threads = [], ends = [];
  for (let k = 0; k < count; k++) {
    const reach = Math.sqrt(1.2 ** 2 + (3.15 ** 2 - 1.2 ** 2) * Math.random()), turn = Math.random() * 6.2832, bright = Math.random() ** 2.2;
    const x = tree.x + reach * Math.cos(turn), z = tree.z + reach * Math.sin(turn), y = tree.y + crown - slope * (reach - 1) - 0.05 - 0.05 * Math.random();
    spots.push(x, y, z), seeds.push(Math.random(), bright);
    const long = 0.05 + 0.17 * Math.random();
    threads.push(x, y, z, x, y - long, z), ends.push(1, bright, 0, bright);
  }
  const buffer = (positions, name, values) => new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(positions, 3)).setAttribute(name, new THREE.Float32BufferAttribute(values, 2));
  const shared = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms };
  const points = new THREE.Points(buffer(spots, 'aSeed', seeds), new THREE.ShaderMaterial({
    ...shared,
    vertexShader: /* glsl */ `
      attribute vec2 aSeed; uniform float uTime, uGlow, uPixels; varying float vGlow;
      void main() {
        vec4 view = viewMatrix * vec4(position, 1.0);
        vGlow = uGlow * (0.35 + 0.95 * aSeed.y) * (0.82 + 0.18 * sin(uTime * (0.4 + aSeed.x) + aSeed.x * 40.0)) * smoothstep(aSeed.x * 0.75, aSeed.x * 0.75 + 0.25, uGlow);
        gl_Position = uGlow < 0.002 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * view;
        gl_PointSize = clamp(uPixels * (0.03 + 0.05 * aSeed.y) / -view.z, 3.0, 90.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vGlow;
      void main() {
        float r = length(gl_PointCoord - 0.5) * 2.0;
        gl_FragColor = vec4(vec3(0.16, 0.78, 1.0) * (exp(-r * r * 60.0) * 9.0 + exp(-r * r * 7.0) * 0.30 * smoothstep(1.0, 0.6, r)) * vGlow, 1.0);
      }`,
  }));
  const silk = new THREE.LineSegments(buffer(threads, 'aEnd', ends), new THREE.ShaderMaterial({
    ...shared,
    vertexShader: 'attribute vec2 aEnd; uniform float uGlow; varying vec2 vEnd; varying float vY; void main() { vEnd = aEnd; vY = position.y; gl_Position = uGlow < 0.002 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec2 vEnd; varying float vY; uniform float uGlow; void main() { float bead = pow(0.5 + 0.5 * sin(vY * 700.0), 6.0); gl_FragColor = vec4(vec3(0.10, 0.42, 0.55) * uGlow * vEnd.x * (0.04 + 0.22 * bead) * (0.3 + vEnd.y), 1.0); }',
  }));
  for (const thing of [points, silk]) thing.frustumCulled = false, (thing.renderOrder = 7);
  return [points, silk];
}

/** A frog that breathes, looks round now and then, and answers a tap on the glass. */
class Frog {
  constructor(pivot, { tank, wide, tall }, call) {
    Object.assign(this, { pivot, call, base: pivot.position.y, turn: 0, from: 0, to: 0, began: -9, next: 26 + 25 * Math.random(), beat: 5 + 3 * Math.random(), time: 0 });
    this.touch = new Touched(new THREE.Box3().setFromCenterAndSize(at(...tank), new THREE.Vector3(wide, tall, 0.46)), () => this.hop(true));
  }

  hop(called = false) {
    if (this.time < this.began + 0.5) return;
    Object.assign(this, { began: this.time, from: this.to, to: clamp(this.to + (Math.random() < 0.5 ? -1 : 1) * (0.4 + 0.7 * Math.random()), -1.3, 1.3), next: this.time + 12 + 30 * Math.random() });
    if (called) this.call(0.26);
  }

  update(time) {
    this.time = time;
    if (time > this.next) this.hop();
    const t = clamp((time - this.began) / 0.3, 0, 1);
    this.pivot.rotation.y = lerp(this.from, this.to, t);
    this.pivot.position.y = this.base + 0.24 * t * (1 - t);
    const breath = 1 + 0.014 * Math.sin(time * this.beat);
    this.pivot.scale.set(1 / Math.sqrt(breath), breath, 1 / Math.sqrt(breath));
  }
}

/** The guest's round room at the end of the rope bridge. Its lamp switch brings down the blinds and puts out every light, and what glows comes up. */
export class Hideaway {
  constructor({ house, facts, interior, night, moths, sizes, sounds, crossing, flash }) {
    const { hub, roof, sheet, switchTurn } = facts, tree = at(...hub), radial = (degrees) => new THREE.Vector3(-Math.cos(degToRad(degrees)), 0, Math.sin(degToRad(degrees)));
    Object.assign(this, { interior, night, sounds, crossing, wanted: 1, lamp: 1, closed: 0, dark: 0, last: null, ambient: new THREE.Vector3() });
    this.gains = { lamps: interior.uniforms.uLamps.value, window: interior.uniforms.uWindow.value };
    this.lights = [], this.fungi = [];
    for (const material of new Set(meshesOf(house).flatMap((mesh) => mesh.material))) {
      if (LAMPS.test(material.name)) this.lights.push([material, material.emissiveIntensity]);
      if (FUNGI.test(material.name)) this.fungi.push([material, material.emissiveIntensity]);
    }
    this.panes = interior.glass.map((material) => [material.uniforms.uStrength, material.uniforms.uStrength.value]);
    this.uniforms = { uTime: { value: 0 }, uGlow: { value: 0 }, uLit: { value: 1 }, uPixels: { value: 900 }, uFlash: flash };
    this.blinds = facts.windows.map((window_) => new Blind(window_, this.uniforms));
    const out = radial(sheet.turn).negate();
    this.moths = new Moths({ picture: moths, sizes, lamp: at(...facts.lamp), hub: tree, ceiling: (reach) => roof[0] - roof[1] * (reach - 1), sheet: { at: at(...sheet.at), out, along: new THREE.Vector3(0, 1, 0).cross(out), wide: sheet.wide, tall: sheet.tall } });
    this.frogs = facts.frogs.map((frog, k) => new Frog(hangFrom(house.getObjectByName(`frog_${k}`), at(...frog.at)), frog, (level) => sounds.croak(k, level)));
    this.lever = hangFrom(house.getObjectByName('switch_lever'), at(...facts.switch));
    const inward = radial(switchTurn).negate();
    this.axis = new THREE.Vector3(0, 1, 0).cross(inward);
    this.switch = new Touched(new THREE.Box3().setFromCenterAndSize(at(...facts.switch).add(new THREE.Vector3(0, 0.05, 0)), new THREE.Vector3(0.3, 0.4, 0.3)), () => this.flip());
    this.touched = [this.switch, ...this.frogs.map((frog) => frog.touch)];
    this.group = new THREE.Group();
    this.group.add(this.moths.group, ...this.blinds.map((blind) => blind.group), ...glowworms(tree, roof, this.uniforms));
  }

  flip() {
    this.wanted = 1 - this.wanted;
    this.sounds.knifeSwitch(this.wanted);
    this.sounds.rattle(this.wanted ? 1.4 : BLINDS);
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05), { uniforms, interior, night } = this, off = 1 - this.wanted;
    this.last = time;
    this.lamp += (this.wanted - this.lamp) * (1 - Math.exp(-delta * (off ? 14 : 7)));
    if (Math.abs(this.lamp - this.wanted) < 0.002) this.lamp = this.wanted;
    this.closed = clamp(this.closed + (delta * (off ? 1 : -1.7)) / BLINDS, 0, 1);
    this.dark = clamp(this.dark + (off ? (delta * smoothstep(this.closed, 0.4, 1)) / DARK : -delta * 1.8), 0, 1);
    const glow = smoothstep(this.dark, 0, 1), down = smoothstep(this.closed, 0, 1), lit = this.lamp;
    this.glow = glow;
    interior.uniforms.uLamps.value = this.gains.lamps * lit;
    night.uGlow.value = GLOW * glow;
    night.uShaded.value = lerp(1, BARE, down);
    for (const [material, bright] of this.lights) material.emissiveIntensity = bright * lit;
    for (const [material, bright] of this.fungi) material.emissiveIntensity = bright * glow;
    for (const [strength, usual] of this.panes) strength.value = usual * lerp(0.03, 1, lit);
    for (const material of interior.probeMaterials) material.envMapIntensity = lerp(0.03 + 0.03 * glow, 1, lit * 0.8 + 0.2 * (1 - down));
    for (const blind of this.blinds) blind.hang(down);
    Object.assign(uniforms.uTime, { value: time }), (uniforms.uGlow.value = glow), (uniforms.uLit.value = lit);
    this.lever.quaternion.setFromAxisAngle(this.axis, lerp(2.75, 0.2, smoothstep(this.lamp, 0, 1)));
    this.ambient.set(0.12, 0.075, 0.045).multiplyScalar(lit).add(new THREE.Vector3(0.012, 0.017, 0.02).multiplyScalar(1 - down)).add(new THREE.Vector3(0.002, 0.012, 0.009).multiplyScalar(glow));
    this.moths.update(time, lit, this.ambient, eye);
    for (const frog of this.frogs) frog.update(time);
    const indoors = this.crossing.indoors(...place(eye.x, eye.z));
    this.sounds.muffled = indoors * lerp(0.55, 0.78, down);
    this.sounds.whirring = this.moths.whirr * indoors;
  }
}
