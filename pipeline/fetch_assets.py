"""Download CC0 Poly Haven assets and public space imagery into assets/."""

import json
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
AGENT = {"User-Agent": "Mozilla/5.0"}

MODELS_2K = """vintage_microscope
Barrel_01 barrel_03 steel_frame_shelves_01 worn_metal_rack modular_airduct_circular_01 modular_industrial_pipes_01 metal_office_desk portable_generator
power_box_01 utility_box_01 old_military_compressor wooden_military_crate dead_quiver_trunk dead_quiver_branch_01 Television_01 metal_tool_chest
bronze_whale_statue bronze_shark_statue bronze_ray_statue GothicBed_01 mid_century_lounge_chair sofa_03
dutch_ship_medium treasure_chest ship_pinnace gothic_coffee_table fancy_picture_frame_01 rock_moss_set_01
namaqualand_boulder_02 namaqualand_boulder_04 vintage_cabinet_01 croissant tea_set_01 lemon food_apple_01 mousetrap pocket_watch round_spectacles
wooden_spoon postcard_set_01 vintage_electric_kettle strawberry_chocolate_cake chess_set
ceiling_fan vintage_day_bed outdoor_table_chair_set_01 throw_pillows_01
Rockingchair_01 ArmChair_01 vintage_grandfather_clock_01 wooden_candlestick""".split()

MODELS_1K = """caged_hanging_light industrial_caged_sconce mounted_fluorescent_lights metal_stool_01 metal_stool_02 hand_truck retro_multimeter Megaphone_01
water_manhole_cover security_camera_02 metal_toolbox plastic_container industrial_pastic_container cassette_player dartboard seeding_tray_01 cement_bag
small_oil_can_01 pipe_wrench plastic_crate_01 bleach_bottle propane_tank vintage_telephone_wall_clock WetFloorSign_01 utility_box_02
desk_lamp_arm_01 wooden_stool_01 binder_notebook
vintage_spacecraft_instrument seadogs_compass lifebuoy ClassicConsole_01 decorative_book_set_01
ClassicNightstand_01 antique_ceramic_vase_01 lambis_shell Lantern_01 vintage_binocular hanging_picture_frame_01
korean_fire_extinguisher_01 moon_rock_01 potted_plant_04 brass_vase_03 mantel_clock_01 wine_bottles_01
brass_candleholders book_encyclopedia_set_01 fire_alarm security_camera_01 modern_arm_chair_01 potted_plant_01
potted_plant_02 Chandelier_02 brass_goblets ceramic_vase_03 anthurium_botany_01 wooden_lantern_01 calathea_orbifolia_01
fern_02 pachira_aquatica_01 moss_01 root_cluster_01 root_cluster_02 single_root shrub_01 shrub_02 shrub_03 shrub_04
shrub_sorrel_01 nettle_plant wicker_basket_01 wicker_basket_02 vintage_suitcase planter_pot_clay machete dead_tree_trunk
dead_tree_trunk_02 dry_branches_medium_01 island_tree_01 island_tree_02 island_tree_03 jacaranda_tree tree_small_02
modular_wooden_pier periwinkle_plant food_lime_01 bananas
wooden_cutting_board brass_pot_01 brass_pot_02 brass_pan_01 pot_enamel_01 jug_01 metal_jug electric_stove
painted_wooden_table painted_wooden_chair_01 painted_wooden_cabinet painted_wooden_cabinet_02 painted_wooden_shelves
wooden_bowl_01 wooden_bowl_02 carved_wooden_plate vintage_pocket_watch
rubber_duck_toy lightbulb_01 magnifying_glass_01 yellow_onion hanging_industrial_lamp wall_clock
carrot_cake vintage_oil_lamp ceramic_vase_01 fish_knife russian_food_cans_01 potted_plant_01
ceramic_pot stationery_supplies vintage_wooden_drawer_01 watering_can_metal_01 painted_wooden_stool plastic_thermos
vintage_radio_transceiver food_pomegranate_01 dining_table street_rat
coast_rocks_01 coast_rocks_02 coast_rocks_03 coast_rocks_05 coast_land_rocks_02 coast_land_rocks_03 sand_rocks_small_01
fishermans_hat gallinera_chair gallinera_table round_wooden_table_01 side_table_01 ceramic_vase_02 ceramic_vase_04 crystalline_iceplant
wooden_bucket_01 wooden_crate_01 Ukulele_01 wooden_axe_02 street_lamp_01 fir_tree_01 fir_sapling_medium
old_bed_frame wooden_bookshelf_worn painted_wooden_chair_02 metal_jerrycan plastic_jerrycan plastic_bottle_gallon
can_rusted long_life_food medical_box medical_tape ammo_box baseball_bat crowbar_01 sledgehammer_01 wooden_axe_03
small_plastic_torch old_gas_mask binoculars cardboard_box_01 trashbag boombox television_02 cross_pein_hammer
rubber_boots small_lpg_tank covered_car concrete_road_barrier metal_trash_can old_tyre bolt_action_rifle_7_62 Sofa_01
wheelchair_01
antique_katana_01 katana_stand_01 rock_moss_set_02 namaqualand_boulder_03 namaqualand_boulder_05 namaqualand_boulder_06 stone_01 pine_tree_01 wooden_bucket_02 grass_bermuda_01
wine_barrel_01 wooden_crate_02 wooden_stool_02 fancy_picture_frame_02 horse_statue_01 wild_rooibos_bush searsia_lucida ornate_mirror_01""".split()

