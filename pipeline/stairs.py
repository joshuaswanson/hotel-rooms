"""The fire stairs: bare concrete from the lobby to the second floor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from elevator import lettering, metals
from kit import *
from stairwell import *

reset()
c = metals()
wall = material("stairwall", scan="paintedwall", tile=1.6, mapping="world")
concrete = material("concrete", scan="concrete", tile=1.6, mapping="world")
grip = material("griptape", (0.025, 0.025, 0.027), 0.95)
rail = material("stairrail", (0.05, 0.065, 0.08), 0.4)
stencil = material("stencil", (0.05, 0.075, 0.1), 0.6)
pale = material("whiteplastic", (0.82, 0.81, 0.78), 0.4)
tube_ = material("striplight", (1, 1, 1), 0.5, glow=(0.93, 0.97, 1.0), power=14)
red = material("sprinkler", (0.42, 0.02, 0.015), 0.35, coat=0.3)
FLOORS = 3
TOP = (FLOORS - 1) * STOREY + 2.95

for side in (-1, 1):
    span(side * SIDE, FAR - 0.15, -0.1, side * (SIDE + 0.15), NEAR + 0.08, TOP, wall, bevel=0)
    for storey in range(FLOORS):
        z = storey * STOREY
        span(side * SIDE, NEAR, z, side * (HALF + 0.03), NEAR + 0.08, z + 2.13, wall, bevel=0)
span(-SIDE, FAR - 0.15, -0.1, SIDE, FAR, TOP, wall, bevel=0)
span(-SIDE - 0.15, FAR - 0.15, TOP, SIDE + 0.15, NEAR + 0.08, TOP + 0.1, wall, bevel=0)
for storey in range(FLOORS):
    z = storey * STOREY
    span(-SIDE, NEAR, z + 2.13, SIDE, NEAR + 0.08, min(z + STOREY, TOP), wall, bevel=0)
    span(-SIDE, EDGE, z - 0.2, SIDE, NEAR + 0.08, z, concrete, bevel=0.004)
    if storey < FLOORS - 1:
        span(-SIDE, FAR, z + STOREY / 2 - 0.2, SIDE, TURN, z + STOREY / 2, concrete, bevel=0.004)


def flight(x0, x1, start, way, z):
    """Nine risers from `start`, climbing towards `way` along y."""
    steps = [(start, z - 0.2)] if z > 0.1 else [(start, z)]
    steps.append((start, z))
    for k in range(1, STEPS):
        steps += [(start + way * RUN * (k - 1), z + RISE * k), (start + way * RUN * k, z + RISE * k)]
    steps.append((start + way * RUN * (STEPS - 1), z + RISE * STEPS - 0.2))
    if steps[0] == steps[1]:
        steps = steps[1:]
    across = Matrix(((0, 0, 1, (x0 + x1) / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    plate(steps, x1 - x0, across, concrete, bevel=0, name="flight")
    for k in range(1, STEPS + 1):
        y, top = start + way * RUN * (k - 1), z + RISE * k
        span(x0 + 0.05, y + way * 0.012, top, x1 - 0.05, y + way * 0.05, top + 0.0025, grip, bevel=0)


def handrail(x, start, way, z, spine):
    rise = RISE * STEPS
    a, b = Vector((x, start, z + 0.95)), Vector((x, start + way * RUN * (STEPS - 1), z + rise + 0.95 - RISE))
    tube([a - Vector((0, way * 0.12, 0)), a, b, b + Vector((0, way * 0.12, RISE * 0.4))], 0.021, rail, smooth_path=False, resolution=5)
    if spine:
        low = Vector((0, 0, -0.78))
        tube([a + low, b + low], 0.011, rail, smooth_path=False, resolution=3)
        for k in range(1, 17):
            foot = (a + low).lerp(b + low, k / 17)
            tube([foot, foot - low], 0.0065, rail, smooth_path=False, resolution=2)
    else:
        out = math.copysign(0.055, x)
        for t in (0.08, 0.5, 0.92):
            p = a.lerp(b, t)
            tube([p, p - Vector((0, 0, 0.05)), p + Vector((out, 0, -0.06))], 0.008, rail, resolution=3)


for storey in range(FLOORS - 1):
    z = storey * STOREY
    flight(SPINE, SIDE, EDGE, -1, z), flight(-SIDE, -SPINE, TURN, 1, z + STOREY / 2)
    for x, spine in ((SPINE + 0.03, True), (SIDE - 0.055, False)):
        handrail(x, EDGE, -1, z, spine)
        handrail(-x, TURN, 1, z + STOREY / 2, spine)
span(-SIDE, EDGE - 0.1, 0, -SPINE, EDGE, STOREY - 0.2, wall, bevel=0)
under = Matrix(((0, 0, 1, -SPINE - 0.04), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
plate([(EDGE - 0.02, 0), (EDGE - 0.02, STOREY - 0.25), (TURN, STOREY / 2 - 0.15), (TURN, 0)][::-1], 0.08, under, wall, bevel=0, name="understair")
top = (FLOORS - 1) * STOREY
for z in (top + 0.95, top + 0.17):
    tube([(SPINE + 0.02, EDGE + 0.05, z), (SIDE, EDGE + 0.05, z)], 0.021 if z > top + 0.5 else 0.011, rail, smooth_path=False, resolution=4)
for k in range(10):
    x = SPINE + 0.03 + (SIDE - SPINE - 0.06) * k / 9
    tube([(x, EDGE + 0.05, top if k == 0 else top + 0.17), (x, EDGE + 0.05, top + 0.95)], 0.02 if k == 0 else 0.0065, rail, smooth_path=False, resolution=3)


def strip(at, along):
    """A bare batten light."""
    at = Vector(at)
    long, thin = (0.6, 0.05) if along == "x" else (0.05, 0.6)
    span(at.x - long, at.y - thin, at.z - 0.035, at.x + long, at.y + thin, at.z, pale, bevel=0.006)
    span(at.x - long * 0.96, at.y - thin * 0.62, at.z - 0.06, at.x + long * 0.96, at.y + thin * 0.62, at.z - 0.035, tube_, bevel=0.01)
    light("AREA", at - Vector((0, 0, 0.075)), 48, (0.93, 0.97, 1.0), long * 1.9, size_y=thin * 1.6)


for storey in range(FLOORS):
    z = storey * STOREY
    strip((0, -15.05, z + (STOREY - 0.2 if storey < FLOORS - 1 else 2.95)), "x")
    strip((0, (TURN + FAR) / 2, z + STOREY * 1.5 - 0.2 if storey < FLOORS - 2 else TOP), "x") if storey < FLOORS - 1 else None
    for side in (-1, 1):
        span(side * HALF, NEAR - 0.015, z, side * (HALF + 0.07), DOOR_AT - 0.1, z + 2.1, paint(), bevel=0.003)
    span(-HALF - 0.07, NEAR - 0.015, z + 2.1, HALF + 0.07, DOOR_AT - 0.1, z + 2.17, paint(), bevel=0.003), span(-HALF, NEAR, z - 0.03, HALF, DOOR_AT - 0.1, z + 0.005, c["steel"], bevel=0.002)
    lettering("G12"[storey], (0.87, NEAR - 0.001, z + 1.5), (0, -1, 0), 0.52, stencil)
    exit_ = material("exit_sign", image="exit", glow=(0.2, 1, 0.45), power=1.6)
    if storey == 0:
        span(-0.2, NEAR - 0.035, z + 2.24, 0.2, NEAR, z + 2.45, pale, bevel=0.006)
        picture((0, NEAR - 0.0365, z + 2.345), 0.38, 0.19, (0, -1, 0), exit_)
for x, r in ((-1.16, 0.045),):
    cylinder(r, TOP, (x, FAR + 0.09, TOP / 2), red, bevel=0)
    for z in (0.9, 2.6, 4.2, 5.9, 7.5, 9.1):
        torus(r + 0.004, 0.007, (x, FAR + 0.09, z), c["steel"], sides=6, segments=24)
        span(x - 0.012, FAR, z - 0.012, x + 0.012, FAR + 0.05, z + 0.012, c["steel"], bevel=0.002)


def back_of_door(storey):
    z, y = storey * STOREY, DOOR_AT - 0.1
    parts = [span(-HALF + 0.005, y, z + 0.01, HALF - 0.005, y + 0.026, z + 2.095, paint(), bevel=0.003)]
    parts.append(span(-0.38, y - 0.003, z + 0.03, 0.38, y, z + 0.27, c["steel"], bevel=0.001))
    parts.append(span(0.33, y - 0.004, z + 0.92, 0.41, y, z + 1.16, c["steel"], bevel=0.002))
    parts.append(tube([(0.37, y, z + 1.03), (0.37, y - 0.055, z + 1.03), (0.34, y - 0.06, z + 1.03), (0.25, y - 0.06, z + 1.03)], 0.0095, c["nickel"], resolution=4))
    parts.append(span(-0.12, y - 0.004, z + 1.3, 0.12, y, z + 1.85, material("wiredglass", (0.03, 0.035, 0.04), 0.1), bevel=0.001))
    parts.append(span(-0.36, y - 0.05, z + 1.96, -0.12, y, z + 2.02, c["steel"], bevel=0.006))
    return join_leaf(parts, f"door_stair_{storey}", (*HINGE, z))


leaves = [back_of_door(storey) for storey in range(FLOORS)]
for storey in range(FLOORS):
    box((1.2, 0.02, 2.3), (0, DOOR_AT - 0.03, storey * STOREY + 1.1), c["shaft"], bevel=0)["proxy"] = True
finish(
    "stairs",
    leaves,
    resolution=3072,
    samples=256,
    detail=(("griptape|stairrail", 0.4),),
    views=[((0.6, -15.3, 8.1), (-0.4, -19, 6.1)), ((0.5, -18.8, 6.6), (-0.3, -14.4, 7.7)), ((0.6, -14.6, 1.64), (0.3, -19, 1.9)), ((0.5, -19.0, 3.3), (-0.6, -15, 3.9)), ((-0.6, -15.7, 4.94), (0.4, -14.2, 4.7)), ((0.7, -17.2, 2.2), (0.2, -14.2, 1.2))],
)
