import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { DEPTH, GRADE, at } from './street.js';

const POINT = new THREE.Vector3();
const between = (low, high) => low + (high - low) * Math.random();
const pick = (list) => list[Math.floor(Math.random() * list.length)];
const turnTowards = (from, to, step) => {
  const gap = Math.atan2(Math.sin(to - from), Math.cos(to - from));
  return from + THREE.MathUtils.clamp(gap, -step, step);
};
/** Heading, in the plan's own axes, to a turn about Y. Bodies are built facing +Z. */
const heading = (du, dv) => Math.atan2(-du, dv);

const AT_BOARDS = [[7.5, 0.9], [7.5, 1.72]];
const AT_EXIT = [[7.5, -1.95]];
/** Where planks have snapped, as (across, up): the only ways in for an arm. */
const BREAKS = new Map([[AT_BOARDS[0], [0.75, 1.46]], [AT_BOARDS[1], [1.92, 1.475]], [AT_EXIT[0], [-1.9, 1.475]]]);
const YARD = [[9.4, -3.6], [10.4, -1.2], [9.1, 0.3], [10.6, 1.9], [9.6, 3.9], [8.9, -2.6]];
const ROAD = [[15.4, -8.5], [18.8, -5.5], [14.9, -2.8], [19.2, 0.4], [15.2, 4.4], [18.6, 9.5], [16.8, 12]];
const PAPER_LANE = [[1.6, 4.05], [7.6, 4.0]];
const INDOORS = [DEPTH - 2.5, 0];

/** How close to the room, past its far wall, anything at (across, up) can come before it meets wood. */
const SIDING = 0.185;
const OPENINGS = [{ from: -0.57, to: 2.13, sill: 0.88, top: 2.15, frame: 0.125 }, { from: -2.37, to: -1.53, sill: 0, top: 2.04, frame: 0.1 }];
const standoff = (v, z) => {
  const open = OPENINGS.find(({ from, to, sill, top }) => v > from && v < to && z > sill && z < top);
  return open ? THREE.MathUtils.lerp(SIDING, open.frame, Math.min(1, Math.min(v - open.from, open.to - v) / 0.08)) : SIDING;
};
const PAPER_SIDE = 3.38;
const SKIN = 0.012;
const DIRECTIONS = [-1, 0, 1].flatMap((x) => [-1, 0, 1].flatMap((y) => [-1, 0, 1].map((z) => [x, y, z]))).filter((way) => way.filter(Boolean).length % 2);

/** The outermost vertices of every bone, enough to know where a body ends in any pose. */
const outlines = new WeakMap();
function outline(geometry) {
  if (outlines.has(geometry)) return outlines.get(geometry);
  const { position, skinIndex, skinWeight } = geometry.attributes;
  const bones = new Map();
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    for (let slot = 0; slot < 4; slot++) {
      if (skinWeight.getComponent(i, slot) < 0.3) continue;
      const bone = skinIndex.getComponent(i, slot);
      if (!bones.has(bone)) bones.set(bone, DIRECTIONS.map(() => ({ far: -Infinity, i: 0 })));
      bones.get(bone).forEach((best, k) => {
        const far = x * DIRECTIONS[k][0] + y * DIRECTIONS[k][1] + z * DIRECTIONS[k][2];
        if (far > best.far) Object.assign(best, { far, i });
      });
    }
  }
  const found = [...new Set([...bones.values()].flat().map(({ i }) => i))];
  outlines.set(geometry, found);
  return found;
}

const named = (root, pattern) => {
  let found = null;
  root.traverse((node) => (found ??= node.isBone && pattern.test(node.name) ? node : null));
  return found;
};

function armsOf(root) {
  return [['Left', 'L_'], ['Right', 'R_']].map(([long, short]) => {
    const bone = (mixamo, other) => named(root, new RegExp(`^(mixamorig${long}${mixamo}_|${short}${other}_)`));
    const arm = { upper: bone('Arm', 'arm'), fore: bone('ForeArm', 'elbow'), hand: bone('Hand', 'wrist'), knuckle: bone('HandMiddle1', 'middle1'), index: bone('HandIndex1', 'point1'), little: bone('HandPinky1', 'pink1') };
    arm.fingers = [];
    arm.hand?.traverse((node) => node !== arm.hand && node.isBone && arm.fingers.push(node));
    return arm;
  });
}

