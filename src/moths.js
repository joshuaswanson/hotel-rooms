import * as THREE from 'three';

/** How many of each kind come to the sheet, in the order of the atlas: the small ones in crowds, the giants alone. */
const CROWD = [2, 0, 3, 1, 3, 5, 6, 3, 3, 0, 9, 7, 5, 3, 0, 6];
const CELLS = 4, WALL = 2.9, BARK = 1.35, HIDDEN = 0.012;
const { clamp, lerp } = THREE.MathUtils;
const random = Math.random, between = (low, high) => low + (high - low) * random();

const HEAD = /* glsl */ `
attribute vec4 aSpot, aTurn; attribute vec2 aWing;
varying vec2 vUv; varying vec3 vWorld, vFacing;
vec3 turned(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void spread() {
  float reach = max(abs(position.x) - 0.03, 0.0), way = sign(position.x);
  vec3 p = vec3(way * (min(abs(position.x), 0.03) + reach * cos(aWing.y)), position.y, reach * sin(aWing.y) + 0.035 * exp(-position.x * position.x * 700.0));
  vFacing = turned(aTurn, normalize(vec3(-way * sin(aWing.y) * step(0.001, reach), 0.0, cos(aWing.y))));
  vWorld = aSpot.xyz + turned(aTurn, p * aSpot.w);
  vUv = (vec2(mod(aWing.x, ${CELLS}.0), floor(aWing.x / ${CELLS}.0)) + vec2(position.x, -position.y) * 0.5 + 0.5) / ${CELLS}.0;
}`;

/** Wings hinge on the body, so there are more columns near it. */
function wings() {
  const columns = [-1, -0.6, -0.3, -0.12, -0.03, 0, 0.03, 0.12, 0.3, 0.6, 1], position = [], index = [];
  columns.forEach((x, k) => {
    position.push(x, -1, 0, x, 1, 0);
    if (k) index.push(2 * k - 2, 2 * k, 2 * k + 1, 2 * k - 2, 2 * k + 1, 2 * k - 1);
  });
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  return geometry;
}

