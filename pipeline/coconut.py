"""Coconuts: green ones for the palms, dry husks and hairy shells for the sand."""

import random

from kit import *


def _nut(radius, mat, frame, rng, long, ridged, rough, segments, rings):
    vertices, faces, uvs = [], [], []
    offset = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    for j in range(rings + 1):
        polar = math.pi * j / rings
        for k in range(segments + 1):
            turn = math.tau * k / segments
            ring = math.sin(polar)
            swell = 1 + ridged * (math.cos(turn * 3) + 0.25 * math.cos(turn * 6)) * ring
            point = Vector((math.cos(turn) * ring * swell, math.sin(turn) * ring * swell, math.cos(polar) * long))
            point.z -= 0.10 * max(0, -math.cos(polar)) ** 6
            dent = rough * noise.noise(point * 2.3 + offset) + rough * 0.4 * noise.noise(Vector((math.cos(turn) * 9, math.sin(turn) * 9, point.z * 1.5)) + offset)
            vertices.append(frame @ (point * radius * (1 + dent)))
            uvs.append((k / segments * 2, j / rings))
    for j in range(rings):
        for k in range(segments):
            a = j * (segments + 1) + k
            faces.append((a, a + segments + 1, a + segments + 2, a + 1))
    return mesh_object("coconut", vertices, faces, uvs, mat, 60)


def _strands(radius, mat, frame, rng, count, long, reach, where=lambda z: True, loose=0.6):
    """Loose fibres that lie along the shell and lift off at their tips."""
    vertices, faces, uvs = [], [], []
    while len(vertices) < count * 7:
        polar, turn = math.acos(rng.uniform(-0.98, 0.98)), rng.uniform(0, math.tau)
        out = Vector((math.sin(polar) * math.cos(turn), math.sin(polar) * math.sin(turn), math.cos(polar)))
        if not where(out.z):
            continue
        along = (Vector((0, 0, -1)) - out * -out.z + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.55).normalized()
        across = out.cross(along).normalized() * rng.uniform(0.0007, 0.0014)
        size, lift = reach * rng.uniform(0.5, 1.3), rng.uniform(0.02, loose)
        start, tint = len(vertices), rng.random()
        foot = Vector((out.x, out.y, out.z * long)) * radius * 0.99
        for n in range(4):
            s = n / 3
            spot = foot + along * size * s + out * size * (lift * s * s - 0.45 * (size / radius) * s * s + 0.02)
            if n < 3:
                vertices += [frame @ (spot - across * (1 - 0.6 * s)), frame @ (spot + across * (1 - 0.6 * s))]
                uvs += [(tint, s), (tint + 0.02, s)]
            else:
                vertices.append(frame @ spot)
                uvs.append((tint, s))
        faces += [(start, start + 1, start + 3, start + 2), (start + 2, start + 3, start + 5, start + 4), (start + 4, start + 5, start + 6)]
    return mesh_object("fibres", vertices, faces, uvs, mat, 60)


def _cap(radius, mat, frame, long, rng, lobes=6):
    """The scaly calyx where the nut hung from its stalk."""
    vertices, faces, uvs = [], [], []
    for lobe in range(lobes):
        turn = lobe * math.tau / lobes + rng.uniform(-0.1, 0.1)
        start = len(vertices)
        size = rng.uniform(0.5, 0.62)
        for n in range(5):
            s = n / 4
            polar = 0.02 + size * s
            half = 0.62 * (1 - s**2.4) + 0.02
            for side in (-1, 0, 1):
                t = turn + side * half
                height = 1.035 + 0.02 * (lobe % 2) + 0.03 * s * (side == 0)
                vertices.append(frame @ (Vector((math.sin(polar) * math.cos(t), math.sin(polar) * math.sin(t), math.cos(polar) * long)) * radius * height))
                uvs.append((lobe * 0.17 + side * 0.06, s * 0.4))
        for n in range(4):
            a = start + n * 3
            faces += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
    return mesh_object("calyx", vertices, faces, uvs, mat, 60)


def _pose(at, rot):
    return Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def green_nut(at, radius, rot, seed, fine=True):
    rng, frame = random.Random(seed), _pose(at, rot)
    made = [_nut(radius, material("coconut", scan="huskgreen"), frame, rng, 1.24, 0.055, 0.03, 30 if fine else 9, 18 if fine else 6)]
    if fine:
        made.append(_cap(radius, material("coconutcap", scan="huskdry"), frame, 1.24, rng))
    return made


def dry_husk(at, radius, rot, seed):
    rng, frame = random.Random(seed), _pose(at, rot)
    husk = material("coconuthusk", scan="huskdry", bump=1.3)
    return [_nut(radius, husk, frame, rng, 1.26, 0.07, 0.09, 48, 30), _cap(radius, husk, frame, 1.26, rng), _strands(radius, husk, frame, rng, 260, 1.26, radius * 0.42, lambda z: z < -0.55 or rng.random() < 0.35)]


def hairy_shell(at, radius, rot, seed):
    rng, frame = random.Random(seed), _pose(at, rot)
    shell, pit = material("coconuthair", scan="huskhair", bump=1.6), material("coconuteye", (0.035, 0.018, 0.01), 0.8)
    made = [_nut(radius, shell, frame, rng, 1.08, 0.02, 0.05, 48, 30), _strands(radius, shell, frame, rng, 1100, 1.08, radius * 0.6, lambda z: z < 0.86, 0.06)]
    for k in range(3):
        turn = k * math.tau / 3
        out = Vector((math.sin(0.36) * math.cos(turn), math.sin(0.36) * math.sin(turn), math.cos(0.36) * 1.08))
        eye = sphere(radius * 0.115, (0, 0, 0), pit, segments=16, scale=(1, 1.15, 0.35))
        eye.matrix_world = frame @ Matrix.Translation(out * radius * 0.985) @ out.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1.15, 0.35, 1))
        made.append(eye)
    return made