/** For each listed vertex, the arm it hangs on, or -1. */
function limbs(mesh, arms, edge) {
  const { skinIndex, skinWeight } = mesh.geometry.attributes;
  const side = mesh.skeleton.bones.map((bone) => {
    for (let node = bone; node; node = node.parent) {
      const k = arms.findIndex(({ upper }) => upper === node);
      if (k >= 0) return k;
    }
    return -1;
  });
  return edge.map((i) => {
    const share = [0, 0];
    for (let slot = 0; slot < 4; slot++) {
      const k = side[skinIndex.getComponent(i, slot)];
      if (k >= 0) share[k] += skinWeight.getComponent(i, slot);
    }
    return share[0] > 0.5 ? 0 : share[1] > 0.5 ? 1 : -1;
  });
}

const place = (bone) => bone.getWorldPosition(new THREE.Vector3());
/** Turns a bone by a rotation given in world axes. */
function turnBone(bone, turn) {
  const above = bone.parent.getWorldQuaternion(new THREE.Quaternion());
  bone.quaternion.premultiply(above.clone().invert().multiply(turn).multiply(above));
  bone.updateMatrixWorld(true);
}
function point(bone, tip, way, weight) {
  const turn = new THREE.Quaternion().setFromUnitVectors(place(tip).sub(place(bone)).normalize(), way);
  turnBone(bone, new THREE.Quaternion().slerp(turn, weight));
}

const UP = new THREE.Vector3(0, 1, 0);
const spun = (way, axis, angle) => way.clone().applyAxisAngle(axis, angle);

/** Turns forearm and hand about their length until the knuckles lie along `level`, whichever way round is nearer. */
function levelPalm({ fore, hand, index, little }, way, level, ease) {
  const width = place(little).sub(place(index));
  width.addScaledVector(way, -width.dot(way)).normalize();
  const flat = level.clone().addScaledVector(way, -level.dot(way)).normalize();
  if (width.dot(flat) < 0) flat.negate();
  const roll = Math.atan2(new THREE.Vector3().crossVectors(width, flat).dot(way), width.dot(flat)) * ease;
  turnBone(fore, new THREE.Quaternion().setFromAxisAngle(way, roll * 0.55));
  turnBone(hand, new THREE.Quaternion().setFromAxisAngle(way, roll * 0.45));
}

/** Bends every finger from straight out along `way` towards `palm`; 1 is a fist. */
function curlFingers({ hand, fingers }, way, palm, curl, ease) {
  const hinge = new THREE.Vector3().crossVectors(way, palm).normalize();
  for (const finger of fingers) {
    const next = finger.children.find((node) => node.isBone);
    if (!next) continue;
    let joint = 1;
    for (let node = finger.parent; node !== hand; node = node.parent) joint++;
    const thumb = /thumb/i.test(finger.name);
    if (thumb && joint === 1) continue;
    point(finger, next, spun(way, hinge, (0.1 + curl * (thumb ? 0.45 : 0.85)) * joint), ease * (thumb ? 0.6 : 0.95));
  }
}

