"""What every floor shares of the elevator: its doorway, its sliding doors and the button that calls it. It stands past y = 14."""

from corridor_door import join_leaf
from kit import *

WALL, HALF, HEAD = 14.0, 0.6, 2.18
LANDING, CAR = 14.13, 14.2


def metals():
    return {
        "steel": material("steel", (0.55, 0.55, 0.55), 0.33, 1),
        "brushed": material("brushed", (0.66, 0.62, 0.56), 0.36, 1),
        "nickel": material("nickel", (0.62, 0.6, 0.57), 0.27, 1),
        "black": material("blackplastic", (0.02, 0.02, 0.022), 0.35),
        "shaft": material("shadowgap", (0.01, 0.01, 0.01), 0.9),
    }


def sliding_pair(y, names, c, thick=0.03):
    """Two steel leaves that meet at x = 0 and slide apart behind the wall."""
    leaves = []
    for side, name in zip((-1, 1), names):
        parts = [span(side * 0.0015, y, 0.008, side * (HALF + 0.03), y + thick, HEAD + 0.03, c["brushed"], bevel=0.002)]
        leaves.append(join_leaf(parts, name, (0, y, 0)))
    return leaves


def button(at, facing, ring, c, size=0.018):
    """A steel button in a ring of light; `ring` names the light so that it can be lit on its own."""
    at, facing = Vector(at), Vector(facing)
    turn = facing.to_track_quat("Z", "Y")
    for obj in (
        lathe([(0, 0), (size, 0), (size, 0.006), (size * 0.8, 0.0085), (0, 0.007)], (0, 0, 0), c["nickel"], segments=36, name="button"),
        torus(size + 0.003, 0.002, (0, 0, 0.003), material(ring, (0.02, 0.02, 0.02), 0.4, glow=(1, 0.55, 0.2), power=5), sides=6, segments=36),
    ):
        obj.matrix_world = Matrix.LocRotScale(at, turn, Vector((1, 1, 1))) @ obj.matrix_world


def lettering(text, at, facing, size, mat, name="lettering", align="CENTER"):
    """Raised letters on a wall that `facing` points out of."""
    from kit import _curve_to_object

    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y, curve.extrude = text, size, align, "CENTER", 0.0008 if size < 0.1 else 0.008
    curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Arial.ttf", check_existing=True)
    out, up = Vector(facing), Vector((0, 0, 1))
    right = up.cross(out)
    frame = Matrix((right, up, out)).transposed().to_4x4()
    frame.translation = Vector(at)
    return _curve_to_object(curve, frame, mat, name, None)


def landing(wall, left, right, top, c):
    """The wall at the end of a floor with the elevator in it."""
    for a, b in ((left, -HALF), (HALF, right)):
        span(a, WALL, 0, b, WALL + 0.1, top, wall, bevel=0)
        collider(a, WALL, b, WALL + 0.3)
    span(-HALF, WALL, HEAD, HALF, WALL + 0.1, top, wall, bevel=0)
    for side in (-1, 1):
        span(side * 0.6, WALL - 0.05, 0, side * 0.72, WALL, HEAD, c["steel"], bevel=0.006)
        span(side * 0.594, WALL - 0.045, 0, side * 0.612, WALL + 0.1, HEAD - 0.006, c["steel"], bevel=0.003)
    span(-0.72, WALL - 0.05, HEAD, 0.72, WALL, HEAD + 0.12, c["steel"], bevel=0.006), span(-0.6, WALL - 0.045, HEAD - 0.006, 0.6, WALL + 0.1, HEAD + 0.01, c["steel"], bevel=0.003)
    span(-0.6, WALL - 0.03, -0.02, 0.6, CAR - 0.012, 0.005, c["steel"], bevel=0.002)
    for a, b, s, t in ((-1.3, -0.62, 0, HEAD), (0.62, 1.3, 0, HEAD)):
        span(a, LANDING + 0.034, s, b, LANDING + 0.04, t, c["shaft"], bevel=0)
    box((0.09, 0.012, 0.2), (0.88, WALL - 0.006, 1.08), c["steel"], bevel=0.004)
    button((0.88, WALL - 0.011, 1.12), (0, -1, 0), "ring_up", c), button((0.88, WALL - 0.011, 1.04), (0, -1, 0), "ring_down", c)
    box((0.26, 0.012, 0.1), (0, WALL - 0.006, 2.42), c["black"], bevel=0.004)
    return sliding_pair(WALL + 0.1, ("lift_left", "lift_right"), c)
