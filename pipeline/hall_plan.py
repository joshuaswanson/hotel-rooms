"""Measurements of the impossible house. Distances: u in from the hotel's door, v to the left, z up from its sill.

Everything you can stand on is either a `Level`, a flat place with its own idea of up, or a `Flight` between two of them. Up may turn over
along a flight, or lean: on the rooftop stair every tread slopes back down what the last riser gained, and along the aqueduct the leaning
makes the way up feel like the way down.
"""

import math

from mathutils import Matrix, Vector

DEEP, WIDE, LOW, HIGH = 22.0, 11.0, -8.0, 14.0
BODY = 0.27
GROUND, RIGHT, FAR, TOP, LEFT = Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, -1)), Vector((0, -1, 0))
LOFT = 2.2
#: The rooftop stair: its middle, half its outer side, the width of its lane, its height, and a side's steps and riser.
ROOF = {"at": Vector((12.5, -2.5, -2.2)), "half": 4.0, "lane": 1.4, "steps": 9, "riser": 0.13}
#: The aqueduct winds twice round the corners of an oblong, always rising.
DUCT = {"corners": ((9.0, 5.0), (19.0, 5.0), (19.0, 8.0), (9.0, 8.0)), "low": -4.6, "high": 4.6, "half": 0.61, "inner": 0.45, "feel": 3.0}
#: Round windows as a face's name, the middle and the radius.
OCULI = {"far": (Vector((DEEP, 4.0, 4.6)), 2.4), "right": (Vector((15.2, -WIDE, 8.2)), 1.5), "top": (Vector((6.0, -4.0, HIGH)), 2.2), "left": (Vector((17.0, WIDE, 3.0)), 2.0), "ground": (Vector((12.5, -2.5, LOW)), 1.7)}
ARCHES = ((-6.6, 1.35), (0.0, 1.35), (6.6, 1.35))
SILL, SPRING = 3.7, 8.3

levels, flights = {}, []


class Level:
    """`areas` are pairs of opposite corners in the plane, `up` is square to it."""

    def __init__(self, name, up, height, areas, ground="stone"):
        self.name, self.up, self.ground = name, up, ground
        self.across = Vector((0, 1, 0)).cross(up) if abs(up.y) < 0.5 else Vector((1, 0, 0))
        self.along = self.across.cross(up)
        self.origin = up * height
        self.areas = [self.flat(a, b) for a, b in areas]
        self.blocks, self.mouths = [], []
        levels[name] = self

    def local(self, p):
        away = Vector(p) - self.origin
        return away.dot(self.across), away.dot(self.along)

    def flat(self, a, b):
        (x0, y0), (x1, y1) = self.local(a), self.local(b)
        return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]

    def block(self, a, b):
        self.blocks.append(self.flat(a, b))

    @property
    def frame(self):
        """Takes something modelled on an ordinary floor and stands it on this one."""
        ahead = self.up.cross(self.across)
        return Matrix((self.across, ahead, self.up)).transposed().to_4x4()


class Flight:
    def __init__(self, name, start, end, foot, head, up, wide, turns=0.0, tilt=0.0, kind="stair", steps=0, ground="stone"):
        self.name, self.start, self.end, self.foot, self.head, self.up = name, start, end, Vector(foot), Vector(head), up
        self.wide, self.turns, self.tilt, self.kind, self.steps, self.ground = wide, turns, tilt, kind, steps, ground
        way = self.head - self.foot
        self.ahead = (way - up * way.dot(up)).normalized()
        self.side = self.ahead.cross(up)
        self.run, self.rise = way.dot(self.ahead), way.dot(up)
        flights.append(self)
        for level, point, inward in ((start, self.foot, -1), (end, self.head, 1)):
            levels[level].mouths.append((self, point, inward))


def turnover(name, start, end, foot, ahead, up, wide, long):
    """A flight at forty-five degrees whose treads are another floor's risers."""
    foot = Vector(foot)
    return Flight(name, start, end, foot, foot + (ahead + up) * long, up, wide, turns=math.pi / 2, steps=round(long / 0.2), kind="shared")