/** Threads a forearm through a hole: it pivots there, and the elbow goes wherever the shoulder allows. */
function grapple(arm, hole, grab, free, inside, weight, tremor) {
  const ease = THREE.MathUtils.smoothstep(weight, 0, 1);
  const shoulder = place(arm.upper), long = shoulder.distanceTo(place(arm.fore));
  const gap = hole.clone().sub(shoulder);
  const straight = gap.clone().normalize();
  const yaw = grab.yaw + 0.03 * Math.sin(tremor), pitch = grab.pitch + 0.03 * Math.sin(tremor * 1.31);
  const swung = new THREE.Vector3(Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch), Math.sin(yaw) * Math.cos(pitch));
  let way = straight, spare = 0;
  for (let share = free; share >= 0; share -= 0.1) {
    way = straight.clone().lerp(swung, share).normalize();
    const along = gap.dot(way);
    spare = along * along - gap.lengthSq() + long * long;
    if (spare > 0 && along - Math.sqrt(spare) > 0.07) break;
  }
  const elbow = hole.clone().addScaledVector(way, -(gap.dot(way) - Math.sqrt(Math.max(0, spare))));
  point(arm.upper, arm.fore, elbow.sub(shoulder).normalize(), ease);
  point(arm.fore, arm.hand, way, ease);
  const flat = new THREE.Vector3().crossVectors(way, UP).normalize();
  const level = spun(flat, way, grab.roll * inside * free);
  levelPalm(arm, way, level, ease);
  const palm = new THREE.Vector3().crossVectors(level, way).normalize();
  if (palm.y > 0) palm.negate();
  const hinge = new THREE.Vector3().crossVectors(way, palm).normalize();
  const ahead = spun(way, hinge, grab.flex * inside);
  point(arm.hand, arm.knuckle, ahead, ease);
  curlFingers(arm, ahead, spun(palm, hinge, grab.flex * inside), grab.curl * inside, ease);
}

/** Bends an arm to put its wrist at a point on the wall, fingers up and hooked into it. */
function clutch(arm, target, curl, weight) {
  const ease = THREE.MathUtils.smoothstep(weight, 0, 1);
  const shoulder = place(arm.upper), elbow = place(arm.fore);
  const upper = shoulder.distanceTo(elbow), fore = elbow.distanceTo(place(arm.hand));
  const way = target.clone().sub(shoulder);
  const far = THREE.MathUtils.clamp(way.length(), Math.abs(upper - fore) + 0.03, (upper + fore) * 0.985);
  way.normalize();
  const along = (upper * upper - fore * fore + far * far) / (2 * far);
  const aside = new THREE.Vector3(-0.35, -1, 0);
  aside.addScaledVector(way, -aside.dot(way)).normalize();
  const bend = way.clone().multiplyScalar(along).addScaledVector(aside, Math.sqrt(Math.max(0, upper * upper - along * along)));
  const wrist = shoulder.clone().addScaledVector(way, far);
  point(arm.upper, arm.fore, bend.clone().normalize(), ease);
  const rise = wrist.sub(shoulder.clone().add(bend)).normalize();
  point(arm.fore, arm.hand, rise, ease);
  levelPalm(arm, rise, new THREE.Vector3(0, 0, 1), ease);
  const ahead = new THREE.Vector3(0.45, 0.9, 0).normalize();
  point(arm.hand, arm.knuckle, ahead, ease);
  curlFingers(arm, ahead, new THREE.Vector3(0.9, -0.45, 0).normalize(), curl, ease);
}

const CAST = [
  { body: 'woman', from: AT_BOARDS[0], roams: 'yard', settled: 26 },
  { body: 'brute', from: AT_EXIT[0], roams: 'yard', settled: 18 },
  { body: 'gaunt', from: [9.6, -0.5], roams: 'yard', settled: 4 },
  { body: 'gaunt', from: [7.5, -0.36], roams: 'siege', climbs: 0.34, size: 1.04 },
  { body: 'woman', from: [7.5, 0.1], roams: 'siege', climbs: 0.05, size: 1.03 },
  { body: 'gaunt', from: [7.5, 0.5], roams: 'siege', climbs: 0.5 },
  { body: 'woman', from: [7.5, 1.33], roams: 'siege', climbs: 0.3, size: 0.97 },
  { body: 'gaunt', from: [7.9, -1.66], roams: 'siege', climbs: 0.1, size: 1.06 },
  { body: 'stooped', from: [9.7, 2.75], roams: null, faces: INDOORS },
  { body: 'stooped', from: [14.8, -1.1], roams: null, faces: [DEPTH, 0.6], size: 1.05 },
  { body: 'brute', from: [16.3, 2.1], roams: 'road', settled: 9 },
  { body: 'woman', from: [18.8, 7.2], roams: 'road', settled: 3 },
  { body: 'gaunt', from: [20.6, -0.4], roams: 'road', settled: 12 },
  { body: 'stooped', from: [22.6, 4.6], roams: null, faces: [DEPTH, 0.6], size: 1.08 },
  { body: 'gaunt', from: PAPER_LANE[0], roams: 'paper', settled: 7 },
];

