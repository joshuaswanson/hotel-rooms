import * as THREE from 'three';
import { meshesOf, plainGeometry } from './geometry.js';

const PACE = 0.56, HIP = 0.86, THIGH = 0.42, SHIN = 0.4, ANKLE = 0.072, APART = 0.088, BEAT = 0.62, CELL = 0.25;
const { smoothstep, clamp, euclideanModulo } = THREE.MathUtils;
const LIMBS = ['upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot'];
const blank = () => ({ across: new THREE.Vector3(), up: new THREE.Vector3(), along: new THREE.Vector3() });

/** The shortest way over a level that keeps clear of whatever stands there. */
function stroll(level, from, to) {
  const [ax, az] = level.locate(from), [bx, bz] = level.locate(to), key = (i, j) => `${i},${j}`, at = (i, j) => [ax + i * CELL, az + j * CELL];
  const goal = [Math.round((bx - ax) / CELL), Math.round((bz - az) / CELL)], away = (i, j) => Math.hypot(goal[0] - i, goal[1] - j);
  const free = (x, z) => level.open(x, z) || Math.hypot(x - bx, z - bz) < 0.6 || Math.hypot(x - ax, z - az) < 0.6;
  const cost = new Map([[key(0, 0), 0]]), came = new Map(), edge = [[away(0, 0), 0, 0]];
  while (edge.length) {
    let least = 0;
    for (let k = 1; k < edge.length; k++) if (edge[k][0] < edge[least][0]) least = k;
    const [, i, j] = edge.splice(least, 1)[0];
    if (i === goal[0] && j === goal[1]) break;
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const [x, z] = at(i + di, j + dj), next = cost.get(key(i, j)) + Math.hypot(di, dj);
      if (next > 400 || !free(x, z) || next >= (cost.get(key(i + di, j + dj)) ?? Infinity)) continue;
      cost.set(key(i + di, j + dj), next), came.set(key(i + di, j + dj), [i, j]), edge.push([next + away(i + di, j + dj), i + di, j + dj]);
    }
  }
  const path = [[bx, bz]];
  for (let cell = came.get(key(...goal)); cell; cell = came.get(key(...cell))) path.unshift(at(...cell));
  const clear = ([x0, z0], [x1, z1]) => { const n = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / 0.1); for (let k = 0; k <= n; k++) if (!free(x0 + ((x1 - x0) * k) / n, z0 + ((z1 - z0) * k) / n)) return false; return true; };
  const taut = [path[0]];
  for (let k = 0; k < path.length - 1; ) {
    let far = path.length - 1;
    while (far > k + 1 && !clear(path[k], path[far])) far--;
    taut.push(path[(k = far)]);
  }
  return taut.map(([x, z]) => level.point(x, z, new THREE.Vector3()));
}

