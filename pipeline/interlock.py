"""Finds animals that fit themselves without gaps, as Escher did, by posing one until its outline is as near as can be to one that does.

An outline that tiles obeys linear conditions: in `p3` each edge is its neighbour turned a third about the corner they share, in `p1` it is
the opposite edge moved across. So the nearest tile to any outline is a projection (Kaplan and Salesin, "Escherization", 2000), and an
evolution strategy looks for the pose with least left over. `interlock.py` writes beasts.json from the poses kept in poses.json;
`interlock.py goose p1 11 300` looks for a new pose for five minutes and prints it.
"""

import itertools
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, RBFInterpolator
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).parent
N = 160


def limb(pts, rs, steps=26):
    pts = np.array(pts, float)
    t = np.linspace(0, 1, len(pts))
    s = np.linspace(0, 1, steps)
    c = CubicSpline(t, pts) if len(pts) > 2 else (lambda q: pts[0] + (pts[1] - pts[0]) * np.asarray(q)[:, None])
    p = c(s)
    r = PchipInterpolator(np.linspace(0, 1, len(rs)), rs)(s)
    parts = []
    for a, b, ra, rb in zip(p, p[1:], r, r[1:]):
        parts.append(unary_union([Point(a).buffer(ra, 12), Point(b).buffer(rb, 12)]).convex_hull)
    return unary_union(parts)


def turtle(start, heading, bends, lengths):
    p = np.array(start, float)
    out = [p]
    h = heading
    for b, l in zip(bends, lengths):
        h += b
        p = p + l * np.array([np.cos(h), np.sin(h)])
        out.append(p)
    return out, h


def outline(shape, n=N):
    if shape.geom_type != "Polygon":
        shape = max(shape.geoms, key=lambda g: g.area)
    ring = LineString(shape.exterior.coords)
    L = ring.length
    return np.array([complex(*ring.interpolate(L * k / n).coords[0]) for k in range(n)])


def ccw(w):
    return w if np.sum(w.real * np.roll(w.imag, -1) - np.roll(w.real, -1) * w.imag) > 0 else w[::-1]


_cache = {}


def basis(kind, split):
    key = (kind, split)
    if key in _cache:
        return _cache[key]
    n = 2 * sum(split)
    rows = []

    def rel(terms):
        r = np.zeros(n, complex)
        for k, c in terms:
            r[k % n] += c
        rows.append(r)

    if kind == "p3":
        q = np.exp(2j * np.pi / 3)
        at = 0
        for k in split:  # edge at..at+k then at+k..at+2k, turned about the corner between them
            c = at + k
            for j in range(1, k + 1):
                rel([(c + j, 1), (c, -1), (c - j, -q.conjugate()), (c, q.conjugate())])
            at += 2 * k
    if kind == "p1":
        a, b, c = split
        h = a + b + c
        starts = [0, a, a + b]
        for s, k in zip(starts, split):
            for j in range(0, k):
                rel([(s + j + 1, 1), (s + j, -1), (s + h + k - j - 1, -1), (s + h + k - j, 1)])
    A = np.array(rows)
    u, s, vh = np.linalg.svd(A)
    r = (s > 1e-9).sum()
    B = vh[r:].conj().T
    _cache[key] = B
    return B


def splits(kind, n=N, step=5, low=10):
    h = n // 2
    for c in itertools.product(range(low, h, step), repeat=2):
        last = h - sum(c)
        if last >= low:
            yield (*c, last)


def fit(w, kind, which=None):
    w = w - w.mean()
    size = np.linalg.norm(w)
    n = len(w)
    idx = (np.arange(n)[:, None] + np.arange(n)[None]) % n
    W = w[idx]
    best = (9,)
    for s in which or splits(kind, n):
        B = basis(kind, s)
        C = B.conj().T @ W
        left = 1 - (np.abs(C) ** 2).sum(0) / size**2
        k = int(left.argmin())
        if left[k] < best[0]:
            best = (left[k], s, k)
    return best


def tile(w, kind, s, k):
    m = w.mean()
    W = np.roll(w - m, -k)
    B = basis(kind, s)
    return B @ (B.conj().T @ W) + m, W + m