TEXTURES = """medieval_blocks_03 large_floor_tiles_02 castle_brick_01 concrete_wall_006 concrete_wall_008 concrete_floor_worn_001 damaged_concrete_floor anti_slip_concrete burned_ground_01 dry_mud_field_001 mud_cracked_dry_03
road_damaged rusty_painted_metal rusty_metal_04 painted_concrete_02 corrugated_iron_03 dry_ground_01 metal_grate_rusty rust_coarse_01 black_walnut_veneer_01 sapele_veneer rosewood_veneer1 american_walnut_veneer rough_linen dirty_carpet
curly_teddy_natural white_plaster_02 leather_white brown_leather blue_metal_plate metal_plate green_metal_rust
herringbone_parquet wood_floor_deck velour_velvet crepe_satin poly_wool_herringbone coast_sand_01 coral_gravel
coral_ground_02 coral_fort_wall_01 scuba_suede quatrefoil_jacquard_fabric hessian_230 dark_wood
reed_roof_03 reed_roof_04 thatch_roof_angled bamboo_wall bamboo_veneer bark_willow bark_brown_02 japanese_camphor_bark
fever_tree_bark moss_wood weathered_planks wood_planks_dirt medieval_wood raw_plank_wall forest_leaves_02 forest_ground_06
bark_bluegum worn_planks terracotta_floor_tiles white_rough_plaster damaged_plaster oak_veneer_01 white_oak_veneer wood_table_001 gingham_check
knitted_fleece terry_cloth denim_fabric cotton_jersey waffle_pique_cotton floral_jacquard wool_boucle
red_brick_03 rough_plaster_broken coated_pine beige_wall_001
palm_bark palm_tree_bark sand_01 sand_02 coast_sand_02 coast_sand_04 coast_sand_05 damp_beach_sand damp_sand shell_floor_01
wood_planks_grey weathered_brown_planks white_planks_clean white_plaster_rough_01 plank_flooring_02 coral_stone_wall seaworn_stone_tiles
rustic_stone_wall rustic_stone_wall_02 stone_wall_04 snow_02 old_wood_floor stained_pine polar_fleece pine_bark rock_boulder_dry rock_2
decrepit_wallpaper rubble asphalt_02 worn_asphalt wood_peeling_paint_weathered old_planks_02 distressed_painted_planks
weathered_plank_siding marble_cliff_03
tatami_mat tatami_mat_borderless sakura_bark japanese_cedar_planks japanese_cedar_bark japanese_stone_wall japanese_wooden_wall clay_plaster yellow_plaster
clay_roof_tiles_02 grey_roof_tiles_02 rock_pitted_mossy mossy_rock gravel_floor_02 granite_tile_03 white_sandstone_bricks ganges_river_pebbles clean_pebbles stretch_poplin
dirt_floor gravelly_sand red_sand blue_painted_planks green_rough_planks roof_planks corrugated_iron rusty_metal_sheet lacquered_cherry_wood brown_planks_09
brown_brick_02 cliff_side""".split()

