import { FOG_AIR } from './ashfall.js';
import { SNOW_AIR, storm } from './blizzard.js';
import { Bunker, emergency } from './bunker.js';
import { CableCar, SHELTER } from './cablecar.js';
import { Cabin } from './cabin.js';
import { Chalet } from './chalet.js';
import { binary, colliders, gather, image, json, lightmap, model, rig, sharedModel, recordings } from './depot.js';
import { DISTANCE } from './desert.js';
import { Castle, candlelight } from './castle.js';
import { France, soiree } from './france.js';
import { Diner } from './diner.js';
import { Gingerbread, hearthlight } from './gingerbread.js';
import { Disco } from './disco.js';
import { mirrorBallLight } from './discolight.js';
import { cloudVolumes } from './cloudsea.js';
import { Hanok } from './hanok.js';
import { Heaven } from './heaven.js';
import { GRIME, Hideout } from './hideout.js';
import { Interior } from './interior.js';
import { nightfall } from './hideaway.js';
import { Jungle } from './jungle.js';
import { Kitchen, KITCHEN } from './kitchen.js';
import { Lagoon } from './lagoon.js';
import { ROOMS } from './layout.js';
import { Escher } from './escher.js';
import { neonLight, parted } from './forecourt.js';
import { fireLight } from './caldera.js';
import { Lair } from './lair.js';
import { DISCS } from './records.js';
import { Lighthouse } from './lighthouse.js';
import { Ocean } from './ocean.js';
import { VALLEY_AIR } from './ropeway.js';
import { glaze } from './panes.js';
import { PUDDLES } from './paris.js';
import { Ryokan } from './ryokan.js';
import { Saloon } from './saloon.js';
import { Screens } from './screens.js';
import { CITY_AIR } from './seoul.js';
import { STREET_LIGHT, beam } from './street.js';
import { SOAKED } from './flood.js';
import { engine } from './wreckage.js';
import { Space } from './space.js';
import { Train } from './train.js';
import { DRENCHED } from './weather.js';
import { Wizard } from './wizard.js';
import { compile, release, settled, upload, warmUp } from './warmup.js';

const MOMENTS = [0, 0.2, 0.36, 0.5, 0.62, 0.74, 0.86, 1];
const lights = (name, kinds) => Object.fromEntries(kinds.map((kind) => [`${name}_${kind}`, lightmap(`${name}.${kind}`)]));

