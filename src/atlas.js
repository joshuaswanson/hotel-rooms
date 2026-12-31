import * as THREE from 'three';

const { clamp, smoothstep } = THREE.MathUtils;
const BODY = 0.27, STEEP = [1.1, 1.1], EASE = 0.9, LIP = 0.02, APPROACH = 0.55;
const vector = (list) => new THREE.Vector3(...list);

/** A flat place with its own idea of up. Whoever stands there is at (x, z) in it: x across, z back from where they would face. */
class Level {
  constructor(name, { origin, across, up, along, areas, blocks, ground }, base) {
    Object.assign(this, { name, origin: vector(origin), across: vector(across), up: vector(up), along: vector(along), areas, blocks, ground, base, gates: [] });
  }

  frame(_, z, out) {
    out.across.copy(this.across), out.up.copy(this.up), out.along.copy(this.along);
    return out;
  }

  point(x, z, target) {
    return target.copy(this.origin).addScaledVector(this.across, x).addScaledVector(this.along, z);
  }

  locate(world) {
    const away = _a.copy(world).sub(this.origin);
    return [away.dot(this.across), away.dot(this.along)];
  }

  nearGate(x, z) {
    return this.gates.find((gate) => Math.abs((x - gate.x) * gate.az - (z - gate.z) * gate.ax) < gate.half && Math.abs((x - gate.x) * gate.ax + (z - gate.z) * gate.az) < APPROACH);
  }

  covered(x, z) {
    return this.areas.some(([x0, z0, x1, z1]) => x > x0 && x < x1 && z > z0 && z < z1);
  }

  open(x, z) {
    if (this.nearGate(x, z)) return true;
    if (this.blocks.some(([x0, z0, x1, z1]) => x > x0 - BODY && x < x1 + BODY && z > z0 - BODY && z < z1 + BODY)) return false;
    return [[BODY, 0], [-BODY, 0], [0, BODY], [0, -BODY]].every(([a, b]) => this.covered(x + a, z + b));
  }

  /** The nearest thing to where they wanted to go that they can stand on. */
  allow(x, z, from) {
    if (this.open(x, z) || !from || !this.open(...from)) return [x, z];
    return [[x, from[1]], [from[0], z]].find(([a, b]) => this.open(a, b)) ?? from;
  }

  leaving(x, z) {
    const gate = this.gates.find((g) => Math.abs((x - g.x) * g.az - (z - g.z) * g.ax) < g.half + 0.05 && (x - g.x) * g.ax + (z - g.z) * g.az > 0 && (x - g.x) * g.ax + (z - g.z) * g.az < APPROACH);
    return gate?.to;
  }
}

/** A way between two levels along which up may turn over or lean. Whoever is on it is z = -s, s being how far along they are. */
class Flight {
  constructor(data, base) {
    Object.assign(this, data, { foot: vector(data.foot), head: vector(data.head), ahead: vector(data.ahead), up: vector(data.up), side: vector(data.side), base });
    this.half = this.wide / 2 - (this.kind === 'channel' ? 0.38 : 0.3);
  }

  /** How far up has turned back from the way ahead. */
  angle(s) {
    if (this.turns) return this.turns * smoothstep(s, STEEP[0], this.run - STEEP[1]);
    return this.tilt * smoothstep(s, 0, EASE) * smoothstep(this.run - s, 0, EASE);
  }

  frame(_, z, out) {
    const a = this.angle(clamp(-z, 0, this.run)), c = Math.cos(a), d = Math.sin(a);
    out.across.copy(this.side);
    out.up.copy(this.up).multiplyScalar(c).addScaledVector(this.ahead, -d);
    out.along.copy(this.ahead).multiplyScalar(-c).addScaledVector(this.up, -d);
    return out;
  }

  point(x, z, target) {
    const s = -z;
    target.copy(this.foot).addScaledVector(this.ahead, s).addScaledVector(this.up, (this.rise * s) / this.run).addScaledVector(this.side, x);
    return this.kind === 'penrose' ? target.addScaledVector(this.up, 0.075 * smoothstep(s, 0, 0.4) * smoothstep(this.run - s, 0, 0.4)) : target;
  }