SKY = {
    "paris.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/belfast_sunset_puresky_8k.hdr",
    "ropeway.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/sunflowers_puresky_4k.hdr",
    "west.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/wasteland_clouds_puresky_4k.hdr",
    "seoul_dusk.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/qwantani_dusk_2_puresky_4k.hdr",
    "ryokan_morning.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/qwantani_mid_morning_puresky_4k.hdr",
    "ryokan_clear.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_43d_clear_puresky_4k.hdr",
    "lagoon_noon.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_48d_partly_cloudy_puresky_4k.hdr",
    "lagoon_sunset.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/belfast_sunset_puresky_4k.hdr",
    "garden.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/symmetrical_garden_02_4k.hdr",
    "starmap.exr": "https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/starmap_2020_4k.exr",
    "jupiter.jpg": "https://www.solarsystemscope.com/textures/download/8k_jupiter.jpg",
    "saturn.jpg": "https://www.solarsystemscope.com/textures/download/8k_saturn.jpg",
    "ring.png": "https://www.solarsystemscope.com/textures/download/8k_saturn_ring_alpha.png",
    "storm.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/overcast_soil_puresky_4k.hdr",
    "moon.jpg": "https://www.solarsystemscope.com/textures/download/8k_moon.jpg",
}
PANORAMAS = "https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG"
LAIR = {
    "france/monalisa.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Mona%20Lisa%2C%20by%20Leonardo%20da%20Vinci%2C%20from%20C2RMF%20retouched.jpg?width=1280",
    "france/chatnoir.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Th%C3%A9ophile-Alexandre%20Steinlen%20-%20Tourn%C3%A9e%20du%20Chat%20Noir%20de%20Rodolphe%20Salis%20%28Tour%20of%20Rodolphe%20Salis%27%20Chat%20Noir%29%20-%20Google%20Art%20Project.jpg?width=1280",
    "france/rainy.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Gustave%20Caillebotte%20-%20Paris%20Street%3B%20Rainy%20Day%20-%20Google%20Art%20Project.jpg?width=1280",
    "france/montorgueil.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Monet-montorgueil.JPG?width=1280",
    "france/galette.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Pierre-Auguste%20Renoir%2C%20Le%20Moulin%20de%20la%20Galette.jpg?width=1280",
    "france/terrace.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Vincent%20Willem%20van%20Gogh%20-%20Cafe%20Terrace%20at%20Night%20%28Yorck%29.jpg?width=1280",
    "france/impression.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Monet%20-%20Impression%2C%20Sunrise.jpg?width=1280",
    "france/toile2.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Route%20to%20Jouy%20MET%20SC30421.jpg?width=1280",
    "france/toile3.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Manufacture%20de%20Oberkampf%20et%20Widmer%20A%C3%AEn%C3%A9-Toile%20de%20coton.jpg?width=1280",
    "lair/storm.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Rembrandt_Christ_in_the_Storm_on_the_Lake_of_Galilee.jpg?width=1600",
    "castle/vlad.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Vlad_Tepes_002.jpg?width=1200",
    "castle/moon.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/FullMoon2010.jpg?width=1400",
    "land/world.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson",
}
PRESS = {
    "street.jpg": f"{PANORAMAS}/pretville_street.jpg",
    "road.jpg": f"{PANORAMAS}/derelict_highway_midday.jpg",
    "ward.jpg": f"{PANORAMAS}/hospital_room_2.jpg",
    "bridge.jpg": f"{PANORAMAS}/adams_place_bridge.jpg",
    "station.jpg": f"{PANORAMAS}/hamburg_hbf.jpg",
    "masthead.ttf": "https://github.com/google/fonts/raw/main/ofl/unifrakturmaguntia/UnifrakturMaguntia-Book.ttf",
    "brush.ttf": "https://github.com/google/fonts/raw/main/ofl/yujiboku/YujiBoku-Regular.ttf",
    "hangul.ttf": "https://github.com/google/fonts/raw/main/ofl/nanumbrushscript/NanumBrushScript-Regular.ttf",
    "western.ttf": "https://github.com/google/fonts/raw/main/ofl/rye/Rye-Regular.ttf",
    "circus.ttf": "https://github.com/google/fonts/raw/main/ofl/sancreek/Sancreek-Regular.ttf",
    "handwriting.ttf": "https://github.com/google/fonts/raw/main/ofl/nothingyoucoulddo/NothingYouCouldDo.ttf",
}
OBJAVERSE = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs"
SCANS = {
    "france/baguette.glb": "000-138/3a3ffc68e286474a85377f4e9e7292bf.glb",
    "france/beret.glb": "000-047/d9e4fd3f6b454693b280f02a88fa87cd.glb",
    "france/bergere.glb": "000-151/83ba11956b8c4c2ba48f00b27d3e076f.glb",
    "france/books.glb": "000-001/a1e98e91ea6549d9b07f4f0c69a179ef.glb",
    "france/cafechair.glb": "000-039/b62c84d3318d41f4a574ef5042c0adb7.glb",
    "france/cafetable.glb": "000-074/54d34c17351d4afcbdfe440351dd7341.glb",
    "france/camembert.glb": "000-159/2a33631736e9487f8d427a9c10e62bb0.glb",
    "france/chaise.glb": "000-081/c7b7999b5c3d425bae23e74b669e97d6.glb",
    "france/champagne.glb": "000-041/9f072cd2ae994511b107c40b05c72b1d.glb",
    "france/chandelier.glb": "000-067/52170a9e940b46239a033fff297c9ed7.glb",
    "france/cheese.glb": "000-131/1eec8ed7b73b4b9f869a1eb1c743f1ce.glb",
    "france/clock.glb": "000-003/12875262c8ae419a95e6f6ff083ded8b.glb",
    "france/croissant.glb": "000-105/ea9992f27d57427cb94944598bc83117.glb",
    "france/dressform.glb": "000-120/edce03ca9ee8410b8e0485504597389b.glb",
    "france/easel.glb": "000-146/b68c2c8c85dd41dda8fa020e954322e1.glb",
    "france/espresso.glb": "000-070/b00505c3fc5b488da2ec1aa7bcfc2bc0.glb",
    "france/geranium.glb": "000-069/8dd8f987f9d64dc3a6f17d9e880d0563.glb",
    "france/gilttable.glb": "000-100/f01054c29829452a9f87437de57a3f6f.glb",
    "france/gramophone1.glb": "000-017/d523fdd39afd4a7db6bbb5ba0d2a8064.glb",
    "france/macarons.glb": "000-159/c94046f717584aa387e0f941e0641ee2.glb",
    "france/mirror.glb": "000-020/68a8a9f27f6f4fb3b9d568bbb5db1086.glb",
    "france/napoleon.glb": "000-146/a177bf0e121641bea6cf1d58ad3efc5b.glb",
    "france/palette.glb": "000-040/f2db9dc21de24510b14619442c133ce7.glb",
    "france/peony.glb": "000-075/c95c7a325d6a4fb4977204b87d77c803.glb",
    "france/perfume.glb": "000-140/88827a4a33b841458f45fba551e5d171.glb",
    "france/pigeon.glb": "000-016/4383b3f88d9646c7b2f336266eaad947.glb",
    "france/renault.glb": "000-111/cfb86acde13541a7a6e45b46183580c3.glb",
    "france/renault12.glb": "000-077/564fc37061494294889ef420bdade877.glb",
    "france/rug.glb": "000-155/0ce2fc1e54724cb79cbb08ab2182760a.glb",
    "france/scooter.glb": "000-043/5431bb42de5743088c849ba080e7ac33.glb",
    "france/secretary.glb": "000-118/a2c15d65216f43318950cdf2f068e3d3.glb",
    "france/snail.glb": "000-074/1bedca252e4d46d7b92826271a578154.glb",
    "france/tophat.glb": "000-092/47915a64e6ea4de6bd5a747e27b0af32.glb",
    "france/tower4.glb": "000-056/6830e60d2c1048f2a33e92679664f652.glb",
    "france/trunk.glb": "000-088/78d7b6f1e70041c498663b4a4145c559.glb",
    "france/tub.glb": "000-010/7427e2c0c32c44b89deb058f6583742a.glb",
    "france/wallace.glb": "000-154/d6c4fb2fa90d468aa0d69f597d44885c.glb",
    "france/candelabrum.glb": "000-054/d871624b3d834ed8aba54f1f5ba8459c.glb",
    "castle/organ.glb": "000-086/996ee029c38b4e78a12cea2e1c2d9f32.glb",
    "castle/stand.glb": "000-078/a3467b35348244b6a26897d46f218f86.glb",
    "castle/candelabrum.glb": "000-054/d871624b3d834ed8aba54f1f5ba8459c.glb",
    "castle/chandelier.glb": "000-032/dd8b8bd637b5420badb323d5ec82a948.glb",
    "castle/gargoyle.glb": "000-152/6ee63765c42642928c61510dac7b3df4.glb",
    "castle/armchair.glb": "000-065/8ab8caf90a0b4d47ac2dc7911febfa66.glb",
    "castle/throne.glb": "000-097/bfc6d2989bb0411d9572733d35c3e6d1.glb",
    "castle/mirror.glb": "000-020/68a8a9f27f6f4fb3b9d568bbb5db1086.glb",
    "castle/goblet.glb": "000-148/a69c357fe0ab4c28bdeebfe6671c0e7e.glb",
    "castle/bat.glb": "000-137/5b3b856dbbb54e01987f5a1c272d49f2.glb",
    "castle/table.glb": "000-104/ad27208b145d489787e3d1d6801185f1.glb",
    "castle/clock.glb": "000-132/cef39f1bd3df43578236f273f273a873.glb",
    "castle/raven.glb": "000-074/d5a9b0df4da3493688b63ce42c8a83e2.glb",
    "castle/chest.glb": "000-051/037b03a3e0274279be4b93b7c7cedf01.glb",
    "castle/skull.glb": "000-112/1a9db900738d44298b0bc59f68123393.glb",
    "castle/bran.glb": "000-124/b90f2e25cfbd47ae9487e7db5a985abb.glb",
    "castle/logs.glb": "000-065/36b73510064943d2b7a08918339dfb99.glb",
    "gingerbread/berry.glb": "000-004/dd6a424807614544835c8cc4529d6f0d.glb",
    "gingerbread/broom.glb": "000-098/cbff5597f6204b03bc8b73bd37f7c2a7.glb",
    "gingerbread/cage.glb": "000-083/c41292560f464b1c8948747409f140f6.glb",
    "gingerbread/choux.glb": "000-132/cacdcc5a3a8b49f8a4ab8c517b2cf142.glb",
    "gingerbread/creamcake.glb": "000-021/d1b442b228e6422f8877bab8f8a6bfec.glb",
    "gingerbread/cupcake.glb": "000-042/6d8e8b0dc4f04022bea0617c0ef074fa.glb",
    "gingerbread/chococup.glb": "000-121/43b8a378e7a74898855fe0075215aa48.glb",
    "gingerbread/hat.glb": "000-059/5288047985384d20b5328b687e291b0c.glb",
    "gingerbread/man.glb": "000-042/0d7cdb8a632a4a099fc1584fbc212463.glb",
    "gingerbread/milk.glb": "000-006/eefcd7bca08b4620997cc0234bab1c97.glb",
    "gingerbread/strawcake.glb": "000-085/90b03e4e1ce24f5592bbfbb15b41c442.glb",
    "gingerbread/teapot.glb": "000-063/d9dba4e568cc4f6786febf6dc1fef91d.glb",
    "heaven/angel.glb": "000-102/2c879fc654b44f5e8d12527948535b51.glb",
    "heaven/nike3.glb": "000-154/4edd6459f2834e7ab0b395e71cee2513.glb",
    "heaven/harp.glb": "000-099/55bcec23e1b34f0d9d748b4dcc3ea123.glb",
    "heaven/dove.glb": "000-056/cc36e7c5445a4270b301f7ef938e671a.glb",
    "heaven/fruit.glb": "000-104/3080da4917d94b4b81a914f94364d451.glb",
    "heaven/sofa.glb": "000-005/4ae798f6eb0b45678f64c923be6ced0b.glb",
    "heaven/peacock.glb": "000-070/77ebfe2aa4084e239bebb760bc848363.glb",
    "heaven/console.glb": "000-018/7a649c5309a7456e80439d0a0637b6dc.glb",
    "heaven/candelabra.glb": "000-079/4b170406b24946c8937cbf2467707979.glb",
    "heaven/vase.glb": "000-092/38bbfc3454de4fe1b260d76f2e9f8b3d.glb",
    "diner/jukebox.glb": "000-012/53363aaabb4c4c2dbbe0e1e8b2020737.glb",
    "diner/delorean.glb": "000-130/f239927bfe2643c1a3e6eb235f58b526.glb",
    "diner/saloon.glb": "000-144/e453bdae0ee1423ea79f1322db1c7459.glb",
    "diner/testarossa.glb": "000-095/82b38bec977044be82822ce598abafc6.glb",
    "diner/payphone.glb": "000-150/7823190220bf43c5a4a9ee28e07b19f1.glb",
    "diner/burger.glb": "000-138/b4cc15417d58445ebb698229d6161e61.glb",
    "diner/fries.glb": "000-006/c48ede685e844f52a9264536eab30c84.glb",
    "diner/cherrypie.glb": "000-130/37e00109d5b04b859f7116742a9c3955.glb",
    "diner/latticepie.glb": "000-035/491aecb4d6e04121be9dcd9bac6e9ba9.glb",
    "diner/meringue.glb": "000-127/3d9bc3fe92934c998ada834711c1ed6e.glb",
    "diner/pancakes.glb": "000-033/f533087557cb47549c5e6ab5554005ce.glb",
    "diner/sauces.glb": "000-037/e8d78a8d1a5e4d6e95570a2c64e7120b.glb",
    "diner/till.glb": "000-091/2e7fd233678f493b89c01ef2caea0444.glb",
    "diner/tv.glb": "000-143/3f7bfa2b8d134c4ca2acd395e307f9e6.glb",
    "diner/walkman.glb": "000-040/1e8296b489084d6ba76b485d1c2fd37c.glb",
    "diner/shake.glb": "000-084/2f38d75f18bf4e908cd83b4fb85b522d.glb",
    "filling/cola.glb": "000-014/d0b81fdb4e514859bfcc95165144e8c7.glb",
    "filling/ice.glb": "000-100/ef3e64b3f227470495fc836f1ff451e8.glb",
    "filling/pickup.glb": "000-157/679354c151984747bb74310ec5af8995.glb",
    "filling/dumpster.glb": "000-006/f77c43a407244009ba49d16540a03515.glb",
    "filling/bin.glb": "000-103/0ad3407cd8104ba58f71885c0e58ca9a.glb",
    "filling/shelf.glb": "000-062/15db5f6f195c4995898af1b0ce431f80.glb",
    "diner/fountain.glb": "000-040/344bb30c8c02401fa0bd21e5be84eca9.glb",
    "diner/donut.glb": "000-135/4e3a9dde2dca4c59809c12a13835c015.glb",
    "disco/turntable.glb": "000-143/7b0f81b82f474f51a382eaa8dd822c4b.glb",
    "disco/quads.glb": "000-035/ae894484675a492ba11554a24e063bdb.glb",
    "disco/dress.glb": "000-146/6fcc25c69a754ab09ab08d75cce06279.glb",
    "disco/minidress.glb": "000-000/04c27525c52748b8a0dead78a14e2f58.glb",
    "disco/suit.glb": "000-122/8cafbab7a73e4fb7966a00659a4e31ef.glb",
    "bunker/cart.glb": "000-091/5770a906c5004041b65604126e71b620.glb",
    "station/o_pink.glb": "000-056/ed453cd6b12f4dfa8d4f3dcf68c97cf1.glb",
    "station/o_plants.glb": "000-129/7cc35e3b3b3149bea4761db1976f70a8.glb",
    "station/o_mauve.glb": "000-120/1337e92837f344c39b2a09f982ab995b.glb",
    "station/o_drac.glb": "000-134/f27422337761457d86098de00dd9bed4.glb",
    "station/o_vamp.glb": "000-089/10abb7d5a4de4814a196761003bea429.glb",
    "station/o_red.glb": "000-153/5d4cff41cbf5417e9b51390e8d279f66.glb",
    "station/o_bee.glb": "000-115/8c3034b3a96444999837b47ef320afcc.glb",
    "station/o_gold.glb": "000-097/53a226834574490488b7fbd1d8e74bc7.glb",
    "station/o_slip.glb": "000-138/63d7409a7ac1409bbb05daced8785321.glb",
    "station/jar.glb": "000-029/4dca1b2513394d0fa0ed12041ff30ddc.glb",
    "station/mantis.glb": "000-017/838384ab83a548ca9178e6ebf5b5facf.glb",
    "station/dart.glb": "000-000/0413d92d70f24a68b3afe8643301c515.glb",
    "station/dart2.glb": "000-019/27bb543b71b94d3db39c19fc45fda67f.glb",
    "station/tree.glb": "000-138/bb554ccf931041629f710d4fed6edcce.glb",
    "alps/cow.glb": "000-042/99d333e3b4e4470a8d7d38436489c001.glb",
    "alps/flirt.glb": "000-102/3f45e0d560614aab98cee987cb7347e9.glb",
    "alps/re44.glb": "000-071/ed93e661475549d3b53270f5b9246ab4.glb",
    "alps/toycow.glb": "000-048/1b0725ab2eca4bc7abd34ab7728f0aa7.glb",
    "cat/cat.glb": "000-090/655edd88cfa74d2cafc13c7aa387d137.glb",
    "dragon/dragon.glb": "000-083/eca98cf6cd084c1596cecf716e110c29.glb",
    "west/piano.glb": "000-141/b88a396e583d4da9951ed2ae73aa287c.glb",
    "west/horse.glb": "000-034/98c3f1c40a6b422dba76bf5403e0a3d8.glb",
    "west/stagecoach.glb": "000-129/3f7be769c796490ea28fc72c29cdb76a.glb",
    "west/mailwagon.glb": "000-036/73c59f9eded94cdea8cc1237ecde53c8.glb",
    "west/black_hat.glb": "000-153/bd968c68d7b74629a7e062af0842082b.glb",
    "west/tan_hat.glb": "000-125/aea2cbc8684c45cf885af4eb3b26ea9c.glb",
    "west/boots.glb": "000-008/f2eb6879afd34893bdf8f7c0cfbabe8d.glb",
    "west/navy_colt.glb": "000-003/c254bb8ee01a4d9db9e6bbdc652d6c11.glb",
    "west/peacemaker.glb": "000-073/fb974d4ab8be44feb9c7acb0a1a8af75.glb",
    "west/rocker.glb": "000-059/d5e784aa92464572af37264c3b3d2fa6.glb",
    "west/skull.glb": "000-036/f2ba012bddca43e1aff1717890be0623.glb",
    "dead/brute.glb": "000-131/165fd9342c364216bfdd8c2f1102223c.glb",
    "dead/woman.glb": "000-020/98415df5d3124381a46ccef5c2e02b71.glb",
    "dead/gaunt.glb": "000-061/25c230a1e2f2462fa3de298fc8bca30a.glb",
    "dead/stooped.glb": "000-145/7394bdf26d664810b42b83153411cf74.glb",
    "dead/backpack.glb": "000-142/a7086b50dae84706b81bb3ce14ad9094.glb",
}


