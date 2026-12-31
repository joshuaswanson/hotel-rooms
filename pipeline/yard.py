"""The snow outside the cabin window, shared by the room and the painted forest behind it."""

from festive import snowman, strip
from kit import *

LAMP_POST = (12.3, 2.1)


def ground(u, v):
    drift = 0.34 * noise.noise(Vector((u * 0.16, v * 0.13, 2.0))) + 0.1 * noise.noise(Vector((u * 0.55, v * 0.4, 5.0)))
    bank = 0.42 * math.exp(-(((u - 8.5) / 0.75) ** 2)) * (0.75 + 0.5 * noise.noise(Vector((v * 0.7, 0, 1))))
    rise = 0.05 * max(0, u - 15) + 0.0016 * max(0, u - 15) ** 2
    return -0.42 + drift + bank + rise


def snowfield(u0, u1, v0, v1, step, mat):
    columns, rows = round((u1 - u0) / step), round((v1 - v0) / step)
    vertices, uvs, faces = [], [], []
    for i in range(columns + 1):
        for j in range(rows + 1):
            u, v = u0 + (u1 - u0) * i / columns, v0 + (v1 - v0) * j / rows
            ripple = 0.012 * noise.noise(Vector((u * 2.6, v * 1.3, 4))) + 0.005 * noise.noise(Vector((u * 9, v * 6, 1)))
            vertices.append((u, v, ground(u, v) + ripple))
            uvs.append((u / 2.2, v / 2.2))
    for i in range(columns):
        for j in range(rows):
            a = i * (rows + 1) + j
            faces.append((a, a + rows + 1, a + rows + 2, a + 1))
    return mesh_object("snowfield", vertices, faces, uvs, mat)


def drifted(points, width, depth, mat, seed=0):
    """Snow settled along the top of something."""
    points = [Vector(p) for p in points]
    vertices, uvs, faces = [], [], []
    for k, point in enumerate(points):
        ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        across = ahead.cross(Vector((0, 0, 1))).normalized()
        end = min(1, min(k, len(points) - 1 - k) / 1.5 + 0.12)
        lump = 0.75 + 0.5 * noise.noise(point * 3.1 + Vector((seed, 0, 0)))
        for j in range(9):
            t = j / 8 * math.pi
            vertices.append(point + across * math.cos(t) * width / 2 * (0.8 + 0.2 * end) + Vector((0, 0, math.sin(t) ** 0.7 * depth * lump * end - 0.004)))
            uvs.append((k * 0.05, j * 0.05))
    for k in range(len(points) - 1):
        for j in range(8):
            a = k * 9 + j
            faces.append((a, a + 1, a + 10, a + 9))
    return mesh_object("drift", vertices, faces, uvs, mat)


def yard(snow):
    snowfield(8.46, 16.5, -11, 11, 0.12, snow)
    x, y = LAMP_POST
    base = ground(x, y) - 0.12
    scanned("street_lamp_01", (x, y, base), (0, 0, 20), 0.86)
    light("POINT", (x, y, base + 2.95), 130, (1, 0.6, 0.27), 0.09)
    drifted([(x + 0.13 * math.cos(t), y + 0.13 * math.sin(t), base + 3.13) for t in [k / 12 * math.tau for k in range(13)]], 0.14, 0.06, snow)
    snowman((10.75, -0.75, ground(10.75, -0.75) - 0.02), 165, snow)
    wood = material("yard_rail", scan="weathered_planks", tile=1.0, mapping="grain")
    posts = [Vector((14.6 + 0.12 * math.sin(k * 2.1), -10 + 2.0 * k, 0)) for k in range(11)]
    for k, post in enumerate(posts):
        post.z = ground(post.x, post.y)
        box((0.11, 0.1, 1.2), post + Vector((0, 0, 0.35)), wood, rot=(2 * math.sin(k * 3), 2 * math.cos(k * 5), 8 * math.sin(k)), bevel=0.012)
        drifted([post + Vector((0, d, 0.945)) for d in (-0.07, -0.035, 0, 0.035, 0.07)], 0.14, 0.085, snow, k)
    for a, b in zip(posts, posts[1:]):
        for z in (0.36, 0.72):
            start, end = a + Vector((-0.03, 0, z)), b + Vector((-0.03, 0, z))
            tube([start, end], 0.042, wood, resolution=2, smooth_path=False)
            drifted([start.lerp(end, k / 14) + Vector((0, 0, 0.034)) for k in range(15)], 0.075, 0.045, snow, z * 9)
