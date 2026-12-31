import * as THREE from 'three';
import { candleFlames } from './candles.js';
import { Crowd } from './dead.js';
import { hangFrom } from './geometry.js';
import { NOISE } from './glsl.js';
import { DEPTH, LAMP_VIEW, Street, at, beam, lampEye } from './street.js';

const SOLID = 28, WALKING = 29, PASSING = 27;
const HALF = 3.2;
const PAPER = { u0: 4.15, u1: 5.35, z0: 0.95, z1: 2.1 };
const FACE_X = at(DEPTH, 0, 0).x;

/** Furniture that arrived clean, seen after years of damp and hands. */
export const GRIME = {
  around: /^(Sofa|painted_wooden|medical_box|plastic_|cardboard|old_bed|oldvelvet|ticking|wooden_crate|insulation)/,
  code: /* glsl */ `
    ${NOISE}
    vec3 soiled(vec3 colour, vec3 spot) {
      float stain = smoothstep(0.36, 0.62, fbm(spot * 3.1 + 7.0, 5)), speck = smoothstep(0.5, 0.72, fbm(spot * 17.0, 3));
      float low = smoothstep(0.55, 0.0, spot.y);
      return colour * mix(vec3(0.60, 0.55, 0.45), vec3(0.20, 0.155, 0.10), clamp(0.72 * stain + 0.35 * speck + 0.45 * low, 0.0, 1.0));
    }`,
  apply: 'gl_FragColor.rgb = soiled(gl_FragColor.rgb, vWorld);',
};

/** Marks everything that hides the air behind it. */
export function solidFor(root) {
  root.traverse((node) => node.isMesh && !node.material.transparent && node.layers.enable(SOLID));
}

const flatBlack = new THREE.MeshBasicMaterial({ color: 0, side: THREE.DoubleSide });

/** Runs `draw` with the scene stripped to plain shapes on one layer. */
function silhouettes(renderer, scene, target, camera, layer, backdrop) {
  const { background, overrideMaterial } = scene;
  const before = renderer.getRenderTarget();
  const clear = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
  camera.layers.set(layer);
  scene.background = null;
  scene.overrideMaterial = flatBlack;
  renderer.setClearColor(backdrop, 1);
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, camera);
  renderer.setRenderTarget(before);
  renderer.setClearColor(clear, alpha);
  Object.assign(scene, { background, overrideMaterial });
}

