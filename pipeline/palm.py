"""Coconut palms grown leaflet by leaflet: ringed trunks, arching fronds and hanging nuts."""

import math
import random

import bpy
import numpy as np
from coconut import green_nut
from kit import material, mesh_object
from mathutils import Matrix, Vector


def trunk_path(base, height, lean, curl, steps=90):
    """A palm leans out for light, then turns back up towards the sky."""
    out = Vector((math.cos(lean), math.sin(lean), 0))
    return [Vector(base) - Vector((0, 0, 0.3)) + out * (curl * height * (1 - (1 - t) ** 2.1) * 0.62) + Vector((0, 0, height * t)) for t in np.linspace(0, 1, steps)]


def trunk(path, rng, bark, girth=0.15, sides=28):
    vertices, faces, uvs = [], [], []
    travelled = 0.0
    for k, point in enumerate(path):
        t = k / (len(path) - 1)
        ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        right = ahead.cross(Vector((0.3, 1, 0))).normalized()
        front = ahead.cross(right)
        if k:
            travelled += (point - path[k - 1]).length
        swell = 0.95 * math.exp(-t * 16) + 0.30 * math.exp(-(((t - 0.985) / 0.035) ** 2))
        ring = 0.035 * abs(math.sin(k * math.pi / 2.0 + 0.6)) + 0.02 * rng.uniform(-1, 1)
        radius = girth * (1 - 0.36 * t) * (1 + swell + ring)
        for j in range(sides + 1):
            angle = j / sides * math.tau
            bump = 1 + 0.03 * math.sin(angle * 5 + k * 0.4) + 0.35 * math.exp(-t * 26) * abs(math.sin(angle * 3.5))
            vertices.append(point + (right * math.cos(angle) + front * math.sin(angle)) * radius * bump)
            uvs.append((j / sides, travelled / 1.05))
    row = sides + 1
    for k in range(len(path) - 1):
        for j in range(sides):
            a = k * row + j
            faces.append((a, a + 1, a + row + 1, a + row))
    return mesh_object("palm_trunk", vertices, faces, uvs, bark)


def frond(origin, azimuth, rise, length, rng, green, stalk, droop=1.0, fine=True):
    """A midrib bending under its own weight, with folded leaflets hanging from both sides."""
    out, up = Vector((math.cos(azimuth), math.sin(azimuth), 0)), Vector((0, 0, 1))
    steps, pairs, nodes = (48, 74, 6) if fine else (12, 30, 2)
    spine, tangent = [Vector(origin)], []
    twist = rng.uniform(-0.5, 0.5)
    for k in range(steps):
        t = k / steps
        pitch = rise - droop * (0.25 * t + 1.75 * t**1.9)
        direction = (out * math.cos(pitch) + up * math.sin(pitch)).normalized()
        tangent.append(direction)
        spine.append(spine[-1] + direction * length / steps)
    tangent.append(tangent[-1])
    across = Vector((-math.sin(azimuth), math.cos(azimuth), 0))

    vertices, faces, uvs = [], [], []
    for k in range(steps + 1):
        t = k / steps
        width = 0.034 * (1 - t) ** 0.8 + 0.004 + 0.06 * math.exp(-t * 22)
        above = across.cross(tangent[k]).normalized() * -1
        for offset, lift in ((-1, 0), (0, 0.55), (1, 0), (0, -0.7)):
            vertices.append(spine[k] + across * offset * width + above * lift * width)
            uvs.append((0.5 + 0.5 * offset, t * 6))
    for k in range(steps):
        for j in range(4):
            a, b = k * 4 + j, k * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    rib = mesh_object("palm_rib", vertices, faces, uvs, stalk)

    vertices, faces, uvs = [], [], []
    for k in range(pairs):
        t = 0.13 + 0.865 * (k / (pairs - 1)) ** 0.94
        spot = t * steps
        i = min(int(spot), steps - 1)
        root = spine[i].lerp(spine[i + 1], spot - i)
        forward = tangent[i]
        above = (across.cross(forward) * -1).normalized()
        reach = length * 0.235 * (0.30 + 0.70 * min(1, t / 0.34) ** 0.7) * (1 - 0.72 * max(0, (t - 0.45) / 0.55) ** 1.7)
        for side in (-1, 1):
            if rng.random() < 0.035:
                continue
            size = reach * rng.uniform(0.86, 1.1)
            sweep = 0.42 + 0.75 * t + rng.uniform(-0.07, 0.07)
            aim = across * side * math.cos(sweep) + forward * math.sin(sweep) + above * (0.32 - 0.25 * t + rng.uniform(-0.12, 0.12))
            aim = (Matrix.Rotation(twist * t, 3, forward) @ aim).normalized()
            flat = aim.cross(above).normalized()
            breadth = (0.020 + 0.012 * math.sin(math.pi * min(t * 1.3, 1))) * (1 if fine else 2.4)
            tint = rng.random()
            start = len(vertices)
            point, heading = root.copy(), aim.copy()
            for n in range(nodes + 1):
                s = n / nodes
                wide = breadth * (0.45 + 0.55 * min(s * 6, 1)) * (1 - s**2.6) + 0.0008
                keel = heading.cross(flat).normalized() * wide * 0.62
                vertices += [point - flat * wide - keel * 0.5, point + keel * 0.5, point + flat * wide - keel * 0.5]
                uvs += [(tint, s), (tint, s), (tint, s)]
                heading = (heading + Vector((0, 0, -1)) * (0.10 + 0.34 * s) * droop * rng.uniform(0.75, 1.2)).normalized()
                point = point + heading * size / nodes
            for n in range(nodes):
                a = start + n * 3
                faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    return [rib, mesh_object("palm_leaf", vertices, faces, uvs, green, 40)]


