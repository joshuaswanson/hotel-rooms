"""Submerged captain's suite. Doorway at the origin, great window at +X, barrel vault above."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from corridor_door import join_leaf
from kit import *

DEPTH, HALF, SPRING, CROWN = 8.0, 3.6, 2.05, 3.55
RIBS = (0.12, 2.1, 3.98, 6.0, 7.86)
WINDOW_Z, WINDOW_R = 1.69, 1.36
SKY_U, SKY_A, SKY_B = 5.02, 0.78, 1.15
PORTS = (1.12, 3.08, 6.93)

reset()
iron = material("tealiron", scan="tealiron", tile=1.5, mapping="world", bump=0.7)
ironplain = material("tealpaint", (0.022, 0.085, 0.1), 0.36, coat=0.2)
brass = material("brass", (0.83, 0.56, 0.23), 0.24, 1)
oldbrass = material("oldbrass", (0.5, 0.33, 0.14), 0.38, 1)
copper = material("copper", (0.78, 0.36, 0.2), 0.3, 1)
mahogany = material("mahogany", scan="mahogany", tile=1.0, mapping="grain", coat=0.35)
parquet = material("parquet", scan="herringbone_parquet", tile=1.7, mapping="world", coat=0.3, bump=0.7)
velvet = material("seavelvet", scan="seavelvet", tile=0.5)
linen = material("linen", scan="linen", tile=0.4)
leather = material("leather", scan="brown_leather", tile=0.6)
rope = material("rope", (0.42, 0.31, 0.18), 0.9, scan="hessian_230", tile=0.12)
black = material("blackiron", (0.02, 0.022, 0.024), 0.45, 0.6)
flame = material("oil_flame", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.16), power=16)
opal = material("opal_glass", (0.95, 0.88, 0.75), 0.3, glow=(1.0, 0.6, 0.28), power=6)
glass = material("glass_hull", (0.75, 0.95, 0.95), 0.02, alpha=0.05)
clear = material("glass_clear", (0.9, 1.0, 0.97), 0.02, alpha=0.1)
rug = material("rug", scan="rug", rough=0.95)


def arch(v):
    """Vault height above the floor at lateral offset v."""
    ratio = max(-1, min(1, v / HALF))
    return SPRING + (CROWN - SPRING) * math.sqrt(1 - ratio * ratio)


def vault(inset=0.0, steps=40):
    points = [(HALF - inset, 0)]
    for k in range(steps + 1):
        t = math.pi * k / steps
        points.append(((HALF - inset) * math.cos(t), SPRING + (CROWN - SPRING - inset) * math.sin(t)))
    return points + [(-HALF + inset, 0)]


def hoop(outer, inner):
    return vault(outer) + vault(inner)[::-1]


def across(u):
    return Matrix.Translation((u, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def on_wall(side, u, z):
    """Local X along the hull, Y up, Z into the room."""
    return Matrix.Translation((u, side * HALF, z)) @ Matrix(((side, 0, 0, 0), (0, 0, -side, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


# Shell ------------------------------------------------------------------------
span(0, -HALF, -0.06, DEPTH, HALF, 0, parquet, bevel=0)
collider(0, HALF - 0.12, DEPTH, HALF + 0.4), collider(0, -HALF - 0.4, DEPTH, -HALF + 0.12)
collider(-0.05, -HALF, 0.2, -0.49), collider(-0.05, 0.49, 0.2, HALF), collider(DEPTH - 0.22, -HALF, DEPTH + 0.3, HALF)

for side in (-1, 1):
    holes = [circle(0.36, 48, centre=(side * u, 1.52)) for u in PORTS]
    ends = sorted((0, side * DEPTH))
    base = Matrix.Translation((0, side * HALF, 0)) @ on_wall(side, 0, 0).to_3x3().to_4x4()
    plate([(ends[0], 0), (ends[1], 0), (ends[1], SPRING), (ends[0], SPRING)], 0.05, base @ Matrix.Translation((0, 0, -0.025)), iron, holes=holes, bevel=0)


def vault_skin():
    """The curved ceiling with an oval cut for the skylight."""
    bm = bmesh.new()
    columns, rows = 128, 84
    grid = {}
    for i in range(columns + 1):
        for j in range(rows + 1):
            u, t = DEPTH * i / columns, math.pi * j / rows
            grid[i, j] = bm.verts.new((u, HALF * math.cos(t), SPRING + (CROWN - SPRING) * math.sin(t)))
    inside = lambda vert: ((vert.co.x - SKY_U) / (SKY_A + 0.02)) ** 2 + (vert.co.y / (SKY_B + 0.02)) ** 2 < 1
    for i in range(columns):
        for j in range(rows):
            corners = [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]]
            if not any(inside(c) for c in corners):
                bm.faces.new(corners)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    mesh = bpy.data.meshes.new("vault")
    bm.to_mesh(mesh)
    bm.free()
    return _link_mesh(mesh)


def _link_mesh(mesh):
    from kit import _link

    return _link("vault", mesh, Matrix(), iron, 60)


vault_skin()


def oval(scale, lift=0.0, count=72):
    points = []
    for k in range(count):
        t = k / count * math.tau
        u, v = SKY_U + SKY_A * scale * math.cos(t), SKY_B * scale * math.sin(t)
        points.append((u, v, arch(v) + lift))
    return points


tube(oval(1.05, -0.02), 0.075, brass, closed=True, smooth_path=False)
tube(oval(0.94, 0.03), 0.03, oldbrass, closed=True, smooth_path=False)
studs([p for p in oval(1.05, -0.095, 28)], (0, 0, -1), 0.02, oldbrass)
for v in (-0.42, 0.42):
    half = SKY_A * math.sqrt(1 - (v / SKY_B) ** 2)
    span(SKY_U - half, v - 0.02, arch(v) - 0.02, SKY_U + half, v + 0.02, arch(v) + 0.05, brass, bevel=0.008)
sky_glass = oval(1.0, 0.05, 40)
mesh = bpy.data.meshes.new("skylight")
mesh.from_pydata(sky_glass, [], [tuple(range(40))])
mesh.uv_layers.new(name="UVMap")
from kit import _link

_link("skylight", mesh, Matrix(), glass, None, keep_uv=True)

# End walls ---------------------------------------------------------------------------
silhouette = vault(-0.02)
chop(plate(silhouette, 0.06, across(DEPTH + 0.03), iron, holes=[circle(WINDOW_R, 96, centre=(0, WINDOW_Z))], bevel=0), (DEPTH, 0, WINDOW_Z), (1, 0, 0), 2)
door_side = [(0.49, 0)] + silhouette + [(-0.49, 0), (-0.49, 2.13), (0.49, 2.13)]
plate(door_side, 0.05, across(0.025), iron, bevel=0)

# Great window --------------------------------------------------------------------------
facing = (0, -90, 0)
centre = (DEPTH, 0, WINDOW_Z)
chop(lathe([(WINDOW_R - 0.03, -0.1), (WINDOW_R - 0.05, 0.03), (WINDOW_R - 0.02, 0.09), (WINDOW_R + 0.03, 0.13), (WINDOW_R + 0.1, 0.13), (WINDOW_R + 0.13, 0.1), (WINDOW_R + 0.135, 0.06), (WINDOW_R + 0.25, 0.05), (WINDOW_R + 0.27, 0.03), (WINDOW_R + 0.27, 0)], centre, brass, rot=facing, segments=128), centre, (1, 0, 0), 5)
chop(torus(WINDOW_R - 0.045, 0.018, (DEPTH - 0.02, 0, WINDOW_Z), material("rubber", (0.015, 0.016, 0.018), 0.7), rot=facing, segments=128), centre, (1, 0, 0), 5)
bolt_ring = [(DEPTH - 0.05, (WINDOW_R + 0.195) * math.cos(k / 36 * math.tau), WINDOW_Z + (WINDOW_R + 0.195) * math.sin(k / 36 * math.tau)) for k in range(36)]
for point in bolt_ring:
    cylinder(0.026, 0.02, (point[0] - 0.008, point[1], point[2]), oldbrass, rot=facing, segments=6, bevel=0.003)
    cylinder(0.014, 0.022, (point[0] - 0.02, point[1], point[2]), brass, rot=facing, segments=12, bevel=0.003)
for angle in (45, 135, 225, 315):
    t = math.radians(angle)
    v, z = (WINDOW_R + 0.06) * math.cos(t), WINDOW_Z + (WINDOW_R + 0.06) * math.sin(t)
    lug = box((0.1, 0.3, 0.12), (DEPTH - 0.13, v, z), oldbrass, rot=(angle, 0, 0), bevel=0.02, segments=3)
    knob = cylinder(0.05, 0.05, (DEPTH - 0.2, v, z), brass, rot=facing, segments=24, bevel=0.012)
pane = [(DEPTH + 0.05, WINDOW_R * math.cos(k / 64 * math.tau), WINDOW_Z + WINDOW_R * math.sin(k / 64 * math.tau)) for k in range(64)]
mesh = bpy.data.meshes.new("pane")
mesh.from_pydata(pane, [], [tuple(range(64))[::-1]])
mesh.uv_layers.new(name="UVMap")
_link("pane", mesh, Matrix(), glass, None, keep_uv=True)

# Portholes -------------------------------------------------------------------------------
for side in (-1, 1):
    for u in PORTS:
        rot = (90 if side > 0 else -90, 0, 0)
        at = (u, side * HALF, 1.52)
        lathe([(0.345, -0.09), (0.33, 0.02), (0.35, 0.055), (0.385, 0.07), (0.42, 0.055), (0.425, 0.03), (0.49, 0.026), (0.5, 0.0)], at, brass, rot=rot, segments=72)
        ring = [(u + 0.458 * math.cos(k / 12 * math.tau), side * (HALF - 0.028), 1.52 + 0.458 * math.sin(k / 12 * math.tau)) for k in range(12)]
        studs(ring, (0, -side, 0), 0.018, oldbrass, sides=6)
        box((0.06, 0.05, 0.16), (u - 0.45, side * (HALF - 0.06), 1.52), oldbrass, bevel=0.012)
        cylinder(0.02, 0.09, (u + 0.42, side * (HALF - 0.1), 1.52), brass, rot=(90, 0, 0))
        pipe([(u + 0.42, side * (HALF - 0.15), 1.46), (u + 0.42, side * (HALF - 0.15), 1.58)], 0.011, brass)
        disc = [(u + 0.35 * math.cos(k / 40 * math.tau), side * (HALF + 0.045), 1.52 + 0.35 * math.sin(k / 40 * math.tau)) for k in range(40)]
        mesh = bpy.data.meshes.new("port")
        mesh.from_pydata(disc, [], [tuple(range(40))])
        mesh.uv_layers.new(name="UVMap")
        _link("port", mesh, Matrix(), glass, None, keep_uv=True)

# Riveted ribs -------------------------------------------------------------------------------
for u in RIBS:
    chop(plate(hoop(-0.01, 0.16), 0.03, across(u), ironplain, bevel=0.004), (u, 0, SPRING - 0.4), (1, 0, 0), 7)
    chop(plate(hoop(0.14, 0.165), 0.17, across(u), ironplain, bevel=0.005), (u, 0, SPRING - 0.4), (1, 0, 0), 7)
    chop(plate(hoop(0.163, 0.172), 0.09, across(u), brass, bevel=0.003), (u, 0, SPRING - 0.4), (1, 0, 0), 7)
    chop(plate(hoop(-0.01, 0.02), 0.26, across(u), ironplain, bevel=0.004), (u, 0, SPRING - 0.4), (1, 0, 0), 7)
    rivets = []
    for v, z in vault(0.02, 44):
        rivets.append((v, z))
    rivets += [(sign * (HALF - 0.02), z) for sign in (-1, 1) for z in [1.05 + 0.13 * k for k in range(8)]]
    inward = lambda p: (0, -p.y / HALF, -max(0, p.z - SPRING) / (CROWN - SPRING))
    for offset in (-0.09, 0.09):
        studs([(u + offset, v, z) for v, z in rivets if z > 1.0], inward, 0.013, oldbrass)
for v in (-2.75, -1.75, 1.75, 2.75):
    z = arch(v)
    tilt = math.degrees(math.atan2((CROWN - SPRING) * v / HALF, HALF * math.sqrt(1 - (v / HALF) ** 2)))
    box((DEPTH, 0.09, 0.025), (DEPTH / 2, v, z - 0.012), ironplain, rot=(-tilt, 0, 0), bevel=0.004)
    studs(line_points((0.1, v, z - 0.024), (DEPTH - 0.1, v, z - 0.024), 0.16), (0, -v / HALF, -1), 0.012, oldbrass)

# Mahogany wainscot ----------------------------------------------------------------------------
CAP = [(0, 0), (0.045, 0), (0.06, 0.015), (0.06, 0.035), (0.045, 0.05), (0, 0.055)]
BASE = [(0, 0), (0.05, 0), (0.05, 0.12), (0.035, 0.14), (0.03, 0.16), (0, 0.16)]


def wainscot(origin, along, length, out):
    """Raised-panel joinery; `along` and `out` are unit vectors."""
    along, out, up = Vector(along), Vector(out), Vector((0, 0, 1))
    frame = Matrix((along, up, out)).transposed().to_4x4()
    if frame.determinant() < 0:
        origin, along = Vector(origin) + along * length, -along
        frame = Matrix((along, up, out)).transposed().to_4x4()
    base = Matrix.Translation(origin) @ frame
    count = max(1, round(length / 0.52))
    width = length / count
    holes = [rounded(width - 0.13, 0.62, 0.004, 1, centre=((k + 0.5) * width, 0.53)) for k in range(count)]
    plate([(0, 0), (length, 0), (length, 1.0), (0, 1.0)], 0.028, base @ Matrix.Translation((0, 0, 0.034)), mahogany, holes=holes, bevel=0.003)
    plate([(0, 0), (length, 0), (length, 1.0), (0, 1.0)], 0.01, base @ Matrix.Translation((0, 0, 0.012)), mahogany, bevel=0)
    for k in range(count):
        middle = (k + 0.5) * width
        plate(rounded(width - 0.2, 0.55, 0.004, 1, centre=(middle, 0.53)), 0.024, base @ Matrix.Translation((0, 0, 0.026)), mahogany, bevel=0.011)
        plate(rounded(width - 0.125, 0.625, 0.004, 1, centre=(middle, 0.53)), 0.01, base @ Matrix.Translation((0, 0, 0.05)), brass, holes=[rounded(width - 0.14, 0.61, 0.004, 1, centre=(middle, 0.53))], bevel=0.001)
    start, end = Vector(origin), Vector(origin) + along * length
    if up.cross((end - start).normalized()).dot(out) < 0:
        start, end = end, start
    moulding(BASE, start + out * 0.04, end + out * 0.04, mahogany)
    moulding(CAP, start + out * 0.02 + up * 0.98, end + out * 0.02 + up * 0.98, mahogany)


for side in (-1, 1):
    stops = [0.05, *[r for r in RIBS[1:-1]], DEPTH]
    for a, b in zip(stops, stops[1:]):
        wainscot((a + 0.09, side * HALF, 0), (1, 0, 0), b - a - 0.18, (0, -side, 0))
for a, b in ((-3.45, -0.78), (0.78, 3.45)):
    wainscot((0.05, a, 0), (0, 1, 0), b - a, (1, 0, 0))
for a, b in ((-3.45, -1.49), (1.49, 3.45)):
    wainscot((DEPTH, a, 0), (0, 1, 0), b - a, (-1, 0, 0))

# Hatch surround ----------------------------------------------------------------------------------
surround = [(-0.78, 0), (-0.5, 0), (-0.5, 1.98), (-0.38, 2.12), (0.38, 2.12), (0.5, 1.98), (0.5, 0), (0.78, 0), (0.78, 2.05), (0.5, 2.38), (-0.5, 2.38), (-0.78, 2.05)]
plate(surround, 0.12, across(0.1), ironplain, bevel=0.015)
trim = [(-0.55, 0), (-0.5, 0), (-0.5, 1.98), (-0.38, 2.12), (0.38, 2.12), (0.5, 1.98), (0.5, 0), (0.55, 0), (0.55, 2.0), (0.4, 2.17), (-0.4, 2.17), (-0.55, 2.0)]
plate(trim, 0.03, across(0.165), brass, bevel=0.006)
bolts = [(0.162, side * 0.67, z) for side in (-1, 1) for z in [0.12 + 0.19 * k for k in range(11)]] + [(0.162, v, 2.28) for v in (-0.4, -0.2, 0, 0.2, 0.4)]
studs(bolts, (1, 0, 0), 0.02, brass)

# Pipework ----------------------------------------------------------------------------------------
for side in (-1, 1):
    for offset, radius, mat in ((0.0, 0.04, copper), (0.1, 0.025, brass), (0.165, 0.018, copper)):
        z = 2.16 + offset
        v = side * (HALF * math.sqrt(max(0, 1 - ((z - SPRING) / (CROWN - SPRING)) ** 2)) - 0.24)
        pipe([(0.05, v, z), (DEPTH - 0.05, v, z)], radius, mat)
        for u in (0.9, 1.6, 2.7, 3.5, 4.7, 5.5, 6.6, 7.4):
            cylinder(radius + 0.012, 0.03, (u, v, z), oldbrass, rot=(0, 90, 0), segments=20)


def wheel_valve(at, rot, radius=0.075):
    frame = place(at, rot)
    parts = [torus(radius, 0.009, (0, 0, 0.05), copper, segments=40, sides=10), cylinder(0.016, 0.07, (0, 0, 0.02), brass), cylinder(0.022, 0.02, (0, 0, 0.052), brass)]
    parts += [box((radius * 1.9, 0.01, 0.008), (0, 0, 0.05), copper, rot=(0, 0, a), bevel=0.003) for a in (0, 60, 120)]
    for part in parts:
        part.matrix_world = frame @ part.matrix_world


gauge_face = material("gauge_face", (0.86, 0.8, 0.66), 0.35)


def gauge(at, rot, radius=0.075, needle=40):
    frame = place(at, rot)
    parts = [
        lathe([(0, 0), (radius, 0), (radius * 1.08, 0.008), (radius * 1.08, 0.035), (radius * 0.98, 0.045), (radius * 0.92, 0.04), (radius * 0.92, 0.026)], (0, 0, 0), brass, segments=48),
        cylinder(radius * 0.93, 0.004, (0, 0, 0.024), gauge_face, bevel=0, segments=40),
        box((radius * 0.72, 0.004, 0.002), (0, 0, 0.03), black, rot=(0, 0, needle), bevel=0),
        cylinder(0.006, 0.006, (0, 0, 0.03), brass, segments=12),
    ]
    parts[2].matrix_world = parts[2].matrix_world @ Matrix.Translation((radius * 0.25, 0, 0))
    for k in range(11):
        t = math.radians(-130 + k * 26)
        parts.append(box((0.002, radius * (0.2 if k % 5 == 0 else 0.12), 0.0015), (radius * 0.78 * math.sin(t), radius * 0.78 * math.cos(t), 0.0268), black, rot=(0, 0, -math.degrees(t)), bevel=0))
    for part in parts:
        part.matrix_world = frame @ part.matrix_world


for index, (v, z, r) in enumerate(((-1.05, 1.72, 0.1), (-1.32, 1.72, 0.075), (-1.05, 1.44, 0.075), (-1.32, 1.46, 0.09))):
    gauge((0.06, v, z), (90, 0, 90), r, 30 + 55 * index)
pipe([(0.08, -1.18, 1.05), (0.08, -1.18, 2.6)], 0.022, copper), pipe([(0.08, -1.18, 1.28), (0.08, -1.55, 1.28), (0.08, -1.55, 2.5)], 0.016, brass)
wheel_valve((0.1, -1.18, 1.25), (0, 90, 0)), wheel_valve((0.1, -1.55, 1.9), (0, 90, 0), 0.06)

# Lamps ----------------------------------------------------------------------------------------------
def bulkhead_lamp(at, side):
    x, y, z = at
    out = -side
    cylinder(0.075, 0.02, (x, y + out * 0.01, z), brass, rot=(90, 0, 0), segments=40)
    pipe([(x, y + out * 0.01, z), (x, y + out * 0.13, z), (x, y + out * 0.13, z + 0.05)], 0.011, brass, 0.04)
    lathe([(0, 0.0), (0.05, 0.005), (0.06, 0.02), (0.045, 0.045), (0.05, 0.05)], (x, y + out * 0.13, z + 0.04), brass)
    lathe([(0.035, 0), (0.062, 0.035), (0.068, 0.075), (0.055, 0.115), (0.036, 0.14), (0.034, 0.17)], (x, y + out * 0.13, z + 0.085), opal, segments=36)
    light("POINT", (x, y + out * 0.22, z + 0.2), 40, (1, 0.6, 0.28), 0.06)


for u in (2.1, 6.0):
    for side in (-1, 1):
        bulkhead_lamp((u, side * (HALF - 0.16), 1.68), side)
light("AREA", (1.4, -1.9, 2.75), 30, (1, 0.66, 0.36), 0.5, rot=(-38, 0, 0))
scanned("Chandelier_02", (2.0, 0, CROWN - 1.12), scale=1.15)
light("POINT", (2.0, 0, CROWN - 0.72), 95, (1, 0.62, 0.32), 0.18)

# Bed on the +V side ------------------------------------------------------------------------------------
scanned("GothicBed_01", (4.62, 2.36, 0), scale=(1.22, 1.1, 1.05))
collider(3.72, 1.2, 5.58, HALF)
bed_top = span(3.86, 1.42, 0.4, 5.42, 3.3, 0.62, linen, bevel=0.06, segments=4)
bedspread = drape(2.0, 1.5, (4.64, 2.05, 0.78), [bed_top], velvet, frames=34, thickness=0.035, wrinkle=0.05)
for index, u in enumerate((4.27, 5.02)):
    cushion((0.68, 0.44, 0.2), (u, 3.14, 0.8), linen, rot=(30, 0, 4 - 8 * index), puff=0.8, wrinkle=0.015, seed=index)
cushion((0.44, 0.44, 0.17), (4.64, 2.9, 0.83), leather, rot=(42, 0, 45), puff=0.8, seed=8)
scanned("ClassicNightstand_01", (3.42, 3.2, 0), scale=0.95)
collider(3.12, 2.95, 3.7, HALF)
scanned("Lantern_01", (3.36, 3.24, 0.665), (0, 0, 25), 1.15, skip=["glass"])
cylinder(0.008, 0.035, (3.36, 3.24, 0.78), flame, segments=10, top=0.002)
light("POINT", (3.36, 3.24, 0.79), 14, (1, 0.52, 0.2), 0.03)
scanned("seadogs_compass", (3.54, 3.08, 0.665), (0, 0, -30), 1.1)

# Ship's wheel over the bed ----------------------------------------------------------------------------------
wheel_at = Matrix.Translation((4.64, HALF - 0.14, 2.02 - 0.18)) @ Matrix.Rotation(math.radians(90), 4, "X")
parts = [torus(0.34, 0.026, (0, 0, 0), mahogany, segments=72), torus(0.34, 0.008, (0, 0, 0.026), brass, segments=72, sides=8), lathe([(0, -0.04), (0.08, -0.04), (0.09, 0), (0.08, 0.04), (0.04, 0.055), (0, 0.06)], (0, 0, 0), brass), torus(0.2, 0.014, (0, 0, 0), mahogany, segments=60)]
SPOKE = [(0, 0.06), (0.014, 0.07), (0.018, 0.13), (0.012, 0.17), (0.02, 0.22), (0.013, 0.28), (0.017, 0.34), (0.013, 0.37), (0.02, 0.42), (0.021, 0.46), (0.012, 0.5), (0, 0.505)]
for k in range(8):
    spoke = lathe(SPOKE, (0, 0, 0), mahogany, segments=16)
    spoke.matrix_world = Matrix.Rotation(k / 8 * math.tau, 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    parts.append(spoke)
for part in parts:
    part.matrix_world = wheel_at @ part.matrix_world

# Lounge on the -V side ----------------------------------------------------------------------------------------
quad(((3.25, -2.65, 0.012), (6.75, -2.65, 0.012), (6.75, -0.3, 0.012), (3.25, -0.3, 0.012)), rug)
rug_object = next(o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] == rug)
for loop, coordinate in zip(rug_object.data.uv_layers[0].data, ((0, 1), (0, 0), (1, 0), (1, 1))):
    loop.uv = coordinate
span(3.25, -2.65, 0.0, 6.75, -0.3, 0.011, rope, bevel=0.002)
scanned("sofa_03", (5.0, -2.92, 0.0), (0, 0, 180), 0.94)
collider(3.7, -HALF, 6.3, -2.42)
scanned("gothic_coffee_table", (5.0, -1.45, 0.012), scale=0.8)
collider(4.43, -2.03, 5.57, -0.87)
top = 0.46
scanned("vintage_binocular", (4.72, -1.68, top + 0.035), (0, 0, 35))
scanned("lambis_shell", (5.3, -1.26, top), (0, 0, 130), 1.25)
scanned("brass_candleholders", (5.02 , -1.2, top), only=["holder_02"], scale=0.7)
light("POINT", (5.02, -1.2, top + 0.36), 9, (1, 0.5, 0.18), 0.03)
span(4.98, -1.85, top, 5.36, -1.56, top + 0.003, material("chart", image="chart", rough=0.8), bevel=0).data.uv_layers.new(name="UVMap")

# Chart desk between bed and window -------------------------------------------------------------------------------
scanned("ClassicConsole_01", (6.92, 3.02, 0), (0, 0, 0), (0.98, 0.9, 0.9))
collider(6.12, 2.75, 7.75, HALF)
ship_scale = 0.036
scanned("dutch_ship_medium", (6.9, 3.06, 0.855 + 0.13), (0, 0, 180), ship_scale)
for u in (-0.2, 0.22):
    span(6.9 + u - 0.012, 3.0, 0.855, 6.9 + u + 0.012, 3.12, 0.94, mahogany, bevel=0.004)
span(6.55, 3.0, 0.853, 7.28, 3.12, 0.868, mahogany, bevel=0.004)

# Cabinet, chest and books by the entrance ---------------------------------------------------------------------------
scanned("vintage_cabinet_01", (1.08, -3.17, 0), (0, 0, 180), (0.8, 0.9, 0.86))
collider(0.22, -HALF, 1.95, -2.78)
for k in range(10):
    scanned("book_encyclopedia_set_01", (0.8, -3.12, 0.93), (0, 0, 180), 0.98, only=[f"book{k + 1:02d}"], ratio=0.25)
scanned("wine_bottles_01", (1.62, -3.05, 0.93), (0, 0, 180), 0.95, only=["burgundy", "champagne"], ratio=0.4)
scanned("treasure_chest", (4.64, 0.86, 0), (0, 0, 0), 0.95, ratio=0.28)
collider(4.15, 0.6, 5.12, 1.16)

# Diving helmet on its stand ---------------------------------------------------------------------------------------------
stand = (1.2, 2.72)
lathe([(0.24, 0), (0.25, 0.03), (0.22, 0.05), (0.08, 0.09), (0.05, 0.16), (0.07, 0.3), (0.045, 0.42), (0.05, 0.72), (0.09, 0.8), (0.25, 0.83), (0.26, 0.86), (0.25, 0.88), (0, 0.88)], (*stand, 0), mahogany, segments=64)
collider(stand[0] - 0.28, stand[1] - 0.28, stand[0] + 0.28, stand[1] + 0.28)
hx, hy, hz = stand[0], stand[1], 1.2
lathe([(0.255, -0.31), (0.26, -0.3), (0.245, -0.25), (0.2, -0.21), (0.17, -0.19), (0.165, -0.17)], (hx, hy, hz), copper, segments=72, scale=(1.0, 0.86, 1))
lathe([(0.17, -0.19), (0.185, -0.185), (0.185, -0.15), (0.17, -0.145)], (hx, hy, hz), brass, segments=72)
sphere(0.2, (hx, hy, hz + 0.02), copper, segments=72, start=0, end=140, scale=(1, 1, 1.02))
look = -130


def helmet_port(azimuth, elevation, radius):
    direction = Vector((math.cos(math.radians(azimuth)) * math.cos(math.radians(elevation)), math.sin(math.radians(azimuth)) * math.cos(math.radians(elevation)), math.sin(math.radians(elevation))))
    frame = Matrix.Translation(Vector((hx, hy, hz + 0.02)) + direction * 0.165) @ direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
    pieces = [
        lathe([(radius * 1.12, 0), (radius * 1.15, 0.05), (radius * 1.08, 0.064), (radius * 0.94, 0.064), (radius * 0.9, 0.045)], (0, 0, 0), brass, segments=48),
        cylinder(radius * 0.93, 0.006, (0, 0, 0.044), material("portglass", (0.01, 0.02, 0.022), 0.06), bevel=0, segments=40),
    ]
    if radius < 0.08:
        pieces += [box((0.007, radius * 2, 0.007), (dx * radius, 0, 0.068), brass, bevel=0.002) for dx in (-0.5, 0, 0.5)]
        pieces += [box((radius * 2, 0.007, 0.007), (0, dy * radius, 0.074), brass, bevel=0.002) for dy in (-0.5, 0, 0.5)]
    else:
        pieces += [cylinder(0.012, 0.03, (radius * 1.12 * math.cos(k / 6 * math.tau), radius * 1.12 * math.sin(k / 6 * math.tau), 0.06), oldbrass, segments=8) for k in range(6)]
    for piece in pieces:
        piece.matrix_world = frame @ piece.matrix_world


helmet_port(look, 2, 0.085), helmet_port(look + 82, 2, 0.062), helmet_port(look - 82, 2, 0.062), helmet_port(look, 58, 0.055)
neck = [(hx + 0.225 * math.cos(k / 12 * math.tau), hy + 0.194 * math.sin(k / 12 * math.tau), hz - 0.232) for k in range(12)]
studs(neck, lambda p: (p.x - hx, p.y - hy, 0.16), 0.018, brass, sides=6)
back = math.radians(look + 180)
pipe([(hx + 0.17 * math.cos(back), hy + 0.17 * math.sin(back), hz + 0.02), (hx + 0.27 * math.cos(back), hy + 0.27 * math.sin(back), hz + 0.02), (hx + 0.27 * math.cos(back), hy + 0.27 * math.sin(back), hz - 0.14)], 0.022, brass, 0.06)

# Telescope at the window ----------------------------------------------------------------------------------------------------
tx, ty, tz = 7.05, 1.55, 1.24
for k in range(3):
    t = math.radians(30 + k * 120)
    foot = (tx + 0.36 * math.cos(t), ty + 0.36 * math.sin(t), 0.012)
    tube([(tx + 0.03 * math.cos(t), ty + 0.03 * math.sin(t), tz - 0.09), foot], 0.017, mahogany, smooth_path=False)
    sphere(0.02, foot, brass, segments=12)
cylinder(0.05, 0.05, (tx, ty, tz - 0.09), brass), cylinder(0.018, 0.09, (tx, ty, tz - 0.05), brass)
barrel = lathe([(0, -0.44), (0.026, -0.44), (0.028, -0.4), (0.02, -0.39), (0.021, -0.27), (0.029, -0.265), (0.03, -0.1), (0.037, -0.095), (0.038, 0.3), (0.046, 0.305), (0.048, 0.4), (0.044, 0.405), (0.042, 0.39), (0, 0.385)], (tx, ty, tz + 0.02), brass, rot=(0, 82, -18), segments=40)
lathe([(0.0385, -0.08), (0.041, -0.075), (0.041, 0.2), (0.0385, 0.205)], (tx, ty, tz + 0.02), leather, rot=(0, 82, -18), segments=40)
collider(tx - 0.2, ty - 0.2, tx + 0.2, ty + 0.2)

# Globe ------------------------------------------------------------------------------------------------------------------------
gx, gy = 7.2, -2.55
for k in range(4):
    t = math.radians(45 + 90 * k)
    lathe([(0, 0), (0.02, 0), (0.026, 0.06), (0.016, 0.16), (0.024, 0.4), (0.018, 0.52), (0, 0.52)], (gx + 0.24 * math.cos(t), gy + 0.24 * math.sin(t), 0), mahogany, segments=20)
torus(0.29, 0.028, (gx, gy, 0.54), mahogany, segments=72), torus(0.262, 0.006, (gx, gy, 0.57), brass, segments=72, sides=8)
globe = sphere(0.235, (gx, gy, 0.6), material("globe", image="globe", rough=0.35, coat=0.4), rot=(23, 0, 40), segments=64)
layer = globe.data.uv_layers.new(name="UVMap")
for face in globe.data.polygons:
    longitudes = [math.atan2(globe.data.vertices[v].co.y, globe.data.vertices[v].co.x) / math.tau for v in face.vertices]
    for loop, vertex, u in zip(face.loop_indices, face.vertices, longitudes):
        height = max(-1, min(1, globe.data.vertices[vertex].co.z / 0.235))
        layer.data[loop].uv = (u + 1 if max(longitudes) - u > 0.5 else u, math.asin(height) / math.pi + 0.5)
globe["keep_uv"] = True
torus(0.25, 0.007, (gx, gy, 0.6), brass, rot=(90, 0, 25), segments=72, sides=8)
collider(gx - 0.32, gy - 0.32, gx + 0.32, gy + 0.32)

# Walls: chart, clock, lifebuoy -----------------------------------------------------------------------------------------------
picture((0.075, 1.72, 1.66), 1.16, 0.79, (1, 0, 0), material("chart"))
for a, b, c, d in ((-0.63, -0.45, 0.63, -0.39), (-0.63, 0.39, 0.63, 0.45), (-0.63, -0.45, -0.57, 0.45), (0.57, -0.45, 0.63, 0.45)):
    span(0.05, 1.72 + a, 1.66 + b, 0.1, 1.72 + c, 1.66 + d, mahogany, bevel=0.012)
picture((0.082, 1.72, 1.66), 1.16, 0.79, (1, 0, 0), clear)
scanned("lifebuoy", (0.12, -2.62, 1.72), (0, 0, 90), 0.92)

# Inner face of the door ----------------------------------------------------------------------------------------------------------------
before = set(bpy.data.objects)
span(-0.041, -0.455, 0.008, -0.006, 0.455, 2.095, ironplain, bevel=0.004)
door_plane = Matrix.Translation((-0.006, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
plate(rounded(0.84, 1.98, 0.2, centre=(0, 1.05)), 0.02, door_plane, iron, bevel=0.005)
plate(rounded(0.86, 2.0, 0.21, centre=(0, 1.05)), 0.03, door_plane, brass, holes=[rounded(0.8, 1.94, 0.19, centre=(0, 1.05))], bevel=0.006)
edge = rounded(0.72, 1.86, 0.17, 3, centre=(0, 1.05))
ring = []
for (y0, z0), (y1, z1) in zip(edge, edge[1:] + edge[:1]):
    ring += line_points((0.005, y0, z0), (0.005, y1, z1), 0.13)[:-1] if math.hypot(y1 - y0, z1 - z0) > 0.1 else []
studs(ring, (1, 0, 0), 0.013, brass)
torus(0.2, 0.016, (0.055, 0, 1.12), brass, rot=(0, 90, 0), segments=64)
for angle in range(0, 180, 36):
    box((0.012, 0.4, 0.016), (0.055, 0, 1.12), brass, rot=(angle, 0, 0), bevel=0.004)
cylinder(0.036, 0.09, (0.03, 0, 1.12), oldbrass, rot=(0, 90, 0))
lathe([(0.12, 0), (0.12, 0.02), (0.145, 0.03), (0.165, 0.02), (0.17, 0)], (0.0, 0, 1.62), brass, rot=(0, 90, 0), segments=56)
cylinder(0.12, 0.006, (0.006, 0, 1.62), material("portglass"), rot=(0, 90, 0), segments=40)
for z in (0.32, 1.12, 1.88):
    for side in (-1, 1):
        cylinder(0.014, 0.16, (0.014, side * 0.33, z), brass, rot=(90, 0, 0), segments=16)
leaf = [o for o in bpy.data.objects if o not in before]
door = join_leaf(leaf, "door_205_inner", (0, -0.455, 0))

for obj in [o for o in bpy.data.objects if o.type == "MESH" and max(o.dimensions) < 0.0015]:
    bpy.data.objects.remove(obj)

# Sea light -----------------------------------------------------------------------------------------------------------------------------------
light("AREA", (DEPTH + 1.1, 0, 2.6), 520, (0.16, 0.62, 0.72), 5, group="window", rot=(0, 72, 0), size_y=6)
light("AREA", (SKY_U, 0, CROWN + 0.9), 440, (0.22, 0.72, 0.78), 2.2, group="window", size_y=3)
for side in (-1, 1):
    light("AREA", (4.0, side * (HALF + 1.0), 2.1), 200, (0.14, 0.55, 0.66), 7.5, group="window", rot=(side * 72, 0, 0), size_y=3)

finish(
    "ocean",
    [door],
    root=Matrix.Translation((-1.35, 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    groups=("lamps", "window"),
    views=[((0.35, 0, 1.62), (8, 0, 1.5)), ((7.2, 0.3, 1.6), (0.2, 0.1, 1.3)), ((3.0, 1.2, 1.6), (5.6, -3.4, 0.9)), ((3.3, -1.2, 1.7), (5.2, 3.4, 1.0))],
)