U, V, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

Level("terrace", GROUND, 0.0, [((0, -4.2, 0), (7, 4.2, 0)), ((3.0, -8.6, 0), (7, -4.2, 0)), ((0.7, -10.7, 0), (2.2, -4.2, 0)), ((2.2, -8.6, 0), (3.0, -4.2, 0)), ((7, -0.1, 0), (8.4, 1.3, 0))], "tile")
Level("bridge", GROUND, LOFT, [((10.3, -8.4, LOFT), (15, -7.0, LOFT)), ((15, -11, LOFT), (22, -3.1, LOFT))])
Level("right", RIGHT, -WIDE, [((2.8, -11, 5.6), (21.6, -11, 13.6))], "tile")
Level("far", FAR, -DEEP, [((22, -10.4, 4.6), (22, 10.4, 13.6)), ((22, -2.0, -7.4), (22, 10.4, 4.6))], "tile")
Level("top", TOP, -HIGH, [((0.15, -9.6, 14), (19.4, 9.6, 14))], "tile")
Level("left", LEFT, -WIDE, [((1.6, 11, -7.0), (20.4, 11, 13.0))], "tile")
Level("ground", GROUND, LOW, [((0.2, -10.8, -8), (21.8, 10.8, -8))])
Level("roof0", GROUND, ROOF["at"].z, [((7.0, -6.5, -2.2), (9.9, -5.1, -2.2)), ((7.0, -5.1, -2.2), (8.4, -3.4, -2.2))])
Level("hanging", TOP, -8.4, [((10.2, -2.6, 8.4), (15.0, 3.4, 8.4))])
Level("sideways", RIGHT, -7.0, [((9.2, -7.0, 5.9), (13.0, -7.0, 9.3))])

Flight("toBridge", "terrace", "bridge", (7, -7.7, 0), (10.3, -7.7, LOFT), GROUND, 1.4, steps=11)
turnover("bridgeRight", "bridge", "right", (19.65, -6, LOFT), -V, GROUND, 1.5, 5.0)
turnover("bridgeFar", "bridge", "far", (17, -3.9, LOFT), U, GROUND, 1.5, 5.0)
turnover("rightFar", "right", "far", (17, -11, 10.6), U, RIGHT, 1.5, 5.0)
turnover("rightTop", "right", "top", (8, -11, 9), Z, RIGHT, 1.5, 5.0)
turnover("farTop", "far", "top", (22, 8.4, 9), Z, FAR, 1.5, 5.0)
turnover("topLeft", "top", "left", (14, 6, 14), V, TOP, 1.5, 5.0)
turnover("groundLeft", "ground", "left", (3.2, 6, -8), V, GROUND, 1.5, 5.0)
Flight("groundTerrace", "ground", "terrace", (13.8, -9.95, -8), (2.2, -9.95, 0), GROUND, 1.4, steps=40)
Flight("roofTerrace", "roof0", "terrace", (7.7, -3.4, -2.2), (7.7, -0.1, 0), GROUND, 1.4, steps=11)
Flight("topHanging", "top", "hanging", (3.4, 2.5, 14), (10.2, 2.5, 8.4), TOP, 1.5, steps=28)
Flight("rightSideways", "right", "sideways", (4.6, -11, 6.7), (9.2, -11 + 4.0, 6.7), RIGHT, 1.4, steps=20)


