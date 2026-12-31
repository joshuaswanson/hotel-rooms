import * as THREE from 'three';
import { ASH, FACE, Travellers, at, flakes, grey, mist, place, sky, straw } from './ashfall.js';
import { BlastDoor } from './blastdoor.js';
import { hangFrom, meshesOf } from './geometry.js';
import { Partition } from './partition.js';

const { clamp, smoothstep, lerp } = THREE.MathUtils;
const VAULT = 9.76, STAIR = { from: 10.55, rise: 0.175, tread: 0.28, steps: 24 }, TOP = 4.2;
const REACH = 2.6, LIMIT = 23, HEART = [23, 0];
/** The room at the top of the stair, whose walls stop the red light. */
const LOCK = { to: 19.6, half: 1.7 };
/** The steel door at the foot of the stair: how far it swings into the shelter, how wide it is, and the wall it hangs on. */
const HATCH = { swing: THREE.MathUtils.degToRad(143), press: 0.008, wide: 1.2, wall: [9.4, 9.76], half: 0.55 };
const FEED = { wide: 384, tall: 300, every: 0.16 };
const FACE_X = (-1.35 - FACE).toFixed(3);

/** The lamp that is failing, the red one that turns, and whatever the open door lets in. */
export function emergency(files) {
  const spot = files.facts.beacon;
  return {
    uniforms: { ...grey, uAilingMap: { value: files.bunker_flicker }, uBeaconMap: { value: files.bunker_beacon }, uAiling: { value: 1 }, uBeacon: { value: 0.3 }, uTurned: { value: 0 }, uSag: { value: 0 }, uLensAt: { value: new THREE.Vector3(...spot) } },
    code: `uniform sampler2D uAilingMap, uBeaconMap; uniform float uAiling, uBeacon, uTurned, uSag, uDay; uniform vec3 uLensAt; ${ASH}`,
    light: /* glsl */ `
      float outside = smoothstep(${FACE_X} + 0.02, ${FACE_X} - 0.25, vWorld.x);
      lampLight = (lampLight + texture2D(uAilingMap, bakedUv).rgb * uLamps * uAiling) * (1.0 - outside) * (1.0 - uSag * smoothstep(-14.0, -18.5, vWorld.x));
      vec2 fromLens = vWorld.xz - uLensAt.xz;
      float facing = abs(dot(fromLens, vec2(cos(uTurned), sin(uTurned)))) / max(length(fromLens), 0.05), swept = facing * facing; swept *= swept; swept *= swept;
      lampLight += texture2D(uBeaconMap, bakedUv).rgb * uBeacon * (0.22 + 1.9 * swept) * (1.0 - outside);
      windowLight /= 1.0 + 1.6 * max(windowLight.r, max(windowLight.g, windowLight.b));
      windowLight = windowLight * uDay * (1.0 - outside) + outside * vec3(0.50, 0.495, 0.47) * (0.55 + 0.45 * inverseTransformDirection(geometryNormal, viewMatrix).y);
      windowLight += uDay * (1.0 - outside) * vec3(0.30, 0.31, 0.32) * smoothstep(${FACE_X} + 0.9, ${FACE_X}, vWorld.x);`,
    apply: 'gl_FragColor.rgb = throughAsh(gl_FragColor.rgb, vWorld);',
  };
}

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