function depthTarget(width, height) {
  const depthTexture = new THREE.DepthTexture(width, height, THREE.UnsignedIntType);
  return new THREE.WebGLRenderTarget(width, height, { depthTexture, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
}

/** Lamplight hanging in the dust, marched at half size and laid over the picture. */
class Shafts {
  constructor() {
    this.depth = depthTarget(2, 2);
    this.air = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, depthBuffer: false });
    this.eye = new THREE.PerspectiveCamera();
    const triangle = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.march = new THREE.Mesh(triangle, new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      uniforms: { ...beam, uDepth: { value: this.depth.depthTexture }, uUnproject: { value: new THREE.Matrix4() }, uEye: { value: new THREE.Vector3() }, uTime: { value: 0 } },
      vertexShader: 'varying vec2 vSpot; void main() { vSpot = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vSpot; uniform highp sampler2D uDepth; uniform mat4 uUnproject; uniform vec3 uEye; uniform float uTime;
        ${LAMP_VIEW}
        ${NOISE}
        void main() {
          float z = texture2D(uDepth, vSpot * 0.5 + 0.5).r;
          vec4 far = uUnproject * vec4(vSpot, z * 2.0 - 1.0, 1.0);
          vec3 way = far.xyz / far.w - uEye;
          float whole = length(way);
          vec3 ray = way / whole;
          vec3 low = vec3(${FACE_X.toFixed(3)}, 0.0, ${at(0, -HALF, 0).z.toFixed(3)}), high = vec3(${at(0.02, 0, 0).x.toFixed(3)}, 2.8, ${at(0, HALF, 0).z.toFixed(3)});
          vec3 safe = ray + vec3(lessThan(abs(ray), vec3(1e-4))) * 1e-4;
          vec3 a = (low - uEye) / safe, b = (high - uEye) / safe;
          vec3 first = min(a, b), last = max(a, b);
          float from = max(max(max(first.x, first.y), first.z), 0.0), to = min(min(min(last.x, last.y), last.z), whole);
          float glow = 0.0;
          if (to > from) {
            const int STEPS = 30;
            float stride = (to - from) / float(STEPS);
            float start = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
            for (int k = 0; k < STEPS; k++) {
              vec3 spot = uEye + ray * (from + (float(k) + start) * stride);
              vec4 seen = fromLamp(spot);
              if (any(greaterThan(abs(seen.xy - 0.5), vec2(0.5)))) continue;
              float open_ = step(seen.w - 0.03, lampRange(texture2D(uStill, seen.xy).r));
              if (open_ < 0.5) continue;
              float dust = 0.55 + 0.9 * noise3(spot * vec3(1.6, 2.2, 1.6) + vec3(uTime * 0.05, -uTime * 0.03, uTime * 0.02));
              vec3 gap = uLampAt - spot;
              float toward = dot(ray, normalize(gap));
              glow += texture2D(uMoving, seen.xy).r * dust * stride / dot(gap, gap) * (0.7 + 0.7 * pow(max(toward, 0.0), 5.0));
            }
          }
          gl_FragColor = vec4(LAMP_COLOUR * uLampPower * glow * 4.2, 1.0);
        }`,
    }));
    this.march.frustumCulled = false;
    this.march.layers.set(SOLID);
    this.stage = new THREE.Scene().add(this.march);
    this.veil = new THREE.Mesh(triangle, new THREE.ShaderMaterial({
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: { uAir: { value: this.air.texture }, uTexel: { value: new THREE.Vector2() } },
      vertexShader: 'varying vec2 vSpot; void main() { vSpot = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vSpot; uniform sampler2D uAir; uniform vec2 uTexel;
        void main() {
          vec3 sum = vec3(0.0);
          for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) sum += texture2D(uAir, vSpot + (vec2(x, y) * 1.4) * uTexel).rgb;
          gl_FragColor = vec4(sum / 9.0, 1.0);
        }`,
    }));
    this.veil.frustumCulled = false;
    this.veil.renderOrder = 50;
    this.veil.visible = false;
    this.size = new THREE.Vector2();
  }

  render(renderer, scene, camera, time) {
    renderer.getDrawingBufferSize(this.size).multiplyScalar(0.5).floor();
    if (this.air.width !== this.size.x || this.air.height !== this.size.y) {
      this.depth.setSize(this.size.x, this.size.y);
      this.air.setSize(this.size.x, this.size.y);
      this.veil.material.uniforms.uTexel.value.set(1 / this.size.x, 1 / this.size.y);
    }
    this.eye.copy(camera, false);
    camera.updateMatrixWorld();
    silhouettes(renderer, scene, this.depth, this.eye, SOLID, 0);
    const { uUnproject, uEye, uTime } = this.march.material.uniforms;
    uUnproject.value.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
    uEye.value.setFromMatrixPosition(camera.matrixWorld);
    uTime.value = time;
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(this.air);
    renderer.render(this.stage, this.eye);
    renderer.setRenderTarget(before);
    this.veil.visible = true;
  }
}