class Dead {
  constructor(role, source, paces) {
    Object.assign(this, { roams: null, size: 1 }, role);
    this.place = { u: this.from[0], v: this.from[1] };
    this.root = clone(source.scene);
    this.root.scale.multiplyScalar(this.size);
    this.eyes = ['eye_l', 'eye_r'].map((name) => this.root.getObjectByName(name));
    this.mixer = new THREE.AnimationMixer(this.root);
    this.clips = Object.fromEntries(source.animations.map((clip) => [clip.name, this.mixer.clipAction(clip)]));
    this.pace = (paces.walk?.speed ?? 0) * this.size;
    this.stride = this.body === 'gaunt' ? 0.55 : 1;
    this.seed = Math.random() * 100;
    for (const action of Object.values(this.clips)) {
      action.play();
      action.time = Math.random() * action.getClip().duration;
      action.setEffectiveWeight(0);
    }
    this.walking = 0;
    this.faces ??= INDOORS;
    this.yaw = heading(this.faces[0] - this.place.u, this.faces[1] - this.place.v);
    this.wait = this.settled ?? Infinity;
    this.goal = this.from;
    this.strike = between(2, 6);
    this.voice = between(1, 14);
    this.skins = [];
    this.root.traverse((node) => {
      if (node.isMesh) node.frustumCulled = false;
      if (node.isSkinnedMesh) this.skins.push({ mesh: node, edge: outline(node.geometry) });
    });
    this.back = this.clear = this.shift = this.lined = this.reach = 0;
    this.besieges = this.roams === 'yard' || this.roams === 'siege';
    this.arms = this.besieges ? armsOf(this.root) : [];
    this.poses = this.arms.flatMap(({ upper, fore, hand, fingers }) => [upper, fore, hand, ...fingers]).map((bone) => [bone, bone.quaternion.clone()]);
    for (const skin of this.skins) skin.limb = limbs(skin.mesh, this.arms, skin.edge);
    if (this.besieges) this.findStance();
    if (this.roams === 'siege') this.lined = 1;
    this.grab = { yaw: 0, pitch: 0, curl: 0.2, flex: 0, roll: 0, push: 0 };
    this.grasp = { ...this.grab, stage: 2, left: 0, quick: 5 };
    this.claws = [0, 1].map(() => ({ phase: Math.random(), pace: between(0.5, 0.9), top: 0.3, side: 0 }));
  }

