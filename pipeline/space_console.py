"""The flight deck of the space suite: printed panels, and every switch, dial and key that stands on them."""

from console_plan import CONTROLS, DIAL_GRID, DIALS, DISPLAY, KEY_GRID, LEGENDS, PANELS, READOUT_GRID, READOUTS, TALL
from hotel_lock import domed, sweep, turned
from kit import *

WALL, WIDE = -3.42, 2.5
#: The desk from the side: metres out from the wall, and up.
PROFILE = [(0, 0), (0.74, 0), (0.74, 0.66), (0.98, 0.74), (0.98, 0.79), (0.728, 0.79), (0.2, 1.03), (0.2, 1.115), (0, 1.115)]
LEVER_SINK = 0.018


def frame(u):
    """X runs to the right of whoever sits at the desk, Y up the slope and Z off it."""
    return Matrix(((-1, 0, 0, u), (0, -0.908, 0.419, WALL + 0.464), (0, 0.419, 0.908, 0.910), (0, 0, 0, 1)))


def upright(u, z):
    return Matrix(((-1, 0, 0, u), (0, 0, 1, WALL + 0.2), (0, 1, 0, z), (0, 0, 0, 1)))


def cell(grid, index):
    across, down = grid
    x, y = index % across, index // across
    return x / across, 1 - (y + 1) / down, 1 / across, 1 / down