const FILES = {
  space: {
    space: model('space'), reef: sharedModel('reef'), facts: json('/world/space.facts.json'), engine, ...lights('space', ['lamps', 'window', 'bare']), boxes: colliders('space', 'space'),
    stars: image('/sky/stars.jpg', { srgb: true, repeat: true }), giant: image('/sky/giant.jpg', { repeat: true }), ring: image('/sky/ring.png'), moon: image('/sky/moon.jpg'),
  },
  ocean: {
    ocean: model('ocean'), creatures: sharedModel('creatures'), reef: sharedModel('reef'), ...lights('ocean', ['lamps', 'window']), boxes: colliders('ocean', 'ocean'),
    sand: image('/sky/sand_diff.jpg', { srgb: true, repeat: true }), sandNormal: image('/sky/sand_nor.jpg', { repeat: true }),
  },
  treehouse: {
    treehouse: model('treehouse'), canopy: model('canopy'), station: model('station'), facts: json('/world/station.facts.json'), stationBoxes: colliders('station', 'treehouse'), plants: sharedModel('plants'), placements: json('/world/plants.json'), layers: json('/jungle/layers.json'), boxes: colliders('treehouse', 'treehouse'),
    ...lights('treehouse', ['lamps', 'window', 'storm']), ...lights('canopy', ['lamps', 'window', 'storm']), ...lights('station', ['lamps', 'window', 'storm', 'glow']),
    jungleSky: image('/jungle/sky.webp', { srgb: true, repeat: true }),
    ...Object.fromEntries([0, 1, 2, 3].flatMap((k) => [[`jungle${k}`, image(`/jungle/${k}.webp`, { srgb: true })], [`jungle${k}Fx`, image(`/jungle/${k}_fx.webp`, { srgb: true })]])),
  },
  cabin: {
    cabin: model('cabin'), greens: json('/world/cabin.greens.json'), facts: json('/world/cabin.facts.json'), boxes: colliders('cabin', 'cabin'), layers: json('/winter/layers.json'), ...lights('cabin', ['lamps', 'fire']),
    ...Object.fromEntries([0, 1, 2].flatMap((k) => [[`winter${k}`, image(`/winter/${k}.webp`, { srgb: true })], [`winter${k}Fx`, image(`/winter/${k}_fx.webp`, { srgb: true })]])),
  },
  hideout: {
    hideout: model('hideout'), street: model('street'), facts: json('/world/hideout.facts.json'), paces: json('/world/dead.json'), boxes: colliders('hideout', 'hideout'), ...lights('hideout', ['lamps', 'window']),
    brute: rig('dead_brute'), woman: rig('dead_woman'), gaunt: rig('dead_gaunt'), stooped: rig('dead_stooped'),
  },
  train: {
    train: model('train'), boxes: colliders('train', 'train'), ...lights('train', ['lamps', 'window']),
    facts: json('/train/facts.json'), nearLand: binary('/train/near.bin'), farLand: binary('/train/far.bin'), trees: binary('/train/trees.bin'),
    rock: image('/train/rock.webp', { srgb: true, repeat: true }), floor: image('/train/floor.webp', { srgb: true, repeat: true }), litter: image('/train/litter.webp', { srgb: true, repeat: true }), land: image('/train/land.webp', { topFirst: true }), cover: image('/train/cover.webp', { topFirst: true }), spruces: image('/train/spruces.webp', { topFirst: true }), sprucesNormal: image('/train/spruces_nor.webp', { topFirst: true }), stars: image('/sky/stars.jpg', { srgb: true, repeat: true, topFirst: true }),
  },
  wizard: {
    wizard: model('wizard'), dragon: rig('dragon'), facts: json('/world/wizard.facts.json'), boxes: colliders('wizard', 'wizard'), ...lights('wizard', ['lamps', 'window']), circle: image('/wizard/circle.webp'),
    crag: binary('/wizard/crag.bin'), posts: json('/wizard/crag.json'), relief: image('/wizard/crag.webp', { topFirst: true }), cliff: image('/wizard/cliff.webp', { srgb: true, repeat: true }),
  },
  ryokan: {
    ryokan: model('ryokan'), garden: model('garden'), facts: json('/world/ryokan.facts.json'), boxes: colliders('ryokan', 'ryokan'), ...lights('ryokan', ['lamps', 'window']), ...lights('garden', ['lamps', 'window']),
    foliage: binary('/ryokan/sprays.bin'), hill: binary('/ryokan/hill.bin'), lie: binary('/ryokan/ground.bin'),
    sprays: image('/ryokan/sprays.webp', { topFirst: true }), spraysNormal: image('/ryokan/sprays_nor.webp', { topFirst: true }), trees: image('/ryokan/trees.webp', { topFirst: true }), sky: image('/ryokan/sky.webp', { topFirst: true }), fuji: image('/ryokan/fuji.webp', { topFirst: true }),
  },
  saloon: {
    saloon: model('saloon'), lodging: model('lodging'), town: model('town'), scrub: model('scrub'), facts: json('/world/saloon.facts.json'), lodgingFacts: json('/world/lodging.facts.json'), townFacts: json('/world/town.facts.json'), boxes: colliders('saloon', 'saloon'), lodgingBoxes: colliders('lodging', 'saloon'), townBoxes: colliders('town', 'saloon'), ...lights('saloon', ['lamps', 'window']), ...lights('lodging', ['lamps', 'window']), ...lights('town', ['lamps', 'window']),
    heaven: image('/saloon/sky.webp', { topFirst: true }), mesa: image('/saloon/mesa.webp', { topFirst: true }),
  },
  hanok: {
    hanok: model('hanok'), madang: model('madang'), facts: json('/world/hanok.facts.json'), yardFacts: json('/world/madang.facts.json'), boxes: colliders('hanok', 'hanok'), yardBoxes: colliders('madang', 'hanok'), ...lights('hanok', ['lamps', 'window']), ...lights('madang', ['lamps', 'window']),
    foliage: binary('/hanok/leaves.bin'), leaves: image('/hanok/leaves.webp', { topFirst: true }), heaven: image('/hanok/sky.webp', { topFirst: true }), city: image('/hanok/seoul.webp', { topFirst: true }), moon: image('/sky/moon.jpg', { topFirst: true }),
  },
  lighthouse: {
    lighthouse: model('lighthouse'), skerry: model('skerry'), facts: json('/world/lighthouse.facts.json'), heights: binary('/world/skerry.heights.bin'), tapes: recordings('lighthouse', ['sea', 'wind', 'splash-1', 'splash-2', 'thunder-1', 'thunder-2', 'thunder-3', 'thunder-4']), boxes: colliders('lighthouse', 'lighthouse'), yardBoxes: colliders('skerry', 'lighthouse'), engine, ...lights('lighthouse', ['lamps', 'after', 'window']), ...lights('skerry', ['lamps', 'window']),
  },
  escher: {
    escher: model('escher'), marble: model('marble'), lattice: model('lattice'), facts: json('/world/escher.facts.json'), boxes: colliders('escher', 'escher'), ...lights('escher', ['lamps', 'window']), ...lights('lattice', ['window']),
  },
  chalet: {
    chalet: model('chalet'), alp: model('alp'), herd: model('herd'), facts: json('/world/chalet.facts.json'), yardFacts: json('/world/alp.facts.json'), boxes: colliders('chalet', 'chalet'), yardBoxes: colliders('alp', 'chalet'), ...lights('chalet', ['lamps', 'window']), ...lights('alp', ['lamps', 'window']),
    turf: binary('/chalet/turf.bin'), land: binary('/chalet/land.bin'), blooms: binary('/chalet/blooms.bin'), flowers: image('/chalet/flowers.webp', { topFirst: true }), heaven: image('/chalet/sky.webp', { topFirst: true }), view: image('/chalet/view.webp', { topFirst: true }), spruces: image('/train/spruces.webp', { topFirst: true }), sprucesNormal: image('/train/spruces_nor.webp', { topFirst: true }),
  },
  bunker: {
    bunker: model('bunker'), wasteland: model('wasteland'), facts: json('/world/bunker.facts.json'), land: json('/world/wasteland.facts.json'), boxes: colliders('bunker', 'bunker'), yardBoxes: colliders('wasteland', 'bunker'), ...lights('bunker', ['lamps', 'flicker', 'beacon', 'window']), ...lights('wasteland', ['window']),
  },
  cablecar: {
    cablecar: model('cablecar'), gondola: model('gondola'), ...lights('gondola', ['lamps', 'window']), facts: json('/world/cablecar.facts.json'), map: json('/ropeway/facts.json'), boxes: colliders('cablecar', 'cablecar'), ...lights('cablecar', ['lamps', 'window']),
    nearGround: binary('/ropeway/near.bin'), farGround: binary('/ropeway/far.bin'), trees: binary('/ropeway/trees.bin'), nearLight: image('/ropeway/near.webp', { topFirst: true }), farLight: image('/ropeway/far.webp', { topFirst: true }), river: image('/ropeway/water.webp', { topFirst: true }), heaven: image('/ropeway/sky.webp', { topFirst: true }), conifers: image('/ropeway/conifers.webp', { topFirst: true }), conifersNormal: image('/ropeway/conifers_nor.webp', { topFirst: true }),
  },
  disco: {
    disco: model('disco'), facts: json('/world/disco.facts.json'), boxes: colliders('disco', 'disco'), ...lights('disco', ['lamps', 'tilesa', 'tilesb', 'ball']),
    ...Object.fromEntries(['lamps', 'tilesa', 'tilesb', 'ball'].map((kind) => [`pile_${kind}`, lightmap(`disco.shag.${kind}`)])),
    labels: image('/disco/labels.webp', { srgb: true }), tapes: recordings('disco', ['gold', 'heat', 'slow']),
  },
  gingerbread: {
    gingerbread: model('gingerbread'), clearing: model('clearing'), facts: json('/world/gingerbread.facts.json'), boxes: colliders('gingerbread', 'gingerbread'), yardBoxes: colliders('clearing', 'gingerbread'), ...lights('gingerbread', ['lamps', 'window']), ...lights('clearing', ['lamps', 'window']),
  },
  france: {
    france: model('france'), rue: model('rue'), voiture: model('voiture'), pigeon: model('pigeon'), facts: json('/world/france.facts.json'), boxes: colliders('france', 'france'), ...lights('france', ['lamps', 'window']), ...lights('rue', ['lamps', 'window']),
    sky: image('/paris/sky.webp', { srgb: true }), city: image('/paris/city.webp', { srgb: true }), tower: image('/paris/tower.webp', { srgb: true }),
  },
  castle: {
    castle: model('castle'), carpathia: model('carpathia'), facts: json('/world/castle.facts.json'), boxes: colliders('castle', 'castle'), ...lights('castle', ['lamps', 'moon']), moon: image('/castle/moon.webp', { srgb: true }), toccata: recordings('castle', ['toccata']),
  },
  diner: {
    diner: model('diner'), traffic: sharedModel('traffic'), facts: json('/world/diner.facts.json'), boxes: colliders('diner', 'diner'), ...lights('diner', ['lamps', 'neon']), lot_lamps: lightmap('diner.lot.lamps'), lot_neon: lightmap('diner.lot.neon'), filling: model('filling'), filling_lamps: lightmap('filling.lamps'), filling_lot: lightmap('filling.lot.lamps'), tapes: recordings('diner', DISCS.map(({ name }) => name)),
  },
  lair: { lair: model('lair'), creatures: sharedModel('creatures'), facts: json('/world/lair.facts.json'), boxes: colliders('lair', 'lair'), ...lights('lair', ['lamps', 'fire']) },
  heaven: {
    heaven: model('heaven'), facts: json('/world/heaven.facts.json'), boxes: colliders('heaven', 'heaven'), ...lights('heaven', ['window']), far: image('/heaven/far.webp', { topFirst: true }), volumes: cloudVolumes,
  },
  mouse: {
    mouse: model('mouse'), shelf: model('shelf'), catFacts: json('/kitchen/cat.json'), boxes: colliders('mouse', 'mouse'), shelfBoxes: colliders('shelf', 'mouse'),
    ...lights('mouse', ['lamps', 'window', 'sun']), ...lights('shelf', ['window', 'sun']),
    kitchenView: image('/kitchen/view.webp', { srgb: true }), cat: image('/kitchen/cat.webp', { srgb: true }), catBlink: image('/kitchen/cat_blink.webp', { srgb: true }), catEars: image('/kitchen/cat_ears.webp', { srgb: true }),
    catEyes: image('/kitchen/cat_eyes.webp'), catRelief: image('/kitchen/cat_relief.png'), catShadow: image('/kitchen/cat_shadow.png'),
  },
  villa: {
    villa: model('villa'), beach: model('beach'), palms: model('palms'), plants: sharedModel('plants'), creatures: sharedModel('creatures'), beachLayout: json('/world/beach.json'), boxes: colliders('villa', 'villa'), beachBoxes: colliders('beach', 'villa'),
    ...lights('villa', ['lamps', 'day', 'dusk']), ...lights('beach', ['lamps', 'day', 'dusk']), ...lights('sand', ['lamps', 'day', 'dusk']),
    noonSky: image('/lagoon/noon.webp'), duskSky: image('/lagoon/dusk.webp'), beachSand: image('/lagoon/sand_diff.webp', { srgb: true, repeat: true }), beachSandNormal: image('/lagoon/sand_nor.webp', { repeat: true }),
  },
};