JOINTS = "spine0 spine1 spine2 neck head fl1 fl2 fl3 fr1 fr2 fr3 bl1 bl2 bl3 br1 br2 br3 t1 t2 t3 t4 body".split()
REST = [0, 0.12, 0.12, -0.1, -0.1, 1.0, -0.5, 0.2, -1.0, 0.5, -0.2, 1.9, -0.5, 0.2, -1.9, 0.5, -0.2, 0.25, 0.35, 0.4, 0.4, 1]


def lizard(p):
    q = dict(zip(JOINTS, p))
    out = {}
    sp, h = turtle((0, 0), 0, [q["spine0"], q["spine1"], q["spine2"]], [0.30, 0.34, 0.30])  # hips to shoulders
    nk, hh = turtle(sp[-1], h, [q["neck"], q["head"]], [0.22, 0.36])
    out["trunk"] = limb(sp + nk[1:], [0.16, 0.205, 0.215, 0.19, 0.15, 0.165, 0.175, 0.13, 0.07])

    def leg(at, base, a, side, l1, l2):
        j, hd = turtle(at, base, [a[0], a[1]], [l1, l2])
        arm = limb(j, [0.105, 0.085, 0.07], 14)
        toes = []
        for k in (-0.62, 0, 0.62):
            t, _ = turtle(j[-1], hd + a[2], [k], [0.235])
            toes.append(limb(t, [0.06, 0.05, 0.03], 6))
        palm = Point(j[-1]).buffer(0.088)
        return unary_union([arm, palm, *toes])

    sh = np.array(sp[2]) * 0.25 + np.array(sp[3]) * 0.75
    out["fl"] = leg(sh, h, [q["fl1"], q["fl2"], q["fl3"]], 1, 0.36, 0.27)
    out["fr"] = leg(sh, h, [q["fr1"], q["fr2"], q["fr3"]], -1, 0.36, 0.27)
    b0 = q["spine0"]
    out["bl"] = leg(sp[0], b0, [q["bl1"], q["bl2"], q["bl3"]], 1, 0.38, 0.29)
    out["br"] = leg(sp[0], b0, [q["br1"], q["br2"], q["br3"]], -1, 0.38, 0.29)
    ta, _ = turtle((0, 0), b0 + math.pi, [q["t1"], q["t2"], q["t3"], q["t4"]], [0.36, 0.36, 0.34, 0.32])
    out["tail"] = limb(ta, [0.165, 0.125, 0.09, 0.06, 0.022], 30)
    return out, dict(spine=sp, neck=nk, tail=ta)


def lizard_shape(p):
    o, _ = lizard(p)
    s = unary_union(list(o.values()))
    return Polygon(max([s] if s.geom_type == "Polygon" else s.geoms, key=lambda g: g.area).exterior)


def lizard_cost(p):
    try:
        o, j = lizard(p)
    except Exception:
        return 5
    pieces = list(o.values())
    s = unary_union(pieces)
    if s.geom_type != "Polygon":
        return 3
    limbs = [o[k] for k in ("fl", "fr", "bl", "br", "tail")]
    neck = LineString([j["neck"][1] * 0.6 + j["neck"][0] * 0.4, j["neck"][2]]).buffer(0.13)
    all_ = limbs + [neck]
    crowd = 0
    for a, b in itertools.combinations(all_, 2):
        crowd += max(0.16 - a.distance(b), 0) if a.intersection(b).area < 1e-9 else 0.2 + 2 * a.intersection(b).area
    buried = 0
    for k in ("fl", "fr", "bl", "br"):
        buried += max(o[k].intersection(o["trunk"]).area / o[k].area - 0.24, 0)
    w = ccw(outline(Polygon(s.exterior)))
    e, sp, k = fit(w, "p3", COARSE["p3"])
    T, _ = tile(w, "p3", sp, k)
    P = Polygon([(z.real, z.imag) for z in T])
    bad = 0 if P.is_valid else 0.012
    if not bad:
        bad = 0.12 * max(P.area - P.buffer(-0.045).buffer(0.05).intersection(P).area, 0)
    stray = np.mean((np.array(p) - REST) ** 2)
    return e * 1.6 + bad + 0.003 * stray + 0.03 * crowd + 0.05 * buried + sum(Polygon(r).area for r in s.interiors)