def face(base, width, height, mat, grid=None, index=0, lift=0.0, round_=False):
    """A flat picture, or the one of a sheet of them that is called for."""
    left, low, wide, tall = cell(grid, index) if grid else (0, 0, 1, 1)
    outline = circle(1, 48) if round_ else [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    points = [base @ Vector((x * width / 2, y * height / 2, lift)) for x, y in outline]
    uvs = [(left + (x + 1) / 2 * wide, low + (y + 1) / 2 * tall) for x, y in outline]
    return mesh_object("face", points, [tuple(range(len(points)))], uvs, mat)


class Deck:
    def __init__(self, u, shell, graphite, alloy, darkmetal, orange, rubber, clear):
        self.u, self.shell, self.graphite, self.alloy, self.dark, self.orange, self.rubber, self.clear = u, shell, graphite, alloy, darkmetal, orange, rubber, clear
        self.white = material("console_white", (0.82, 0.82, 0.80), 0.45)
        self.cap = material("console_cap", (0.055, 0.058, 0.062), 0.38)
        self.red = material("console_guard", (0.42, 0.022, 0.014), 0.33, coat=0.3)
        self.keys = material("console_keys", image="console_keys", rough=0.32, glow=(1, 1, 1), power=1.1)
        self.readouts = material("console_readouts", image="console_readouts", rough=0.12, glow=(1, 1, 1), power=1.5)
        self.dials = material("console_dials", image="console_dials", rough=0.5, glow=(1, 1, 1), power=0.10)
        self.needle = material("console_needle", (0.95, 0.32, 0.06), 0.5, glow=(1, 0.3, 0.05), power=0.25)
        self.lamps = {name: material(f"console_{name}", tuple(0.15 * c for c in colour), 0.25, glow=colour, power=5) for name, colour in {"green": (0.12, 1, 0.38), "amber": (1, 0.47, 0.07)}.items()}

    def body(self):
        plate(PROFILE, WIDE, Matrix.Translation((self.u, WALL, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), self.shell, bevel=0.012)
        slope = frame(self.u)
        plate(rounded(2.43, TALL / 1000 + 0.026, 0.012), 0.010, slope @ Matrix.Translation((0, 0, 0.001)), self.dark, bevel=0.002)
        for name, (x, wide, _) in PANELS.items():
            base = slope @ Matrix.Translation((x / 1000, 0, 0.006))
            plate(rounded(wide / 1000, TALL / 1000, 0.003), 0.006, base @ Matrix.Translation((0, 0, 0.003)), self.graphite, bevel=0.0012)
            face(base, wide / 1000 - 0.003, TALL / 1000 - 0.003, material(f"console_{name}", image=f"console_{name}", rough=0.52), lift=0.0063)
            top = base @ Matrix.Translation((0, 0, 0.0063))
            for sx in (-1, 1):
                for y in (-0.255, 0, 0.255) if name != "gravity" else (-0.255, 0.255):
                    self.fastener(top @ Matrix.Translation((sx * (wide / 2000 - 0.011), y, 0)), 40 * sx + 300 * y)
            for index, item in enumerate(CONTROLS[name]):
                getattr(self, item["kind"])(top @ Matrix.Translation((item["x"] / 1000, item["y"] / 1000, 0)), item, (name, index))
        self.riser()
        self.stick(-0.99)
        for side in (-1, 1):
            base = slope @ Matrix.Translation((side * 1.226, 0, 0.004))
            rail = pipe([(0, -0.25, 0), (0, -0.25, 0.048), (0, 0.25, 0.048), (0, 0.25, 0)], 0.008, self.alloy, 0.03)
            turned(rail, base)
            for y in (-0.25, 0.25):
                turned(lathe([(0.016, 0), (0.016, 0.003), (0.0125, 0.006), (0.0085, 0.007)], (0, y, 0), self.dark, segments=28), base)

    def fastener(self, base, turn):
        turned(lathe([(0.0062, 0), (0.0062, 0.0008), (0.0054, 0.0015), (0, 0.0017)], (0, 0, 0), self.alloy, segments=20), base)
        turned(box((0.0092, 0.0013, 0.0006), (0, 0, 0.0016), self.rubber, bevel=0), base @ Matrix.Rotation(math.radians(turn), 4, "Z"))

    def toggle(self, base, item, _):
        turned(cylinder(0.0074, 0.0026, (0, 0, 0.0013), self.alloy, segments=6, bevel=0.0005), base)
        turned(lathe([(0.0052, 0.002), (0.0052, 0.0072), (0.0044, 0.008), (0.003, 0.0078)], (0, 0, 0), self.alloy, segments=20), base)
        turned(lathe([(0.0016, 0), (0.0018, 0.005), (0.0031, 0.019), (0.0030, 0.0215), (0.002, 0.0232), (0, 0.0238)], (0, 0, 0), self.alloy, segments=18), base @ Matrix.Translation((0, 0, 0.005)) @ Matrix.Rotation(math.radians(-21 if item["up"] else 21), 4, "X"))

    def guard_(self, base, shut):
        hinge = base @ Matrix.Translation((0, 0.021, 0.004)) @ Matrix.Rotation(0 if shut else math.radians(-112), 4, "X")
        outline = [(0, 0), (0, 0.019), (-0.008, 0.024), (-0.034, 0.024), (-0.042, 0.012), (-0.042, 0)]
        side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        for x in (-0.0105, 0.0105):
            turned(plate(outline, 0.0014, side, self.red, bevel=0.0004), hinge @ Matrix.Translation((x, 0, 0)))
        roof = [(-0.042, 0.012), (-0.034, 0.024), (-0.008, 0.024), (0, 0.019)]
        for (y0, z0), (y1, z1) in zip(roof, roof[1:]):
            turned(box((0.0224, math.hypot(y1 - y0, z1 - z0) + 0.0012, 0.0014), (0, (y0 + y1) / 2, (z0 + z1) / 2), self.red, rot=(math.degrees(math.atan2(z1 - z0, y1 - y0)), 0, 0), bevel=0.0005), hinge)
        turned(cylinder(0.0024, 0.026, (0, 0.0015, 0.001), self.alloy, rot=(0, 90, 0), segments=14, bevel=0.0004), hinge)

    def guard(self, base, item, _):
        turned(domed(0.030, 0.050, 0.003, 0.0028, 0.0008, self.dark, 3), base)
        self.toggle(base @ Matrix.Translation((0, 0.002, 0.0024)), {"up": not item["shut"]}, None)
        self.guard_(base, item["shut"])

    def knob(self, base, item, _):
        size = item["size"] / 1000
        spun = base @ Matrix.Rotation(math.radians(-item["turn"]), 4, "Z")
        turned(lathe([(size, 0), (size, 0.0022), (size * 0.94, 0.0036), (size * 0.80, 0.0042), (size * 0.72, 0.0062)], (0, 0, 0), self.cap, segments=48), base)
        flutes = [(size * (0.78 if k % 4 < 2 else 0.725) * math.cos(k / 96 * math.tau), size * (0.78 if k % 4 < 2 else 0.725) * math.sin(k / 96 * math.tau)) for k in range(96)]
        high = 0.0135 + size * 0.28
        turned(plate(flutes, high - 0.0045, Matrix.Translation((0, 0, (high + 0.0045) / 2)), self.cap, bevel=0.0006), spun)
        turned(lathe([(size * 0.66, high - 0.0006), (size * 0.64, high + 0.0006), (size * 0.60, high + 0.0009), (0, high + 0.0004)], (0, 0, 0), self.alloy, segments=48), base)
        turned(box((0.0013, size * 0.36, 0.0006), (0, size * 0.80, 0.0038), self.white, bevel=0), spun)
        turned(box((0.0015, size * 0.44, 0.0006), (0, size * 0.40, high + 0.0009), self.white, bevel=0), spun)

    def selector(self, base, item, _):
        spun = base @ Matrix.Rotation(math.radians(-item["turn"]), 4, "Z")
        turned(lathe([(0.0165, 0), (0.0165, 0.003), (0.0155, 0.0042), (0.010, 0.0046)], (0, 0, 0), self.cap, segments=40), base)
        turned(box((0.0092, 0.036, 0.0145), (0, 0.001, 0.0105), self.cap, bevel=0.0026, segments=3), spun)
        turned(box((0.0016, 0.0145, 0.0006), (0, 0.0105, 0.0179), self.white, bevel=0), spun)

    def key(self, base, item, spot):
        wide, tall = item.get("wide", 56) / 1000, item.get("tall", 42) / 1000
        turned(domed(wide, tall, 0.003, 0.0036, 0.0009, self.dark, 2), base)
        turned(domed(wide - 0.006, tall - 0.006, 0.0022, 0.0078, 0.0013, self.cap, 3), base)
        face(base, wide - 0.0095, tall - 0.0095, self.keys, KEY_GRID, LEGENDS.index(spot), 0.0079)

    def breaker(self, base, item, _):
        out = 0.007 if item["out"] else 0.0
        turned(cylinder(0.0080, 0.0022, (0, 0, 0.0011), self.alloy, segments=6, bevel=0.0004), base)
        turned(lathe([(0.0062, 0.002), (0.0062, 0.0062), (0.0054, 0.0068), (0.0048, 0.006)], (0, 0, 0), self.alloy, segments=24), base)
        if item["out"]:
            turned(cylinder(0.0045, 0.008, (0, 0, 0.009), self.white, segments=20, bevel=0), base)
        turned(lathe([(0.0052, 0.0064 + out), (0.0056, 0.0072 + out), (0.0056, 0.0112 + out), (0.0048, 0.0122 + out), (0, 0.0118 + out)], (0, 0, 0), self.cap, segments=24), base)

    def gauge(self, base, item, spot):
        size = item["size"] / 1000
        self.bezel(base, size)
        face(base, size * 1.84, size * 1.84, self.dials, DIAL_GRID, DIALS.index(spot), 0.0012, round_=True)
        aimed = base @ Matrix.Rotation(math.radians(135 - 270 * item["at"]), 4, "Z")
        turned(plate([(-0.0013, -size * 0.2), (0.0013, -size * 0.2), (0.0009, size * 0.5), (0, size * 0.72), (-0.0009, size * 0.5)], 0.0007, Matrix.Translation((0, 0, 0.0044)), self.needle, bevel=0), aimed)
        turned(lathe([(size * 0.13, 0.0032), (size * 0.13, 0.0056), (size * 0.10, 0.0066), (0, 0.0068)], (0, 0, 0), self.cap, segments=24), base)
        turned(cylinder(size * 0.91, 0.0004, (0, 0, 0), self.clear, bevel=0), base @ Matrix.Translation((0, 0, 0.0092)))

    def bezel(self, base, size):
        turned(lathe([(size * 1.08, 0), (size * 1.08, 0.004), (size * 1.06, 0.0068), (size * 1.00, 0.0112), (size * 0.955, 0.0112), (size * 0.92, 0.0092), (size * 0.92, 0.001)], (0, 0, 0), self.cap, segments=64), base)
        for k in range(4):
            t = math.radians(45 + 90 * k)
            turned(lathe([(0.0031, 0), (0.0031, 0.0008), (0.0024, 0.0014), (0, 0.0015)], (size * 1.18 * math.cos(t), size * 1.18 * math.sin(t), 0), self.alloy, segments=14), base)

    def ball(self, base, item, _):
        size = item["size"] / 1000
        globe = sphere(size * 0.94, (0, 0, 0), material("console_ball", image="console_ball", rough=0.42), segments=72)
        self.map_globe(globe)
        turned(globe, base @ Matrix.Translation((0, 0, -size * 0.50)) @ Matrix.Rotation(math.radians(13), 4, "Z") @ Matrix.Rotation(math.radians(-96), 4, "X"))
        turned(lathe([(size * 1.10, 0), (size * 1.10, 0.006), (size * 1.07, 0.0105), (size * 0.99, 0.0150), (size * 0.93, 0.0150), (size * 0.88, 0.011), (size * 0.82, 0.0006)], (0, 0, 0), self.cap, segments=80), base)
        for k in range(36):
            tick = base @ Matrix.Rotation(k / 36 * math.tau, 4, "Z")
            turned(box((0.0011 if k % 3 else 0.0019, 0.0042 if k % 3 else 0.0062, 0.0004), (0, size * 0.96, 0.0151), self.white, bevel=0), tick)
        for x0, x1 in ((-0.62, -0.2), (0.2, 0.62)):
            turned(box((size * (x1 - x0), 0.0019, 0.0009), (size * (x0 + x1) / 2, 0, size * 0.47), self.needle, bevel=0), base)
        turned(box((0.0032, 0.0032, 0.0009), (0, 0, size * 0.47), self.needle, rot=(0, 0, 45), bevel=0), base)
        turned(cylinder(size * 0.93, 0.0004, (0, 0, 0), self.clear, segments=64, bevel=0), base @ Matrix.Translation((0, 0, max(size * 0.5, 0.0146))))

    @staticmethod
    def map_globe(globe):
        mesh = globe.data
        layer = mesh.uv_layers.new(name="UVMap")
        for polygon in mesh.polygons:
            spots = []
            for index in polygon.loop_indices:
                p = mesh.vertices[mesh.loops[index].vertex_index].co.normalized()
                spots.append([math.atan2(p.y, p.x) / math.tau + 0.5, math.asin(max(-1, min(1, p.z))) / math.pi + 0.5, abs(p.z) > 0.9999])
            known = [s[0] for s in spots if not s[2]]
            if max(known) - min(known) > 0.5:
                known = [k + 1 if k < 0.5 else k for k in known]
                for s in spots:
                    s[0] += 1 if s[0] < 0.5 else 0
            for index, s in zip(polygon.loop_indices, spots):
                layer.data[index].uv = (sum(known) / len(known) if s[2] else s[0], s[1])
        globe["keep_uv"] = True

    def display(self, base, item, spot):
        wide, tall = item["wide"] / 1000, item["tall"] / 1000
        plate(rounded(wide + 0.014, tall + 0.014, 0.004), 0.0046, base @ Matrix.Translation((0, 0, 0.0023)), self.cap, holes=[rounded(wide, tall, 0.002)], bevel=0.0012)
        face(base, wide, tall, self.readouts, READOUT_GRID, READOUTS.index(spot), 0.0012)
        for sx in (-1, 1):
            self.screw(base @ Matrix.Translation((sx * (wide / 2 + 0.0035), 0, 0.0046)))

    def screw(self, base):
        turned(lathe([(0.0019, 0), (0.0019, 0.0004), (0.0012, 0.0008), (0, 0.0008)], (0, 0, 0), self.alloy, segments=10), base)

    def slider(self, base, item, _):
        long = item["long"] / 1000
        plate(rounded(0.0085, long, 0.003), 0.0022, base @ Matrix.Translation((0, 0, 0.001)), self.dark, holes=[rounded(0.0035, long - 0.008, 0.0015)], bevel=0.0005)
        turned(box((0.0034, long - 0.006, 0.0006), (0, 0, 0.0006), self.rubber, bevel=0), base)
        grip = base @ Matrix.Translation((0, (item["share"] - 0.5) * (long - 0.02), 0))
        turned(box((0.0016, 0.007, 0.009), (0, 0, 0.005), self.alloy, bevel=0), grip)
        turned(plate([(-0.0115, 0), (0.0115, 0), (0.0085, 0.0095), (0.0045, 0.0072), (-0.0045, 0.0072), (-0.0085, 0.0095)], 0.0135, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0.0072), (0, 0, 0, 1))), self.cap, bevel=0.0009), grip)
        turned(box((0.0137, 0.0011, 0.0006), (0, 0, 0.0145), self.white, bevel=0), grip)

    def led(self, base, item, _):
        turned(lathe([(0.0056, 0), (0.0056, 0.0022), (0.0046, 0.0030), (0.0040, 0.0026)], (0, 0, 0), self.alloy, segments=20), base)
        turned(lathe([(0.0039, 0.001), (0.0039, 0.0030), (0.0031, 0.0052), (0.0016, 0.0064), (0, 0.0067)], (0, 0, 0), self.lamps[item["lit"]], segments=18), base)

    def riser(self):
        """The upright strip under the screens, with the name of what matters most in the middle and the warnings to either side."""
        base = upright(self.u, 1.0745)
        for x, wide, name, power in ((0, 0.5, "console_sign", 2.6), (-0.745, 0.93, "console_warnings0", 1.2), (0.745, 0.93, "console_warnings1", 1.2)):
            spot = base @ Matrix.Translation((x, 0, 0))
            plate(rounded(wide + 0.016, 0.072, 0.005), 0.010, spot @ Matrix.Translation((0, 0, 0.004)), self.graphite, holes=[rounded(wide, 0.058, 0.002)], bevel=0.002)
            face(spot, wide, 0.058, material(name, image=name, rough=0.25, glow=(1, 1, 1), power=power), lift=0.004)
            for sx in (-1, 1):
                self.screw(spot @ Matrix.Translation((sx * (wide / 2 + 0.004), 0, 0.009)))

    def stick(self, x):
        """A hand controller, for whoever likes to fly it themselves."""
        base = Matrix(((-1, 0, 0, self.u - x), (0, -1, 0, WALL + 0.86), (0, 0, 1, 0.79), (0, 0, 0, 1)))
        turned(domed(0.125, 0.125, 0.018, 0.010, 0.004, self.graphite, 4), base)
        for k in range(4):
            self.fastener(base @ Matrix.Translation((0.05 * (-1) ** k, 0.05 * (-1) ** (k // 2), 0.010)), 30 * k)
        boot = [(0.046, 0.009)]
        for k in range(5):
            boot += [(0.045 - 0.0062 * k, 0.013 + 0.0066 * k), (0.0395 - 0.0062 * k, 0.0162 + 0.0066 * k)]
        turned(lathe(boot, (0, 0, 0), self.rubber, segments=48, smooth=70), base)
        lean = Matrix.Rotation(math.radians(-7), 4, "X")
        path = [(0, 0.035, 0.0095, 0.0095, 2), (0, 0.046, 0.0105, 0.0105, 2), (0, 0.050, 0.019, 0.016, 2.2), (0.0006, 0.062, 0.0205, 0.0165, 2.2), (0.0016, 0.080, 0.0185, 0.0150, 2.2), (0.0022, 0.097, 0.0195, 0.0160, 2.2), (0.0018, 0.114, 0.0182, 0.0150, 2.2), (0.0005, 0.130, 0.0198, 0.0166, 2.3), (-0.001, 0.144, 0.0215, 0.0185, 2.5), (-0.0018, 0.153, 0.0205, 0.0175, 2.5), (-0.002, 0.158, 0.0165, 0.0140, 2.4), (-0.002, 0.160, 0.010, 0.0085, 2.2)]
        turned(sweep(path, self.cap), base @ lean)
        turned(lathe([(0.0058, 0), (0.0058, 0.002), (0.0044, 0.0042), (0, 0.0048)], (0, 0, 0), self.red, segments=24), base @ lean @ Matrix.Translation((-0.005, 0.005, 0.1595)))
        turned(box((0.011, 0.008, 0.023), (0, 0.0205, 0.128), self.red, bevel=0.003, segments=3), base @ lean)

    def gravity(self):
        """The display behind the lever, the quadrant that guides it, and the lever by itself with where it turns."""
        slope = frame(self.u) @ Matrix.Translation((DISPLAY["x"] / 1000, DISPLAY["y"] / 1000, 0.0123))
        wide, tall = DISPLAY["wide"] / 1000, DISPLAY["tall"] / 1000
        plate(rounded(wide + 0.010, tall + 0.010, 0.008), 0.006, slope @ Matrix.Translation((0, 0, 0.003)), self.cap, holes=[rounded(wide - 0.004, tall - 0.004, 0.005)], bevel=0.0015)
        face(slope, wide, tall, material("screen_gravity", (0, 0, 0), 0.12, glow=(0.3, 0.5, 0.7), power=0.5), lift=0.0022)
        arc = [(0.105 * math.sin(t), 0.105 * math.cos(t) - 0.052) for t in (math.radians(-60 + 7.5 * k) for k in range(17))]
        cheek = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        for x in (-0.026, 0.026):
            turned(plate(arc, 0.011, cheek, self.graphite, bevel=0.0026), slope @ Matrix.Translation((x, 0, 0.002)))
            turned(plate([(p * 1.03, (q + 0.052) * 1.03 - 0.052) for p, q in arc], 0.0035, cheek, self.alloy, bevel=0.0008), slope @ Matrix.Translation((x * 1.24, 0, 0.002)))
        for k in range(1, 16):
            t = math.radians(-60 + 7.5 * k)
            turned(box((0.0355, 0.0042, 0.006), (0, 0, 0), self.dark, bevel=0.0006), slope @ Matrix.Translation((0, 0, -0.050)) @ Matrix.Rotation(-t, 4, "X") @ Matrix.Translation((0, 0, 0.094)))
        before = set(bpy.data.objects)
        pivot = slope @ Matrix.Translation((0, 0, -LEVER_SINK))
        for x in (-0.0095, 0.0095):
            turned(box((0.0052, 0.020, 0.148), (x, 0, 0.088), self.alloy, bevel=0.0018, segments=3), pivot)
        turned(box((0.014, 0.016, 0.110), (0, 0, 0.075), self.dark, bevel=0.002), pivot)
        for z in (0.072, 0.098, 0.124):
            turned(cylinder(0.0052, 0.0272, (0, 0, z), self.dark, rot=(0, 90, 0), segments=6, bevel=0.0006), pivot)
        across = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0.170), (0, 0, 0, 1)))
        grip = [(0.0, -0.078)]
        grip += [(0.0135, -0.078), (0.0180, -0.0745), (0.0192, -0.069)]
        for k in range(13):
            z = -0.063 + 0.0105 * k
            grip += [(0.0188, z - 0.0035), (0.0200, z - 0.0018), (0.0200, z + 0.0018), (0.0188, z + 0.0035)]
        grip += [(0.0192, 0.069), (0.0180, 0.0745), (0.0135, 0.078), (0.0, 0.078)]
        turned(lathe(grip, (0, 0, 0), self.orange, segments=40, smooth=50), pivot @ across)
        for end in (-1, 1):
            turned(lathe([(0.0125, 0.0778), (0.0125, 0.0812), (0.0105, 0.0828), (0, 0.0832)], (0, 0, 0), self.alloy, segments=32), pivot @ across @ Matrix.Scale(end, 4, (0, 0, 1)))
        turned(box((0.030, 0.026, 0.024), (0, 0, 0.158), self.alloy, bevel=0.005, segments=3), pivot)
        return [o for o in bpy.data.objects if o not in before], pivot @ Vector(), slope @ Vector((0, 0, 0.08))
