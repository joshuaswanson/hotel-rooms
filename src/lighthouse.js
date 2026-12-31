import * as THREE from 'three';
import { candleFlames } from './candles.js';
import { Flood } from './flood.js';
import { PERIOD, ROCK_SPAN, TOWER, WAY, at, crest, heave, isGiant, place, storm, tugAt, washAt } from './gale.js';
import { hangFrom, meshesOf } from './geometry.js';
import { steam } from './kitchen.js';
import { cutGlass, mantle } from './lens.js';
import { Lightning } from './lightning.js';
import { Partition } from './partition.js';
import { Sea, heavens } from './sea.js';
import { Doorway } from './threshold.js';
import { breakers } from './breakers.js';
import { beams, drowning, lashed, rain, spindrift } from './weather.js';

const { clamp, lerp, smoothstep, degToRad, radToDeg } = THREE.MathUtils;
/** As in lighthouse_plan.py. Turns are counted in degrees round the wall from the foot of the stair, to the right. */
const WALL = 3.3, STOREROOM = 3.2, LANTERN = 9.2, STAIR = { foot: -62, inner: 2.36, sweep: 405 }, LEVEL = [126.4, 152];
/** Height underfoot so far round the stair, which levels out beside the storeroom, and the other way about. */
const slope = (turned) => turned < LEVEL[1] ? lerp(0.06, STOREROOM, clamp(turned / LEVEL[0], 0, 1)) : lerp(STOREROOM, LANTERN, clamp((turned - LEVEL[1]) / (STAIR.sweep - LEVEL[1]), 0, 1));
const turnAt = (z) => z < STOREROOM ? z / STOREROOM * LEVEL[0] : lerp(LEVEL[1], STAIR.sweep, (z - STOREROOM) / (LANTERN - STOREROOM));
const REACH = WALL - 0.27, RAIL = STAIR.inner + 0.27, CUPBOARDS = 101, LEDGE = STAIR.inner - 0.36;
/** Turns between which the wall can be reached: past the stair's well in the storeroom, and where its rail is open. */
const LANDING = [129.4, 150], WATCH = [[...LANDING], [turnAt(STOREROOM + 2.34) - 360, turnAt(STOREROOM - 2.02) - 6]], TOP = STAIR.sweep - 360, LOFT = [[TOP - 2, turnAt(LANTERN - 2.05) - 6]];
const GALLERY = { from: 60.5, to: 74.5, glass: 3.24, hinge: 3.268, tall: 2.08, inner: 3.78, outer: 4.54, swing: 1.6, clear: 3.1 };
const DOOR = { out: 8.2, half: 0.5, tall: 2.1, swing: 1.62 }, SILL = 8.5, PORCH = [7.2, 8.45], APRON = 4.9;
const PATH = [[8.3, 0], [10.4, 0.15], [12.2, -0.55], [14.2, -0.35], [16, 0.9], [17.6, 1.6]], CHAIN = { side: 0.88, from: 9.8, to: 16.6 };
const GRID = 512;
/** Water this deep takes you off your feet altogether, and below this the rock belongs to the sea. */
const CHIN = 1.3, BRINK = -3.2;
/** Which of the flames burns on the table by the window. */
const TABLE_LAMP = 1;
const VAPOUR = new THREE.Color(0.55, 0.42, 0.3);

