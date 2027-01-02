import * as THREE from 'three';
import { BloomEffect, BrightnessContrastEffect, HueSaturationEffect, EffectComposer, EffectPass, NoiseEffect, BlendFunction, RenderPass, ToneMappingEffect, ToneMappingMode, VignetteEffect } from 'postprocessing';
import { Audio } from './audio.js';
import { colliders, gather, lightmap, model } from './depot.js';
import { Doors } from './doors.js';
import { Ashore } from './ashore.js';
import { Elevator } from './elevator.js';
import { solidFor } from './hideout.js';
import { Interior } from './interior.js';
import { CAR, CORRIDOR, LOBBY, ROOMS, STILL, WALL_BACK, doorsOf, insideRoom, meeting, settled, unsettled } from './layout.js';
import { HANDHELD } from './handheld.js';
import { Player } from './player.js';
import { litByLightmap, openRoom } from './rooms.js';
import { vacate } from './vacate.js';
import { enter, openBy } from './splash.js';
import { FIRE_DOORS, STAIRWELL, Stairwell } from './stairs.js';
import { Threshold } from './threshold.js';
import { Touch } from './touch.js';
import { picturesOf, release } from './warmup.js';

const FOV = 68;
const MAX_PIXELS = HANDHELD ? 1.5e6 : 3.4e6;

const canvas = document.querySelector('#view');
const reticle = document.querySelector('#reticle');
const doorway = document.querySelector('#doorway');
const doorwayArc = doorway.querySelector('.arc');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
canvas.addEventListener('webglcontextrestored', () => location.reload());
renderer.toneMapping = THREE.NoToneMapping;
renderer.localClippingEnabled = true;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0);
const camera = new THREE.PerspectiveCamera(FOV, 1, 0.05, 16000);

function composeEffects() {
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: HANDHELD ? 2 : 4 });
  const grain = new NoiseEffect({ blendFunction: BlendFunction.OVERLAY, premultiply: false });
  grain.blendMode.opacity.value = 0.045;
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(
    new EffectPass(
      camera,
      new BloomEffect({ mipmapBlur: true, luminanceThreshold: 1.0, luminanceSmoothing: 0.4, intensity: 0.75, radius: 0.72 }),
      new ToneMappingEffect({ mode: ToneMappingMode.AGX }),
      new HueSaturationEffect({ saturation: 0.14 }),
      new BrightnessContrastEffect({ brightness: 0.015, contrast: 0.17 }),
      new VignetteEffect({ offset: 0.32, darkness: 0.42 }),
      grain,
    ),
  );
  return composer;
}

const HALL = { box: CORRIDOR, probe: [0, 1.5, 0], typical: 0.12, mirror: 0.6, repeat: 4, lampsUp: 2.5, leaf: [0.16, 0.135, 0.105] };
const FLOORS = [
  { name: 'lobby', light: { ...LOBBY, lampGain: 1.75, typical: 0.12, mirror: 0.8 } },
  { name: 'first', light: HALL, specs: doorsOf(1) },
  { name: 'corridor', light: HALL, specs: doorsOf(2) },
];
/** Guests begin where the elevator would have let them out. */
const FIRST = 1;
/** How much of the first wait the elevator takes, that floor being the rest. */
const CAR_SHARE = 0.15;