/** A camera on the headwall, and the old set that shows what it sees, a few pictures a second. */
class Feed {
  constructor(house, where) {
    this.target = new THREE.WebGLRenderTarget(FEED.wide, FEED.tall, { type: THREE.HalfFloatType });
    this.camera = new THREE.PerspectiveCamera(66, FEED.wide / FEED.tall, 0.1, 600);
    this.camera.position.set(...where);
    this.camera.lookAt(at(31, 0.4, 3.9));
    this.next = 0;
    this.material = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: { uPicture: { value: this.target.texture }, uGreyTime: grey.uGreyTime, uLost: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; uniform sampler2D uPicture; uniform float uGreyTime, uLost;
        float rough(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main() {
          vec2 p = vec2(vUv.x, 1.0 - vUv.y), middle = p - 0.5;
          p = 0.5 + middle * (1.0 + 0.10 * dot(middle, middle));
          float t = floor(uGreyTime * 14.0), roll = fract(uGreyTime * 0.11), band = smoothstep(0.10, 0.0, abs(p.y - roll));
          p.x += (rough(vec2(floor(p.y * 110.0), t)) - 0.5) * (0.004 + 0.05 * band * band + 0.25 * uLost);
          float grain = rough(floor(p * vec2(300.0, 230.0)) + t * 1.7) - 0.5;
          float seen = dot(texture2D(uPicture, clamp(p, 0.0, 1.0)).rgb, vec3(0.3, 0.6, 0.1));
          seen = clamp((seen - 0.03) * 2.5, 0.0, 1.0);
          float lines = 0.86 + 0.14 * sin(p.y * 720.0) * smoothstep(0.012, 0.003, fwidth(p.y)), edge = smoothstep(0.72, 0.30, length(middle));
          float shown = mix(seen, 0.5 + grain, clamp(uLost, 0.0, 1.0)) + grain * 0.20 + band * 0.07;
          gl_FragColor = vec4(vec3(0.62, 0.88, 0.74) * max(shown, 0.012) * lines * edge * 0.95, 1.0);
        }`,
    });
    for (const mesh of meshesOf(house)) if (mesh.material.name === 'screen_outside') mesh.material = this.material;
  }

  paint(renderer, scene, group, time) {
    if (time < this.next && time > this.next - 1) return;
    this.next = time + FEED.every;
    const seen = scene.children.map((child) => child.visible), former = renderer.getRenderTarget(), hidden = group.visible;
    for (const child of scene.children) child.visible = child === group;
    renderer.setRenderTarget(this.target);
    renderer.clear();
    renderer.render(scene, this.camera);
    renderer.setRenderTarget(former);
    group.visible = hidden;
    scene.children.forEach((child, index) => (child.visible = seen[index]));
  }
}

/** Paint and chalk on the concrete, as bright as the wall they are on. */
const PAINT = { decal_exit: 0.36, decal_sealed: 0.34, decal_tally: 0.42 };
const painted = ({ name, map }) => new THREE.MeshBasicMaterial({ name, map, color: new THREE.Color().setScalar(PAINT[name]), transparent: true, depthWrite: false, side: THREE.DoubleSide });

/** The two shafts of a turning lamp, as far as the dust in the air shows them. */
function shafts(where) {
  const geometry = new THREE.CylinderGeometry(0.05, 0.62, 1.9, 40, 1, true).translate(0, -0.95, 0).rotateZ(Math.PI / 2);
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uStrength: { value: 0 } },
    vertexShader: 'varying float vFar, vEdge; varying vec3 vSpot; void main() { vSpot = (modelMatrix * vec4(position, 1.0)).xyz; vFar = abs(position.x) / 1.9; vec3 n = normalize(normalMatrix * normal), eye = normalize(-(modelViewMatrix * vec4(position, 1.0)).xyz); vEdge = abs(dot(n, eye)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying float vFar, vEdge; varying vec3 vSpot; uniform float uStrength; void main() { if (vSpot.x < ${(-1.35 - LOCK.to).toFixed(3)} || abs(vSpot.z + 2.0) > ${LOCK.half.toFixed(2)}) discard; float thin = 1.0 - vFar; gl_FragColor = vec4(vec3(1.0, 0.05, 0.02) * uStrength * thin * thin * vEdge * vEdge * 0.5, 1.0); }`,
  });
  const pair = new THREE.Group(), glow = new THREE.Mesh(new THREE.CapsuleGeometry(0.028, 0.05, 6, 16), new THREE.MeshBasicMaterial({ color: 0xff1206 }));
  for (let k = 0; k < 2; k++) pair.add(Object.assign(new THREE.Mesh(geometry, material), { frustumCulled: false, renderOrder: 7 }));
  pair.children[1].rotation.y = Math.PI;
  pair.add(glow);
  pair.position.copy(where);
  return Object.assign(pair, { shine: (strength) => { material.uniforms.uStrength.value = strength; glow.material.color.setRGB(6 * strength + 0.4, 0.22 * strength + 0.01, 0.1 * strength); } });
}

const footprint = (u0, v0, u1, v1) => { const a = at(u0, v0, 0), b = at(u1, v1, 0); return { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) }; };

