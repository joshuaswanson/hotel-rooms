# Hotel Rooms

An ordinary hotel, except for what is behind the doors: 24 rooms, each of them another world. Walk around it at [joshuaswanson.github.io/hotel-rooms](https://joshuaswanson.github.io/hotel-rooms/).

```bash
npm install
npm run dev
```

Every push to `main` publishes the website. GitHub Pages takes sites of up to 1 GB, so `vite.config.js` leaves the largest models out of it and the page fetches those from this repository.

`public/world` holds the built scenes. To rebuild them you need Blender 5.2 and the sea creature models in `~/Developer/3d-models/downloaded`:

```bash
uv run pipeline/fetch_assets.py
uv run pipeline/make_textures.py
uv run --no-project --with numpy,pillow,scipy pipeline/make_festive_textures.py
uv run --no-project --with numpy,pillow,scipy pipeline/make_ruin_textures.py
uv run --no-project --with numpy,pillow,scipy pipeline/make_newspapers.py
pipeline/build.sh                  # or: pipeline/build.sh ocean
uv run pipeline/pack_jungle.py    # after: blender -b --python pipeline/jungle.py
uv run --no-project --with openexr,numpy,pillow pipeline/pack_kitchen.py    # after: kitchen_view.py and cat_view.py in Blender
uv run --no-project --with opencv-python-headless,numpy pipeline/pack_lagoon.py    # skies for the beach
uv run pipeline/make_ryokan_textures.py
blender -b --python pipeline/sprays.py && uv run pipeline/pack_sprays.py
uv run pipeline/make_grove.py
blender -b --python pipeline/hilltrees.py && uv run pipeline/make_fuji.py && uv run pipeline/pack_ryokan.py    # before: build.sh ryokan garden
uv run pipeline/make_mesa.py && uv run pipeline/make_saloon_textures.py && blender -b --python pipeline/west_props.py    # before: build.sh lodging saloon town scrub
uv run pipeline/make_seoul.py && blender -b --python pipeline/seoul_view.py -- full && uv run pipeline/make_city.py    # the city beyond the hanok
uv run pipeline/make_hanok_textures.py && uv run pipeline/make_hanok_trees.py    # before: build.sh hanok madang
uv run --no-project --with numpy,pillow,scipy pipeline/make_lighthouse_textures.py    # before: build.sh lighthouse skerry
uv run --no-project --with numpy,pillow,scipy pipeline/make_hall_textures.py && uv run --no-project --with numpy,pillow,scipy pipeline/make_hall_tiles.py    # before: build.sh lattice escher
uv run pipeline/make_jungfrau.py sky land panorama && blender -b --python pipeline/herd_view.py && uv run --no-project --with numpy,pillow,scipy pipeline/make_chalet_textures.py && blender -b --python pipeline/alpflowers.py    # before: build.sh alp chalet herd
uv run --no-project --with numpy,pillow,scipy pipeline/make_bunker_textures.py    # before: build.sh bunker wasteland
blender -b --python pipeline/ropeway_trees.py && uv run pipeline/pack_conifers.py && uv run pipeline/make_ropeway.py land sky ground && uv run --no-project --with numpy,pillow,scipy,opencv-python-headless pipeline/make_cablecar_textures.py    # before: build.sh cablecar gondola
uv run --no-project --with numpy,pillow,scipy pipeline/make_bath_textures.py    # before: build.sh station
uv run --no-project --with numpy,pillow,Hershey-Fonts pipeline/make_disco_textures.py    # before: build.sh disco
uv run --no-project --with torch,numpy,pillow pipeline/make_clouds.py && node pipeline/paint_horizon.mjs && uv run --no-project --with numpy,pillow,scipy pipeline/make_heaven_textures.py    # before: build.sh heaven
uv run --no-project --with numpy,pillow pipeline/make_lair_textures.py    # before: build.sh lair
uv run --no-project pipeline/make_diner_textures.py && uv run --no-project pipeline/make_filling_textures.py    # before: build.sh diner filling
uv run --no-project --with numpy,pillow pipeline/make_castle_textures.py && uv run --no-project --with numpy,scipy pipeline/organ.py    # before: build.sh castle carpathia
uv run --no-project --with numpy,pillow,scipy pipeline/make_gingerbread_textures.py    # before: build.sh gingerbread clearing
blender -b --python pipeline/paris_view.py -- tower && blender -b --python pipeline/paris_view.py -- city && uv run --no-project --with OpenEXR,numpy,pillow,scipy,opencv-python-headless pipeline/make_paris.py && uv run --no-project --with numpy,pillow,scipy pipeline/make_france_textures.py    # before: build.sh france rue voiture pigeon
node pipeline/press_records.mjs    # only when the music in groove.js or synths.js changes; needs npm run dev running and ffmpeg
uv run --no-project --with numpy,scipy,shapely pipeline/interlock.py    # only when an animal in poses.json changes
uv run --no-project --with numpy,pillow,scipy pipeline/make_office_textures.py    # before: build.sh lobby
PREVIEW=1 blender -b --python pipeline/ocean.py   # quick stills in /tmp/ph
```

`src/guests.json` says which room is behind which number. Any room can go behind any number, on either side of the corridor, without rendering anything again except the hallways it leaves and joins (`build.sh first corridor`), for the light under the doors and whatever `pipeline/doorsteps.py` leaves outside them. Three rooms also have their number written inside. The space suite and the gingerbread house are baked again, after `make_textures.py` and `make_gingerbread_textures.py`, as their numbers cast shadows. The diner only needs a new picture: `make_diner_textures.py`, then `uv run --no-project --with pillow pipeline/relabel.py diner=dinerslip`.

Each room is a Python file in `pipeline/`. Cycles bakes lamp light and window light into separate maps, and `src/interior.js` mixes them live. A new room needs a pipeline script, an entry in `src/layout.js` and something to put outside its window.

## Credits

- Furniture, rocks, plants, trees, storm sky and scanned materials: [Poly Haven](https://polyhaven.com), CC0
- Storm, sea, splash and thunder recordings: Joseph Sardin, [BigSoundBank](https://bigsoundbank.com), CC0
- Cat: based on ["Cat"](https://sketchfab.com/3d-models/655edd88cfa74d2cafc13c7aa387d137) by miss86615, CC BY 4.0, with new fur, whiskers, eyes and poses
- The dead: based on ["Zombie Walk Test"](https://sketchfab.com/3d-models/zombie-walk-test-165fd9342c364216bfdd8c2f1102223c) by OSCAR CREATIVO, [".fuse female zombie 1"](https://sketchfab.com/3d-models/fuse-female-zombie-1-98415df5d3124381a46ccef5c2e02b71) by Leonardo Carvalho, ["Zombie"](https://sketchfab.com/3d-models/zombie-25c230a1e2f2462fa3de298fc8bca30a) by DJMaesen and ["Possessed undead"](https://sketchfab.com/3d-models/possessed-undead-7394bdf26d664810b42b83153411cf74) by giantSwing, all CC BY 4.0, resized, reclothed and with new eyes and movement
- Backpack: ["Large Camping BackPack"](https://sketchfab.com/3d-models/large-camping-backpack-freegameready-a7086b50dae84706b81bb3ce14ad9094) by Sebastian Webster, CC BY 4.0
- The disco suite: turntables from ["Technics SL-1200 MK2"](https://sketchfab.com/3d-models/7b0f81b82f474f51a382eaa8dd822c4b) by Igor Harmendani, [roller skates](https://sketchfab.com/3d-models/ae894484675a492ba11554a24e063bdb) by Vladislav Fedulov, [long dress](https://sketchfab.com/3d-models/6fcc25c69a754ab09ab08d75cce06279) by ZahraAmini, [short dress](https://sketchfab.com/3d-models/04c27525c52748b8a0dead78a14e2f58) by Hadimhmd and [suit](https://sketchfab.com/3d-models/8cafbab7a73e4fb7966a00659a4e31ef) by DineshThennarasan
- The saloon: based on ["Caroline Harrison Piano"](https://sketchfab.com/3d-models/b88a396e583d4da9951ed2ae73aa287c) by IU Indianapolis University Library, ["Armored Horse"](https://sketchfab.com/3d-models/98c3f1c40a6b422dba76bf5403e0a3d8) by naminoff, ["Coach Draft"](https://sketchfab.com/3d-models/3f7be769c796490ea28fc72c29cdb76a) by artimiz, ["Rural Free Delivery wagon"](https://sketchfab.com/3d-models/73c59f9eded94cdea8cc1237ecde53c8) by Aldemona, ["Cowboy Hat (Free)"](https://sketchfab.com/3d-models/bd968c68d7b74629a7e062af0842082b) by wolfgar74, ["Hat"](https://sketchfab.com/3d-models/aea2cbc8684c45cf885af4eb3b26ea9c) by Murat Can ÜNAL, ["boots and cowboy hat"](https://sketchfab.com/3d-models/f2eb6879afd34893bdf8f7c0cfbabe8d) by hcwiley, ["Revolver Navy Colt 1851 Silver"](https://sketchfab.com/3d-models/c254bb8ee01a4d9db9e6bbdc652d6c11) by Johan Pindeville, ["Colt SAA Peacemaker"](https://sketchfab.com/3d-models/fb974d4ab8be44feb9c7acb0a1a8af75) by Tuuttipingu, ["Western Rocking Chair"](https://sketchfab.com/3d-models/d5e784aa92464572af37264c3b3d2fa6) by jeltato and ["Cow Cranium"](https://sketchfab.com/3d-models/f2ba012bddca43e1aff1717890be0623) by Benjamin, all CC BY 4.0. The piano has new keys that move, the horse has swapped its armour for a mane and a tail, and the skull has grown horns
- Mount Fuji and its lake, Monument Valley and the hills of Seoul: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) elevation data
- Seoul's buildings and roads: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL
- The Lauterbrunnen valley, Eiger, Mönch and Jungfrau: [swisstopo](https://www.swisstopo.admin.ch) elevation data and aerial images
- Lettering in the hanok: [Nanum Brush Script](https://fonts.google.com/specimen/Nanum+Brush+Script) by Sandoll, SIL Open Font License
- Star map: NASA/Goddard Space Flight Center Scientific Visualization Studio
- Planet, ring and moon maps: [Solar System Scope](https://www.solarsystemscope.com/textures/), CC BY 4.0
- Sea creatures and wreck: see `SOURCES.md` in the 3d-models library. Several have licences that do not allow redistribution.