/** Interiors come first in each list; a second one is the part of the world outdoors that has baked light. */
const LIGHTING = {
  space: (files) => ({
    space: { box: ROOMS.space, probe: ROOMS.space.probe, lamps: files.space_lamps, window: files.space_window, bare: files.space_bare, lampGain: 0.55, windowGain: 1.05, leaf: [0.12, 0.13, 0.15] },
  }),
  ocean: (files) => ({
    ocean: { box: ROOMS.ocean, probe: ROOMS.ocean.probe, lamps: files.ocean_lamps, window: files.ocean_window, lampGain: 1.7, windowGain: 0.95, caustic: true, typical: 0.05, leaf: [0.09, 0.08, 0.06] },
  }),
  treehouse: (files) => ({
    treehouse: { box: { min: [-10.55, 0, ROOMS.treehouse.doorZ - 3.5], max: [-1.35, 4.3, ROOMS.treehouse.doorZ + 3.5] }, probe: ROOMS.treehouse.probe, lamps: files.treehouse_lamps, window: files.treehouse_window, storm: files.treehouse_storm, lampGain: 0.72, windowGain: 1.9, typical: 0.05, leaf: [0.1, 0.075, 0.05] },
    canopy: { box: { min: [-40, -30, ROOMS.treehouse.doorZ - 36], max: [10, 40, ROOMS.treehouse.doorZ + 34] }, probe: [-10.2, 2.2, ROOMS.treehouse.doorZ], lamps: files.canopy_lamps, window: files.canopy_window, storm: files.canopy_storm, outdoors: true, lampGain: 1, windowGain: 1.35, typical: 0.08 },
    station: { box: { min: [-26.6, 0.7, ROOMS.treehouse.doorZ + 3.3], max: [-20.1, 4.2, ROOMS.treehouse.doorZ + 9.9] }, probe: [-22.1, 2.35, ROOMS.treehouse.doorZ + 8.55], lamps: files.station_lamps, window: files.station_window, storm: files.station_storm, outdoors: true, soft: true, lampGain: 1.5, windowGain: 1.35, typical: 0.05, flood: nightfall(files.station_glow, files.facts) },
  }),
  cabin: (files) => ({
    cabin: { box: { min: [1.45, 0, ROOMS.cabin.doorZ - 3.8], max: [9.6, 4.1, ROOMS.cabin.doorZ + 3.8] }, probe: ROOMS.cabin.probe, lamps: files.cabin_lamps, window: files.cabin_fire, hearth: true, lampGain: 1.05, windowGain: 2.1, typical: 0.06, leaf: [0.02, 0.014, 0.01], air: { around: /^(yard|street_lamp)/, uniforms: storm, code: SNOW_AIR, apply: 'gl_FragColor.rgb = throughSnow(min(gl_FragColor.rgb, 0.16) * windowGlow(vWorld), vWorld);' } },
  }),
  hideout: (files) => ({
    hideout: { box: ROOMS.hideout, probe: ROOMS.hideout.probe, lamps: files.hideout_lamps, window: files.hideout_window, lampGain: 3.6, windowGain: 15, typical: 0.05, leaf: [0.02, 0.022, 0.02], street: { uniforms: beam, code: STREET_LIGHT }, air: GRIME },
  }),
  train: (files) => ({
    train: { box: { min: [1.35, 0, ROOMS.train.doorZ - 1.72], max: [14.75, 2.66, ROOMS.train.doorZ + 1.28] }, probe: ROOMS.train.probe, lamps: files.train_lamps, window: files.train_window, hairline: /^inlay/, lampGain: 2.3, windowGain: 1.3, typical: 0.05, leaf: [0.045, 0.036, 0.024] },
  }),
  wizard: (files) => ({
    wizard: { box: { min: [-10.15, 0, ROOMS.wizard.doorZ - 4.25], max: [-1.65, 9, ROOMS.wizard.doorZ + 4.25] }, probe: ROOMS.wizard.probe, lamps: files.wizard_lamps, window: files.wizard_window, hairline: /^leadcame/, tooFine: /^(dried|twine)/, lampGain: 2.2, windowGain: 1.6, typical: 0.05, leaf: [0.24, 0.2, 0.16] },
  }),
  ryokan: (files) => ({
    ryokan: { box: { min: [2.82, 0.15, ROOMS.ryokan.doorZ - 2.73], max: [7.4, 3, ROOMS.ryokan.doorZ + 2.73] }, probe: ROOMS.ryokan.probe, lamps: files.ryokan_lamps, window: files.ryokan_window, lampGain: 1.5, windowGain: 1.25, typical: 0.08, leaf: [0.24, 0.2, 0.15] },
    garden: { box: { min: [-30, -0.5, ROOMS.ryokan.doorZ - 60], max: [90, 50, ROOMS.ryokan.doorZ + 60] }, probe: [14.6, 1.6, ROOMS.ryokan.doorZ - 2.4], lamps: files.garden_lamps, window: files.garden_window, lampGain: 1, windowGain: 1, typical: 0.3 },
  }),
  saloon: (files) => ({
    saloon: { box: { min: [-6.25, -3.6, ROOMS.saloon.doorZ - 5.75], max: [2.95, 2.8, ROOMS.saloon.doorZ + 2.65] }, probe: ROOMS.saloon.probe, lamps: files.saloon_lamps, window: files.saloon_window, hearth: true, lampGain: 2.05, windowGain: 3.4, typical: 0.06, leaf: [0.1, 0.075, 0.05] },
    lodging: { box: { min: [-6.23, 0, ROOMS.saloon.doorZ - 1.9], max: [-1.35, 2.75, ROOMS.saloon.doorZ + 2.63] }, probe: [-3.6, 1.45, ROOMS.saloon.doorZ + 0.3], lamps: files.lodging_lamps, window: files.lodging_window, hearth: true, lampGain: 2.05, windowGain: 3.4, typical: 0.07, leaf: [0.12, 0.09, 0.06] },
    town: { box: { min: [-86, -4.1, ROOMS.saloon.doorZ - 61.5], max: [69, 50, ROOMS.saloon.doorZ + 58.5] }, probe: [-17.7, -1.9, ROOMS.saloon.doorZ - 2.05], lamps: files.town_lamps, window: files.town_window, lampGain: 1, windowGain: 1, typical: 0.25, air: DISTANCE },
  }),
  hanok: (files) => ({
    hanok: { box: { min: [-7.35, 0, ROOMS.hanok.doorZ - 3.3], max: [-1.35, 3.8, ROOMS.hanok.doorZ + 3.3] }, probe: ROOMS.hanok.probe, lamps: files.hanok_lamps, window: files.hanok_window, hairline: /^(silkstring|horsehair)/, lampGain: 1.9, windowGain: 3.2, typical: 0.07, leaf: [0.12, 0.09, 0.06] },
    madang: { box: { min: [-110, -0.5, ROOMS.hanok.doorZ - 60], max: [60, 60, ROOMS.hanok.doorZ + 60] }, probe: [-12.4, 1.4, ROOMS.hanok.doorZ + 0.6], lamps: files.madang_lamps, window: files.madang_window, lampGain: 1.5, windowGain: 3.2, typical: 0.12, air: CITY_AIR },
  }),
  lighthouse: (files) => ({
    lighthouse: { box: { min: [-8.65, 0, ROOMS.lighthouse.doorZ - 3.3], max: [-2.05, 3.15, ROOMS.lighthouse.doorZ + 3.3] }, probe: ROOMS.lighthouse.probe, lamps: files.lighthouse_lamps, window: files.lighthouse_window, hearth: true, soft: true, lampGain: 3, windowGain: 1.6, typical: 0.06, leaf: [0.1, 0.09, 0.07], flood: { ...SOAKED, uniforms: { ...SOAKED.uniforms, uAfterMap: { value: files.lighthouse_after } } } },
    skerry: { box: { min: [-80, -6, ROOMS.lighthouse.doorZ - 60], max: [60, 60, ROOMS.lighthouse.doorZ + 60] }, probe: [-15.4, 1.4, ROOMS.lighthouse.doorZ], lamps: files.skerry_lamps, window: files.skerry_window, lampGain: 2.4, windowGain: 3.6, typical: 0.12, air: DRENCHED },
  }),
  escher: (files) => {
    const house = { box: { min: [1.35, -8, ROOMS.escher.doorZ - 11], max: [23.35, 14, ROOMS.escher.doorZ + 11] }, probe: ROOMS.escher.probe, lamps: files.escher_lamps, window: files.escher_window, soft: true, hearth: true, lampGain: 2.6, windowGain: 3.4, typical: 0.12 };
    return { escher: house, marble: house };
  },
  chalet: (files) => ({
    chalet: { box: { min: [1.47, 0, ROOMS.chalet.doorZ - 3.3], max: [8.35, 3.7, ROOMS.chalet.doorZ + 3.3] }, probe: ROOMS.chalet.probe, lamps: files.chalet_lamps, window: files.chalet_window, hearth: true, soft: true, lampGain: 5, windowGain: 13, typical: 0.12, leaf: [0.14, 0.11, 0.08] },
    alp: { box: { min: [-60, -12, ROOMS.chalet.doorZ - 70], max: [120, 60, ROOMS.chalet.doorZ + 70] }, probe: [16, 0.6, ROOMS.chalet.doorZ], lamps: files.alp_lamps, window: files.alp_window, lampGain: 1, windowGain: 1.15, typical: 0.3 },
  }),
  bunker: (files) => ({
    bunker: { box: { min: [-10.75, 0, ROOMS.bunker.doorZ - 2.5], max: [-1.47, 2.75, ROOMS.bunker.doorZ + 2.5] }, probe: ROOMS.bunker.probe, lamps: files.bunker_lamps, window: files.bunker_window, soft: true, lampGain: 2.6, windowGain: 1.6, typical: 0.08, leaf: [0.09, 0.09, 0.08], flood: emergency(files) },
    wasteland: { box: { min: [-90, 2, ROOMS.bunker.doorZ - 60], max: [30, 60, ROOMS.bunker.doorZ + 60] }, probe: [-24.5, 5.8, ROOMS.bunker.doorZ], lamps: files.wasteland_window, lampGain: 1.1, typical: 0.3, mirror: 0.5, air: FOG_AIR },
  }),
  cablecar: (files) => ({
    cablecar: { box: { min: [1.47, 0, ROOMS.cablecar.doorZ - 4.6], max: [5.75, 2.62, ROOMS.cablecar.doorZ + 4.6] }, probe: ROOMS.cablecar.probe, lamps: files.cablecar_lamps, window: files.cablecar_window, soft: true, lampGain: 2.4, windowGain: 3.6, typical: 0.12, leaf: [0.14, 0.13, 0.10], flood: SHELTER },
    gondola: { box: { min: [-400, -300, ROOMS.cablecar.doorZ - 400], max: [400, 400, ROOMS.cablecar.doorZ + 400] }, probe: [8, 1, ROOMS.cablecar.doorZ], lamps: files.gondola_lamps, window: files.gondola_window, soft: true, lampGain: 2.4, windowGain: 1, typical: 0.12, air: VALLEY_AIR },
  }),
  disco: (files) => ({
    disco: { box: { min: [1.47, 0, ROOMS.disco.doorZ - 5.2], max: [8.95, 2.8, ROOMS.disco.doorZ + 5.4] }, probe: ROOMS.disco.probe, lamps: files.disco_lamps, window: files.disco_tilesa, typical: 0.035, leaf: [0.10, 0.07, 0.06], flood: mirrorBallLight(files) },
  }),
  gingerbread: (files) => ({
    gingerbread: { box: { min: [1.47, 0, ROOMS.gingerbread.doorZ - 4.1], max: [8.95, 4.4, ROOMS.gingerbread.doorZ + 4.1] }, probe: ROOMS.gingerbread.probe, lamps: files.gingerbread_lamps, window: files.gingerbread_window, soft: true, hairline: /^(cage|broom|hat)_/, lampGain: 1, windowGain: 1, typical: 0.10, leaf: [0.05, 0.03, 0.015], flood: hearthlight },
    clearing: { box: { min: [-60, -12, ROOMS.gingerbread.doorZ - 70], max: [90, 60, ROOMS.gingerbread.doorZ + 70] }, probe: [14.5, 1.5, ROOMS.gingerbread.doorZ - 1.5], lamps: files.clearing_lamps, window: files.clearing_window, lampGain: 1.5, windowGain: 0.80, typical: 0.3 },
  }),
  france: (files) => ({
    france: { box: { min: [1.47, 0, ROOMS.france.doorZ - 5.2], max: [8.75, 4, ROOMS.france.doorZ + 5.2] }, probe: ROOMS.france.probe, lamps: files.france_lamps, window: files.france_window, soft: true, lampGain: 1, windowGain: 1, typical: 0.10, leaf: [0.09, 0.07, 0.05], flood: soiree },
    rue: { box: { min: [9.3, -21, ROOMS.france.doorZ - 60], max: [155, 60, ROOMS.france.doorZ + 60] }, probe: [12.4, -8, ROOMS.france.doorZ], lamps: files.rue_lamps, window: files.rue_window, soft: true, lampGain: 1, windowGain: 1, typical: 0.10, flood: PUDDLES },
  }),
  castle: (files) => ({
    castle: { box: { min: [1.47, 0, ROOMS.castle.doorZ - 6], max: [10.45, 5.6, ROOMS.castle.doorZ + 6] }, probe: ROOMS.castle.probe, lamps: files.castle_lamps, window: files.castle_moon, soft: true, hairline: /^castlewax/, lampGain: 1, typical: 0.10, leaf: [0.05, 0.032, 0.016], flood: candlelight },
  }),
  diner: (files) => {
    files.forecourt = parted(files.diner);
    const lit = { lamps: files.diner_lamps, window: files.diner_neon, soft: true, hairline: /^(dinerblock$|gumball\d|(burger|fries|cherrypie|latticepie|meringue|pancakes|donut|shake|sauces|walkman)_)/, lampGain: 1.8, typical: 0.12, leaf: [0.20, 0.13, 0.13], flood: neonLight }, { doorZ, probe } = ROOMS.diner;
    return {
      diner: { ...lit, box: { min: [1.47, 0, doorZ - 5.4], max: [7.65, 2.98, doorZ + 5.9] }, probe },
      forecourt: { ...lit, box: { min: [7.8, -0.13, doorZ - 60], max: [70, 60, doorZ + 60] }, probe: [11.2, 1.5, doorZ] },
    };
  },
  lair: (files) => ({
    lair: { box: { min: [1.47, 0, ROOMS.lair.doorZ - 6], max: [11, 3.4, ROOMS.lair.doorZ + 6] }, probe: ROOMS.lair.probe, lamps: files.lair_lamps, window: files.lair_fire, hairline: /^(whitecat|cateyes)/, soft: true, lampGain: 3.4, typical: 0.05, leaf: [0.05, 0.03, 0.02], flood: fireLight },
  }),
  heaven: (files) => ({
    heaven: { box: { min: [-60, -20, ROOMS.heaven.doorZ - 70], max: [160, 90, ROOMS.heaven.doorZ + 120] }, probe: ROOMS.heaven.probe, lamps: files.heaven_window, hairline: /^heavenpearl/, lampGain: 1, typical: 0.3, mirror: 0.8 },
  }),
  mouse: (files) => ({
    mouse: { box: { min: ROOMS.mouse.min.with(2, ROOMS.mouse.doorZ - 3.5), max: [9.35, 3.45, ROOMS.mouse.doorZ + 3.5] }, probe: ROOMS.mouse.probe, lamps: files.mouse_lamps, window: files.mouse_window, sun: files.mouse_sun, lampGain: 1, windowGain: 2, sunGain: 1.2, typical: 0.06, leaf: [0.12, 0.09, 0.06] },
    shelf: { box: KITCHEN, probe: [12.55, 1.64, ROOMS.mouse.doorZ - 1], lamps: files.shelf_window, sun: files.shelf_sun, lampGain: 2.6, sunGain: 1.5, typical: 0.2 },
  }),
  villa: (files) => ({
    villa: { box: { min: [1.35, 0, ROOMS.villa.doorZ - 3.9], max: [8.85, 4.2, ROOMS.villa.doorZ + 3.9] }, probe: ROOMS.villa.probe, lamps: files.villa_lamps, window: files.villa_day, dusk: files.villa_dusk, tooFine: /^(palmleaf|palmstalk|ceramic_vase|potted_plant_0[14])/, lampGain: 0.55, typical: 0.12, leaf: [0.02, 0.018, 0.015] },
    beach: { box: { min: [-40, -1.2, ROOMS.villa.doorZ - 50], max: [90, 60, ROOMS.villa.doorZ + 50] }, probe: [18, 1.2, ROOMS.villa.doorZ + 0.5], lamps: files.beach_lamps, window: files.beach_day, dusk: files.beach_dusk, tooFine: /^coconut(husk|hair|eye)/, lampGain: 0.6, typical: 0.3 },
  }),
};

