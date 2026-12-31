"""The staff side of the reception desk: two places to work, facing the lobby."""

from kit import *


def monitor(x, y, image, black):
    """Screen, foot and the leads running off behind it. `x` is the face, which looks towards -x."""
    span(x - 0.055, y - 0.12, 0.76, x + 0.125, y + 0.12, 0.768, black, bevel=0.003)
    span(x + 0.045, y - 0.024, 0.765, x + 0.062, y + 0.024, 1.0, black, bevel=0.003)
    span(x, y - 0.275, 0.895, x + 0.022, y + 0.275, 1.222, black, bevel=0.004)
    span(x + 0.02, y - 0.16, 0.95, x + 0.046, y + 0.16, 1.13, black, bevel=0.012)
    picture((x - 0.0006, y, 1.063), 0.532, 0.299, (-1, 0, 0), material(image, image=image, rough=0.3, glow=(1, 1, 1), power=0.6))
    for side, z in ((-0.05, 0.975), (0.05, 0.98)):
        tube([(x + 0.044, y + side, z), (x + 0.085, y + side, z - 0.03), (x + 0.10, y + side * 1.2, 0.86), (x + 0.12, y + side * 0.9, 0.79), (x + 0.17, y + side * 0.4, 0.7625), (x + 0.21, y, 0.752)], 0.0032, black, resolution=3)


def keyboard(x, y, black, key):
    span(x - 0.066, y - 0.218, 0.7605, x + 0.066, y + 0.218, 0.774, black, bevel=0.004)
    pitch = 0.0191
    rows = ((1,) * 13 + (2,), (1.5,) + (1,) * 12 + (1.5,), (1.8,) + (1,) * 11 + (2.2,), (2.3,) + (1,) * 10 + (2.7,), (1.4, 1.3, 1.3, 6.0, 1.3, 1.3, 1.2, 1.2))
    for k, row in enumerate(rows):
        reach = 0.0
        for wide in row:
            wide = wide * 21.6 * pitch / sum(row)
            middle = y + 0.206 - reach - wide / 2
            box((0.0165, wide - 0.0026, 0.006), (x + 0.042 - k * 0.0205, middle, 0.7765), key, bevel=0.0016, segments=2, name="key")["probe"] = True
            reach += wide


def mouse(x, y, black, mat):
    span(x - 0.11, y - 0.10, 0.76, x + 0.10, y + 0.10, 0.7625, mat, bevel=0.001)
    sphere(1, (x - 0.01, y, 0.7625), black, scale=(0.055, 0.031, 0.034), segments=32, end=90, name="mouse")
    span(x + 0.012, y - 0.0025, 0.789, x + 0.032, y + 0.0025, 0.797, mat, bevel=0.002)


def telephone(x, y, black, grey, led):
    """A desk set, its handset to the caller's left."""
    tilt = (0, 11, 0)
    box((0.20, 0.19, 0.03), (x, y, 0.79), black, rot=tilt, bevel=0.008)
    lift = lambda dx: 0.807 - math.tan(math.radians(11)) * dx
    for row in range(4):
        for column in range(3):
            dx = 0.012 - row * 0.024
            box((0.016, 0.018, 0.006), (x + dx, y - 0.022 - column * 0.025 + 0.012, lift(dx)), grey, rot=tilt, bevel=0.002)["probe"] = True
    box((0.036, 0.085, 0.003), (x + 0.062, y - 0.034, lift(0.062)), led, rot=tilt, bevel=0.001)
    hand = y + 0.062
    box((0.185, 0.036, 0.02), (x, hand, lift(0) + 0.027), black, rot=tilt, bevel=0.009, segments=4)
    for dx in (-0.075, 0.075):
        cylinder(0.024, 0.026, (x + dx, hand, lift(dx) + 0.012), black, rot=tilt, segments=28, bevel=0.006)
    coil = []
    for k in range(150):
        t, a = k / 149, k * 0.95
        coil.append((x - 0.092 - 0.055 * math.sin(math.pi * t) + 0.0062 * math.cos(a), hand + 0.012 - 0.115 * t, 0.768 + 0.0062 * math.sin(a) + 0.02 * (1 - t) ** 6))
    tube(coil, 0.0017, black, resolution=2, step=1)


def card_encoder(x, y, black, white, led):
    """Where the room keys are cut, with a tray of blanks beside it."""
    box((0.13, 0.085, 0.036), (x, y, 0.778), black, bevel=0.007)
    span(x - 0.02, y - 0.031, 0.795, x + 0.05, y + 0.031, 0.7972, white, bevel=0.0009)
    box((0.004, 0.012, 0.003), (x - 0.045, y + 0.022, 0.7965), led, bevel=0.001)
    for wall in ((-0.05, -0.036, 0.05, -0.033), (-0.05, 0.033, 0.05, 0.036), (-0.05, -0.036, -0.047, 0.036), (0.047, -0.036, 0.05, 0.036)):
        span(x + wall[0], y - 0.12 + wall[1], 0.76, x + wall[2], y - 0.12 + wall[3], 0.785, black, bevel=0.001)
    for k in range(22):
        slip = 0.0012 * math.sin(k * 2.3)
        span(x - 0.043 + slip, y - 0.12 - 0.027, 0.7605 + k * 0.0011, x + 0.0426 + slip, y - 0.12 + 0.027, 0.7614 + k * 0.0011, white, bevel=0.0003)