  locate(world) {
    const away = _a.copy(world).sub(this.foot);
    return [away.dot(this.side), -away.dot(this.ahead)];
  }

  allow(x, z) {
    return [clamp(x, -this.half, this.half), z];
  }

  leaving(_, z) {
    return -z < 0 ? this.start : -z > this.run ? this.end : null;
  }
}

const blank = () => ({ across: new THREE.Vector3(), up: new THREE.Vector3(), along: new THREE.Vector3() });

/** Every place in the house and how they join. */
export class Atlas {
  constructor({ levels, flights, doorsteps }) {
    this.places = {};
    let shelf = 0;
    for (const [name, data] of Object.entries(levels)) this.places[name] = new Level(name, data, name === 'terrace' ? [data.origin[0], data.origin[2]] : [80 * ++shelf, 400]);
    for (const { from, to, ...data } of flights) this.places[data.name] = Object.assign(new Flight(data, [80 * ++shelf, 400]), { start: from, end: to });
    const gate = (level, at, ahead, wide, to) => {
      const place = this.places[level], [x, z] = place.locate(at);
      place.gates.push({ x, z, ax: Math.round(ahead.dot(place.across)), az: Math.round(ahead.dot(place.along)), half: wide / 2 - BODY + 0.02, to });
    };
    for (const { name } of flights) {
      const flight = this.places[name], { along } = flight.frame(0, -flight.run, blank());
      gate(flight.start, flight.foot, flight.ahead, flight.wide, name), gate(flight.end, flight.head, along, flight.wide, name);
    }
    for (const { from, to, at, ahead, wide } of doorsteps) gate(from, vector(at), vector(ahead), wide, to), gate(to, vector(at), vector(ahead).negate(), wide, from);
  }
}

/** Keeps track of which place somebody is in. Their own position is flat, and `carry` puts their eyes where that really is. */
export class Footing {
  constructor(atlas) {
    this.atlas = atlas;
    this.place = atlas.places.terrace;
    this.was = null;
    this.spot = new THREE.Vector3();
    this.now = blank();
    this.rolled = new THREE.Quaternion();
  }

  local({ x, z }) {
    return [x - this.place.base[0], z - this.place.base[1]];
  }

  put(position, [x, z]) {
    position.x = this.place.base[0] + x;
    position.z = this.place.base[1] + z;
    this.was = [x, z];
  }

  /** `turn(angle)` is told how much the axes have turned under whoever crosses into another place. */
  confine(position, turn) {
    const [x, z] = this.place.allow(...this.local(position), this.was), onward = this.place.leaving(x, z);
    if (onward) this.cross(position, x, z, this.atlas.places[onward], turn);
    else this.put(position, [x, z]);
  }

  cross(position, x, z, next, turn) {
    const here = this.place.point(x, z, _b), before = this.place.frame(x, z, _before), [nx, nz] = next.locate(here);
    const after = next.frame(nx, nz, _after), ahead = _c.copy(before.along).negate();
    this.place = next;
    if (next.run) this.put(position, [clamp(nx, -next.half, next.half), -clamp(-nz, LIP, next.run - LIP)]);
    else this.put(position, [nx, nz]);
    turn(Math.atan2(-ahead.dot(after.across), -ahead.dot(after.along)));
  }

  leave(position) {
    this.place = this.atlas.places.terrace;
    this.was = null;
    if (position) this.put(position, [0.4, 0]);
  }

  /** Moves a camera that thinks the floor is flat to where it really is. */
  carry(camera, position) {
    const [x, z] = this.local(position), [cx, cz] = this.local(camera.position), high = camera.position.y;
    const { across, up, along } = this.place.frame(x, z, this.now);
    this.place.point(x, z, this.spot);
    camera.position.copy(this.spot).addScaledVector(across, cx - x).addScaledVector(along, cz - z).addScaledVector(up, high);
    camera.quaternion.premultiply(this.rolled.setFromRotationMatrix(_frame.makeBasis(across, up, along)));
  }
}
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _before = blank(), _after = blank(), _frame = new THREE.Matrix4();