/** The height of the rock under any point, from the same map the sea breaks on. */
class Rock {
  constructor(buffer) {
    this.heights = new Float32Array(buffer);
    const half = Uint16Array.from(this.heights, THREE.DataUtils.toHalfFloat);
    const texture = Object.assign(new THREE.DataTexture(half, GRID, GRID, THREE.RedFormat, THREE.HalfFloatType), { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
    storm.uRock.value = texture;
  }

  at(u, v) {
    const x = clamp((TOWER.u + 6 + ROCK_SPAN / 2 - u) / ROCK_SPAN * GRID - 0.5, 0, GRID - 1.001), y = clamp((v + ROCK_SPAN / 2) / ROCK_SPAN * GRID - 0.5, 0, GRID - 1.001);
    const i = Math.floor(x), j = Math.floor(y), h = (a, b) => this.heights[(j + b) * GRID + i + a];
    return lerp(lerp(h(0, 0), h(1, 0), x - i), lerp(h(0, 1), h(1, 1), x - i), y - j);
  }
}

/** How far along the path you are nearest to, and how far to the side of it, left being positive. */
function besidePath(u, v) {
  let best = { far: Infinity };
  PATH.slice(1).forEach(([c, d], k) => {
    const [a, b] = PATH[k], long = Math.hypot(c - a, d - b), along = clamp(((u - a) * (c - a) + (v - b) * (d - b)) / long ** 2, 0, 1);
    const foot = [a + (c - a) * along, b + (d - b) * along], far = Math.hypot(u - foot[0], v - foot[1]);
    if (far < best.far) best = { far, foot, side: Math.sign((v - foot[1]) * (c - a) - (u - foot[0]) * (d - b)) || 1 };
  });
  return best;
}

function seaDoor(house, sounds, exposed) {
  const { out, half, tall, swing } = DOOR, leaf = hangFrom(house.getObjectByName('door_sea'), at(out, -half, 0));
  const box = (u0, v0, u1, v1) => new THREE.Box3().setFromPoints([at(u0, v0, 0), at(u1, v1, tall)]);
  const footprint = ({ min, max }) => ({ minX: min.x, maxX: max.x, minZ: min.z, maxZ: max.z });
  return new Partition({
    half: 0.55,
    plane: (eye) => { const [u, v] = place(eye.x, eye.z); return [eye.y < STOREROOM ? u - out : Infinity, v]; },
    move: (open) => (leaf.rotation.y = -swing * open),
    leaf,
    doorway: 0.3,
    hides: (eye, spot) => {
      const [u0, v0] = place(eye.x, eye.z), [u1, v1] = place(spot.x, spot.z);
      return PORCH.some((mouth) => u0 < mouth && u1 > mouth && Math.abs(lerp(v0, v1, (mouth - u0) / (u1 - u0))) > half + 0.03);
    },
    shut: [footprint(box(out - 0.05, -half, out + 0.09, half))],
    ajar: [],
    onMove: (open) => open ? sounds.unbar() : sounds.porchDoor(),
    onShut: () => exposed.shut(),
  });
}

/** The bay of the lantern's glass that opens onto the gallery. */
function galleryDoor(house, sounds) {
  const { from, to, glass, hinge: edge, swing } = GALLERY, spot = (angle, r, z) => at(TOWER.u + r * Math.cos(degToRad(angle)), r * Math.sin(degToRad(angle)), z), hinge = spot(from + 0.2, edge, LANTERN);
  const leaf = hangFrom(house.getObjectByName('door_gallery'), hinge);
  return new Partition({
    half: 0.38,
    plane: (eye) => {
      const [u, v] = place(eye.x, eye.z), r = Math.hypot(u - TOWER.u, v), off = degToRad(radToDeg(Math.atan2(v, u - TOWER.u)) - (from + to) / 2);
      return [eye.y > LANTERN ? r * Math.cos(off) - glass : Infinity, r * Math.sin(off)];
    },
    move: (open) => (leaf.rotation.y = swing * open),
    leaf,
    shut: [],
    ajar: [],
    onMove: (open) => open ? sounds.unbar() : sounds.porchDoor(),
    onShut: () => sounds.slam(),
  });
}

/** A lighthouse on a rock, in a force twelve. */
export class Lighthouse {
  constructor({ house, skerry, files, interiors, sounds, renderer }) {
    this.group = new THREE.Group();
    this.rock = new Rock(files.heights);
    this.sea = new Sea(renderer);
    const { froth } = this.sea, { facts } = files, spot = (p) => new THREE.Vector3(...p);
    this.sky = heavens();
    this.beams = beams();
    this.lightning = new Lightning();
    this.breakers = breakers();
    sounds.thread(files.tapes);
    this.weather = [rain(), ...this.breakers.meshes, spindrift(froth), this.beams, this.sea.mesh, this.sky, this.lightning.mesh];
    this.vapour = steam(spot(facts.spout), 0.07, VAPOUR);
    this.flames = candleFlames(facts.flames, 0.11);
    this.hanging = { flame: candleFlames([facts.hanging], 0.14), hook: spot(facts.hook), below: spot(facts.hanging).sub(spot(facts.hook)), tilt: new THREE.Vector2(), speed: new THREE.Vector2() };
    this.hanging.lamp = hangFrom(house.getObjectByName('hanginglamp'), this.hanging.hook);
    this.lens = hangFrom(house.getObjectByName('greatlens'), spot(facts.beacon));
    const entrance = house.getObjectByName('door_101_inner');
    const panes = lashed();
    for (const mesh of meshesOf(house)) if (mesh.material.name === 'glass_storm') Object.assign(mesh, { material: panes, renderOrder: 12 });
    const heart = spot(facts.beacon), lensGlass = cutGlass(heart);
    for (const mesh of meshesOf(house)) if (mesh.material.name === 'lens') Object.assign(mesh, { material: lensGlass, renderOrder: 10 });
    this.group.add(mantle(heart));
    this.flood = new Flood({ house, facts, interior: interiors.lighthouse, sounds, renderer, sea: this.sea, rock: { feel: (x, z, water) => this.onRock(x, z, water), at: (u, v) => this.rock.at(u, v) } });
    this.doorway = new Doorway('lighthouse', [house, skerry], entrance);
    this.drowning = drowning();
    this.group.add(skerry, ...this.weather, this.vapour, this.flames, this.hanging.flame, this.drowning.veil, ...this.flood.meshes);
    this.wicks = this.flames.geometry.attributes.aSpot.clone();
    this.partitions = [seaDoor(house, sounds, { shut: () => sounds.slam() }), galleryDoor(house, sounds)];
    [this.door, this.hatch] = this.partitions;
    const glow = (interior) => ({ uniform: interior.uniforms.uWindow, still: interior.uniforms.uWindow.value });
    Object.assign(this, { sounds, renderer, windows: [glow(interiors.lighthouse), glow(interiors.skerry)], lamps: interiors.lighthouse.uniforms.uLamps, bright: interiors.lighthouse.uniforms.uLamps.value });
    Object.assign(this, { zone: 'room', turned: 0, was: null, last: null, jolt: 0, shove: { x: 0, z: 0, hold: 0 }, heard: null, swept: null, lost: false, wide: false, exposed: 0, ticked: 0, embers: meshesOf(house).map(({ material }) => material).filter(({ name }) => name === 'embers') });
  }

  get level() {
    return { room: 'keeper', store: 'store' }[this.zone] ?? 'aloft';
  }

  strays(eye, within) {
    if (!within) this.zone = 'room', this.was = null;
    return within && this.zone !== 'room';
  }

  underfoot() {
    if (this.zone === 'room' && this.flood.wet) return 'water';
    return { rock: 'rock', stair: 'stone', room: 'boards', store: 'boards', lantern: 'boards', gallery: 'stone' }[this.zone];
  }

  floor(x, z) {
    if (this.zone === 'stair') return slope(this.turned);
    if (this.zone === 'lantern' || this.zone === 'gallery') return LANTERN;
    if (this.zone === 'store') return STOREROOM;
    return this.zone === 'rock' ? this.rock.at(...place(x, z)) : 0;
  }

  /** Keeps you on whatever you are standing on, and notices when you step from one thing to another. */
  confine(position) {
    let [u, v] = place(position.x, position.z);
    if (this.zone === 'rock') [u, v] = this.overRock(u, v);
    else if (u > SILL && this.zone === 'room') this.zone = 'rock';
    else if (Math.hypot(u - TOWER.u, v) > REACH && Math.abs(v) < DOOR.half && this.zone === 'room') v = clamp(v, -DOOR.half + 0.24, DOOR.half - 0.24);
    else [u, v] = this.indoors(u, v);
    if (this.zone === 'room') {
      const spot = at(u, v, 0), porch = Math.abs(v) < DOOR.half && Math.hypot(u - TOWER.u, v) > REACH;
      if (this.flood.wreck.meet(spot)) {
        const [a, b] = place(spot.x, spot.z);
        [u, v] = porch ? [a, clamp(b, -DOOR.half + 0.24, DOOR.half - 0.24)] : this.indoors(a, b);
      }
    }
    this.was = [u, v];
    const back = at(u, v, 0);
    position.x = back.x;
    position.z = back.z;
  }

  indoors(u, v) {
    let r = Math.hypot(u - TOWER.u, v), angle = radToDeg(Math.atan2(v, u - TOWER.u));
    const round = ((STAIR.foot - angle) % 360 + 360) % 360, before = this.round ?? round, moved = ((round - before + 540) % 360) - 180;
    this.round = round;
    const doors = this.zone === 'room' && Math.abs(v) < DOOR.half - 0.2;
    const { from, to, clear } = GALLERY, aside = angle - (from + to) / 2, loft = this.zone === 'lantern' || this.zone === 'gallery';
    const gateway = loft && this.hatch.openness > 0.45 && Math.abs(aside) < clear + 3;
    if (gateway && r > REACH && r < GALLERY.inner) angle -= aside - clamp(aside, -clear, clear);
    if (!doors && !gateway && this.zone !== 'gallery') r = Math.min(r, REACH);
    const fence = (spans) => {
      const inside = (turn) => spans.some(([a, b]) => turn >= a && turn <= b || turn - 360 >= a && turn - 360 <= b);
      if (r <= LEDGE || inside(round) && (this.wide || r < LEDGE + 0.3 || moved === 0)) return void (this.wide = r > LEDGE);
      if (!this.wide || !inside(before)) return void (r = LEDGE, this.wide = false);
      angle += moved;
      this.round = before;
    };
    if (this.zone === 'stair') {
      this.turned += moved;
      if (this.turned < -0.5) this.zone = 'room';
      else if (this.turned > STAIR.sweep) this.zone = 'lantern', this.wide = true;
      else if (this.turned > LANDING[0] && this.turned < LANDING[1] && r < RAIL) {
        if (r < STAIR.inner - 0.05) this.zone = 'store', this.wide = true;
      } else r = clamp(r, RAIL, REACH);
    } else if (this.zone === 'store') {
      fence(WATCH);
      if (this.wide && r > STAIR.inner + 0.05 && this.round > LANDING[0] - 1 && this.round < LANDING[1] + 1) this.zone = 'stair', this.turned = this.round;
    } else if (this.zone === 'room') {
      if (moved > 0 && before > 300 && round < 60 && r > STAIR.inner + 0.05) this.zone = 'stair', this.turned = round, r = Math.max(r, RAIL);
      else if (round < CUPBOARDS && r > STAIR.inner - 0.25) {
        const past = CUPBOARDS - round;
        if (past < 6 && moved < 0 && r > STAIR.inner - 0.1) angle -= past, this.round = CUPBOARDS;
        else r = STAIR.inner - 0.25;
      }
    } else if (this.zone === 'gallery') {
      r = Math.min(r, GALLERY.outer);
      if (r < GALLERY.inner && !gateway) r = GALLERY.inner;
      if (gateway && r < GALLERY.glass + 0.1) this.zone = 'lantern', this.wide = true;
    } else {
      if (moved < 0 && before >= TOP && before < TOP + 90 && round < TOP && r > RAIL - 0.1) this.zone = 'stair', this.turned = round + 360, r = Math.max(r, RAIL);
      else if (gateway && r > GALLERY.glass + 0.2) this.zone = 'gallery';
      else fence(LOFT);
      r = Math.max(r, 0.92);
    }
    const a = degToRad(angle);
    return [TOWER.u + r * Math.cos(a), r * Math.sin(a)];
  }

  /** You can scramble, but not up or down anything steep, nor through the chains or the wall of the tower. */
  overRock(u, v) {
    const from = this.was ?? [u, v];
    if (u < SILL + 0.2 && Math.abs(v) < DOOR.half + 0.1 && Math.hypot(u - TOWER.u, v) < APRON) {
      if (u < SILL) this.zone = 'room';
      return [u, clamp(v, -DOOR.half + 0.24, DOOR.half - 0.24)];
    }
    const clear = ([a, b]) => {
      const far = Math.hypot(a - from[0], b - from[1]);
      const climb = this.rock.at(a, b) - this.rock.at(...from), borne = this.shove.hold > 0.35;
      if (far > 1e-5 && (borne ? climb > 2.2 * far + 0.012 : Math.abs(climb) > 1.25 * far + 0.012)) return false;
      return borne || this.rock.at(a, b) > BRINK;
    };
    [u, v] = [[u, v], [u, from[1]], [from[0], v], from].find(clear) ?? from;
    const now = besidePath(u, v), then = besidePath(...from), limit = CHAIN.side;
    if (now.foot[0] > CHAIN.from && now.foot[0] < CHAIN.to) {
      const inside = then.far < limit, wanted = inside ? Math.min(now.far, limit - 0.2) : Math.max(now.far, limit + 0.2);
      if (wanted !== now.far && now.far > 1e-4) [u, v] = [now.foot[0] + (u - now.foot[0]) / now.far * wanted, now.foot[1] + (v - now.foot[1]) / now.far * wanted];
    }
    const r = Math.hypot(u - TOWER.u, v);
    if (r < APRON && !(Math.abs(v) < DOOR.half - 0.2 && u > TOWER.u)) u = TOWER.u + (u - TOWER.u) * APRON / r, v *= APRON / r;
    return [u, v];
  }

  /** The hanging lamp swings, and the tower shudders when a great sea reaches it. */
  swing(time, delta) {
    const { tilt, speed, lamp, flame, hook, below } = this.hanging;
    for (const axis of ['x', 'y']) {
      speed[axis] += (-11.5 * tilt[axis] - 0.35 * speed[axis] + 0.10 * Math.sin(time * (axis === 'x' ? 0.83 : 1.27)) * Math.sin(time * 0.31)) * delta;
      tilt[axis] += speed[axis] * delta;
    }
    lamp.rotation.set(tilt.y, 0, tilt.x);
    const spot = below.clone().applyEuler(lamp.rotation).add(hook), anchor = flame.geometry.attributes.aSpot;
    anchor.setXYZ(0, ...spot);
    anchor.needsUpdate = true;
    this.jolt *= Math.exp(-delta * 2.6);
  }

  /** What each swell does as it arrives. */
  arrivals(time) {
    const n = Math.floor((time + 0.15) / PERIOD);
    if (this.heard === null) this.heard = n;
    if (n > this.heard) {
      this.heard = n;
      this.sounds.breaker(crest(n) / 9, this.exposed);
      this.due = isGiant(n) ? n * PERIOD + 0.95 : null;
    }
    if (this.due && time > this.due) {
      this.due = null;
      this.jolt = 1;
      this.hanging.speed.x += 0.55;
      this.hanging.speed.y += 0.22;
      this.sounds.pound(this.exposed);
    }
  }

  /** The sea shoving you up the rock, and dragging you back down it, or pouring round you indoors. */
  current(position, delta) {
    if (this.zone === 'room' || this.zone === 'stair' && this.turned < 60) return this.flood.current(position, delta);
    const { shove } = this, out = this.zone === 'rock' && !this.swept, { speed, hold } = out ? tugAt(position, this.last ?? 0) : { speed: 0, hold: 0 };
    if (hold > 0.3 && shove.hold <= 0.3 && speed > 0) this.sounds.drench(hold);
    const catching = 1 - Math.exp(-delta * (hold > 0.02 ? 9 * hold : 6));
    shove.x += (speed * WAY[0] - shove.x) * catching;
    shove.z += (speed * WAY[1] - shove.z) * catching;
    shove.hold = hold;
    return shove;
  }

  /** Called after you have moved: takes hold of the camera while the sea has you, and shakes it when the tower is struck. */
  drift(camera, player, time) {
    const { veil, uniforms } = this.drowning;
    if (!this.swept && this.zone === 'rock') {
      const [u, v] = place(player.position.x, player.position.z), engulfed = washAt(player.position, time) > CHIN, dragged = this.rock.at(u, v) < BRINK - 0.15;
      if (engulfed || dragged) {
        this.swept = { from: camera.position.clone(), yaw: player.yaw, pitch: player.pitch, start: engulfed ? time : time - 1.4, begun: time, thrown: engulfed ? 6.5 : 0, side: Math.random() < 0.5 ? -1 : 1 };
        this.sounds.swallow();
      }
    }
    if (!this.swept) {
      const shove = this.zone === 'rock' ? this.shove : this.flood.pushed, against = shove.x * Math.cos(player.yaw) - shove.z * Math.sin(player.yaw), struggle = shove.hold * Math.min(Math.hypot(shove.x, shove.z) / 4, 1);
      camera.position.y += 0.012 * this.jolt * Math.sin(time * 47) - struggle * (0.16 + 0.05 * Math.sin(time * 9.3));
      camera.rotation.z += 0.004 * this.jolt * Math.sin(time * 39) - 0.028 * against * shove.hold + 0.02 * struggle * Math.sin(time * 6.1);
      camera.rotation.x += 0.018 * struggle * Math.sin(time * 7.7);
      const over = this.zone === 'room' ? this.flood.over(camera.position) : 0;
      uniforms.uUnder.value = smoothstep(over, -0.04, 0.12) * 0.9;
      veil.visible = uniforms.uUnder.value > 0.001;
      return;
    }
    const { from, start, begun, thrown, yaw, pitch, side } = this.swept, t = time - start, rush = smoothstep(t, 0, 0.4), drag = smoothstep(t, 1.4, 4.8);
    player.velocity.set(0, 0);
    const [u0, v0] = place(from.x, from.z), inland = thrown * (1 - Math.exp(-t * 2.1)), up = [u0 - WAY[0] * inland, v0 + WAY[1] * inland], round = Math.max(Math.hypot(up[0] - TOWER.u, up[1]), 0.01), kept = Math.max(APRON + 0.4, round) / round;
    const u = lerp(TOWER.u + (up[0] - TOWER.u) * kept, Math.max(u0, 9) + 17, drag ** 1.3), v = lerp(up[1] * kept, v0 + side * 5, drag);
    if (t < 5.2) {
      const spot = at(u, v, 0), rock = this.rock.at(u, v), breath = Math.exp(-(((t - 1.55) / 0.34) ** 2)), again = Math.exp(-(((t - 2.95) / 0.26) ** 2));
      const afloat = rock + washAt(spot, time) + 0.5 + 0.1 * Math.sin(t * 5.1);
      camera.position.set(spot.x, Math.max(lerp(lerp(from.y - 0.75 * rush, afloat, smoothstep(t, 0.5, 1.4)), -6.2, drag), rock + 0.35), spot.z);
      const tumble = smoothstep(t, 0.15, 3.4) * (1 - 0.6 * breath);
      camera.rotation.set(pitch + tumble * 1.3 * Math.sin(t * 1.9) + 0.3 * rush * (1 - breath), yaw + side * tumble * (0.5 * t + 0.5 * Math.sin(t * 2.6)), side * tumble * (1.1 * Math.sin(t * 1.5) + 0.4 * t), 'YXZ');
      uniforms.uUnder.value = smoothstep(t, 0, 0.14) * smoothstep(time - begun, 0, 0.25) * (1 - 0.85 * breath - 0.6 * again);
      uniforms.uDark.value = smoothstep(t, 3.8, 5.1);
    } else {
      uniforms.uDark.value = 1;
      this.lost = true;
    }
    veil.visible = uniforms.uUnder.value > 0.001 || uniforms.uDark.value > 0.001;
  }

  /** Puts the room back as it was before anyone went out. */
  recover() {
    const { veil, uniforms } = this.drowning;
    Object.assign(this, { zone: 'room', was: null, round: undefined, wide: false, swept: null, lost: false, shove: { x: 0, z: 0, hold: 0 } });
    for (const door of this.partitions) door.close();
    this.flood.tidy();
    uniforms.uUnder.value = uniforms.uDark.value = 0;
    veil.visible = false;
  }

  /** The water outside the sea door, and the ground it lies on. */
  onRock(x, z, water) {
    const [u, v] = place(x, z), ground = u < SILL ? 0 : this.rock.at(u, v);
    this.sea.runoff.feel(x, z, water);
    return Object.assign(water, { ground, surface: ground + water.depth, drawn: ground + water.depth });
  }

  /** Flames go out under water. */
  douse() {
    const { flood, flames, wicks, vapour } = this;
    vapour.visible = !flood.quenched;
    if (this.doused === flood.lampLost) return;
    this.doused = flood.lampLost;
    const { aSpot } = flames.geometry.attributes;
    aSpot.copy(wicks);
    if (this.doused) aSpot.setY(TABLE_LAMP, -50);
    aSpot.needsUpdate = true;
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    heave(time);
    this.breakers.update(time);
    const clap = this.lightning.update(time);
    if (clap !== null) this.sounds.thunder(clap, 'lighthouse', 0.45 + 0.55 * this.exposed);
    this.arrivals(time);
    this.last = time;
    this.swing(time, delta);
    this.sea.update(time);
    for (const door of this.partitions) door.update(time, eye);
    storm.uHotel.value = this.hotelOpen ? 1 : 0;
    const turn = time * 2 * Math.PI / 15;
    storm.uBeam.value.set(Math.cos(turn), Math.sin(turn));
    this.beams.visible = !this.swept;
    this.lens.rotation.y = -turn;
    this.sky.position.copy(eye);
    const lightning = 1 + 11 * storm.uFlash.value;
    for (const { uniform, still } of this.windows) uniform.value = still * lightning;
    this.flood.update(time, { open: this.door.openness > 0.35, hotel: this.hotelOpen });
    this.flood.wreck.tread(eye, this.zone === 'room' && this.last !== null && eye.y < STOREROOM);
    this.douse();
    this.lamps.value = this.bright * (1 + 0.012 * Math.sin(time * 6.1) * Math.sin(time * 2.3) + 0.010 * Math.sin(time * 11.7));
    for (const embers of this.embers) embers.color.setScalar(this.flood.quenched ? 0.02 : 1), embers.emissiveIntensity = this.flood.quenched ? 0 : 1.9 + 0.35 * Math.sin(time * 3.1) * Math.sin(time * 1.7) + 0.2 * Math.sin(time * 9.3);
    for (const { material } of [this.vapour, this.flames, this.hanging.flame]) material.uniforms.uTime.value = time;
    const goal = this.swept ? 1 : { rock: 1, gallery: 1, lantern: 0.4 + 0.45 * this.hatch.openness, store: 0.2, room: 0.62 * this.door.openness, stair: 0.12 + 0.2 * this.turned / STAIR.sweep }[this.zone];
    this.exposed += (goal - this.exposed) * (1 - Math.exp(-delta * 6));
    const beat = Math.floor(time);
    if (beat !== this.ticked) this.ticked = beat, this.sounds.tick(this.zone === 'room' ? 0.3 : 0, beat % 2 === 0, 'lighthouse');
  }
}