def sm(pts, n=40):
    return [tuple(q) for q in CubicSpline(np.linspace(0, 1, len(pts)), np.array(pts))(np.linspace(0, 1, n))]


def goose(p):
    b, n1, n2, w1, w1b, w1l, w2, w2b, w2l, t, c1, c2, f = p
    sp, h = turtle((-0.62, 0), b, [0, b * 0.5, 0.0], [0.42, 0.42, 0.30])
    nk, hh = turtle(sp[-1], h, [n1, n2, 0], [0.24, 0.24, 0.24])
    body = limb(sp + nk[1:], [0.05, 0.13, 0.185, 0.19, 0.12, 0.085, 0.095, 0.03])
    tail = Polygon(
        [
            sp[0] + np.array([0.10, 0.05]),
            sp[0] + 0.42 * np.array([math.cos(math.pi + t + 0.32), math.sin(math.pi + t + 0.32)]),
            sp[0] + 0.33 * np.array([math.cos(math.pi + t), math.sin(math.pi + t)]),
            sp[0] + 0.42 * np.array([math.cos(math.pi + t - 0.32), math.sin(math.pi + t - 0.32)]),
            sp[0] + np.array([0.10, -0.05]),
        ]
    ).buffer(0.012)

    def wing(root, a, bend, l, side, chord):
        r = np.array(root)
        d = lambda q: np.array([math.cos(q), math.sin(q)])
        e = r + l * 0.5 * d(a)
        tip = e + l * 0.62 * d(a + bend)
        lead = sm([r + np.array([0.24, 0]), e + np.array([0.13, 0.0]), tip], 24)
        back = [
            tuple(tip + np.array([-0.10, -0.03 * side])),
            tuple(e * 0.35 + tip * 0.65 + np.array([-chord, -0.02 * side])),
            tuple(e + np.array([-chord * 1.2, 0])),
            tuple(r + np.array([-0.26, 0])),
        ]
        return Polygon(lead + sm([lead[-1]] + back, 24)).buffer(0)

    wa = wing(sp[2] * 0.75 + sp[1] * 0.25, w1, w1b, w1l, 1, c1)
    wb = wing(sp[2] * 0.75 + sp[1] * 0.25, w2, w2b, w2l, -1, c2)
    return dict(body=body, tail=tail, wa=wa, wb=wb), dict(spine=sp, neck=nk, far=[("wa", "wb")])


GOOSE = [0, 0.05, -0.05, 1.75, 0.35, 0.95, -1.75, -0.35, 0.95, 0, 0.22, 0.22, 0]


def fish(p):
    b, b2, d1, d2, dl, v1, vl, tl, tb, ts, pv, fat, _ = p
    sp, h = turtle((-0.75, 0), 0, [b, b2, -b2, -b], [0.36, 0.4, 0.4, 0.42])
    body = limb(sp, [0.075, 0.2 * fat, 0.285 * fat, 0.25 * fat, 0.05])
    s = np.array(sp)
    tail = Polygon(
        sm([s[0] + np.array([0.12, 0.05]), s[0] + tl * np.array([-0.6, 0.35]), s[0] + tl * np.array([-1, 0.85 + tb])], 16)
        + sm([s[0] + tl * np.array([-1, 0.85 + tb]), s[0] + tl * np.array([-0.62, ts]), s[0] + tl * np.array([-1, -0.85 + tb])], 16)
        + sm([s[0] + tl * np.array([-1, -0.85 + tb]), s[0] + tl * np.array([-0.6, -0.35]), s[0] + np.array([0.12, -0.05])], 16)
    ).buffer(0.01)
    dor = Polygon(
        [s[3] + np.array([-0.02, 0.12]), s[2] + np.array([-0.05 + d1 * 0.2, 0.24 + dl]), s[2] + np.array([-0.42 + d2 * 0.2, 0.2 + dl * 0.7]), s[1] + np.array([-0.02, 0.08])]
    ).buffer(0.02)
    ven = Polygon([s[2] + np.array([0.1, -0.12]), s[2] + np.array([-0.18 + v1 * 0.2, -0.26 - vl]), s[1] + np.array([-0.04, -0.08])]).buffer(0.02)
    pel = Polygon([s[3] + np.array([0.1, -0.1]), s[3] + np.array([-0.22 + pv * 0.2, -0.24 - vl]), s[3] + np.array([-0.16, -0.1])]).buffer(0.02)
    return dict(body=body, tail=tail, dor=dor, ven=ven, pel=pel), dict(spine=sp, neck=[sp[-1]], far=[("ven", "pel"), ("tail", "dor"), ("tail", "ven")])