/** Every footfall of a round trip over `legs`, each a flight's name and +1 to climb it or -1 to come down. `lane` is how far they keep to one side. */
function footfalls(atlas, legs, lane) {
  const falls = [], ways = legs.map(([name, sense]) => ({ flight: atlas.places[name], sense }));
  const spotOn = (flight, s, high) => flight.foot.clone().addScaledVector(flight.ahead, s).addScaledVector(flight.up, high).addScaledVector(flight.side, lane);
  ways.forEach(({ flight, sense }, leg) => {
    const { steps, run, rise } = flight, tread = run / steps, riser = rise / steps, turned = (k) => flight.angle(tread * (k + 0.5));
    for (let n = 0; n < steps; n++) {
      const k = sense > 0 ? n : steps - 1 - n, up = flight.frame(0, -tread * (k + 0.5), blank()).up;
      const spot = flight.kind === 'penrose' ? spotOn(flight, tread * (k + 0.5), 0.065) : flight.turns && turned(k) > Math.PI / 4 ? spotOn(flight, tread * k, riser * (k + 0.5)) : spotOn(flight, tread * (k + 0.5), riser * (k + 1));
      falls.push({ spot, up, stairs: true, edge: Math.sign(lane * sense) });
    }
    const next = ways[(leg + 1) % ways.length], level = atlas.places[sense > 0 ? flight.end : flight.start], end = (way, last) => {
      const point = spotOn(way.flight, (way.sense > 0) === last ? way.flight.run : 0, (way.sense > 0) === last ? way.flight.rise : 0), beyond = way.flight.frame(0, (way.sense > 0) === last ? -way.flight.run : 0, blank()).along;
      return { point, onward: beyond.clone().multiplyScalar(way.sense * (last ? -1 : 1)) };
    };
    const a = end({ flight, sense }, true), b = end(next, false);
    const out = a.point.clone().addScaledVector(a.onward, 0.45), into = b.point.clone().addScaledVector(b.onward, -0.45);
    const route = flight.kind === 'penrose' ? [a.point.clone().addScaledVector(a.onward, 0.3), a.point.clone().lerp(b.point, 0.5).addScaledVector(a.onward, 0.16).addScaledVector(b.onward, -0.16), b.point.clone().addScaledVector(b.onward, -0.3)] : [out, ...stroll(level, out, into)];
    const curve = new THREE.CatmullRomCurve3([falls.at(-1).spot, ...route.filter((p, k) => !k || p.distanceTo(route[k - 1]) > 0.05), b.point], false, 'centripetal', 0.5), long = curve.getLength(), count = Math.max(2, Math.round(long / PACE));
    for (let k = 1; k < count; k++) {
      const spot = curve.getPointAt(k / count);
      spot.addScaledVector(level.up, level.origin.clone().sub(spot).dot(level.up));
      falls.push({ spot, up: level.up.clone() });
    }
  });
  if (falls.length % 2) falls.splice(falls.findLastIndex((fall) => !fall.stairs), 1);
  return falls;
}

const ROOF = [0, 1, 2, 3].map((k) => [`roofside${k}`, 1]);
/** Two files on the roof that never get any higher or lower, one party that walks the ceiling and every wall, and one that shares its stairs. */
const PARTIES = [
  { legs: ROOF, lane: 0.36, count: 2 },
  { legs: ROOF.map(([name]) => [name, -1]).reverse(), lane: -0.34, count: 1 },
  { legs: [['groundLeft', 1], ['topLeft', -1], ['rightTop', -1], ['bridgeRight', -1], ['toBridge', -1], ['groundTerrace', -1]], lane: 0.34, count: 3 },
  { legs: [['bridgeRight', 1], ['rightFar', 1], ['bridgeFar', -1]], lane: -0.34, count: 2 },
];

