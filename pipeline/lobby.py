"""The ground floor: a reception desk, somewhere to sit and wait, and the way out into the night."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from elevator import WALL, landing, lettering, metals
from kit import *
from lobby_things import halo_sign, holdall, roller, sofa
from reception import staff_side
from stairwell import beside, fire_exit

LEFT, RIGHT, FRONT, TOP = -6.4, 5.0, 3.0, 3.1
DOOR_HALF, GLASS_TOP = 1.0, 2.35
WINDOWS = ((-5.4, -2.2), (2.0, 4.4))

reset()
c = metals()
wallpaper = material("wallpaper", scan="wallpaper", tile=1.1, mapping="world")
stone = material("lobbyfloor", scan="granite_tile_03", tile=1.8, mapping="world", rough=0.28, coat=0.35)
rug = material("carpet", scan="carpet", tile=1.5, mapping="world", bump=0.8)
trim = material("trim", (0.78, 0.74, 0.67), 0.38)
ceiling = material("ceiling", (0.84, 0.82, 0.78), 0.92)
wood = material("doorwood", scan="doorwood", tile=1.0, mapping="grain", coat=0.25)
panelling = material("panelling", scan="doorwood", tile=1.0, mapping="grain", coat=0.25)
white = material("whiteplastic", (0.82, 0.81, 0.78), 0.4)
marble = material("countertop", (0.78, 0.76, 0.72), 0.12, coat=0.4)
linen = material("linen", scan="linen", tile=0.4)
frame = material("framepaint", (0.12, 0.105, 0.09), 0.4)
glass = material("glass_clear", (0.9, 0.95, 0.95), 0.03, alpha=0.18)
shade = material("lampshade", (0.9, 0.8, 0.62), 0.9, glow=(1.0, 0.74, 0.48), power=4.5)
bulb = material("downlight", (1, 1, 1), 0.5, glow=(1.0, 0.86, 0.7), power=26)
paving = material("paving", scan="asphalt_02", tile=2.0, mapping="world")
night = material("nightsky", (0, 0, 0), 1, glow=(0.012, 0.018, 0.04), power=1)

SKIRTING = [(0, 0), (0.014, 0), (0.014, 0.088), (0.01, 0.098), (0, 0.1)]
CORNICE = [(0, -0.05), (0.012, -0.048), (0.046, -0.012), (0.048, 0), (0, 0)]

span(LEFT, FRONT, -0.05, RIGHT, WALL, 0, stone, bevel=0)
span(LEFT, FRONT, TOP, RIGHT, WALL, TOP + 0.05, ceiling, bevel=0)
STAIRS = 2.6
dynamic = landing(wallpaper, LEFT, STAIRS - 0.46, TOP, c)
span(STAIRS + 0.46, WALL, 0, RIGHT, WALL + 0.1, TOP, wallpaper, bevel=0), span(STAIRS - 0.46, WALL, 2.1, STAIRS + 0.46, WALL + 0.1, TOP, wallpaper, bevel=0)
collider(STAIRS + 0.46, WALL, RIGHT, WALL + 0.3)
hotel = set(bpy.data.objects)
fire_door = fire_exit()
bpy.context.view_layer.update()
for obj in set(bpy.data.objects) - hotel:
    obj.matrix_world = beside(STAIRS) @ obj.matrix_world
dynamic.append(fire_door)
span(STAIRS - 0.2, WALL - 0.035, 2.26, STAIRS + 0.2, WALL, 2.47, material("whiteplastic", (0.82, 0.81, 0.78), 0.4), bevel=0.006)
lettering("STAIRS", (STAIRS, WALL - 0.036, 2.365), (0, -1, 0), 0.085, material("stairsign", (0.02, 0.2, 0.08), 0.5))
for x, start, end in ((LEFT, (LEFT, WALL), (LEFT, FRONT)), (RIGHT, (RIGHT, FRONT), (RIGHT, WALL))):
    span(x, FRONT, 0, x + math.copysign(0.2, x), WALL, TOP, wallpaper, bevel=0)
    collider(x, FRONT, x + math.copysign(0.3, x), WALL)
    moulding(SKIRTING, (*start, 0), (*end, 0), trim), moulding(CORNICE, (*start, TOP), (*end, TOP), trim)
moulding(CORNICE, (RIGHT, WALL, TOP), (LEFT, WALL, TOP), trim)
for a, b in ((RIGHT, STAIRS + 0.535), (STAIRS - 0.535, 0.73), (-0.73, LEFT)):
    moulding(SKIRTING, (a, WALL, 0), (b, WALL, 0), trim)


def glazing(x0, x1, z0, z1, bars):
    """Dark metal frames around night-black glass."""
    y = FRONT - 0.1
    for x in [x0 + (x1 - x0) * k / bars for k in range(bars + 1)]:
        span(x - 0.025, y - 0.03, z0, x + 0.025, y + 0.03, z1, frame, bevel=0.003)
    for z in (z0 + 0.025, z1 - 0.025):
        span(x0 - 0.025, y - 0.03, z - 0.025, x1 + 0.025, y + 0.03, z + 0.025, frame, bevel=0.003)
    quad([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], glass)


def curtain(x0, x1):
    """Pleated linen from the pole to just above the floor."""
    y, folds, rows, columns = FRONT + 0.12, round((x1 - x0) / 0.085), 14, round((x1 - x0) / 0.085) * 10
    points = []
    for r in range(rows + 1):
        down = r / rows
        for k in range(columns + 1):
            t = k / columns
            points.append((x0 + (x1 - x0) * t, y + (0.028 + 0.016 * down) * math.sin(t * folds * math.tau + 0.5 * math.sin(3 * down + t * 5)), 2.62 - 2.6 * down))
    wide = columns + 1
    faces = [(r * wide + k, (r + 1) * wide + k, (r + 1) * wide + k + 1, r * wide + k + 1) for r in range(rows) for k in range(columns)]
    uvs = [(x / 0.4, z / 0.4) for x, _, z in points]
    cloth = mesh_object("curtain", points, faces, uvs, linen)
    cloth.modifiers.new("thick", "SOLIDIFY").thickness = 0.004


edges = [LEFT, WINDOWS[0][0], WINDOWS[0][1], -DOOR_HALF, DOOR_HALF, WINDOWS[1][0], WINDOWS[1][1], RIGHT]
for a, b in zip(edges[::2], edges[1::2]):
    span(a, FRONT - 0.2, 0, b, FRONT, TOP, wallpaper, bevel=0)
    moulding(SKIRTING, (a, FRONT, 0), (b, FRONT, 0), trim)
moulding(CORNICE, (LEFT, FRONT, TOP), (RIGHT, FRONT, TOP), trim)
collider(LEFT, FRONT - 0.3, RIGHT, FRONT)
for a, b in WINDOWS:
    span(a, FRONT - 0.2, 0, b, FRONT, 0.42, wallpaper, bevel=0), span(a, FRONT - 0.2, GLASS_TOP + 0.1, b, FRONT, TOP, wallpaper, bevel=0)
    span(a - 0.03, FRONT - 0.08, 0.42, b + 0.03, FRONT + 0.05, 0.45, trim, bevel=0.005)
    moulding(SKIRTING, (a, FRONT, 0), (b, FRONT, 0), trim)
    glazing(a, b, 0.45, GLASS_TOP + 0.1, 3)
    curtain(a - 0.28, a + 0.3), curtain(b - 0.3, b + 0.28)
    tube([(a - 0.36, FRONT + 0.12, 2.65), (b + 0.36, FRONT + 0.12, 2.65)], 0.014, c["nickel"], smooth_path=False)
    for x in (a - 0.36, b + 0.36):
        sphere(0.026, (x, FRONT + 0.12, 2.65), c["nickel"], segments=20)
    for x in (a - 0.32, b + 0.32):
        span(x - 0.008, FRONT, 2.63, x + 0.008, FRONT + 0.12, 2.645, c["nickel"], bevel=0.002)
span(-DOOR_HALF, FRONT - 0.2, GLASS_TOP + 0.1, DOOR_HALF, FRONT, TOP, wallpaper, bevel=0)
glazing(-DOOR_HALF, DOOR_HALF, 0.0, GLASS_TOP + 0.1, 2)
for x in (-0.09, 0.09):
    tube([(x, FRONT - 0.05, 0.85), (x, FRONT - 0.02, 0.87), (x, FRONT - 0.02, 1.33), (x, FRONT - 0.05, 1.35)], 0.011, c["nickel"], resolution=4)
span(-0.95, FRONT + 0.1, 0, 0.95, FRONT + 1.5, 0.012, material("doormat", (0.045, 0.043, 0.04), 0.95), bevel=0.004)
exit_sign = material("exit_sign", image="exit", glow=(0.2, 1, 0.45), power=1.6)
span(-0.2, FRONT, 2.56, 0.2, FRONT + 0.035, 2.77, white, bevel=0.006)
picture((0, FRONT + 0.0365, 2.665), 0.38, 0.19, (0, 1, 0), exit_sign)

# The desk stands before a panelled wall.
for k in range(6):
    y = 6.4 + k * 0.8
    span(LEFT, y + 0.004, 0.1, LEFT + 0.03, y + 0.796, TOP - 0.06, panelling, bevel=0.004)
halo_sign("RECEPTION", (LEFT + 0.03, 8.8, 2.3), (1, 0, 0), 0.3)
desk_x, desk0, desk1 = -4.3, 7.1, 10.5
span(desk_x - 0.06, desk0, 0.08, desk_x, desk1, 1.06, wood, bevel=0.004)
span(desk_x - 0.05, desk0 + 0.03, 0, desk_x - 0.03, desk1 - 0.03, 0.08, c["steel"], bevel=0)
for y in (desk0, desk1 - 0.06):
    span(desk_x - 0.75, y, 0, desk_x - 0.06, y + 0.06, 1.06, wood, bevel=0.004)
for k in range(1, 5):
    y = desk0 + (desk1 - desk0) * k / 5
    span(desk_x, y - 0.006, 0.08, desk_x + 0.004, y + 0.006, 1.06, c["nickel"], bevel=0.001)
span(desk_x - 0.4, desk0 - 0.04, 1.06, desk_x + 0.05, desk1 + 0.04, 1.1, marble, bevel=0.006)
span(desk_x - 0.75, desk0 + 0.06, 0.72, desk_x - 0.06, desk1 - 0.06, 0.76, wood, bevel=0.004)
collider(desk_x - 0.78, desk0 - 0.04, desk_x + 0.05, desk1 + 0.04)
staff_side(desk_x, desk0, desk1, wood, c["nickel"])
bell = (desk_x - 0.12, 8.8, 1.1)
cylinder(0.045, 0.01, (bell[0], bell[1], 1.105), c["black"])
lathe([(0.04, 0.012), (0.038, 0.026), (0.026, 0.04), (0.008, 0.046), (0.005, 0.05), (0.005, 0.058), (0, 0.059)], bell, c["nickel"], segments=40)
for y in (7.45, 10.15):
    lathe([(0, 0), (0.07, 0), (0.07, 0.012), (0.014, 0.022), (0.011, 0.3), (0, 0.3)], (desk_x - 0.18, y, 1.1), c["nickel"])
    lathe([(0.13, 0.27), (0.095, 0.47), (0.093, 0.47), (0.128, 0.27)], (desk_x - 0.18, y, 1.1), shade)
    light("POINT", (desk_x - 0.18, y, 1.46), 7, (1, 0.78, 0.54), 0.04)
scanned("ceramic_vase_01", (desk_x - 0.17, 9.35, 1.1), scale=0.75)
scanned("wall_clock", (LEFT + 0.03, 6.9, 2.1), (0, 0, 90), 1.1, probe=True)

rug_box = (1.35, 6.2, 4.75, 10.2)
span(rug_box[0], rug_box[1], 0, rug_box[2], rug_box[3], 0.012, rug, bevel=0.004)
FLOOR = 0.012
sofa((4.4, 8.2, FLOOR))
collider(3.92, 7.05, RIGHT, 9.35)
for y, turn in ((6.75, 160), (9.65, 20)):
    scanned("modern_arm_chair_01", (2.3, y, FLOOR), (0, 0, turn))
    collider(1.85, y - 0.45, 2.75, y + 0.45)
span(2.3, 7.65, 0.37, 3.1, 8.75, 0.41, wood, bevel=0.006), span(2.36, 7.71, 0.16, 3.04, 8.69, 0.18, wood, bevel=0.004)
for x in (2.35, 3.05):
    for y in (7.7, 8.7):
        span(x - 0.018, y - 0.018, FLOOR, x + 0.018, y + 0.018, 0.37, c["black"], bevel=0.003)
collider(2.3, 7.65, 3.1, 8.75)
scanned("potted_plant_04", (2.7, 8.4, 0.41), probe=True)
lathe([(0, 0), (0.15, 0), (0.15, 0.015), (0.016, 0.03), (0.012, 1.5), (0, 1.5)], (4.65, 6.45, 0), c["nickel"])
lathe([(0.2, 1.4), (0.16, 1.68), (0.158, 1.68), (0.198, 1.4)], (4.65, 6.45, 0), shade)
light("POINT", (4.65, 6.45, 1.56), 14, (1, 0.78, 0.54), 0.05)
collider(4.45, 6.25, 4.85, 6.65)
lathe([(0, 0), (0.135, 0), (0.15, 0.012), (0.185, 0.35), (0.182, 0.36), (0.168, 0.36), (0.165, 0.31), (0, 0.31)], (4.35, 10.75, 0), material("planter", (0.62, 0.6, 0.56), 0.55), segments=64)
cylinder(0.1645, 0.02, (4.35, 10.75, 0.312), material("pottingsoil", (0.035, 0.022, 0.014), 0.95), segments=48, bevel=0)
scanned("pachira_aquatica_01", (4.35, 10.75, 0.315), scale=0.9, probe=True, only=("bark_b", "leaves_b"))
collider(4.05, 10.45, 4.65, 11.05)
scanned("potted_plant_02", (-1.35, 13.5, 0), scale=1.05, probe=True)
collider(-1.65, 13.2, -1.05, 13.8)

for index, y in enumerate((7.4, 9.0)):
    for a, b, s, t in ((-0.38, -0.52, 0.38, -0.49), (-0.38, 0.49, 0.38, 0.52), (-0.38, -0.52, -0.35, 0.52), (0.35, -0.52, 0.38, 0.52)):
        span(RIGHT, y + a, 1.75 + b, RIGHT - 0.026, y + s, 1.75 + t, wood, bevel=0.004)
    picture((RIGHT - 0.008, y, 1.75), 0.73, 1.01, (-1, 0, 0), material("matboard", (0.8, 0.77, 0.7), 0.9))
    picture((RIGHT - 0.01, y, 1.75), 0.58, 0.82, (-1, 0, 0), material(f"art{index}", image=f"art{index}", rough=0.55))


def luggage_cart(x, y):
    """A bellhop's trolley: carpeted deck, four wheels and a bright steel hoop at each end."""
    half, long = 0.29, 0.52
    span(x - half, y - long, 0.2, x + half, y + long, 0.225, wood, bevel=0.004)
    span(x - half + 0.02, y - long + 0.02, 0.225, x + half - 0.02, y + long - 0.02, 0.235, rug, bevel=0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylinder(0.075, 0.03, (x + sx * (half - 0.06), y + sy * (long - 0.1), 0.075), c["black"], rot=(0, 90, 0), bevel=0.008)
            span(x + sx * (half - 0.06) - 0.022, y + sy * (long - 0.1) - 0.02, 0.075, x + sx * (half - 0.06) - 0.017, y + sy * (long - 0.1) + 0.02, 0.2, c["steel"], bevel=0.001)
            span(x + sx * (half - 0.06) + 0.017, y + sy * (long - 0.1) - 0.02, 0.075, x + sx * (half - 0.06) + 0.022, y + sy * (long - 0.1) + 0.02, 0.2, c["steel"], bevel=0.001)
        arch = [(x + sx * (half - 0.03), y + long * 0.92 * math.cos(math.radians(a)), 1.35 + 0.42 * math.sin(math.radians(a))) for a in range(0, 181, 12)]
        tube([(arch[0][0], arch[0][1], 0.225), *arch, (arch[-1][0], arch[-1][1], 0.225)], 0.014, c["nickel"], smooth_path=False, resolution=5)
    tube([(x - half + 0.03, y, 1.77), (x + half - 0.03, y, 1.77)], 0.014, c["nickel"], smooth_path=False)
    collider(x - half, y - long, x + half, y + long)


luggage_cart(-3.0, 12.9)
roller((-3.0, 12.56, 0.235), 3, 0.44, 0.68, 0.27, (0.035, 0.06, 0.1), "suitcaseblue")
roller((-2.99, 12.87, 0.235), -4, 0.37, 0.52, 0.22, (0.33, 0.035, 0.03), "suitcasered")
holdall((-3.0, 13.18, 0.235), 2)

for x in (-5.2, -2.6, 0, 2.6):
    for y in (4.4, 6.8, 9.2, 11.6):
        lathe([(0.075, 0), (0.075, -0.006), (0.058, -0.006), (0.05, 0.02), (0.046, 0.05)], (x, y, TOP), trim, segments=40)
        cylinder(0.046, 0.004, (x, y, TOP - 0.001), bulb, bevel=0)
        light("SPOT", (x, y, TOP - 0.012), 230, (1, 0.88, 0.74), 0.05, spot=140, blend=1.0)
light("SPOT", (0, 13.1, TOP - 0.012), 200, (1, 0.88, 0.74), 0.05, spot=130, blend=1.0)
cylinder(0.046, 0.004, (0, 13.1, TOP - 0.001), bulb, bevel=0)

# Outside the doors.
span(-14, -9, -0.06, 14, FRONT - 0.2, -0.01, paving, bevel=0)
quad([(14, -9, -0.1), (-14, -9, -0.1), (-14, -9, 9), (14, -9, 9)], night)
for x in (-14, 14):
    corners = [(x, -9, -0.1), (x, FRONT - 0.2, -0.1), (x, FRONT - 0.2, 9), (x, -9, 9)]
    quad(corners if x < 0 else corners[::-1], night)
span(-2.2, -0.4, 2.75, 2.2, FRONT - 0.2, 2.95, white, bevel=0.01)
for x in (-1.3, 1.3):
    cylinder(0.06, 2.76, (x, -0.1, 1.37), c["steel"], bevel=0)
    cylinder(0.05, 0.004, (x * 0.6, 1.2, 2.748), bulb, bevel=0)
    light("SPOT", (x * 0.6, 1.2, 2.73), 160, (1, 0.86, 0.7), 0.05, spot=130, blend=1.0)
for x in (-1.75, 1.75):
    span(x - 0.27, 1.9, -0.01, x + 0.27, 2.44, 0.5, frame, bevel=0.01)
    span(x - 0.24, 1.93, 0.44, x + 0.24, 2.41, 0.47, material("soil", (0.03, 0.022, 0.016), 1), bevel=0)
    scanned("shrub_02", (x, 2.17, 0.45), scale=0.6, probe=True)

box((2.4, 0.02, 3), (0, WALL + 0.2, 1.5), c["shaft"], bevel=0)["proxy"] = True
finish(
    "lobby",
    dynamic,
    resolution=3072,
    samples=320,
    detail=[("panelling", 1.8)],
    views=[((-4.0, 8.0, 1.64), (-6.4, 8.8, 2.3)), ((-1.2, 8.2, 1.64), (-6.4, 8.8, 1.7)), ((-1.5, 13.4, 1.5), (-3.0, 12.87, 0.55)), ((3.0, 11.2, 1.5), (4.4, 10.6, 0.4)), ((1.6, 10.6, 1.6), (2.2, 14, 1.3)), ((-1.7, 11.6, 1.5), (-3.0, 12.9, 0.7)), ((0, 13.4, 1.64), (-0.6, 3, 1.1)), ((0.2, 5.5, 1.64), (-5.5, 9.4, 1.0)), ((-1.8, 5.2, 1.64), (4.4, 9.4, 0.8)), ((-2.0, 6.5, 1.64), (0, 14, 1.2))],
)