/** Between the shelter and the stair, worked by a wheel on either side. */
class Hatch extends Partition {
  constructor(house, facts, sounds) {
    const hinge = new THREE.Vector3(...facts.stairdoor), { swing, press, wide, wall, half } = HATCH, [hu, hv] = place(hinge.x, hinge.z);
    const pivot = hangFrom(house.getObjectByName('stair_door'), hinge), hub = hinge.clone().add(new THREE.Vector3(0.03, 1.04, -wide / 2));
    const wheel = hangFrom(house.getObjectByName('stair_wheel'), hub);
    pivot.attach(wheel);
    const along = (s) => [hu - s * Math.sin(swing), hv - s * Math.cos(swing)];
    super({
      half: half + 0.15, doorway: 0.62, pace: 0.72, leaf: pivot,
      plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [u - hu - 0.1, v]; },
      move: (open) => { pivot.rotation.y = press * (1 - open) - swing * open; wheel.rotation.x = 4.4 * smoothstep(open, 0, 0.3); },
      hides: (eye, spot) => {
        const [u0, v0] = place(eye.x, eye.z), [u1, v1] = place(spot.x, spot.z), through = (wall[0] - u0) / (u1 - u0);
        return u0 > wall[0] && u1 < wall[0] && Math.abs(lerp(v0, v1, through)) > half;
      },
      shut: [footprint(hu - 0.06, -half - 0.1, wall[1], half + 0.1)],
      ajar: [0.25, 0.55, 0.85, 1.12].map((s) => { const [u, v] = along(s); return footprint(u - 0.09, v - 0.09, u + 0.09, v + 0.09); }),
      onMove: () => sounds.swingHatch(),
      onShut: () => sounds.ironBoom(0.5),
    });
    this.hung = [hu, hv];
  }

  /** Whoever stands where the leaf is passing is moved back to its edge. */
  shove(u, v) {
    const [hu, hv] = this.hung, du = u - hu, dv = v - hv, far = Math.hypot(du, dv), clear = HATCH.wide + 0.34;
    if (Math.abs(this.speed) < 0.02 || far > clear || du > 0) return [u, v];
    const ahead = Math.atan2(-du, -dv) - HATCH.swing * this.openness;
    if (Math.abs(ahead) > 0.55) return [u, v];
    const grown = Math.min(clear, far + 0.045) / Math.max(far, 0.05);
    return [hu + du * grown, hv + dv * grown];
  }
}

/** A shelter for two, four hundred and eleven days in, and what is left at the top of its stair. */
export class Bunker {
  constructor({ house, yard, files, interiors, sounds }) {
    const { facts, land } = files, spot = (p) => new THREE.Vector3(...p);
    Object.assign(this, { sounds, land, group: new THREE.Group(), outdoors: new THREE.Group(), light: interiors.bunker.flood.uniforms, near: 0, turned: 0, time: 0, knocking: 50, clicking: 0, failing: { until: 0, next: 4 }, tuned: 0 });
    this.door = new BlastDoor(house, facts, sounds);
    this.feed = new Feed(house, land.camera);
    this.travellers = new Travellers({ road: land.road, height: (u, v) => this.height(u, v) });
    this.mist = mist((u, v) => this.height(u, v));
    for (const mesh of meshesOf(yard)) if (mesh.material.name === 'deadgrass') mesh.material = straw();
    for (const mesh of meshesOf(house)) if (mesh.material.name in PAINT) mesh.material = painted(mesh.material);
    this.outdoors.add(yard, sky(), this.mist, this.travellers.mesh);
    this.flakes = flakes();
    this.beacon = shafts(spot(facts.beacon));
    this.group.add(this.outdoors, this.flakes, this.beacon);
    this.tubes = [...new Set(meshesOf(house).map(({ material }) => material).filter(({ name }) => name === 'ailinglight'))];
    for (const tube of this.tubes) tube.userData.full = tube.emissiveIntensity;
    this.radio = new Touched(new THREE.Box3().setFromCenterAndSize(spot(facts.radio), new THREE.Vector3(0.6, 0.45, 0.5)), () => this.tune());
    this.hatch = new Hatch(house, facts, sounds);
    this.partitions = [this.door, this.hatch, this.radio];
  }

  tune() {
    this.tuned = this.sounds.numbersStation(this.tuned > this.time) ? this.time + 26 : 0;
  }

  height(u, v) {
    const { grid: [rows, wide], step, corner: [u0, v0], heights } = this.land;
    const i = clamp((u - u0) / step, 0, rows - 1.001), j = clamp((v - v0) / step, 0, wide - 1.001), a = Math.floor(i), b = Math.floor(j), s = i - a, t = j - b;
    const pick = (m, n) => heights[m * wide + n];
    return lerp(lerp(pick(a, b), pick(a, b + 1), t), lerp(pick(a + 1, b), pick(a + 1, b + 1), t), s);
  }

  floor(x, z) {
    const [u, v] = place(x, z), { yard, out } = this.land;
    if (u < STAIR.from) return 0;
    if (u < FACE - 0.1) return Math.min(Math.ceil((u - STAIR.from) / STAIR.tread), STAIR.steps) * STAIR.rise;
    if (u < FACE + 0.35) return lerp(TOP, out, smoothstep(u, FACE + 0.02, FACE + 0.35));
    return u < yard.to - 0.4 && Math.abs(v) < yard.half ? out : this.height(u, v);
  }