/** Specks that only show where lamplight finds them. */
function motes(count) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const low = at(DEPTH, -HALF, 0), high = at(0.2, HALF, 2.6);
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { ...beam, uTime: { value: 0 }, uPixel: { value: 0.001 } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime, uPixel; varying float vLit;
      ${LAMP_VIEW}
      void main() {
        vec3 low = vec3(${low.toArray().map((n) => n.toFixed(3)).join(', ')}), high = vec3(${high.toArray().map((n) => n.toFixed(3)).join(', ')});
        vec3 drift = vec3(0.011, -0.009 - 0.011 * aSeed.w, 0.007) * uTime + 0.03 * sin(uTime * 0.35 + aSeed.wxy * 40.0);
        vec3 spot = low + fract(aSeed.xyz + drift / (high - low)) * (high - low);
        vec4 seen = fromLamp(spot);
        bool inside = all(lessThan(abs(seen.xy - 0.5), vec2(0.5)));
        vLit = inside ? step(seen.w - 0.03, lampRange(texture2D(uStill, seen.xy).r)) * texture2D(uMoving, seen.xy).r * uLampPower : 0.0;
        vec4 view = viewMatrix * vec4(spot, 1.0);
        float size = 0.0026 * (0.5 + aSeed.w) / (uPixel * -view.z);
        gl_PointSize = clamp(size, 1.5, 7.0);
        vLit *= min(1.0, size / 1.5) * smoothstep(0.25, 0.8, -view.z) * (0.6 + 0.4 * sin(uTime * (0.6 + aSeed.x) + aSeed.y * 30.0));
        gl_Position = vLit > 0.01 ? projectionMatrix * view : vec4(2.0, 2.0, 2.0, 1.0);
      }`,
    fragmentShader: 'varying float vLit; void main() { gl_FragColor = vec4(vec3(0.62, 0.85, 0.78) * 0.55 * vLit * smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5)), 1.0); }',
  }));
  points.frustumCulled = false;
  points.renderOrder = 7;
  return points;
}

/** Grit shaken loose whenever something hits the boards. */
function grit(count) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uAge: { value: 9 }, uFrom: { value: new THREE.Vector3() }, uPixel: { value: 0.001 } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uAge, uPixel; uniform vec3 uFrom; varying float vShow;
      void main() {
        float age = max(uAge - aSeed.w * 0.25, 0.0), heavy = 0.35 + 0.65 * aSeed.x;
        vec3 spot = uFrom + vec3(0.05 + 0.32 * aSeed.y * age, (aSeed.z - 0.5) * 0.9 - 0.9 * heavy * age * age, (aSeed.x + aSeed.y - 1.0) * 1.1);
        vec4 view = viewMatrix * vec4(spot, 1.0);
        gl_PointSize = clamp((0.002 + 0.005 * aSeed.y) / (uPixel * -view.z), 1.0, 9.0);
        vShow = step(0.001, age) * smoothstep(1.5, 0.5, age) * step(0.0, spot.y);
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: 'varying float vShow; void main() { gl_FragColor = vec4(vec3(0.085, 0.09, 0.08), vShow * 0.75 * smoothstep(0.5, 0.15, length(gl_PointCoord - 0.5))); }',
  }));
  points.frustumCulled = false;
  points.renderOrder = 7;
  return points;
}

/** Old newspaper with the street behind it, and whoever is passing. */
class PaperedWindow {
  constructor(house) {
    this.target = new THREE.WebGLRenderTarget(256, 256, { type: THREE.UnsignedByteType });
    const wide = PAPER.u1 - PAPER.u0, tall = PAPER.z1 - PAPER.z0;
    this.eye = new THREE.OrthographicCamera(-wide / 2, wide / 2, tall / 2, -tall / 2, 0.02, 1.9);
    this.eye.position.copy(at((PAPER.u0 + PAPER.u1) / 2, HALF + 0.06, (PAPER.z0 + PAPER.z1) / 2));
    this.eye.lookAt(this.eye.position.clone().add(new THREE.Vector3(0, 0, 1)));
    this.eye.updateMatrixWorld();
    this.uniforms = { uShade: { value: this.target.texture }, uLampPower: beam.uLampPower, uTime: { value: 0 }, uNear: { value: 0.5 } };
    const sheets = [];
    house.traverse((node) => node.isMesh && /^news/.test(node.material.name) && sheets.push(node));
    for (const sheet of sheets) sheet.add(new THREE.Mesh(sheet.geometry, this.glow(sheet.material.map)));
  }

  /** What comes through the paper from behind, laid over the print that the room lights. */
  glow(print) {
    const view = new THREE.Matrix4().multiplyMatrices(this.eye.projectionMatrix, this.eye.matrixWorldInverse);
    return new THREE.ShaderMaterial({
      name: 'news_backlit',
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      polygonOffset: true,
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -2,
      uniforms: { ...this.uniforms, uPrint: { value: print }, uView: { value: view } },
      vertexShader: 'varying vec2 vUv_, vSeen; varying float vOut; uniform mat4 uView; void main() { vUv_ = uv; vec4 world = modelMatrix * vec4(position, 1.0); vOut = world.z; vSeen = (uView * world).xy * 0.5 + 0.5; gl_Position = projectionMatrix * viewMatrix * world; }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv_, vSeen; varying float vOut; uniform sampler2D uPrint, uShade; uniform float uLampPower, uTime, uNear;
        ${NOISE}
        float sheet(vec2 centre, vec2 half_, float turn) {
          vec2 off = (vSeen - centre) * vec2(1.2, 1.15);
          off = abs(vec2(off.x * cos(turn) + off.y * sin(turn), off.y * cos(turn) - off.x * sin(turn))) - half_;
          return smoothstep(0.0015, -0.0015, max(off.x, off.y));
        }
        void main() {
          vec2 rim = min(vSeen, 1.0 - vSeen);
          if (min(rim.x, rim.y) < 0.0 || vOut < ${at(0, HALF - 0.1, 0).z.toFixed(3)}) discard;
          float clear = 0.0;
          for (int k = 0; k < 20; k++) {
            float r = sqrt((float(k) + 0.5) / 20.0), a = float(k) * 2.39996;
            clear += texture2D(uShade, vSeen + vec2(cos(a), sin(a)) * r * (0.012 + 0.06 * uNear)).r;
          }
          clear /= 20.0;
          vec2 pane = abs(vec2(vSeen.x - 0.5, vSeen.y - 0.511));
          float bars = min(smoothstep(0.016, 0.026, pane.x) * smoothstep(0.013, 0.024, pane.y), smoothstep(0.03, 0.042, rim.x) * smoothstep(0.031, 0.043, rim.y));
          vec2 fold = vSeen - vec2(0.62, 0.7);
          float pool = exp(-2.4 * dot(fold, fold)) * (0.85 + 0.3 * noise3(vec3(vSeen * 3.0, uTime * 0.1)));
          float layers = sheet(vec2(0.175, 0.268), vec2(0.39, 0.3025), 0.0087) + sheet(vec2(0.792, 0.269), vec2(0.39, 0.3025), -0.0105)
            + sheet(vec2(0.217, 0.778), vec2(0.39, 0.3025), -0.0175) + sheet(vec2(0.817, 0.776), vec2(0.39, 0.3025), 0.014)
            + sheet(vec2(0.533, 0.565), vec2(0.195, 0.3025), 0.0698) + sheet(vec2(1.058, 0.974), vec2(0.135, 0.15), -0.2269);
          vec3 behind = vec3(1.0, 0.86, 0.60) * 0.5 * (0.25 + pool) * pow(0.62, max(layers - 1.0, 0.0)) * (0.35 + 0.65 * uLampPower) * mix(0.09, 1.0, clear) * mix(0.3, 1.0, bars);
          gl_FragColor = vec4(texture2D(uPrint, vUv_).rgb * behind, 1.0);
        }`,
    });
  }

  render(renderer, scene, passerby, time) {
    this.uniforms.uTime.value = time;
    const gap = Math.abs(passerby.root.position.z - this.eye.position.z);
    this.uniforms.uNear.value = THREE.MathUtils.smoothstep(gap, 0.35, 1.3);
    silhouettes(renderer, scene, this.target, this.eye, PASSING, 0xffffff);
  }
}