const WORLDS = {
  space(files, audio, interiors) {
    const asteroid = files.reef.getObjectByName('asteroid');
    return new Space({ suite: files.space, facts: files.facts, textures: files, asteroid: asteroid.isMesh ? asteroid : asteroid.children[0], interior: interiors.space, sounds: audio });
  },
  ocean: (files) => new Ocean({ creatures: files.creatures, reef: files.reef, textures: files }),
  treehouse: (files, audio, interiors) => new Jungle({ treehouse: files.treehouse, canopy: files.canopy, station: files.station, plants: files.plants, placements: files.placements, textures: files, layers: files.layers, facts: files.facts, interiors, night: interiors.station.flood.uniforms, sounds: audio }),
  cabin: (files, audio, interiors) => new Cabin({ house: files.cabin, greens: files.greens, facts: files.facts, textures: files, layers: files.layers, interior: interiors.cabin, onTick: (near, tock) => audio.tick(near, tock, 'cabin'), onVisit: () => audio.sleighBells() }),
  hideout: (files, audio, interiors) => new Hideout({ house: files.hideout, street: files.street, dead: { brute: files.brute, woman: files.woman, gaunt: files.gaunt, stooped: files.stooped }, paces: files.paces, facts: files.facts, interior: interiors.hideout, onBang: (near) => audio.bang(near), onGroan: (near, body) => audio.groan(near, body), onScratch: (near) => audio.scratch(near) }),
  train: (files, audio, interiors) => new Train({ files, interior: interiors.train, sounds: audio, onJoint: (dark) => audio.joint(dark), onHorn: () => audio.horn() }),
  wizard: (files, audio, interiors) => new Wizard({ house: files.wizard, dragon: files.dragon, land: files, facts: files.facts, circle: files.circle, interior: interiors.wizard, sounds: audio }),
  ryokan: (files, audio, interiors) => new Ryokan({ house: files.ryokan, yard: files.garden, files, interiors, sounds: audio, onTock: (near) => audio.tock(near), onRing: (near) => audio.windBell(near) }),
  saloon: (files, audio, interiors) => new Saloon({ house: files.saloon, lodging: files.lodging, town: files.town, files, interiors, sounds: audio }),
  hanok: (files, audio, interiors) => new Hanok({ house: files.hanok, yard: files.madang, files, interiors, sounds: audio }),
  lighthouse: (files, audio, interiors, renderer) => new Lighthouse({ house: files.lighthouse, skerry: files.skerry, files, interiors, sounds: audio, renderer }),
  escher: (files, audio, interiors) => new Escher({ files, interiors, sounds: audio }),
  chalet: (files, audio, interiors) => new Chalet({ house: files.chalet, yard: files.alp, files, interiors, sounds: audio }),
  bunker: (files, audio, interiors) => new Bunker({ house: files.bunker, yard: files.wasteland, files, interiors, sounds: audio }),
  cablecar: (files, audio) => new CableCar({ cabin: files.cablecar, files, sounds: audio }),
  disco: (files, audio) => new Disco({ suite: files.disco, files, sounds: audio }),
  gingerbread: (files, audio, interiors) => new Gingerbread({ house: files.gingerbread, yard: files.clearing, files, interiors, sounds: audio }),
  france: (files, audio, interiors) => new France({ suite: files.france, street: files.rue, files, interiors, sounds: audio }),
  castle: (files, audio) => new Castle({ suite: files.castle, files, sounds: audio }),
  diner: (files, audio) => new Diner({ suite: files.diner, forecourt: files.forecourt, files, sounds: audio }),
  lair: (files, audio, interiors) => new Lair({ suite: files.lair, files, interior: interiors.lair, sounds: audio }),
  heaven: (files, audio) => new Heaven({ suite: files.heaven, files, sounds: audio, volumes: files.volumes }),
  mouse: (files, audio) => new Kitchen({ house: files.mouse, shelf: files.shelf, textures: files, facts: files.catFacts, onMood: () => audio.sniff(), onTick: (near, tock) => audio.tick(near, tock) }),
  villa: (files) => new Lagoon({ villa: files.villa, beach: files.beach, palms: files.palms, plants: files.plants, creatures: files.creatures, layout: files.beachLayout, textures: files }),
};