  underfoot(x, z) {
    const [u, v] = place(x, z), { yard, road } = this.land;
    if (u < yard.to && Math.abs(v) < yard.half) return u > FACE - 1 && u < FACE + 0.1 ? 'grating' : 'concrete';
    const across = (v - road.at[1]) * road.along[0] - (u - road.at[0]) * road.along[1];
    return Math.abs(across) < road.half ? 'rock' : 'ash';
  }

  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (u < FACE + 0.2) {
      const pushed = this.hatch.shove(u, v), { x, z } = at(...pushed, 0);
      return void Object.assign(position, { x, z });
    }
    u = this.door.shove(u, v);
    if (Math.abs(v) > 0.3) u = Math.max(u, FACE + 0.27);
    if (Math.abs(v) > this.land.yard.half + 0.2) u = Math.max(u, FACE + 2.2);
    const du = u - HEART[0], dv = v - HEART[1], far = Math.hypot(du, dv);
    if (far > LIMIT) (u = HEART[0] + (du / far) * LIMIT), (v = HEART[1] + (dv / far) * LIMIT);
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  /** One tube that catches, buzzes and gives up again. */
  flicker(time) {
    const { failing } = this;
    if (time > failing.next) Object.assign(failing, { until: time + 0.25 + 0.9 * Math.random(), next: time + 2.5 + 9 * Math.random() });
    const on = time < failing.until ? (Math.sin(time * 71) * Math.sin(time * 43) > 0.05 ? 0.12 : 0.75) : 0.97 + 0.03 * Math.sin(time * 60);
    this.light.uAiling.value = on;
    for (const tube of this.tubes) tube.emissiveIntensity = tube.userData.full * (0.15 + 0.85 * on);
    if (time < failing.until && Math.random() < 0.2) this.sounds.tubeTick(this.near);
  }

  update(time, eye) {
    const delta = clamp(time - this.time, 0, 0.05), [u, v] = place(eye.x, eye.z), { door, sounds } = this;
    this.time = time;
    grey.uGreyTime.value = time;
    door.update(time, eye);
    this.hatch.update(time, eye);
    const { gap, alarm } = door, outside = smoothstep(u, FACE - 0.6, FACE + 0.6);
    grey.uDay.value = gap * gap * (3 - 2 * gap);
    grey.uSpill.value += ((gap > 0.05 ? 0.35 + 0.65 * alarm : 0) - grey.uSpill.value) * (1 - Math.exp(-delta * 0.9));
    this.turned += delta * lerp(0.9, 4.6, alarm);
    this.light.uTurned.value = this.turned;
    this.light.uBeacon.value = lerp(0.42, 3.4, alarm);
    this.light.uSag.value = alarm * (0.62 + 0.12 * Math.sin(time * 31) * Math.sin(time * 7.7));
    this.beacon.rotation.y = -this.turned;
    this.beacon.shine(lerp(0.12, 1, alarm));
    this.near = u < VAULT ? 1 : 0.4 * (1 - outside);
    this.flicker(time);
    this.outside = gap > 0 || outside > 0;
    this.outdoors.visible = this.hotelOpen === undefined || this.outside;
    this.flakes.visible = this.outdoors.visible;
    if (this.outside || u < VAULT) this.travellers.update(time, Math.max(u, FACE + 2), v), this.mist.update(time);
    Object.assign(sounds, { bleak: Math.max(outside, gap * smoothstep(u, 7, FACE) * 0.75), buried: 1 - outside });
    if (time > this.clicking) {
      this.clicking = time + (0.02 - Math.log(1 - Math.random())) * lerp(2.6 - 2.1 * gap * smoothstep(u, 10, 19), 0.16, outside);
      sounds.geiger(lerp(0.25 + 0.75 * smoothstep(u, 11, 18), 0.8, outside));
    }
    if (time > this.knocking) {
      this.knocking = time + 80 + 120 * Math.random();
      if (gap === 0 && alarm < 0.05 && u < FACE - 1) sounds.someoneKnocks(lerp(0.35, 1, smoothstep(u, 4, 19)));
    }
  }

  /** Keeps the set on the desk supplied with pictures while there is somebody to look at it. */
  paint(renderer, scene, camera) {
    const [u] = place(camera.position.x, camera.position.z);
    if (u > VAULT) return;
    const kept = this.outdoors.visible;
    this.outdoors.visible = true;
    this.feed.material.uniforms.uLost.value = Math.max(0, Math.sin(this.time * 0.37) * Math.sin(this.time * 0.83) - 0.86) * 7;
    this.feed.paint(renderer, scene, this.group, this.time);
    this.outdoors.visible = kept;
  }
}