def rooftop():
    """Four corners all at one height, and four sides that each climb from one to the next."""
    at, half, lane = ROOF["at"], ROOF["half"], ROOF["lane"]
    middle = half - lane / 2
    corners = [at + Vector((x * middle, y * middle, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in (1, 2, 3):
        Level(f"roof{k}", GROUND, at.z, [(corners[k] - (U + V) * lane / 2, corners[k] + (U + V) * lane / 2)])
    lean = math.atan2(ROOF["riser"] * ROOF["steps"], 2 * middle - lane)
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        way = (b - a).normalized()
        Flight(f"roofside{k}", f"roof{k}", f"roof{(k + 1) % 4}", a + way * lane / 2, b - way * lane / 2, GROUND, lane, tilt=-lean, kind="penrose", steps=ROOF["steps"])


def aqueduct():
    corners, half = [Vector((*c, 0)) for c in DUCT["corners"]], DUCT["half"]
    spans = [((corners[(k + 1) % 4] - corners[k % 4]).length - 2 * half) for k in range(8)]
    slope = (DUCT["high"] - DUCT["low"]) / sum(spans)
    z, places = DUCT["low"], []
    for k in range(9):
        places.append(corners[k % 4] + Z * z)
        if k < 8:
            z += spans[k] * slope
    for k, p in enumerate(places):
        Level(f"duct{k}", GROUND, p.z, [(p - (U + V) * half, p + (U + V) * half)], "water")
    for k, (a, b) in enumerate(zip(places, places[1:])):
        way = (b - a - Z * (b.z - a.z)).normalized()
        Flight(f"channel{k}", f"duct{k}", f"duct{k + 1}", a + way * half, b - way * half, GROUND, 2 * half, tilt=math.atan(slope) + math.radians(DUCT["feel"]), kind="channel", ground="water")
    return places


rooftop()
DUCT["places"] = aqueduct()
EXIT = DUCT["places"][7]
Level("spout", GROUND, EXIT.z, [((6.6, 7.4, EXIT.z), (9 - DUCT["half"], 8.6, EXIT.z))])
turnover("spoutLeft", "spout", "left", (7.4, 8.6, EXIT.z), V, GROUND, 1.2, 2.4)
Level("landing", GROUND, DUCT["low"], [((8.3, 2.4, DUCT["low"]), (10.1, 5 - DUCT["half"], DUCT["low"]))])
Flight("groundLanding", "ground", "landing", (15.2, 3.1, LOW), (10.1, 3.1, DUCT["low"]), GROUND, 1.4, steps=17)
#: Places that lie side by side at one height, with the point where they meet, the way from the first to the second, and the width.
DOORSTEPS = [("landing", "duct0", Vector((9, 5 - DUCT["half"], DUCT["low"])), V, 0.9), ("duct7", "spout", Vector((9 - DUCT["half"], 8, EXIT.z)), -U, 0.9)]


def furnish_plan():
    """What stands in the way on each level: the flights themselves, and whatever holds them up."""
    for flight in flights:
        for name, at_head in ((flight.start, False), (flight.end, True)):
            level, half = levels[name], flight.wide / 2 + 0.06
            if flight.kind != "shared" and at_head:
                continue
            reach = flight.head if not at_head else flight.foot
            point = flight.foot if not at_head else flight.head
            flat = reach - level.up * (reach - point).dot(level.up)
            if flight.kind in ("shared", "stair"):
                level.block(point - flight.side * half, flat + flight.side * half)


furnish_plan()


def to_world(p):
    """The browser's axes, with the room where the hotel's door expects it."""
    return [round(x, 4) for x in (1.35 + p[0], p[2], -10 - p[1])]


def to_way(p):
    return [round(x, 5) + 0.0 for x in (p[0], p[2], -p[1])]


def atlas():
    """The same plan for the code that walks about in it."""
    places = {n: {"origin": to_world(p.origin), "across": to_way(p.across), "up": to_way(p.up), "along": to_way(p.along), "areas": p.areas, "blocks": p.blocks, "ground": p.ground} for n, p in levels.items()}
    ways = [{"name": f.name, "from": f.start, "to": f.end, "foot": to_world(f.foot), "head": to_world(f.head), "ahead": to_way(f.ahead), "up": to_way(f.up), "side": to_way(f.side), "wide": f.wide, "run": round(f.run, 4), "rise": round(f.rise, 4), "turns": f.turns, "tilt": round(f.tilt, 5), "kind": f.kind, "steps": f.steps, "ground": f.ground} for f in flights]
    steps = [{"from": a, "to": b, "at": to_world(p), "ahead": to_way(w), "wide": wide} for a, b, p, w, wide in DOORSTEPS]
    return {"levels": places, "flights": ways, "doorsteps": steps}