const DOORWAY = -1.2;

/** Everything nailed over the window and the back door, jolted by whatever strikes it. */
class Planks {
  constructor(house) {
    const nodes = [];
    house.traverse((node) => /^(plank|loose)_\d+$/.test(node.name) && !nodes.includes(node.parent) && nodes.push(node));
    this.hits = [];
    this.list = nodes.map((node) => {
      const box = new THREE.Box3().setFromObject(node), centre = box.getCenter(new THREE.Vector3());
      const pivot = hangFrom(node, centre);
      return {
        pivot,
        home: pivot.position.clone(),
        v: centre.z - at(0, 0, 0).z,
        z: centre.y,
        half: box.getSize(new THREE.Vector3()).length() / 2,
        give: node.name.startsWith('loose') ? 2 : 1,
        pace: 52 + 38 * Math.random(),
        phase: 6.28 * Math.random(),
      };
    });
  }

  hit(v, z, force) {
    this.hits.push({ v, z, force, age: 0 });
  }

  update(delta) {
    for (const hit of this.hits) hit.age += delta;
    this.hits = this.hits.filter(({ age }) => age < 0.9);
    const { clamp } = THREE.MathUtils;
    const near = (door) => this.hits.filter(({ v }) => v < DOORWAY === door);
    const sides = [false, true].map((door) => {
      const hits = near(door);
      return { hits, push: Math.min(0.012, hits.reduce((sum, { force, age }) => sum + 0.012 * force * Math.exp(-7 * age) * Math.sin(28 * age) ** 2, 0)) };
    });
    for (const { pivot, home, v, z, half, give, pace, phase } of this.list) {
      const { hits, push } = sides[+(v < DOORWAY)];
      let tip = 0, lift = 0;
      for (const hit of hits) {
        const share = hit.force * Math.exp(-5.5 * hit.age) * (0.45 + 0.55 * Math.exp(-1.2 * ((v - hit.v) ** 2 + (z - hit.z) ** 2))) * Math.min(1, hit.age * 40);
        tip += 0.016 * share * Math.sin(hit.age * pace + phase);
        lift += 0.005 * share * Math.sin(hit.age * pace * 1.27 + phase * 2);
      }
      pivot.rotation.x = clamp(give * tip, -0.02, 0.02) / half;
      pivot.position.set(home.x + push, home.y + clamp(lift, -0.006, 0.006), home.z);
    }
  }
}