/** Moths that come in to a lamp by a white sheet, and lose interest when it goes out. */
export class Moths {
  constructor({ picture, sizes, sheet, lamp, hub, ceiling }) {
    Object.assign(this, { sheet, lamp, hub, ceiling, last: null });
    const kinds = CROWD.flatMap((many, kind) => Array(many).fill(kind));
    this.all = [];
    for (const kind of kinds) this.all.push(this.hatch(kind, sizes[kind]));
    const geometry = wings(), attribute = (size) => new THREE.InstancedBufferAttribute(new Float32Array(kinds.length * size), size).setUsage(THREE.DynamicDrawUsage);
    Object.assign(this, { spots: attribute(4), turns: attribute(4), wings: attribute(2) });
    geometry.setAttribute('aSpot', this.spots).setAttribute('aTurn', this.turns).setAttribute('aWing', this.wings);
    geometry.instanceCount = kinds.length;
    this.uniforms = { uPicture: { value: picture }, uLampAt: { value: lamp }, uLamp: { value: 1 }, uAmbient: { value: new THREE.Vector3() }, uSheetAt: { value: sheet.at }, uOut: { value: sheet.out }, uAlong: { value: sheet.along }, uHalf: { value: new THREE.Vector2(sheet.wide / 2, sheet.tall / 2) } };
    const flying = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: this.uniforms,
      vertexShader: `${HEAD} void main() { spread(); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vWorld, vFacing;
        uniform sampler2D uPicture; uniform vec3 uLampAt, uAmbient; uniform float uLamp;
        void main() {
          vec4 painted = texture2D(uPicture, vUv);
          if (painted.a < 0.5) discard;
          vec3 way = uLampAt - vWorld; float far2 = dot(way, way), facing = dot(normalize(vFacing), way) / sqrt(far2);
          float lit = max(facing, 0.0) * 0.8 + max(-facing, 0.0) * 0.35 + 0.12;
          gl_FragColor = vec4(painted.rgb * (vec3(0.78, 0.89, 1.0) * uLamp * min(lit / (0.16 + far2), 1.5) + uAmbient), 1.0);
        }`,
    });
    const shadows = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.uniforms,
      vertexShader: /* glsl */ `
        ${HEAD} uniform vec3 uLampAt, uSheetAt, uOut; varying float vFar;
        void main() {
          spread();
          vec3 ray = vWorld - uLampAt; float toward = dot(ray, uOut), gap = dot(uSheetAt + uOut * ${HIDDEN} - uLampAt, uOut);
          float t = toward < -0.02 ? gap / toward : -1.0;
          vFar = dot(vWorld - uSheetAt, uOut);
          vWorld = uLampAt + ray * t;
          gl_Position = t < 0.98 || t > 12.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vWorld; varying float vFar;
        uniform sampler2D uPicture; uniform vec3 uSheetAt, uAlong; uniform vec2 uHalf; uniform float uLamp;
        void main() {
          vec3 from = vWorld - uSheetAt;
          if (abs(dot(from, uAlong)) > uHalf.x || abs(from.y) > uHalf.y - 0.05) discard;
          float soft = 1.0 + 14.0 * max(vFar, 0.0);
          float cover = smoothstep(0.2, 0.8, textureLod(uPicture, vUv, clamp(log2(soft * 6.0), 0.0, 5.0)).a);
          gl_FragColor = vec4(0.0, 0.0, 0.0, cover * 0.62 * min(uLamp, 1.0) / soft);
        }`,
    });
    this.group = new THREE.Group();
    for (const [material, order] of [[shadows, 3], [flying, 4]]) {
      const mesh = new THREE.Mesh(geometry, material);
      Object.assign(mesh, { frustumCulled: false, renderOrder: order });
      this.group.add(mesh);
    }
  }

  hatch(kind, size) {
    const moth = { kind, size, spot: new THREE.Vector3(), going: new THREE.Vector3(), turn: new THREE.Quaternion(), wing: 0.1, beat: random() * 9, pace: lerp(34, 13, clamp(size * 5, 0, 1)), until: 0, waits: random() };
    this.settle(moth, random() < 0.82);
    if (moth.resting) moth.spot.copy(moth.home);
    else moth.spot.copy(this.lamp).add(new THREE.Vector3(between(-0.6, 0.6), between(-0.5, 0.5), between(-0.6, 0.6)));
    moth.until = between(2, 40);
    return moth;
  }

  /** Picks somewhere on the sheet that nobody else has taken, nearer the lamp more often than not. */
  settle(moth, resting) {
    const { sheet } = this;
    let best = null, most = -Infinity;
    for (let k = 0; k < 22; k++) {
      const across = between(-0.44, 0.44) * sheet.wide, up = between(-0.42, 0.38) * sheet.tall;
      const spot = sheet.at.clone().addScaledVector(sheet.along, across).addScaledVector(sheet.out, HIDDEN + 0.004 + random() * 0.004);
      spot.y += up;
      const room = this.all.reduce((least, other) => (other === moth || !other.home ? least : Math.min(least, other.home.distanceTo(spot) - (other.size + moth.size) * 0.36)), 0.09);
      const liked = room * 9 - 0.32 * spot.distanceTo(this.lamp);
      if (liked > most) [best, most] = [spot, liked];
    }
    const lean = between(-0.9, 0.9), up = new THREE.Vector3(0, Math.cos(lean), 0).addScaledVector(sheet.along, Math.sin(lean)), across = new THREE.Vector3().crossVectors(up, sheet.out);
    Object.assign(moth, { home: best, homeTurn: new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(across, up, sheet.out)), resting, flat: between(0.04, 0.22), circle: [between(0.25, 0.75), between(0.2, 0.55), random() * 6.28, between(1.5, 3.2) * (random() < 0.5 ? -1 : 1)] });
    if (resting) moth.turn.copy(moth.homeTurn);
  }

  /** Off into the dark under the thatch, round the tree. */
  refuge(moth) {
    const turn = moth.waits * 6.283, reach = 1.7 + 1.1 * ((moth.waits * 7) % 1);
    return new THREE.Vector3(this.hub.x + Math.cos(turn) * reach, this.hub.y + this.ceiling(reach) - 0.25, this.hub.z + Math.sin(turn) * reach);
  }

  fly(moth, target, time, delta, haste) {
    const pull = target.clone().sub(moth.spot), far = pull.length();
    pull.multiplyScalar(Math.min(1, haste / Math.max(far, 1e-3)) * 3.4);
    const jitter = moth.beat;
    pull.x += 1.5 * Math.sin(time * 5.1 + jitter * 7) + 1.1 * Math.sin(time * 9.7 + jitter * 3);
    pull.y += 1.3 * Math.sin(time * 6.3 + jitter * 5) + 0.9 * Math.sin(time * 11.9 + jitter);
    pull.z += 1.5 * Math.sin(time * 4.7 + jitter * 11) + 1.1 * Math.sin(time * 8.9 + jitter * 13);
    moth.going.addScaledVector(pull, delta * 3).multiplyScalar(Math.exp(-delta * 2.4)).clampLength(0, 1.9);
    moth.spot.addScaledVector(moth.going, delta);
    const dx = moth.spot.x - this.hub.x, dz = moth.spot.z - this.hub.z, away = Math.hypot(dx, dz), kept = clamp(away, BARK, WALL);
    if (kept !== away) moth.spot.set(this.hub.x + (dx / away) * kept, moth.spot.y, this.hub.z + (dz / away) * kept);
    const ahead = moth.going.clone().normalize(), up = new THREE.Vector3(0.25 * Math.sin(time * 3 + jitter), 1, 0.25 * Math.cos(time * 2.6 + jitter));
    ahead.y = ahead.y * 0.5 + 0.25;
    ahead.normalize();
    const across = new THREE.Vector3().crossVectors(ahead, up).normalize(), dorsal = new THREE.Vector3().crossVectors(across, ahead);
    moth.turn.slerp(new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(across, ahead, dorsal)), 1 - Math.exp(-delta * 7));
    moth.wing = 0.25 + 0.95 * Math.sin(time * moth.pace + jitter * 20);
    return far;
  }

  update(time, lamp, ambient, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.05), on = lamp > 0.5;
    this.last = time;
    if (on !== this.on) for (const moth of this.all) moth.until = time + (on ? between(1.2, 9) : between(0.1, 2.2));
    this.on = on;
    this.uniforms.uLamp.value = lamp * 1.15;
    this.uniforms.uAmbient.value.copy(ambient);
    let nearby = 0;
    this.all.forEach((moth, k) => {
      if (moth.resting) {
        const startled = eye.distanceTo(moth.spot) < 0.42 + moth.waits * 0.2;
        if (startled) moth.until = Math.min(moth.until, time + 0.15);
        const twitch = Math.max(0, Math.sin(time * (0.35 + 0.3 * moth.waits) + moth.beat * 4) - 0.96) * 16;
        moth.wing = lerp(moth.wing, moth.flat + twitch * (0.35 + 0.35 * Math.sin(time * 41)), 1 - Math.exp(-delta * 9));
        if (time > moth.until) this.settle(moth, false), Object.assign(moth, { resting: false, until: on ? time + between(4, 13) : time, going: this.sheet.out.clone().multiplyScalar(0.7) });
      } else if (!on) {
        if (time > moth.until) this.fly(moth, this.refuge(moth), time, delta, 1.2);
      } else {
        const [wide, tall, phase, speed] = moth.circle, t = time * speed + phase, homing = time > moth.until;
        const target = homing ? moth.home : this.lamp.clone().addScaledVector(this.sheet.along, wide * Math.cos(t)).addScaledVector(this.sheet.out, 0.18 + 0.3 * wide * (1 + Math.sin(t))).add(new THREE.Vector3(0, tall * Math.sin(t * 1.37 + phase) - 0.15, 0));
        const far = this.fly(moth, target, time, delta, homing ? 0.9 : 1.4);
        if (homing && far < 0.16) {
          const ease = 1 - Math.exp(-delta * 9);
          moth.spot.lerp(moth.home, ease), moth.turn.slerp(moth.homeTurn, ease), moth.going.multiplyScalar(1 - ease);
        }
        if (homing && far < 0.05) {
          moth.resting = true;
          moth.spot.copy(moth.home), moth.turn.copy(moth.homeTurn), moth.going.set(0, 0, 0);
          moth.until = time + between(15, 70);
        }
      }
      if (!moth.resting) nearby += 0.03 / (0.05 + eye.distanceToSquared(moth.spot));
      this.spots.setXYZW(k, moth.spot.x, moth.spot.y, moth.spot.z, moth.size / 2);
      this.turns.setXYZW(k, moth.turn.x, moth.turn.y, moth.turn.z, moth.turn.w);
      this.wings.setXY(k, moth.kind, moth.wing);
    });
    this.whirr = Math.min(1, nearby);
    for (const attribute of [this.spots, this.turns, this.wings]) attribute.needsUpdate = true;
  }
}
