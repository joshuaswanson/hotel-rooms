"""Grooms fur strand by strand onto a sculpted cat, posed with blinking eyelids and turning ears."""

import math

import bpy
import numpy as np
from kit import ROOT
from mathutils import Matrix, Vector

SOURCE = ROOT / "assets" / "cat" / "cat.glb"
FLOOR = 0.05
STRANDS = 620_000
POINTS = 6


def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def ripple(points, scale, seed):
    """Cheap smooth vector noise for clumps and stray hairs."""
    generator = np.random.default_rng(seed)
    total = np.zeros_like(points)
    for octave in range(4):
        directions = generator.normal(size=(3, 3)) * scale * 1.7**octave
        total += np.sin(points @ directions.T + generator.random(3) * 6.28) / 1.5**octave
    return total / 2.2


class Cat:
    """The head looks along -X in its own units; a unit is about nine centimetres of real cat."""

    def __init__(self):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SOURCE))
        bpy.context.view_layer.update()
        fresh = [o for o in bpy.data.objects if o not in before]
        body = next(o for o in fresh if o.type == "MESH" and o.name.startswith("body"))
        eyes = next(o for o in fresh if o.type == "MESH" and o.name.startswith("Eyes"))
        self.image = next(n.image for n in body.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.outputs["Color"].is_linked and n.outputs["Color"].links[0].to_socket.name == "Base Color")
        self.read_eyes(eyes)
        self.read_body(body)
        for obj in fresh:
            bpy.data.objects.remove(obj)

    def read_eyes(self, eyes):
        points = np.array([eyes.matrix_world @ v.co for v in eyes.data.vertices])
        self.eyes = []
        for side in (-1, 1):
            half = points[(points[:, 1] - np.median(points[:, 1])) * side > 0]
            system = np.c_[2 * half, np.ones(len(half))]
            solution = np.linalg.lstsq(system, (half**2).sum(1), rcond=None)[0]
            centre = solution[:3]
            self.eyes.append((centre, math.sqrt(solution[3] + centre @ centre)))
        self.middle = (self.eyes[0][0] + self.eyes[1][0]) / 2

    def read_body(self, body):
        mesh = body.data
        mesh.calc_loop_triangles()
        self.vertices = np.array([body.matrix_world @ v.co for v in mesh.vertices])
        self.faces = np.array([t.vertices for t in mesh.loop_triangles])
        loops = np.array([t.loops for t in mesh.loop_triangles])
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[0].data.foreach_get("uv", uv)
        self.uv = uv.reshape(-1, 2)[loops]
        front = (np.abs(self.vertices[:, 1] - self.middle[1]) < 0.06) & (self.vertices[:, 2] > self.middle[2] - 0.5) & (self.vertices[:, 2] < self.middle[2])
        self.nose = self.vertices[front][np.argmin(self.vertices[front][:, 0])]
        width, height = self.image.size
        pixels = np.empty(width * height * 4, np.float32)
        self.image.pixels.foreach_get(pixels)
        encoded = pixels.reshape(height, width, 4)[..., :3]
        linear = np.where(encoded < 0.04045, encoded / 12.92, ((encoded + 0.055) / 1.055) ** 2.4)
        grey = linear.mean(-1, keepdims=True)
        self.pixels = np.clip(grey + (linear - grey) * 1.15, 0.002, 1)

    def colour(self, uv):
        height, width = self.pixels.shape[:2]
        return self.pixels[(uv[:, 1] % 1 * (height - 1)).astype(int), (uv[:, 0] % 1 * (width - 1)).astype(int)]

    def posed(self, blink=0.0, ears=(0.0, 0.0)):
        points = self.vertices.copy()
        for (centre, radius), turn in zip(self.eyes, ears):
            offset = points - centre
            distance = np.linalg.norm(offset, axis=1)
            elevation = np.arctan2(offset[:, 2], -offset[:, 0])
            near = 1 - smoothstep(1.02, 1.9, distance / radius)
            near *= smoothstep(-0.1, 0.35, -offset[:, 0] / radius)
            upper = elevation > -0.12
            swing = np.where(upper, -1.22, 0.5) * blink * near * np.clip(np.abs(elevation + 0.12) * 1.25, 0, 1.05)
            cos, sin = np.cos(swing), np.sin(swing)
            x, z = offset[:, 0], offset[:, 2]
            turned = np.c_[x * cos + z * sin, offset[:, 1], z * cos - x * sin]
            lift = np.maximum(np.linalg.norm(turned, axis=1, keepdims=True), radius * (1.0 + 0.035 * blink * near[:, None]))
            points = centre + unit(turned) * lift
        slim = smoothstep(-0.62, -0.2, points[:, 0]) * smoothstep(0.55, 0.85, points[:, 2]) * (1 - smoothstep(1.5, 1.75, points[:, 2]))
        points[:, 1] = self.middle[1] + (points[:, 1] - self.middle[1]) * (1 - 0.24 * slim)
        side = np.sign(points[:, 1] - self.middle[1])
        crown = self.middle[2] + 0.42
        for sign, turn in zip((-1, 1), ears):
            if not turn:
                continue
            weight = smoothstep(crown, crown + 0.28, points[:, 2]) * (side == sign)
            pivot = np.array([points[weight > 0.5][:, 0].mean(), points[weight > 0.5][:, 1].mean()])
            angle = weight * turn * sign
            dx, dy = points[:, 0] - pivot[0], points[:, 1] - pivot[1]
            points[:, 0] = pivot[0] + dx * np.cos(angle) - dy * np.sin(angle)
            points[:, 1] = pivot[1] + dx * np.sin(angle) + dy * np.cos(angle)
            points[:, 2] -= weight * abs(turn) * 0.05
        return points

    def build(self, matrix: Matrix, blink=0.0, ears=(0.0, 0.0)):
        points = self.posed(blink, ears)
        made = [self.skin(points, matrix), self.fur(points, matrix), self.whiskers(points, matrix)]
        return made + [self.eyeball(centre, radius, matrix) for centre, radius in self.eyes]

    def skin(self, points, matrix):
        mesh = bpy.data.meshes.new("cat_skin")
        mesh.from_pydata(points.tolist(), [], self.faces.tolist())
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", self.uv.astype(np.float32).ravel())
        mesh.shade_smooth()
        mat = bpy.data.materials.new("cat_skin")
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        picture = nodes.new("ShaderNodeTexImage")
        picture.image = self.image
        links.new(picture.outputs["Color"], shader.inputs["Base Color"])
        grain = nodes.new("ShaderNodeTexVoronoi")
        grain.inputs["Scale"].default_value = 85
        place = nodes.new("ShaderNodeNewGeometry")
        links.new(place.outputs["Position"], grain.inputs["Vector"])
        relief = nodes.new("ShaderNodeBump")
        relief.inputs["Strength"].default_value = 0.35
        relief.inputs["Distance"].default_value = 0.01
        links.new(grain.outputs["Distance"], relief.inputs["Height"])
        links.new(relief.outputs["Normal"], shader.inputs["Normal"])
        shader.inputs["Roughness"].default_value = 0.42
        shader.inputs["Subsurface Weight"].default_value = 0.6
        shader.inputs["Subsurface Radius"].default_value = (0.25, 0.09, 0.05)
        shader.inputs["Subsurface Scale"].default_value = 0.35
        mesh.materials.append(mat)
        return self.link("cat_skin", mesh, matrix)

    @staticmethod
    def link(name, data, matrix):
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = matrix
        return obj

    def eyeball(self, centre, radius, matrix):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=radius * 0.985)
        obj = bpy.context.object
        obj.data.shade_smooth()
        obj.matrix_world = matrix @ Matrix.Translation(centre)
        obj.name = "cat_eye"
        mat = bpy.data.materials.get("cat_eye") or bpy.data.materials.new("cat_eye")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
        obj.data.materials.append(mat)
        return obj

    def fur(self, points, matrix):
        generator = np.random.default_rng(5)
        corners = points[self.faces]
        rest = self.vertices[self.faces]
        cross = np.cross(rest[:, 1] - rest[:, 0], rest[:, 2] - rest[:, 0])
        area = np.linalg.norm(cross, axis=1) / 2
        middle = rest.mean(1)
        reach = np.linalg.norm(middle - self.nose, axis=1)
        area = area * (middle[:, 2] > FLOOR) * (1 + 2.2 * (1 - smoothstep(0.2, 0.8, reach)) + 1.6 * smoothstep(1.6, 1.8, middle[:, 2]))
        chosen = generator.choice(len(area), STRANDS, p=area / area.sum())
        a, b = generator.random((2, STRANDS))
        flip = a + b > 1
        a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
        weights = np.stack([1 - a - b, a, b], 1)[..., None]
        vertex_normals = np.zeros_like(points)
        face_normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        for k in range(3):
            np.add.at(vertex_normals, self.faces[:, k], face_normals)
        vertex_normals = unit(vertex_normals)
        roots = (corners[chosen] * weights).sum(1)
        home = (rest[chosen] * weights).sum(1)
        normals = unit((vertex_normals[self.faces[chosen]] * weights).sum(1))
        tint = self.colour((self.uv[chosen] * weights).sum(1))

        reach = np.linalg.norm(home - self.nose, axis=1)
        across = np.abs(home[:, 1] - self.middle[1])
        height = home[:, 2] - self.middle[2]
        length = 0.022 + 0.085 * smoothstep(0.18, 0.95, reach)
        length += 0.13 * smoothstep(0.36, 0.56, across) * smoothstep(0.15, -0.35, height)
        length += 0.09 * smoothstep(-0.45, -0.9, height)
        ear = smoothstep(0.42, 0.62, height)
        length = length * (1 - ear) + 0.027 * ear
        inside = ear * smoothstep(0.25, 0.6, -normals[:, 0]) * smoothstep(0.02, 0.10, tint[:, 0] - tint[:, 1] + 0.05)
        keep = generator.random(STRANDS) > 0.72 * inside
        length = length * (1 + 2.2 * inside * (generator.random(STRANDS) < 0.4))
        for centre, radius in self.eyes:
            gap = np.linalg.norm(home - centre, axis=1) / radius
            length = np.minimum(length, 0.006 + 0.09 * smoothstep(1.0, 2.3, gap))
            keep &= ~((gap < 1.075) & (home[:, 0] < centre[0]))
        snout = np.abs(home - self.nose)
        bare = (snout[:, 1] < 0.075) & (home[:, 2] > self.nose[2] - 0.055) & (home[:, 2] < self.nose[2] + 0.05) & (snout[:, 0] < 0.05)
        keep &= ~bare

        away = home - self.nose
        lean = unit(away) + np.c_[np.zeros(STRANDS), np.zeros(STRANDS), -1.5 * smoothstep(-0.15, -0.7, height)]
        lean = lean * (1 - ear[:, None]) + ear[:, None] * np.array([0.1, 0, 1.0])
        lean += 0.22 * ripple(home, 9, 1) + 0.12 * ripple(home, 34, 2) + generator.normal(size=lean.shape) * 0.10
        along = unit(lean - normals * (lean * normals).sum(1, keepdims=True))
        length *= generator.uniform(0.55, 1.12, STRANDS)
        rise = 0.36 + 0.16 * generator.random(STRANDS)

        roots, normals, along, length, rise, tint = (v[keep] for v in (roots, normals, along, length, rise, tint))
        count = len(roots)
        steps = np.linspace(0, 1, POINTS)
        strands = np.empty((count, POINTS, 3))
        for k, t in enumerate(steps):
            strands[:, k] = roots + length[:, None] * (along * (t * 0.92) + normals * (rise * (t - 0.52 * t * t))[:, None])
        radius = 0.0017 * (1 - 0.88 * steps**1.6)
        shade = generator.uniform(0.82, 1.14, (count, 1))
        return self.hair("cat_fur", strands, np.tile(radius, count), np.clip(tint * shade, 0, 1), matrix, 0.34)

    def hair(self, name, strands, radius, colours, matrix, roughness):
        count, points = strands.shape[:2]
        curves = bpy.data.hair_curves.new(name)
        curves.add_curves([points] * count)
        curves.attributes["position"].data.foreach_set("vector", strands.astype(np.float32).ravel())
        if "radius" not in curves.attributes:
            curves.attributes.new("radius", "FLOAT", "POINT")
        curves.attributes["radius"].data.foreach_set("value", radius.astype(np.float32))
        curves.attributes.new("tint", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[colours, np.ones(count)].astype(np.float32).ravel())
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        output, shader, attribute = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeBsdfHairPrincipled"), nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = "tint"
        shader.parametrization = "COLOR"
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Radial Roughness"].default_value = 0.5
        shader.inputs["Random Roughness"].default_value = 0.2
        links.new(attribute.outputs["Color"], shader.inputs["Color"])
        links.new(shader.outputs[0], output.inputs["Surface"])
        curves.materials.append(mat)
        return self.link(name, curves, matrix)

    def whiskers(self, points, matrix):
        generator = np.random.default_rng(12)
        strands = []
        steps = np.linspace(0, 1, 16)[:, None]

        def nearest(target):
            return points[np.argmin(np.linalg.norm(points - target, axis=1))]

        for side in (-1, 1):
            for row in range(4):
                for column in range(4):
                    root = nearest(self.nose + np.array([0.05 + column * 0.035, side * (0.10 + column * 0.042), -0.07 - row * 0.032]))
                    direction = unit(np.array([0.12 + 0.1 * column - 0.25, side * 1.0, 0.24 - 0.17 * row + generator.normal() * 0.05]))
                    size = generator.uniform(0.62, 1.0) * (0.75 + 0.1 * column)
                    droop = np.array([0.22, 0, -0.26])
                    strands.append(root + direction * steps * size + droop * steps**2 * size * generator.uniform(0.6, 1.2))
            centre, radius = self.eyes[0 if side < 0 else 1]
            for k in range(5):
                root = nearest(centre + np.array([-0.05, side * (0.02 + 0.03 * k), radius * 1.45]))
                direction = unit(np.array([-0.35, side * (0.25 + 0.16 * k), 0.9]))
                strands.append(root + direction * steps * generator.uniform(0.25, 0.42) + np.array([0.12, side * 0.08, -0.05]) * steps**2)
        strands = np.array(strands)
        radius = 0.0042 * (1 - 0.93 * steps[:, 0] ** 0.9)
        return self.hair("cat_whiskers", strands, np.tile(radius, len(strands)), np.full((len(strands), 3), 0.86), matrix, 0.2)