/** The last safe room on the street, and what stands outside it. */
export class Hideout {
  constructor({ house, street, dead, paces, facts, interior, onBang, onGroan, onScratch }) {
    this.group = new THREE.Group();
    this.house = house;
    this.interior = interior;
    this.gain = interior.uniforms.uLamps.value;
    this.windowGain = interior.uniforms.uWindow.value;
    solidFor(house);
    house.traverse(({ material }) => material?.name.startsWith('backpack') && material.color.setScalar(3));
    this.street = new Street(street);
    this.crowd = new Crowd({ bodies: dead, paces, onBang: (one, near) => this.struck(one, near, onBang), onGroan, onScratch: (near, v, z) => (this.planks.hit(v, z, 0.08 + 0.5 * Math.random() ** 3), onScratch(near)), onTug: (v, z) => this.planks.hit(v, z, 0.7) });
    this.crowd.group.traverse((node) => node.isMesh && node.layers.enable(WALKING));
    this.crowd.passerby.root.traverse((node) => node.isMesh && (node.layers.disable(WALKING), node.layers.enable(PASSING)));
    this.street.dress(this.crowd.group, true);
    this.paper = new PaperedWindow(house);
    this.still = depthTarget(2600, 1000);
    this.moving = new THREE.WebGLRenderTarget(1040, 400, { type: THREE.UnsignedByteType });
    beam.uStill.value = this.still.depthTexture;
    beam.uMoving.value = this.moving.texture;
    this.shafts = new Shafts();
    this.motes = motes(900);
    this.grit = grit(150);
    this.flames = candleFlames(facts.flames);
    this.group.add(this.street.group, this.crowd.group, this.shafts.veil, this.motes, this.grit, this.flames);
    const hung = (name, where) => hangFrom(house.getObjectByName(name), where);
    this.planks = new Planks(house);
    this.exit = { leaf: hung('exit_leaf', at(DEPTH, -2.41, 0)), kick: 0 };
    this.bulb = hung('swinging_bulb', at(4, 0.1, 2.75));
    this.last = null;
  }

  struck(one, near, onBang) {
    const { v } = one.place;
    if (v < DOORWAY) this.exit.kick = 1;
    this.planks.hit(v, 1.45, 1);
    this.grit.material.uniforms.uAge.value = 0;
    this.grit.material.uniforms.uFrom.value.copy(at(DEPTH - 0.09, v, 1.45));
    onBang(near);
  }

  resize(height, fov) {
    this.crowd.resize(height, fov);
    this.motes.material.uniforms.uPixel.value = this.grit.material.uniforms.uPixel.value = (2 * Math.tan((fov * Math.PI) / 360)) / height;
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : THREE.MathUtils.clamp(time - this.last, 0, 0.1);
    this.last = time;
    this.time = time;
    this.street.update(time);
    this.crowd.update(time, delta, eye);
    this.motes.material.uniforms.uTime.value = time;
    this.flames.material.uniforms.uTime.value = time;
    this.grit.material.uniforms.uAge.value += delta;
    this.planks.update(delta);
    this.exit.kick = Math.max(0, this.exit.kick - delta * 2.1);
    this.exit.leaf.rotation.y = 0.022 * this.exit.kick ** 2 * Math.sin(time * 71);
    this.bulb.rotation.set(0.045 * Math.sin(time * 0.9), 0, 0.03 * Math.sin(time * 1.13 + 1));
    this.interior.uniforms.uLamps.value = this.gain * (1 + 0.05 * Math.sin(time * 8.3) * Math.sin(time * 3.7) + 0.035 * Math.sin(time * 14.1 + 2) * Math.sin(time * 2.3));
    this.interior.uniforms.uWindow.value = this.windowGain * (0.45 + 0.55 * beam.uLampPower.value);
  }

  /** Whatever stands still only has to be seen from the lamp once. */
  castStill(renderer, scene) {
    const parts = [this.house, this.group], shown = parts.map((part) => part.visible);
    for (const part of parts) part.visible = true;
    silhouettes(renderer, scene, this.still, lampEye, SOLID, 0);
    silhouettes(renderer, scene, this.moving, lampEye, WALKING, 0xffffff);
    parts.forEach((part, k) => (part.visible = shown[k]));
  }

  shade(renderer, scene, camera) {
    silhouettes(renderer, scene, this.moving, lampEye, WALKING, 0xffffff);
    this.paper.render(renderer, scene, this.crowd.passerby, this.time);
    this.shafts.render(renderer, scene, camera, this.time);
  }
}