  /** The moment of the walk with a shoulder furthest ahead of the knees and the face: the one to stop at and reach. */
  findStance() {
    const { walk } = this.clips, length = walk.getClip().duration;
    const ahead = new THREE.Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw));
    this.root.rotation.y = this.yaw;
    walk.setEffectiveWeight(1);
    let best = Infinity;
    for (let k = 0; k < 32; k++) {
      walk.time = (k / 32) * length;
      this.mixer.update(0);
      this.root.updateMatrixWorld(true);
      let front = -Infinity;
      for (const { mesh, edge, limb } of this.skins) edge.forEach((i, n) => limb[n] < 0 && (front = Math.max(front, mesh.getVertexPosition(i, POINT).applyMatrix4(mesh.matrixWorld).dot(ahead))));
      this.arms.forEach(({ upper }, side) => {
        const short = front - upper.getWorldPosition(POINT).dot(ahead);
        if (short < best) [best, this.stance, this.using] = [short, walk.time, side];
      });
    }
    walk.setEffectiveWeight(0);
  }

  get attacking() {
    return this.roams === 'siege' || !this.moving && (AT_BOARDS.includes(this.goal) || AT_EXIT.includes(this.goal));
  }

  /** One hand at a time: seek something, snatch at it, drag it back with a closed fist. */
  grope(delta, gap) {
    const { grab, grasp } = this;
    grasp.left -= delta;
    if (grasp.left < 0) {
      grasp.stage = (grasp.stage + 1) % 3;
      if (grasp.stage === 0) Object.assign(grasp, { yaw: between(-0.62, 0.62), pitch: between(-0.3, 0.3), curl: between(0, 0.22), flex: between(-0.75, -0.2), roll: between(-0.7, 0.7), push: between(0.5, 1), left: between(0.45, 1), quick: 5 });
      if (grasp.stage === 1) Object.assign(grasp, { yaw: grasp.yaw * between(0.2, 1), pitch: Math.max(-0.27, grasp.pitch - 0.3), curl: 1, flex: between(0.3, 0.8), left: between(0.2, 0.32), quick: 15 });
      if (grasp.stage === 2 && this.reach > 0.6) this.onTug(...gap);
      if (grasp.stage === 2) Object.assign(grasp, { yaw: grasp.yaw * 0.3, pitch: between(-0.05, 0.2), push: between(-0.2, 0.1), flex: between(-0.1, 0.4), left: between(0.3, 0.8), quick: 7 });
    }
    for (const key of Object.keys(grab)) grab[key] += (grasp[key] - grab[key]) * (1 - Math.exp(-delta * grasp.quick * (key === 'push' ? 0.6 : 1)));
  }

  /** Puts one arm through a break in the planks and sets the other clawing at the outside. */
  aim(gap, delta, keen) {
    this.root.updateMatrixWorld(true);
    if (gap) {
      const arm = this.arms[this.using];
      if (keen) this.shift += (at(0, gap[0], 0).z - place(arm.upper).z) * Math.min(1, delta * 2.5);
      this.grope(delta, gap);
      const free = THREE.MathUtils.smoothstep(this.reach, 0.6, 1);
      const inside = THREE.MathUtils.smoothstep(place(arm.knuckle).x - at(DEPTH - 0.13, 0, 0).x, 0, 0.09);
      grapple(arm, at(DEPTH - 0.045, ...gap), this.grab, free, inside, this.lined, this.clock * 9 + this.seed);
    }
    this.arms.forEach((arm, side) => (gap && side === this.using) || this.claw(arm, side, delta));
  }

  /** Slaps a hand high on the wood and drags it down. */
  claw(arm, side, delta) {
    const beat = this.claws[side];
    beat.phase += delta * beat.pace * (0.8 + 0.7 * this.stirred);
    if (beat.phase > 1) {
      Object.assign(beat, { phase: 0, pace: between(0.45, 1.05), top: between(0.16, 0.42), side: between(-0.1, 0.12), slapped: false });
    }
    const raise = THREE.MathUtils.smoothstep(beat.phase, 0, 0.22), drag = Math.max(0, beat.phase - 0.26) / 0.74;
    const shoulder = place(arm.upper), middle = this.root.position.z;
    const lift = THREE.MathUtils.lerp(-0.14, beat.top, raise) - (beat.top + 0.14) * drag ** 1.3 + 0.012 * Math.sin(this.clock * 23 + side);
    const off = 0.13 * Math.sin(Math.PI * Math.min(1, beat.phase / 0.24));
    const z = shoulder.y + lift, v = shoulder.z - at(0, 0, 0).z + beat.side * Math.sign(shoulder.z - middle);
    const curl = 0.18 + 0.5 * drag;
    if (beat.phase > 0.24 && !beat.slapped) (beat.slapped = true), this.lined === 1 && this.onScratch(this, v, z);
    const before = [arm.upper, arm.fore, arm.hand, ...arm.fingers].map((bone) => bone.quaternion.clone());
    const solve = (out) => clutch(arm, at(DEPTH + out, v, z), curl, this.lined);
    let out = standoff(v, z) + 0.07 + off;
    solve(out);
    for (let tries = 0; tries < 3; tries++) {
      const over = this.overreach((limb) => limb === side);
      if (over <= 0) break;
      out += over + 0.01;
      [arm.upper, arm.fore, arm.hand, ...arm.fingers].forEach((bone, k) => bone.quaternion.copy(before[k]));
      this.root.updateMatrixWorld(true);
      solve(out);
    }
  }

  /** How far the body has to move away from the house for no part of it to touch the wood. */
  overreach(counts = () => true) {
    const paper = this.roams === 'paper';
    const wall = at(DEPTH, 0, 0);
    let most = -Infinity;
    this.root.updateMatrixWorld(true);
    for (const { mesh, edge, limb } of this.skins) {
      for (let k = 0; k < edge.length; k++) {
        if (!counts(limb[k])) continue;
        const i = edge[k];
        mesh.getVertexPosition(i, POINT).applyMatrix4(mesh.matrixWorld);
        const v = POINT.z - wall.z;
        most = Math.max(most, SKIN + (paper ? PAPER_SIDE - v : standoff(v, POINT.y) - (wall.x - POINT.x)));
      }
    }
    return most;
  }

  next(taken) {
    if (this.roams === 'paper') {
      const there = this.goal === PAPER_LANE[0] ? PAPER_LANE[1] : PAPER_LANE[0];
      if (Math.random() < 0.55 && !this.stopped) return (this.stopped = [between(4.55, 4.95), 3.85]);
      this.stopped = null;
      return there;
    }
    if (this.roams === 'road') return pick(ROAD.filter((spot) => spot !== this.goal));
    const drawn = [...AT_BOARDS, ...AT_EXIT].filter((spot) => !taken.has(spot));
    const away = AT_BOARDS.includes(this.goal) || AT_EXIT.includes(this.goal);
    return pick(!away && drawn.length && Math.random() < 0.75 ? drawn : YARD.filter((spot) => !taken.has(spot)));
  }

  update(time, delta, { taken, crowd, stirred, onBang, onGroan, onScratch, onTug }) {
    const { place, goal } = this;
    Object.assign(this, { stirred, onScratch, onTug });
    const du = goal[0] - place.u, dv = goal[1] - place.v, left = Math.hypot(du, dv);
    this.moving = left > 0.08;
    let effort = 0;
    if (this.moving) {
      let su = du / left, sv = dv / left;
      for (const other of crowd) {
        if (other === this) continue;
        const gu = place.u - other.place.u, gv = place.v - other.place.v, gap = Math.hypot(gu, gv);
        if (gap < 0.75 && gap > 1e-3) (su += (gu / gap) * (0.75 - gap) * 3.2 + (gv / gap) * 0.5, sv += (gv / gap) * (0.75 - gap) * 3.2 - (gu / gap) * 0.5);
      }
      this.yaw = turnTowards(this.yaw, heading(su, sv), delta * 1.1);
      const ahead = Math.max(0, Math.cos(this.yaw - heading(su, sv)));
      effort = this.stride * (0.35 + 0.65 * ahead);
      const step = Math.min(this.pace * effort * delta * ahead, left);
      const norm = Math.hypot(su, sv);
      place.u += (su / norm) * step;
      place.v += (sv / norm) * step;
    } else {
      this.wait -= delta;
      const look = this.roams === 'paper' ? (this.stopped ? [place.u, 0] : null) : this.attacking || !this.roams || this.roams === 'yard' ? (this.roams ? [DEPTH - 3, place.v] : this.faces) : INDOORS;
      if (look) this.yaw = turnTowards(this.yaw, heading(look[0] - place.u, look[1] - place.v) + 0.12 * Math.sin(time * 0.4 + this.seed), delta * 0.9);
      if (this.wait < 0 && !this.lined) {
        taken.delete(goal);
        this.goal = this.next(taken);
        taken.add(this.goal);
        this.wait = this.goal === this.stopped ? between(5, 9) : this.roams === 'paper' ? between(8, 20) : AT_BOARDS.includes(this.goal) || AT_EXIT.includes(this.goal) ? between(16, 40) : between(3, 14);
      }
      if (this.attacking) {
        effort = 0.3 + 0.55 * stirred;
        this.strike -= delta * (1 + 2.2 * stirred);
        if (this.strike < 0) {
          this.strike = this.roams === 'siege' ? between(5, 15) : between(2.4, 7);
          this.lunge = 1;
          onBang(this);
        }
      }
    }
    this.lunge = Math.max(0, (this.lunge ?? 0) - delta * 2.6);
    this.voice -= delta * (this.attacking ? 1.5 + stirred : 0.7);
    if (this.voice < 0) {
      this.voice = between(6, 19);
      onGroan(this);
    }
    const { walk, sway } = this.clips;
    this.walking += ((this.moving ? 1 : 0) - this.walking) * Math.min(1, delta * 3);
    if (walk) {
      const weight = sway ? this.walking : 1;
      walk.setEffectiveWeight(Math.max(weight, 1e-3));
      walk.timeScale = this.moving ? effort : this.attacking ? effort + this.lunge * 1.6 : 0.16;
      sway?.setEffectiveWeight(1 - weight);
    } else sway.setEffectiveWeight(1);
    if (sway) sway.timeScale = 0.55 + 0.2 * Math.sin(this.seed);
    if (this.lined) {
      walk.time = this.stance + 0.012 * walk.getClip().duration * Math.sin(time * 1.3 + this.seed);
      walk.timeScale = 0;
    }
    for (const [bone, pose] of this.poses) bone.quaternion.copy(pose);
    this.mixer.update(delta);
    for (const [bone, pose] of this.poses) pose.copy(bone.quaternion);
    this.clock = time;
    const push = 0.16 * Math.sin(Math.PI * this.lunge);
    const paper = this.roams === 'paper';
    this.rest = (this.rest ?? 0) + ((this.attacking ? 0.16 : 0) - (this.rest ?? 0)) * Math.min(1, delta * 2);
    const siege = this.roams === 'siege';
    const heave = siege ? this.climbs + 0.09 * this.climbs ** 0.5 * (Math.sin(time * 0.9 + this.seed) + 0.6 * Math.sin(time * 2.3 + this.seed * 3)) : 0;
    const up = GRADE - (place.u > 14.4 ? 0.24 : 0.13) + heave;
    const stand = (clear) => this.root.position.copy(paper ? at(place.u, place.v + clear, up) : at(place.u + clear, place.v + this.shift, up));
    this.root.rotation.set(0.05 * Math.sin(time * 0.6 + this.seed) + 0.05 * push, this.yaw + (siege ? 0.13 * Math.sin(time * 1.1 + this.seed) : 0), (siege ? 0.1 : 0.04) * Math.sin(time * (siege ? 1.3 : 0.47) + this.seed * 2));
    if (!paper && place.u > DEPTH + 2) return stand(0);
    const gap = BREAKS.get(this.goal), settled = this.lined || (this.stance !== undefined && Math.abs(this.clips.walk.time - this.stance) < 0.05);
    const keen = siege || (this.attacking && gap && this.wait > 0 && settled);
    if (!this.reach) this.lined = THREE.MathUtils.clamp(this.lined + (keen ? delta : -delta) / 1.4, 0, 1);
    if (this.lined === 1 && gap) this.reach = THREE.MathUtils.clamp(this.reach + (keen ? delta : -delta) / 2.2, 0, 1);
    stand(this.clear);
    if (this.lined) this.aim(gap, delta, keen);
    else this.shift -= this.shift * Math.min(1, delta * 1.5);
    const bare = this.clear + this.overreach(this.lined < 1 ? undefined : (limb) => limb < 0);
    const whole = this.lined === 1 && gap ? Math.max(bare, this.clear + this.overreach((limb) => limb === this.using)) : bare;
    this.back = Math.max(0, THREE.MathUtils.lerp(whole, bare, THREE.MathUtils.smootherstep(this.reach, 0, 1)), this.back - delta * 0.3);
    this.clear = this.back + Math.max(0, this.rest - push) * (1 - this.reach) + 0.09 * this.reach * (1 - THREE.MathUtils.clamp(this.grab.push, 0, 1));
    stand(this.clear);
  }
}