FISH = [0.12, -0.1, 0, 0, 0.12, 0, 0.10, 0.42, 0, 0, 0, 1, 0]
BOX = dict(goose=[0.18, 0.45, 0.5, 0.42, 0.35, 0.17, 0.42, 0.35, 0.17, 0.3, 0.05, 0.05, 0], fish=[0.35, 0.35, 0.8, 0.8, 0.07, 0.8, 0.07, 0.07, 0.25, 0.22, 0.8, 0.12, 0])
FLAT = dict(goose=(goose, GOOSE, 0.14), fish=(fish, FISH, 0.12))


def whole(kind, p):
    o, j = FLAT[kind][0](p)
    s = unary_union(list(o.values()))
    return s, o, j


def flat_cost(kind, p, sym):
    fn, S, _ = FLAT[kind]
    try:
        s, o, j = whole(kind, p)
    except Exception:
        return 5
    if s.geom_type != "Polygon" or any(not v.is_valid for v in o.values()):
        return 3
    w = ccw(outline(Polygon(s.exterior)))
    e, sp, k = fit(w, sym, COARSE[sym])
    T, _ = tile(w, sym, sp, k)
    P = Polygon([(z.real, z.imag) for z in T])
    bad = 0.012 if not P.is_valid else 0.12 * max(P.area - P.buffer(-0.04).buffer(0.045).intersection(P).area, 0)
    crowd = sum(o[a].intersection(o[b]).area for a, b in j["far"])
    return 1.6 * e + bad + 0.0006 * np.mean(((np.array(p) - S) / (np.array(BOX[kind]) + 1e-9)) ** 2) + 0.1 * crowd + 0.2 * sum(Polygon(r).area for r in s.interiors)


def shape_of(kind, p):
    return Polygon(whole(kind, p)[0].exterior)


def P(z):
    return np.stack([np.real(z), np.imag(z)], -1)


def curve(pts, n=24):
    pts = np.array(pts, float)
    return CubicSpline(np.linspace(0, 1, len(pts)), pts)(np.linspace(0, 1, n)) if len(pts) > 2 else pts


def side(line, off):
    line = np.array(line)
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    return line + np.stack([-d[:, 1], d[:, 0]], -1) * np.array(off)[:, None]


def marks_lizard(p):
    o, j = lizard(p)
    out = []
    back = curve(list(j["tail"][::-1]) + list(j["spine"][1:]) + [j["neck"][1]], 80)
    n = len(back)
    out.append((0.024, back[6:]))
    w = np.interp(np.linspace(0, 1, n), [0, 0.4, 0.52, 0.7, 0.86, 1], [0.0, 0.09, 0.11, 0.14, 0.12, 0.08])
    for k in range(10, n - 2, 3):
        for s in (-1, 1):
            a = back[k]
            r = side(back, np.full(n, s * w[k] * 0.92))[max(k - 3, 0)]
            m = side(back, np.full(n, s * w[k] * 0.5))[max(k - 1, 0)]
            out.append((0.013, np.array([a + (m - a) * 0.25, m, r])))
    hd = np.array(j["neck"][2]) - j["neck"][1]
    hd /= np.linalg.norm(hd)
    nr = np.array([-hd[1], hd[0]])
    c = j["neck"][1] * 0.45 + j["neck"][2] * 0.55
    dots = [(0.036, c + nr * s * 0.085) for s in (-1, 1)] + [(0.013, np.array(j["neck"][2]) - hd * 0.0 + nr * s * 0.028) for s in (-1, 1)]
    out.append((0.012, np.array([c + nr * 0.12 - hd * 0.2, c - hd * 0.16, c - nr * 0.12 - hd * 0.2])))
    q = dict(zip(JOINTS, p))
    sh = np.array(j["spine"][2]) * 0.25 + np.array(j["spine"][3]) * 0.75
    h = q["spine0"] + q["spine1"] + q["spine2"]
    for at, base, (a, b, cc), (l1, l2) in (
        (sh, h, (q["fl1"], q["fl2"], q["fl3"]), (0.36, 0.27)),
        (sh, h, (q["fr1"], q["fr2"], q["fr3"]), (0.36, 0.27)),
        (np.array(j["spine"][0]), q["spine0"], (q["bl1"], q["bl2"], q["bl3"]), (0.38, 0.29)),
        (np.array(j["spine"][0]), q["spine0"], (q["br1"], q["br2"], q["br3"]), (0.38, 0.29)),
    ):
        jn, hh = turtle(at, base, [a, b], [l1, l2])
        for t in (-0.31, 0.31):
            e, _ = turtle(jn[-1], hh + cc, [t], [0.16])
            s0 = np.array(jn[-1]) + 0.03 * (np.array(e[-1]) - jn[-1]) / 0.16
            out.append((0.014, np.array([s0, e[-1]])))
        ax = curve(jn, 16)
        for k in range(6, 14, 2):
            d = ax[k + 1] - ax[k - 1]
            d /= np.linalg.norm(d)
            nn = np.array([-d[1], d[0]])
            out.append((0.010, np.array([ax[k] - nn * 0.055 - d * 0.02, ax[k] + d * 0.012, ax[k] + nn * 0.055 - d * 0.02])))
    return out, dots