async function start() {
  const files = await gather({ car: model('lift'), lamps: lightmap('lift.lamps'), boxes: colliders('lift') }, (share) => openBy(share * CAR_SHARE));
  const { car, boxes } = files;
  const building = new THREE.Group();
  scene.add(building);
  const thresholds = {};
  const cabin = new Interior({ box: CAR, probe: [0, 1.5, -15], lamps: files.lamps, typical: 0.12, mirror: 0.8 });
  cabin.adopt(car, { hasLightmap: litByLightmap });
  building.add(car);
  await cabin.capture(renderer, scene, async (work) => work(), 5);
  release(renderer, picturesOf([car], [files.lamps]));

  const audio = new Audio();
  const composer = composeEffects();
  const places = ['corridor', ...Object.keys(ROOMS)];
  const rooms = {};
  const waiting = new Map();
  const showWaiting = () => {
    const share = [...waiting.values()].at(-1);
    doorway.classList.toggle('on', share !== undefined);
    if (share === undefined) return;
    doorwayArc.style.transition = share ? '' : 'none';
    doorwayArc.style.strokeDashoffset = 1 - share;
  };
  /** Every room there is would not fit on the graphics card, so only the last one visited stays while the next is made up, and on a phone not even that. */
  const clearOut = (next) => {
    for (const room of Object.values(rooms)) {
      const { name } = room, door = doorTo(name);
      if (name === next || (name === current && !HANDHELD) || name === place || door.openness > 0) continue;
      door.strip();
      delete rooms[name];
      const gone = new Set(room.solids);
      for (const list of [boxes, solids]) list.splice(0, list.length, ...list.filter((box) => !gone.has(box)));
      vacate(room, Object.values(rooms), [renderer, scene, camera, audio, composer]);
    }
  };
  const prepare = async (name) => {
    const report = (share) => (waiting.set(name, share), showWaiting());
    if (!waiting.size) clearOut(name);
    report(0);
    try {
      const room = await openRoom(name, { renderer, scene, camera, target: composer.inputBuffer, audio, onProgress: report });
      rooms[name] = room;
      boxes.push(...room.boxes);
      room.solids = [...room.boxes, ...(room.world.partitions ?? []).flatMap((doors) => doors.colliders)];
      solids.push(...room.solids);
      fit(room.world);
      return room.root;
    } finally {
      waiting.delete(name);
      showWaiting();
    }
  };
  const storeys = {};
  /** Brings a floor into being the first time anyone goes there. */
  const build = async (level, report = () => {}) => {
    const { name, light, specs } = FLOORS[level];
    const { root, lamps, walls } = await gather({ root: model(name), lamps: lightmap(`${name}.lamps`), walls: colliders(name) }, report);
    root.traverse((node) => {
      if (node.material?.name === 'wall_clock_glass') node.visible = false;
      if (node.material?.name === 'wall_clock') node.geometry.deleteAttribute('uv1');
    });
    const interior = new Interior({ ...light, lamps });
    interior.adopt(root, { hasLightmap: litByLightmap });
    building.add(root);
    if (specs?.some(({ room }) => room === 'hideout')) solidFor(root);
    if (specs) thresholds[level] = new Threshold(root, interior);
    await photograph(root, interior);
    for (const box of walls) box.floor = level;
    boxes.push(...walls);
    solids.push(...walls);
    hallBoxes.push(...walls.map(cornered));
    elevator.serve(level, root);
    stairs.serve(level, root);
    return { root, interior, doors: specs && new Doors({ corridor: root, audio, specs, prepare, onUnlatch: settle }) };
  };
  /** Takes a new part of the building's picture for its reflections, with nothing else standing in the way. */
  const photograph = async (root, interior) => {
    root.visible = false;
    await renderer.compileAsync(root, camera, scene);
    await interior.capture(renderer, scene, async (work) => {
      const seen = building.children.map((node) => node.visible);
      for (const node of building.children) node.visible = node === root || node === root.parent;
      root.visible = true;
      const former = stance;
      settleTo(STILL);
      work();
      settleTo(former);
      building.children.forEach((node, index) => (node.visible = seen[index]));
    });
    release(renderer, picturesOf([root], [interior.lampMap]));
  };
  const arrive = async (level, report) => {
    storeys[level] ??= await build(level, report);
    for (const { doors } of Object.values(storeys)) doors?.shut();
    settleTo(STILL);
    current = null;
    stairs.meet(level);
    stairlight?.follow(stairs.group.matrixWorld);
  };
  let stairlight = null;
  const openStairs = async (report) => {
    const { root, lamps } = await gather({ root: model('stairs'), lamps: lightmap('stairs.lamps') }, report);
    stairlight = new Interior({ ...STAIRWELL, lamps, typical: 0.12, mirror: 0.6, leaf: [0.2, 0.2, 0.2] });
    stairlight.adopt(root, { hasLightmap: litByLightmap });
    stairs.furnish(root);
    stairlight.follow(stairs.group.matrixWorld);
    await photograph(root, stairlight);
    root.visible = true;
  };
  /** Opening a fire door may need the stairs, the floor behind it, or both. */
  const reach = async (level) => {
    const share = { stairs: stairs.root ? 1 : 0, floor: storeys[level] ? 1 : 0 };
    const report = (part) => (done) => {
      share[part] = done;
      waiting.set('stairs', Math.min(share.stairs, share.floor));
      showWaiting();
    };
    try {
      if (!stairs.root) await openStairs(report('stairs'));
      if (level === stairs.level) return;
      await arrive(level, report('floor'));
      elevator.leaveFor(level);
    } finally {
      waiting.delete('stairs');
      showWaiting();
    }
  };
  const elevator = new Elevator({ building, car, audio, arrive, level: FIRST });
  const player = new Player(canvas, camera, { onStep: () => audio.step(place, underfoot()), onUse: () => aimed?.use(), onBump: (force) => audio.bump(force) });
  const stairs = new Stairwell({ building, audio, reach, player });
  const cornered = (box) => ({ box, corners: [{ x: box.minX, z: box.minZ }, { x: box.maxX, z: box.maxZ }] });
  const hallBoxes = [...boxes, elevator.collider, ...FIRE_DOORS.filter(({ floor }) => floor)].map(cornered);
  let stance = STILL;
  let current = null;
  /** Rooms stay where they were built. The hotel, with whoever is standing in it, turns and slides until the door meets its room. */
  const settle = (door) => {
    settleTo(meeting(door.spec));
    current = door.room;
  };
  const settleTo = (next) => {
    const former = stance, half = next.turned !== former.turned ? Math.PI : 0;
    stance = next;
    building.rotation.y = stance.turned ? Math.PI : 0;
    building.position.z = stance.slide;
    building.updateMatrixWorld(true);
    cabin.settle(stance);
    stairlight?.follow(stairs.group.matrixWorld);
    for (const { interior, doors } of Object.values(storeys)) interior?.settle(stance), doors?.settle(stance);
    for (const { box, corners } of hallBoxes) {
      const [a, b] = corners.map((corner) => settled(stance, corner));
      Object.assign(box, { minX: Math.min(a.x, b.x), maxX: Math.max(a.x, b.x), minZ: Math.min(a.z, b.z), maxZ: Math.max(a.z, b.z) });
    }
    for (const { position } of [player, camera]) Object.assign(position, settled(stance, unsettled(former, position)));
    player.yaw += half;
    player.look.x += half;
    camera.rotation.y += half;
    if (half) player.velocity.negate();
  };
  const doorTo = (name) => Object.values(storeys).map((storey) => storey.doors?.byRoom(name)).find(Boolean);
  let place = 'corridor';
  const ashore = new Ashore();
  scene.add(ashore.lids);
  let washing = false;
  const comeRound = async (world) => {
    washing = true;
    try {
      await arrive(0);
      elevator.leaveFor(0);
      ashore.begin(player);
      audio.wake();
    } finally {
      world.recover();
      washing = false;
    }
  };
  let aimed = null;
  const underfoot = () => {
    if (place === 'wizard') return rooms.wizard.world.level === 'gallery' ? 'boards' : 'stone';
    if (place === 'ryokan') return rooms.ryokan.world.underfoot(player.position.x, player.position.z);
    if (place === 'saloon') return rooms.saloon.world.underfoot(player.position.x, player.position.z);
    if (place === 'lighthouse') return rooms.lighthouse.world.underfoot();
    if (place === 'escher') return rooms.escher.world.underfoot(player.position.x, player.position.z);
    if (place === 'hanok') return rooms.hanok.world.underfoot(player.position.x, player.position.z);
    if (place === 'treehouse') return rooms.treehouse.world.underfoot(player.position.x, player.position.z);
    if (place === 'chalet') return rooms.chalet.world.underfoot(player.position.x, player.position.z);
    if (place === 'bunker') return rooms.bunker.world.underfoot(player.position.x, player.position.z);
    if (place === 'cablecar') return rooms.cablecar.world.underfoot(player.position.x, player.position.z);
    if (place === 'disco') return rooms.disco.world.underfoot(player.position.x, player.position.z);
    if (place === 'france') return rooms.france.world.underfoot(player.position.x, player.position.z);
    if (place === 'castle') return rooms.castle.world.underfoot(player.position.x, player.position.z);
    if (place === 'gingerbread') return rooms.gingerbread.world.underfoot(player.position.x, player.position.z);
    if (place === 'diner') return rooms.diner.world.underfoot(player.position.x);
    if (place === 'lair') return rooms.lair.world.underfoot(player.position.x, player.position.z);
    if (place === 'heaven') return rooms.heaven.world.underfoot(player.position.x, player.position.z);
    if (stairs.inside) return 'concrete';
    if (place === 'corridor' && (elevator.aboard || elevator.level === 0)) return 'stone';
    return player.height < -0.3 ? 'sand' : 'boards';
  };
  player.ground = (x, z) => stairs.inside ? stairs.ground() : rooms[place]?.world.floor?.(x, z) ?? 0;
  player.confine = (position) => (stairs.inside ? stairs.confine(position) : rooms[place]?.world.confine?.(position));
  const afloat = () => (stairs.inside ? null : rooms[place]?.world.weightless?.(player.position)) ?? null;
  player.weightless = afloat;
  player.indoors = () => place !== 'corridor';
  const still = { x: 0, z: 0, hold: 0 };
  player.current = (position, delta) => (stairs.inside ? null : rooms[place]?.world.current?.(position, delta)) ?? still;
  const solids = [...boxes, elevator.collider, ...FIRE_DOORS];
  for (const kind of ['pointerdown', 'pointerup', 'keydown']) addEventListener(kind, () => audio.start(), { capture: true });

  let quality = 1;
  const fit = (world) => world.resize?.(innerHeight * renderer.getPixelRatio(), camera.fov);
  const resize = () => {
    const { innerWidth: width, innerHeight: height } = window;
    const ratio = Math.min(devicePixelRatio, Math.sqrt(MAX_PIXELS / (width * height))) * quality;
    renderer.setPixelRatio(ratio);
    composer.setSize(width, height);
    camera.aspect = width / height;
    camera.fov = camera.aspect > 1 ? FOV : 82;
    camera.updateProjectionMatrix();
    for (const { world } of Object.values(rooms)) fit(world);
  };
  addEventListener('resize', resize);
  resize();

  const slowdown = { frames: 0, elapsed: 0 };
  const adapt = (delta) => {
    slowdown.frames += 1;
    slowdown.elapsed += delta;
    if (slowdown.elapsed < 2) return;
    const rate = slowdown.frames / slowdown.elapsed;
    slowdown.frames = slowdown.elapsed = 0;
    if (rate < 42 && quality > 0.55) {
      quality *= 0.85;
      resize();
    }
  };

  /** Rooms overlap in space, so only the one whose door was opened last counts. */
  const whereabouts = () => {
    const room = rooms[current];
    if (room?.world.strays?.(camera.position, place === current)) return current;
    return room && insideRoom(current, camera.position) ? current : 'corridor';
  };

  /** A room that reaches round behind its door has walls where the corridor runs. */
  const inTheHall = (box) => Boolean(rooms[box.room]?.world.doorway) && Math.abs(box.minX + box.maxX) / 2 < WALL_BACK - 0.05;

  /** The door, button or other thing to be used that is in the middle of `eye`'s view. */
  const lookedAt = (eye) => {
    if (stairs.inside) return stairs.aimed(eye);
    const hotel = rooms[place]?.world.abroad ? null : elevator.aimed(eye) ?? (place === 'corridor' ? stairs.aimed(eye) : null) ?? storeys[elevator.level].doors?.aimed(eye, place);
    return hotel ?? rooms[place]?.world.partitions?.find((inner) => inner.aimed(eye)) ?? null;
  };
  document.body.classList.toggle('touch', HANDHELD);
  new Touch({
    canvas, player, pad: document.querySelector('#pad'),
    onTap(x, y) {
      const eye = camera.clone();
      eye.lookAt(new THREE.Vector3((2 * x) / innerWidth - 1, 1 - (2 * y) / innerHeight, 0.5).unproject(camera));
      eye.updateMatrixWorld();
      (lookedAt(eye) ?? aimed)?.use();
    },
  });

  const tick = (time, delta) => {
    player.update(delta);
    rooms[place]?.world.drift?.(camera, player, time);
    if (rooms[place]?.world.lost && !washing) comeRound(rooms[place].world);
    ashore.update(delta, player, camera);
    const here = storeys[elevator.level].doors;
    here?.update(delta, player.position);
    elevator.update(delta, player);
    stairs.update(delta, player);
    place = whereabouts();
    for (const box of boxes) box.disabled = box.floor !== undefined && box.floor !== elevator.level || Boolean(box.room) && box.room !== place && !(place === 'corridor' && doorTo(box.room)?.openness > 0) || Boolean(box.room && rooms[box.room]?.world.aloft) || Boolean(box.level) && box.level !== rooms[box.room]?.world.level || place === 'corridor' && inTheHall(box);
    const abroad = Boolean(rooms[place]?.world.abroad);
    const floating = Boolean(afloat());
    player.colliders = rooms[place]?.world.apart ? rooms[place].solids : [...solids.filter((box) => !floating || box.room !== place), ...(here?.list.map((door) => door.collider) ?? [])];
    const levels = Object.fromEntries(places.map((name) => [name, 0]));
    levels[place] = 1;
    const hotelInSight = !abroad && (place === 'corridor' || doorTo(place).openness > 0.001);
    for (const [level, { root }] of Object.entries(storeys)) root.visible = elevator.level === Number(level) && hotelInSight;
    if (stairs.inside && stairs.openness === 0) storeys[elevator.level].root.visible = false;
    elevator.show(place === 'corridor');
    for (const { name, root, world, interiors } of Object.values(rooms)) {
      const door = doorTo(name);
      if (!door) continue;
      const visible = place === name || door.openness > 0.001;
      if (door.openness > 0 && place !== name) levels[name] = door.openness * 0.4 / (1 + camera.position.distanceTo(door.where) * 0.5);
      if (door.openness > 0 && place === name) levels.corridor = 0.15 * door.openness;
      root.visible = world.group.visible = visible;
      world.hotelOpen = door.openness > 0;
      if (visible) world.update(time, camera.position);
      world.doorway?.frame(camera.position, place === name, !world.abroad && door.openness > 0);
      for (const inner of world.partitions ?? []) inner.block(place === name);
      interiors[name].uniforms.uTime.value = time;
    }
    const { space, villa, mouse, hideout, train, bunker, disco, heaven } = rooms;
    thresholds[elevator.level]?.frame(camera.position, ['treehouse', 'train', 'ryokan', 'saloon', 'hanok', 'lighthouse', 'escher', 'chalet', 'bunker', 'cablecar', 'disco', 'heaven', 'lair', 'diner', 'castle', 'gingerbread', 'france'].includes(place) ? place : null);
    if (train?.root.visible) train.world.paint(renderer, scene, camera);
    if (bunker?.root.visible) bunker.world.paint(renderer, scene, camera);
    if (disco?.root.visible) disco.world.paint(renderer, scene, camera);
    if (heaven?.root.visible) heaven.world.paint(renderer, scene, camera);
    if (space?.root.visible) space.screens.update(time);
    if (villa?.root.visible) {
      villa.world.shade(renderer);
      for (const part of Object.values(villa.interiors)) part.recall(villa.world.evening);
      audio.surf = villa.world.surf(time, camera.position);
      audio.evening = villa.world.evening;
    }
    if (hideout?.root.visible) hideout.world.shade(renderer, scene, camera);
    aimed = lookedAt(camera);
    reticle.classList.toggle('hot', Boolean(aimed));
    reticle.classList.toggle('on', (player.locked || document.body.classList.contains('touch') || Boolean(aimed)) && !rooms[place]?.world.playing);
    canvas.style.cursor = player.locked ? 'none' : 'pointer';
    audio.humming = elevator.humming;
    audio.exposed = place === 'lighthouse' ? rooms.lighthouse.world.exposed : 0;
    audio.dancing = place === 'disco' ? 1 : 0;
    audio.tunnel = train?.world.dark ?? 0;
    audio.purring = mouse?.world.cat.purr ?? 0;
    audio.update(levels);
    composer.render(delta);
  };

  let clock = 20;
  let last = performance.now();
  const loop = (now) => {
    const delta = Math.min((now - last) / 1000, 0.05);
    last = now;
    clock += delta;
    if (!storeys[elevator.level].doors?.list.some((door) => door.preparing)) adapt(delta);
    tick(clock, delta);
    requestAnimationFrame(loop);
  };

  await arrive(FIRST, (share) => openBy(CAR_SHARE + share * (1 - CAR_SHARE)));
  if (import.meta.env.DEV) {
    window.hotel = {
      renderer, elevator, stairs, storeys, player, scene, camera, rooms, places: Object.keys(ROOMS),
      get doors() {
        return storeys[elevator.level]?.doors;
      },
      get worlds() {
        return Object.fromEntries(Object.values(rooms).map(({ name, world }) => [name, world]));
      },
      load: (name) => rooms[name] ?? doorTo(name).furnish(),
      pose(x, z, yaw, pitch = 0, open = [], time = clock, inside = null) {
        const door = doorTo(inside ?? open[0]);
        if (door) settle(door);
        player.position.set(x, 0, z);
        player.look.set(yaw, pitch);
        Object.assign(player, { yaw, pitch });
        player.velocity.set(0, 0);
        for (const door of storeys[elevator.level].doors.list) if (door.room) Object.assign(door, { target: open.includes(door.room) ? 1.68 : 0, angle: open.includes(door.room) ? 1.68 : 0, speed: 0 });
        clock = time;
        place = 'corridor';
        player.height = null;
        place = inside ?? whereabouts();
        tick(time, 0.0001);
      },
    };
  }
  renderer.compile(scene, camera);
  requestAnimationFrame((now) => {
    last = now;
    loop(now);
    canvas.classList.add('ready');
    enter();
  });
}

start();