/** Eyeshine: two sparks per skull that hide behind boards like anything else. */
function eyeshine(count) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 6), 3).setUsage(THREE.DynamicDrawUsage));
  geometry.setAttribute('aShine', new THREE.BufferAttribute(new Float32Array(count * 2), 1).setUsage(THREE.DynamicDrawUsage));
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uPixel: { value: 0.001 } },
    vertexShader: /* glsl */ `
      attribute float aShine; uniform float uPixel; varying float vShine, vCore;
      void main() {
        vec4 view = viewMatrix * vec4(position, 1.0);
        float distance_ = length(view.xyz);
        view.xyz *= 1.0 - 0.05 / distance_;
        float size = 0.17 / (uPixel * distance_);
        gl_PointSize = clamp(size, 7.0, 150.0);
        vCore = clamp(0.0085 / (uPixel * distance_) / gl_PointSize, 0.09, 0.2);
        vShine = aShine * exp(-0.028 * distance_) * smoothstep(0.35, 0.9, distance_);
        gl_Position = projectionMatrix * view;
        if (aShine < 0.01) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vShine, vCore;
      void main() {
        float r = length(gl_PointCoord - 0.5);
        float core = smoothstep(vCore, vCore * 0.45, r), halo = exp(-r * r * 46.0) * smoothstep(0.5, 0.3, r);
        gl_FragColor = vec4((vec3(1.0, 0.52, 0.13) * 9.0 * core + vec3(1.0, 0.24, 0.03) * 0.42 * halo) * vShine, 1.0);
      }`,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 6;
  return points;
}