/** Jointed wooden figures who each walk on whichever floor is theirs. */
export class Walkers {
  constructor(atlas, parts) {
    this.group = new THREE.Group();
    this.loft = new THREE.Group();
    this.figures = [];
    for (const { legs, lane, count } of PARTIES) {
      const falls = footfalls(atlas, legs, lane);
      for (let k = 0; k < count; k++) this.figures.push(this.assemble(falls, (k * falls.length) / count + 3));
    }
    this.sets = Object.entries(parts).map(([name, part]) => {
      const bones = this.figures.flatMap((figure) => (LIMBS.includes(name) ? [figure.bones[`${name}-1`], figure.bones[`${name}1`]] : [figure.bones[name]]));
      const bodies = meshesOf(part).map((mesh) => Object.assign(new THREE.InstancedMesh(plainGeometry(mesh), mesh.material, bones.length), { frustumCulled: false }));
      part.removeFromParent();
      this.group.add(...bodies);
      return { bones, bodies };
    });
    this.shade = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.62, 0.4), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 vUv; void main() { float r = dot(vUv, vUv); gl_FragColor = vec4(0.03, 0.025, 0.02, 0.5 * exp(-3.2 * r) * smoothstep(1.0, 0.6, r)); }',
    }), this.figures.length * 2);
    this.shade.frustumCulled = false;
    this.shade.renderOrder = 2;
    this.group.add(this.shade);
  }

  assemble(falls, step) {
    const bones = {}, body = new THREE.Group(), put = (name) => (bones[name] = new THREE.Group());
    const pelvis = put('pelvis'), chest = put('chest'), head = put('head');
    chest.position.y = 0.125, head.position.y = 0.43;
    body.add(pelvis), pelvis.add(chest), chest.add(head);
    for (const side of [-1, 1]) {
      const upper = put(`upperarm${side}`), lower = put(`forearm${side}`), hand = put(`hand${side}`);
      upper.position.set(0, 0.325, side * 0.182), lower.position.y = -0.29, hand.position.y = -0.25;
      chest.add(upper), upper.add(lower), lower.add(hand);
      for (const part of ['thigh', 'shin', 'foot']) this.loft.add(put(`${part}${side}`));
    }
    this.loft.add(body);
    return { falls, bones, body, step, pace: 1, gaze: 0, shift: 0, spot: new THREE.Vector3(1e3, 1e3, 1e3), up: new THREE.Vector3(0, 1, 0), ahead: new THREE.Vector3(1, 0, 0), aside: new THREE.Vector3(), soles: [new THREE.Matrix4(), new THREE.Matrix4()] };
  }

  at({ falls }, index) {
    return falls[euclideanModulo(Math.floor(index), falls.length)];
  }

  /** Between footfalls `step` and the next. */
  between(figure, step, spot, up) {
    const a = this.at(figure, step), b = this.at(figure, step + 1), f = step - Math.floor(step);
    spot.lerpVectors(a.spot, b.spot, f);
    up.lerpVectors(a.up, b.up, f).normalize();
  }

  update(delta, player) {
    for (const figure of this.figures) {
      this.between(figure, figure.step + 0.5, figure.spot, figure.up);
      this.between(figure, figure.step + 2.6, _ahead, _b);
      figure.ahead.copy(_ahead).sub(figure.spot).addScaledVector(figure.up, -_ahead.sub(figure.spot).dot(figure.up)).normalize();
      figure.aside.crossVectors(figure.ahead, figure.up);
      figure.spot.addScaledVector(figure.aside, figure.shift);
    }
    this.figures.forEach((figure, k) => {
      const toPlayer = _c.copy(player).sub(figure.spot), distance = toPlayer.length(), inFront = toPlayer.dot(figure.ahead) / Math.max(distance, 0.01);
      const off = toPlayer.dot(figure.aside), wide = Math.abs(off), meets = distance < 1.9 && inFront > 0;
      const sees = (one, other) => { const gap = _d.copy(other.spot).sub(one.spot), far = gap.length(); return far < 1.0 && gap.dot(one.ahead) > 0.6 * far && Math.abs(gap.dot(one.aside)) < 0.42; };
      const blocked = (distance < 1.25 && inFront > 0.1 && wide < 0.42) || this.figures.some((other, j) => j !== k && sees(figure, other) && !(j > k && sees(other, figure)));
      figure.pace += ((blocked ? 0 : 1) - figure.pace) * (1 - Math.exp(-delta * 7));
      if (blocked && figure.pace < 0.25) figure.step += (Math.round(figure.step) - figure.step) * (1 - Math.exp(-delta * 5));
      else figure.step += (delta / BEAT) * figure.pace;
      const look = distance < 3.2 ? clamp(Math.atan2(-toPlayer.dot(figure.aside), toPlayer.dot(figure.ahead)), -1.15, 1.15) : 0;
      figure.gaze += (look - figure.gaze) * (1 - Math.exp(-delta * 3));
      const room = meets ? 0.2 * (this.at(figure, figure.step).edge || -Math.sign(off) || 1) : 0;
      figure.shift += (room - figure.shift) * (1 - Math.exp(-delta * 5));
      this.pose(figure);
    });
    this.loft.updateMatrixWorld(true);
    for (const { bones, bodies } of this.sets) for (const body of bodies) {
      bones.forEach((bone, slot) => body.setMatrixAt(slot, bone.matrixWorld));
      body.instanceMatrix.needsUpdate = true;
    }
    this.figures.forEach(({ soles }, k) => soles.forEach((sole, side) => this.shade.setMatrixAt(2 * k + side, sole)));
    this.shade.instanceMatrix.needsUpdate = true;
  }

  pose(figure) {
    const { bones, body, step, spot, up, ahead, aside } = figure, whole = Math.floor(step), f = step - whole;
    const here = this.at(figure, step), next = this.at(figure, step + 1), climbs = here.stairs && next.stairs, rise = climbs ? _b.copy(next.spot).sub(here.spot).dot(up) : 0;
    const height = HIP - (climbs ? 0.055 : 0.012) + 0.018 * Math.cos((f - 0.5) * 2 * Math.PI) + 0.02;
    _hip.copy(spot).addScaledVector(up, height);
    body.position.copy(_hip);
    body.quaternion.setFromRotationMatrix(_frame.makeBasis(ahead, up, aside));
    const swing = Math.cos((step % 2) * Math.PI);
    bones.pelvis.rotation.set(0, 0.10 * swing, 0);
    bones.chest.rotation.set(0, -0.20 * swing, -0.035 - 0.12 * clamp(rise / 0.2, -0.3, 1));
    bones.head.rotation.set(0, 0.10 * swing + figure.gaze, 0.03);
    [-1, 1].forEach((side, slot) => {
      const planted = euclideanModulo(whole, 2) === (side > 0 ? 0 : 1);
      const from = this.at(figure, planted ? whole : whole - 1), to = this.at(figure, planted ? whole : whole + 1), t = planted ? 0 : smoothstep(f, 0.08, 0.94);
      _foot.copy(from.spot).lerp(to.spot, t).addScaledVector(aside, side * APART + figure.shift);
      const lift = planted ? 0 : Math.sin(Math.PI * t) * (climbs ? 0.15 : 0.075), fade = 1 - 0.75 * Math.min(lift / 0.1, 1);
      _d.copy(_foot).addScaledVector(ahead, 0.05).addScaledVector(up, 0.004);
      figure.soles[slot].makeBasis(_e.copy(ahead).multiplyScalar(fade), _f.copy(aside).multiplyScalar(-fade), up).setPosition(_d);
      _foot.addScaledVector(up, ANKLE + lift);
      const roll = planted ? -0.28 * smoothstep(f, 0.62, 1) : -0.5 * Math.sin(Math.PI * Math.min(1, t * 1.6)) * (t < 0.62 ? 1 : 0) + 0.2 * Math.sin(Math.PI * smoothstep(t, 0.6, 1));
      _joint.copy(_hip).addScaledVector(aside, side * APART).addScaledVector(up, -0.02);
      this.leg(figure, side, roll);
      const reach = side * swing;
      bones[`upperarm${side}`].rotation.set(side * -0.07, 0, -0.06 - 0.42 * reach);
      bones[`forearm${side}`].rotation.set(0, 0, 0.3 + 0.16 * -reach);
      bones[`hand${side}`].rotation.set(0, 0, 0.08);
    });
  }

  /** Bends the knee so that the foot is where it has to be. */
  leg({ bones, ahead, up, aside }, side, roll) {
    const to = _c.copy(_foot).sub(_joint), long = Math.min(to.length(), THIGH + SHIN - 0.004);
    to.normalize();
    _foot.copy(_joint).addScaledVector(to, long);
    const cosine = clamp((THIGH ** 2 + long ** 2 - SHIN ** 2) / (2 * THIGH * long), -1, 1), forward = _d.copy(ahead).addScaledVector(to, -ahead.dot(to)).normalize();
    const knee = _knee.copy(_joint).addScaledVector(to, THIGH * cosine).addScaledVector(forward, THIGH * Math.sqrt(1 - cosine * cosine));
    const hang = (bone, top, end) => {
      _e.copy(top).sub(end).normalize();
      _f.copy(ahead).addScaledVector(_e, -ahead.dot(_e)).normalize();
      bone.position.copy(top);
      bone.quaternion.setFromRotationMatrix(_frame.makeBasis(_f, _e, _g.crossVectors(_f, _e)));
    };
    hang(bones[`thigh${side}`], _joint, knee), hang(bones[`shin${side}`], knee, _foot);
    const foot = bones[`foot${side}`];
    foot.position.copy(_foot);
    foot.quaternion.setFromRotationMatrix(_frame.makeBasis(ahead, up, aside)).multiply(_turn.setFromAxisAngle(_z, roll));
  }
}
const [_b, _c, _d, _e, _f, _g, _ahead, _hip, _foot, _joint, _knee] = Array.from({ length: 11 }, () => new THREE.Vector3()), _frame = new THREE.Matrix4(), _turn = new THREE.Quaternion(), _z = new THREE.Vector3(0, 0, 1);