def marks_goose(p):
    o, j = goose(p)
    out = []
    b, n1, n2, w1, w1b, w1l, w2, w2b, w2l, t, c1, c2, f = p
    sp, nk = j["spine"], j["neck"]
    root = sp[2] * 0.75 + sp[1] * 0.25
    d = lambda q: np.array([math.cos(q), math.sin(q)])
    for a, bend, l, s, ch in ((w1, w1b, w1l, 1, c1), (w2, w2b, w2l, -1, c2)):
        e = root + l * 0.5 * d(a)
        tip = e + l * 0.62 * d(a + bend)
        arm = curve([root + d(a) * 0.12 + np.array([0.05, 0]), e + np.array([0.02, 0]), tip * 0.75 + e * 0.25], 30)
        out.append((0.02, arm))
        for k in range(3, 30, 3):
            u = k / 29
            q = arm[k]
            long = ch * (1.25 - 0.55 * u)
            back = np.array([-1, 0]) * (1 - 0.55 * u) + d(a + bend) * 0.75 * u
            back /= np.linalg.norm(back)
            out.append((0.014, np.array([q + back * long * 0.12, q + back * long * 0.6 + d(a) * 0.012, q + back * long])))
    for k in (-0.18, 0, 0.18):
        out.append((0.012, np.array([sp[0] + d(math.pi + t + k) * 0.02, sp[0] + d(math.pi + t + k) * 0.27])))
    hd = np.array(nk[3]) - nk[2]
    hd /= np.linalg.norm(hd)
    nr = np.array([-hd[1], hd[0]])
    c = np.array(nk[2])
    out.append((0.013, np.array([c + hd * 0.07 + nr * 0.07, c + hd * 0.10, c + hd * 0.07 - nr * 0.07])))
    return out, [(0.022, c + nr * 0.045 * s) for s in (-1, 1)]


def marks_fish(p):
    o, j = fish(p)
    out = []
    b, b2, d1, d2, dl, v1, vl, tl, tb, ts, pv, fat, _ = p
    sp = j["spine"]
    ax = curve(sp, 60)
    s = np.array(sp)
    hull = o["body"].buffer(-0.035)
    c = ax[50]
    hd = ax[59] - ax[50]
    hd /= np.linalg.norm(hd)
    nr = np.array([-hd[1], hd[0]])
    out.append((0.018, np.array([c + nr * 0.15 - hd * 0.03, c - hd * 0.10, c - nr * 0.15 - hd * 0.03])))
    out.append((0.012, np.array([ax[59] - hd * 0.02 - nr * 0.02, ax[59] - hd * 0.10 - nr * 0.045])))
    for i in range(0, 17):
        for q in range(-4, 5):
            u = 6 + i * 2.35
            k = int(u)
            if k > 43:
                continue
            z = ax[k] + np.array([0, 1]) * (q + 0.5 * (i % 2)) * 0.07
            arc = [z + np.array([0.034 * math.cos(t), 0.036 * math.sin(t)]) for t in np.linspace(0.5 * math.pi, 1.5 * math.pi, 7)]
            if all(hull.contains(Point(a)) for a in arc):
                out.append((0.009, np.array(arc)))
    for k in np.linspace(-0.6, 0.6, 6):
        out.append((0.011, np.array([s[0] + tl * np.array([-0.35, 0.25 * k]), s[0] + tl * np.array([-0.85, k * 1.05 + tb])])))
    for k in range(5):
        r = s[2] * (1 - k / 6) + s[1] * k / 6
        out.append((0.010, np.array([r + np.array([-0.04, 0.21]), r + np.array([-0.12, 0.27 + dl * 0.55])])))
        r2 = s[2] * (1 - k / 7) + s[1] * k / 7
        out.append((0.010, np.array([r2 + np.array([0, -0.2]), r2 + np.array([-0.08, -0.25 - vl * 0.6])])))
    return out, [(0.034, c + hd * 0.03 + nr * 0.055)]