def get(url: str, path: Path) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-sfL", "--retry", "4", "-A", AGENT["User-Agent"], "-o", str(path), url], check=True)


def listing(asset: str) -> dict:
    request = urllib.request.Request(f"https://api.polyhaven.com/files/{asset}", headers=AGENT)
    return json.load(urllib.request.urlopen(request, timeout=60))


def model_jobs(asset: str, resolution: str) -> list[tuple[str, Path]]:
    gltf = listing(asset)["gltf"][resolution]["gltf"]
    folder = ASSETS / "models" / asset
    return [(gltf["url"], folder / f"{asset}.gltf")] + [
        (entry["url"], folder / name) for name, entry in gltf["include"].items()
    ]


def texture_jobs(asset: str) -> list[tuple[str, Path]]:
    files = listing(asset)
    jobs = []
    for channel, key in (("diff", "Diffuse"), ("nor", "nor_gl"), ("rough", "Rough")):
        jobs.append((files[key]["2k"]["jpg"]["url"], ASSETS / "textures" / f"{asset}_{channel}.jpg"))
    return jobs


def safely(job):
    try:
        get(*job)
    except Exception as error:
        print("FAILED", job[0], error)


def collect(task):
    kind, asset = task
    try:
        return texture_jobs(asset) if kind == "texture" else model_jobs(asset, kind)
    except Exception as error:
        print("FAILED listing", asset, error)
        return []


if __name__ == "__main__":
    tasks = [("2k", m) for m in MODELS_2K] + [("1k", m) for m in MODELS_1K] + [("texture", t) for t in TEXTURES]
    with ThreadPoolExecutor(8) as pool:
        jobs = [job for group in pool.map(collect, tasks) for job in group]
        jobs += [(url, ASSETS / "sky" / name) for name, url in SKY.items()]
        jobs += [(url, ASSETS / name) for name, url in LAIR.items()]
        jobs += [(url, ASSETS / "press" / name) for name, url in PRESS.items()]
        jobs += [(f"{OBJAVERSE}/{glb}", ASSETS / name) for name, glb in SCANS.items()]
        list(pool.map(safely, jobs))