export class Crowd {
  constructor({ bodies, paces, onBang, onGroan, onScratch, onTug }) {
    this.group = new THREE.Group();
    this.list = CAST.map((role) => new Dead(role, bodies[role.body], paces[role.body]));
    this.taken = new Set(this.list.map((one) => one.goal));
    this.eyes = eyeshine(this.list.length);
    this.group.add(...this.list.map((one) => one.root), this.eyes);
    Object.assign(this, { onBang, onGroan, onScratch, onTug });
    this.spot = new THREE.Vector3();
    this.gaze = new THREE.Vector3();
  }

  get passerby() {
    return this.list.at(-1);
  }

  resize(height, fov) {
    this.eyes.material.uniforms.uPixel.value = (2 * Math.tan((fov * Math.PI) / 360)) / height;
  }

  update(time, delta, eye) {
    const window_ = at(DEPTH, 0.6, 1.5);
    const stirred = THREE.MathUtils.smoothstep(4.6 - eye.distanceTo(window_), 0, 3);
    const near = (one) => 1 / (1 + 0.12 * eye.distanceToSquared(one.root.position));
    const context = { taken: this.taken, crowd: this.list, stirred, onBang: (one) => this.onBang(one, near(one)), onScratch: (one, v, z) => this.onScratch(near(one), v, z), onTug: this.onTug, onGroan: (one) => this.onGroan(near(one), one.body === 'woman' ? 1.45 : one.body === 'brute' ? 0.85 : 1.05) };
    const { position, aShine } = this.eyes.geometry.attributes;
    this.list.forEach((one, k) => {
      one.update(time, delta, context);
      one.root.updateMatrixWorld(true);
      this.gaze.set(Math.sin(one.yaw), 0, Math.cos(one.yaw));
      const blink = Math.sin(time * 0.71 + one.seed) > 0.995 || Math.sin(time * 1.13 + one.seed * 3) > 0.997 ? 0 : 1;
      one.eyes.forEach((mark, side) => {
        mark.getWorldPosition(this.spot);
        position.setXYZ(k * 2 + side, this.spot.x, this.spot.y, this.spot.z);
        const facing = this.gaze.dot(this.spot.subVectors(eye, this.spot).normalize());
        aShine.setX(k * 2 + side, blink * THREE.MathUtils.smoothstep(facing, -0.05, 0.55));
      });
    });
    position.needsUpdate = aShine.needsUpdate = true;
  }
}