def pedestal(front, back, y0, y1, wood, dark, pull):
    """Three drawers on a plinth, opening towards -x."""
    span(front + 0.03, y0 + 0.01, 0, back, y1 - 0.01, 0.06, dark, bevel=0)
    span(front + 0.019, y0, 0.06, back, y1, 0.70, wood, bevel=0.002)
    for z0, z1 in ((0.062, 0.33), (0.333, 0.514), (0.517, 0.698)):
        span(front, y0 + 0.0015, z0, front + 0.018, y1 - 0.0015, z1, wood, bevel=0.002)
        middle, z = (y0 + y1) / 2, z1 - 0.045
        tube([(front, middle - 0.065, z), (front - 0.026, middle - 0.065, z), (front - 0.026, middle + 0.065, z), (front, middle + 0.065, z)], 0.0045, pull, resolution=4, smooth_path=False)
    cylinder(0.008, 0.004, (front - 0.001, y1 - 0.05, 0.65), pull, rot=(0, 90, 0), segments=20, bevel=0.001)


def swivel_chair(x, y, turn, cloth, black, steel):
    """On five castors; faces +x before it is turned."""
    before = set(bpy.data.objects)
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        way = Vector((math.cos(a), math.sin(a), 0))
        tube([way * 0.03 + Vector((0, 0, 0.115)), way * 0.16 + Vector((0, 0, 0.105)), way * 0.275 + Vector((0, 0, 0.075))], 0.016, steel, resolution=5)
        side = Vector((-way.y, way.x, 0))
        for s in (-1, 1):
            cylinder(0.027, 0.018, way * 0.275 + side * 0.014 * s + Vector((0, 0, 0.0275)), black, rot=(90, 0, math.degrees(a)), segments=28, bevel=0.004)
        cylinder(0.009, 0.04, way * 0.275 + Vector((0, 0, 0.06)), steel, segments=16)
    cylinder(0.036, 0.09, (0, 0, 0.125), steel, segments=32), cylinder(0.026, 0.16, (0, 0, 0.24), black, segments=32), cylinder(0.015, 0.14, (0, 0, 0.37), steel, segments=24)
    box((0.24, 0.2, 0.035), (-0.02, 0, 0.44), black, bevel=0.01)
    cushion((0.47, 0.48, 0.075), (0, 0, 0.492), cloth, puff=0.05, wrinkle=0.0015, resolution=28, seed=round(y * 10))
    tube([(-0.12, 0, 0.445), (-0.25, 0, 0.45), (-0.30, 0, 0.53), (-0.295, 0, 0.72)], 0.018, steel, resolution=6)
    cushion((0.06, 0.42, 0.40), (-0.255, 0, 0.80), cloth, rot=(0, -8, 0), puff=0.10, wrinkle=0.0015, resolution=26, seed=round(y * 10) + 1)
    tube([(0.02, -0.12, 0.44), (0.02, -0.25, 0.435), (0.03, -0.285, 0.435)], 0.006, black, resolution=4)
    bpy.context.view_layer.update()
    frame = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = frame @ obj.matrix_world


def staff_side(desk, y0, y1, wood, steel):
    """`desk` is where the front of the desk stands; the worktop is 0.76 high and runs from 0.06 to 0.75 behind it."""
    black, dark = material("officeblack", (0.022, 0.022, 0.024), 0.45), material("officedark", (0.05, 0.05, 0.055), 0.6)
    grey, paper = material("keycaps", (0.075, 0.077, 0.082), 0.5), material("cardwhite", (0.82, 0.81, 0.78), 0.35)
    led = material("ledgreen", (0.05, 0.3, 0.1), 0.4, glow=(0.3, 1.0, 0.45), power=1.2)
    cloth = material("chairweave", scan="navywool", tile=0.4)
    left, right = y0 + 0.9, y1 - 0.9
    for y, image in ((left, "screenrooms"), (right, "screenarrivals")):
        monitor(desk - 0.5, y, image, black)
        keyboard(desk - 0.665, y + 0.02, black, grey)
        mouse(desk - 0.63, y - 0.36, black, dark)
        cylinder(0.03, 0.004, (desk - 0.285, y, 0.761), dark, segments=32, bevel=0.001)
    middle = (y0 + y1) / 2
    telephone(desk - 0.6, middle + 0.16, black, grey, led)
    card_encoder(desk - 0.6, middle - 0.16, black, paper, led)
    pad = Matrix.Translation((desk - 0.63, left + 0.42, 0.76)) @ Matrix.Rotation(math.radians(7), 4, "Z")
    before = set(bpy.data.objects)
    span(-0.074, -0.052, 0, 0.074, 0.052, 0.011, paper, bevel=0.0008), span(0.062, -0.0525, 0, 0.0745, 0.0525, 0.0125, dark, bevel=0.001)
    cylinder(0.0042, 0.128, (-0.01, 0.0, 0.0155), black, rot=(90, 0, 24), segments=16, bevel=0.001), cylinder(0.0046, 0.02, (0.013, 0.052, 0.0155), steel, rot=(90, 0, 24), segments=16, bevel=0.001)
    bpy.context.view_layer.update()
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = pad @ obj.matrix_world
    for a, b in ((y0 + 0.075, y0 + 0.50), (y1 - 0.50, y1 - 0.075)):
        pedestal(desk - 0.70, desk - 0.12, a, b, wood, dark, steel)
    lathe([(0, 0.004), (0.105, 0.004), (0.13, 0.30), (0.133, 0.302), (0.133, 0.296), (0.109, 0.012), (0, 0.012)], (desk - 0.36, middle, 0), dark, segments=56)
    for y, turn, x in ((left + 0.03, 14, 0.98), (right - 0.05, -22, 1.02)):
        swivel_chair(desk - x, y, turn, cloth, black, steel)
        collider(desk - x - 0.24, y - 0.25, desk - 0.75, y + 0.25)