def palm(base, height, lean, curl, seed, mats, fronds=27, size=3.5, fine=True):
    """Everything of one tree, as a list of objects."""
    rng = random.Random(seed)
    path = trunk_path(base, height, lean, curl, 90 if fine else 16)
    made = [trunk(path, rng, mats["bark"], 0.12 + height * 0.006, 28 if fine else 8)]
    crown = path[-1] + Vector((0, 0, 0.05))
    for k in range(fronds):
        age = k / (fronds - 1)
        azimuth = k * 2.39996 + rng.uniform(-0.15, 0.15)
        rise = 1.38 - 1.75 * age**0.85 + rng.uniform(-0.08, 0.08)
        old = age > 0.9
        made += frond(crown - Vector((0, 0, 0.18 * age)), azimuth, rise, size * (0.62 + 0.38 * math.sin(math.pi * min(age + 0.28, 1) * 0.72)) * rng.uniform(0.92, 1.06), rng, mats["dry"] if old else mats["leaf"], mats["dry"] if old else mats["stalk"], droop=0.75 + 0.55 * age, fine=fine)
    for k in range(rng.randint(5, 9)):
        angle = k * 2.1 + rng.uniform(-0.3, 0.3)
        spot = crown + Vector((math.cos(angle) * 0.24, math.sin(angle) * 0.24, -0.26 - 0.12 * rng.random()))
        made += green_nut(spot, 0.115 * rng.uniform(0.85, 1.1), (rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, 120)), seed * 10 + k, fine)
    return made


def foliage(name, young, old, glow=0.5):
    """Leaf that brightens when the sun is behind it, varied from leaflet to leaflet."""
    mat = material(name, young, 0.36)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    uv, split, ramp = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*young, 1), (*old, 1)
    clear, mix = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    links.new(uv.outputs["UV"], split.inputs[0])
    links.new(split.outputs["X"], ramp.inputs[0])
    links.new(ramp.outputs[0], shader.inputs["Base Color"])
    links.new(ramp.outputs[0], clear.inputs["Color"])
    mix.inputs[0].default_value = glow
    links.new(shader.outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    return mat


def palm_materials():
    return {
        "bark": material("palmbark", scan="palm_tree_bark", tile=1.0),
        "leaf": foliage("palmleaf", (0.055, 0.135, 0.018), (0.15, 0.22, 0.03)),
        "dry": foliage("palmdry", (0.30, 0.19, 0.075), (0.42, 0.29, 0.12), 0.35),
        "stalk": material("palmstalk", (0.24, 0.27, 0.06), 0.45),
    }
