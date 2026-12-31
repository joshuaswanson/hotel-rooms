"""Things that are not fixed down: each becomes an object of its own, along with what it takes to throw it about."""

import math
from itertools import product

import bpy
from corridor_door import join_leaf
from mathutils import Vector

NAME = "loose_"
pieces, known, wedged = [], [], []
#: Ways in which to look for the outermost points of a thing.
WAYS = [Vector((math.sqrt(max(1 - z * z, 0)) * math.cos(a), math.sqrt(max(1 - z * z, 0)) * math.sin(a), z)) for k in range(110) for z, a in [(1 - 2 * (k + 0.5) / 110, k * math.pi * (3 - math.sqrt(5)))]]
WAYS += [Vector(way).normalized() for way in product((-1, 0, 1), repeat=3) if any(way)]


def made_since(before):
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def solidified(parts):
    """Their modifiers, which joining would mix up, made part of the mesh."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in parts:
        if obj.modifiers:
            obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
            obj.modifiers.clear()
        elif obj.data.users > 1:
            obj.data = obj.data.copy()
    return parts


def corners(parts):
    bpy.context.view_layer.update()
    spots = [obj.matrix_world @ vertex.co for obj in parts for vertex in obj.data.vertices]
    found = {max(range(len(spots)), key=lambda k: spots[k].dot(way)) for way in WAYS}
    return [spots[k] for k in sorted(found)]


def let_go(name, groups, mass, floats, trim=()):
    """`groups` are the parts in convex lots, `trim` whatever is too slight to touch anything. `floats` is how many times its own weight of water it pushes aside."""
    parts = solidified([*(o for lot in groups for o in lot), *trim])
    hulls = [corners(lot) for lot in groups]
    low, high = [Vector([pick(p[k] for hull in hulls for p in hull) for k in range(3)]) for pick in (min, max)]
    middle = (low + high) / 2
    pieces.append(join_leaf(parts, NAME + name, middle))
    known.append({"name": NAME + name, "at": middle, "hulls": hulls, "mass": mass, "floats": floats})


def stay(parts):
    """Fixed, but in the way of what is not."""
    wedged.append(corners(parts))


def cloth(name, parts, spot, columns, rows, thick, stiff=0.15, within=lambda _: True):
    """`spot(s, t)` is where the cloth lies at rest; it hangs together at `columns` by `rows` knots."""
    knots = [spot(i / columns, j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    middle = sum(knots, Vector()) / len(knots)
    pieces.append(join_leaf(solidified(parts), NAME + name, middle))
    known.append({"name": NAME + name, "at": middle, "knots": [p if within(p) else None for p in knots], "columns": columns + 1, "thick": thick, "stiff": stiff})


def hung(name, parts, peg, out):
    pieces.append(join_leaf(solidified(parts), NAME + name, peg))
    known.append({"name": NAME + name, "at": peg, "out": out})


def adrift():
    return pieces