MARKS = dict(lizard=marks_lizard, goose=marks_goose, fish=marks_fish)
COARSE = {k: list(splits(k, step=10)) for k in ("p1", "p3")}


def shape(kind, p):
    return lizard_shape(p) if kind == "lizard" else shape_of(kind, p)


def drawn(d):
    p, sym, kind = d["pose"], d["sym"], d["kind"]
    sh = shape(kind, p)
    w = ccw(outline(sh))
    T, W = tile(w, sym, tuple(d["split"]), d["start"])
    src = P(W)
    u, idx = np.unique(np.round(src, 6), axis=0, return_index=True)
    warp = RBFInterpolator(src[idx], (P(T) - P(W))[idx], kernel="thin_plate_spline", smoothing=1e-4)
    lines, dots = MARKS[kind](p)
    go = lambda q: np.atleast_2d(q) + warp(np.atleast_2d(q))
    poly = Polygon(P(T)).buffer(-0.012)
    keep = []
    for wd, l in lines:
        l = curve(l, 24) if len(l) < 8 else np.array(l)
        l = go(l)
        g = LineString(l).intersection(poly)
        for part in [g] if g.geom_type == "LineString" else getattr(g, "geoms", []):
            if part.length > 0.03:
                keep.append([wd, [[round(a, 4), round(b, 4)] for a, b in part.coords]])
    f = lambda q: [round(q[0], 4), round(q[1], 4)]
    return dict(sym=sym, split=d["split"], outline=[f(q) for q in P(T)], lines=keep, dots=[[r, f(go(q)[0])] for r, q in dots])


def search(kind, sym, seed, seconds):
    rng = np.random.default_rng(seed)
    started = time.time()
    least = 9
    rest, spread = (np.array(REST), 0.2) if kind == "lizard" else (np.array(FLAT[kind][1]), FLAT[kind][2] * 1.3)
    reach = np.full(len(rest), 9.0) if kind == "lizard" else np.array(BOX[kind])
    cost = lizard_cost if kind == "lizard" else (lambda q: flat_cost(kind, q, sym))
    middle, wide = rest + rng.normal(0, spread, len(rest)), np.full(len(rest), spread)
    weight = np.log(8) - np.log(np.arange(1, 8))
    weight /= weight.sum()
    while time.time() - started < seconds:
        tried = [np.clip(middle + rng.normal(0, 1, len(rest)) * wide, rest - reach, rest + reach) for _ in range(26)]
        costs = [cost(q) for q in tried]
        order = np.argsort(costs)[:7]
        best = np.array([tried[k] for k in order])
        wide = np.clip(0.8 * wide + 0.25 * np.sqrt((weight[:, None] * (best - middle) ** 2).sum(0)), 0.005, 0.4)
        middle = (weight[:, None] * best).sum(0)
        if costs[order[0]] < least:
            least, pose = costs[order[0]], best[0]
    _, split, start = fit(ccw(outline(shape(kind, pose))), sym)
    return dict(kind=kind, sym=sym, split=[int(k) for k in split], start=start, pose=[float(a) for a in pose]), least


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(search(sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]))))
    else:
        poses = json.loads((HERE / "poses.json").read_text())
        (HERE / "beasts.json").write_text(json.dumps({name: drawn(found) for name, found in poses.items()}))
