"""Furniture and luggage for the lobby."""

from kit import *
from kit import _curve_to_object


def sofa(at, length=2.25):
    """A plain upholstered three-seater against the wall on +x, facing -x."""
    at = Vector(at)
    cloth = material("sofaweave", scan="greywool", tile=0.5, bump=1.2)
    leg, half, deep = material("sofaleg", (0.05, 0.035, 0.025), 0.4), length / 2, 0.9
    spot = lambda x, y, z: at + Vector((x, y, z))
    for x in (-deep / 2 + 0.08, deep / 2 - 0.08):
        for y in (-half + 0.1, half - 0.1):
            cylinder(0.016, 0.13, spot(x, y, 0.065), leg, top=0.024, segments=20, bevel=0)
    cushion((deep, length, 0.2), spot(0, 0, 0.225), cloth, puff=0.06, wrinkle=0.002, resolution=30, seed=1)
    for side in (-1, 1):
        cushion((deep, 0.17, 0.46), spot(0, side * (half - 0.085), 0.4), cloth, puff=0.14, wrinkle=0.003, resolution=26, seed=3 + side)
    cushion((0.2, length - 0.3, 0.62), spot(deep / 2 - 0.1, 0, 0.51), cloth, puff=0.12, wrinkle=0.003, resolution=30, seed=5)
    inner = length - 0.35
    for k in range(3):
        y = -inner / 2 + inner * (k + 0.5) / 3
        cushion((deep - 0.22, inner / 3 - 0.008, 0.17), spot(-0.1, y, 0.395), cloth, puff=0.22, wrinkle=0.005, resolution=26, seed=10 + k)
        cushion((0.2, inner / 3 - 0.02, 0.46), spot(0.2, y, 0.68), cloth, rot=(0, 13, 0), puff=0.34, wrinkle=0.008, resolution=26, seed=20 + k)
    for y, tone, turn, name in ((-0.72, (0.09, 0.2, 0.28), 9, "pillowteal"), (0.74, (0.5, 0.26, 0.07), -11, "pillowochre")):
        cushion((0.13, 0.42, 0.42), spot(0.03, y, 0.69), material(name, tone, 0.88), rot=(0, 19, turn), puff=0.62, wrinkle=0.01, seed=round(y * 50) + 60)


def halo_sign(text, at, facing, size):
    """Solid satin brass letters standing off the wall, with light spilling out from behind each one."""
    brass, light_ = material("signbrass", (0.72, 0.53, 0.3), 0.3, 0.85), material("signhalo", (1, 0.86, 0.66), 0.5, glow=(1.0, 0.76, 0.48), power=9)
    out, up = Vector(facing), Vector((0, 0, 1))
    frame = Matrix((up.cross(out), up, out)).transposed().to_4x4()
    for name, mat, off, deep, swell, edge in (("signletters", brass, 0.044, 0.012, 0.0, 0.0018), ("signglow", light_, 0.027, 0.003, -0.004, 0.0)):
        curve = bpy.data.curves.new(name, "FONT")
        curve.body, curve.size, curve.align_x, curve.align_y, curve.space_character = text, size, "CENTER", "CENTER", 1.32
        curve.extrude, curve.offset, curve.bevel_depth, curve.bevel_resolution = deep, swell, edge, 2
        curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Futura.ttc", check_existing=True)
        frame.translation = Vector(at) + out * off
        _curve_to_object(curve, frame.copy(), mat, name, 30)


def roller(at, turn, wide, tall, deep, colour, name):
    """A hard-shelled suitcase standing on its four wheels with its handle pushed in."""
    shell, black, metal = material(name, colour, 0.34, coat=0.35), material("blackplastic", (0.02, 0.02, 0.022), 0.35), material("nickel", (0.62, 0.6, 0.57), 0.27, 1)
    base = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    upright = base @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0.055 + tall / 2), (0, 0, 0, 1)))
    for side in (-1, 1):
        plate(rounded(wide, tall, 0.055, 8), deep / 2 - 0.004, upright @ Matrix.Translation((0, 0, side * (deep / 4 + 0.002))), shell, bevel=0.022)
    plate(rounded(wide - 0.008, tall - 0.008, 0.052, 8), 0.012, upright, black, bevel=0.002)
    local = lambda x, y, z: base @ Vector((x, y, z))
    count = 7
    for face in (-1, 1):
        for k in range(count):
            x = (k - (count - 1) / 2) * (wide - 0.13) / (count - 1)
            tube([local(x, face * deep / 2, 0.055 + 0.075), local(x, face * deep / 2, 0.055 + tall - 0.075)], 0.0055, shell, smooth_path=False, resolution=3)
    for x in (-wide / 2 + 0.055, wide / 2 - 0.055):
        for y in (-deep / 2 + 0.045, deep / 2 - 0.045):
            wheel = local(x, y, 0.024)
            cylinder(0.024, 0.02, wheel, black, rot=(90, 0, turn), segments=24)
            box((0.032, 0.03, 0.03), local(x, y, 0.046), black, rot=(0, 0, turn), bevel=0.006)
    top = 0.055 + tall
    for x in (-0.07, 0.07):
        tube([local(x, deep / 2 - 0.05, top - 0.01), local(x, deep / 2 - 0.05, top + 0.018)], 0.007, metal, smooth_path=False, resolution=3)
    box((0.18, 0.026, 0.02), local(0, deep / 2 - 0.05, top + 0.022), black, rot=(0, 0, turn), bevel=0.007)
    tube([local(-0.075, -0.01, top), local(-0.06, -0.01, top + 0.026), local(0.06, -0.01, top + 0.026), local(0.075, -0.01, top)], 0.008, black, resolution=4)


def holdall(at, turn):
    """A soft weekend bag."""
    at, canvas = Vector(at), material("holdall", (0.035, 0.05, 0.085), 0.85)
    strap = material("bagstrap", (0.16, 0.075, 0.03), 0.6)
    way = Matrix.Rotation(math.radians(turn), 4, "Z")
    cushion((0.48, 0.24, 0.25), at + Vector((0, 0, 0.125)), canvas, rot=(0, 0, turn), puff=0.4, wrinkle=0.012, resolution=30, seed=44)
    for face in (-1, 1):
        points = [(-0.1, face * 0.128, 0.05), (-0.1, face * 0.13, 0.18), (-0.08, face * 0.06, 0.3), (0, face * 0.03, 0.335), (0.08, face * 0.06, 0.3), (0.1, face * 0.13, 0.18), (0.1, face * 0.128, 0.05)]
        tube([at + way @ Vector(p) for p in points], 0.009, strap, resolution=4)