export const litByLightmap = (node) => Boolean(node.geometry.attributes.uv1) && !node.material.name.startsWith('screen_');

/**
 * Brings one room into being: fetches it, builds it, photographs it for its reflections and draws it once.
 * Work on the graphics card is cut into `stage`s so the hallway stays smooth meanwhile.
 */
export async function openRoom(name, { renderer, scene, camera, target, audio, onProgress }) {
  const files = await gather(FILES[name], (share) => onProgress(share * 0.5));
  const lit = LIGHTING[name](files);
  for (const part of Object.keys(lit)) files[part].position.z += ROOMS[name].shift;
  const interiors = Object.fromEntries(Object.entries(lit).map(([part, light]) => [part, new Interior(light)]));
  const root = files[name];
  const screens = name === 'space' ? new Screens(root) : null;
  for (const [part, interior] of Object.entries(interiors)) interior.adopt(files[part], { hasLightmap: litByLightmap });
  const world = WORLDS[name](files, audio, interiors, renderer);
  const panes = glaze([root, world.group]);
  root.visible = world.group.visible = false;
  scene.add(root, world.group);

  const parts = Object.values(interiors);
  const stages = name === 'villa' ? parts.length * (MOMENTS.length + 1) : parts.length * 2;
  let staged = 0;
  const stage = async (work) => {
    for (const doors of world.partitions ?? []) doors.close();
  await compile(surfaces);
    const before = scene.children.map((child) => child.visible);
    for (const child of scene.children) child.visible = child === root || child === world.group;
    work();
    scene.children.forEach((child, index) => (child.visible = before[index]));
    await settled(renderer.getContext());
    onProgress(0.7 + 0.18 * Math.min(1, ++staged / stages));
  };
  const surfaces = { renderer, scene, camera, target, roots: [root, world.group] };
  const pictures = await upload({ ...surfaces, extra: [...panes, ...Object.values(files).filter((file) => file?.isTexture)], onProgress: (share) => onProgress(0.5 + 0.2 * share) });
  if (name === 'space') world.freezeSky(renderer);
  world.update(20, parts[0].probePosition);
  if (name === 'train') world.prepare(renderer);
  if (name === 'hideout') world.castStill(renderer, scene);
  if (name === 'villa') {
    for (const part of parts) await part.captureMoments(renderer, scene, MOMENTS, (moment) => world.photograph(renderer, moment), stage);
    world.hold(null);
  } else {
    for (const part of parts) await part.capture(renderer, scene, stage);
    if (['escher', 'disco', 'heaven'].includes(name)) await stage(() => world.photograph(renderer, scene));
  }
  await compile(surfaces);
  await warmUp({ ...surfaces, onProgress: (share) => onProgress(0.88 + 0.12 * share) });
  release(renderer, pictures);
  return { name, root, world, interiors, screens, files, boxes: [files.boxes, files.shelfBoxes, files.lodgingBoxes, files.beachBoxes, files.townBoxes, files.yardBoxes, files.stationBoxes].flatMap((boxes) => boxes ?? []) };
}
