"""Renders the nuclear bomb at 8 times game size: for the inventory, and
lying on the ground as the game's art camera sees it; each with its timer off
and ticking.

Usage: blender -b --python render.py -- <output folder>
"""

import math
import os
import sys

import bpy
from mathutils import Vector

SCALE = 8


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.device = "CPU"
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    scene.world = world
    return scene


def lamp(scene, energy, rotation, color=(1, 1, 1)):
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = energy
    sun.data.angle = math.radians(6)
    sun.data.color = color
    sun.rotation_euler = [math.radians(angle) for angle in rotation]
    scene.collection.objects.link(sun)


def paint(name, color, worn, metallic=0.2, roughness=0.5, wear=0.5, scale=0.09, glow=0.0):
    """Paint that flakes off to `worn` in patches, with dents."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    where = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8
    noise.inputs["Roughness"].default_value = 0.7
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = wear
    ramp.color_ramp.elements[0].color = (*color, 1)
    ramp.color_ramp.elements[1].position = wear + 0.09
    ramp.color_ramp.elements[1].color = (*worn, 1)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 1.5
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if glow > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def add(scene, parent, name, verts, faces, mat, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = smooth
    thing = bpy.data.objects.new(name, mesh)
    thing.parent = parent
    scene.collection.objects.link(thing)
    return thing


def lathe(scene, parent, name, profile, mat, sides=64):
    """`profile`: (x, radius) pairs turned round the x axis."""
    verts = [(x, r * math.cos(math.tau * i / sides), r * math.sin(math.tau * i / sides)) for x, r in profile for i in range(sides)]
    faces = [(row * sides + i, row * sides + (i + 1) % sides, (row + 1) * sides + (i + 1) % sides, (row + 1) * sides + i)
             for row in range(len(profile) - 1) for i in range(sides)]
    return add(scene, parent, name, verts, faces, mat)


def box(scene, parent, name, low, high, mat):
    (a, b, c), (d, e, f) = low, high
    verts = [(a, b, c), (d, b, c), (d, e, c), (a, e, c), (a, b, f), (d, b, f), (d, e, f), (a, e, f)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    thing = add(scene, parent, name, verts, faces, mat, smooth=False)
    bevel = thing.modifiers.new("bevel", "BEVEL")
    bevel.width = 0.6
    bevel.segments = 2
    return thing


def wire(scene, parent, points, mat, radius):
    curve = bpy.data.curves.new("wire", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    line = curve.splines.new("NURBS")
    line.points.add(len(points) - 1)
    for point, at in zip(line.points, points):
        point.co = (*at, 1)
    line.use_endpoint_u = True
    line.order_u = 4
    curve.materials.append(mat)
    thing = bpy.data.objects.new("wire", curve)
    thing.parent = parent
    scene.collection.objects.link(thing)


def hull(x):
    """The radius of the body `x` from its middle, nose at +50."""
    if x > 0:
        return 24.0 * math.sqrt(max(0.0, 1 - (x / 50.0) ** 2.3))
    return 24.0 - 14.0 * (min(1.0, -x / 40.0)) ** 1.7


def bomb(scene, ticking):
    body = bpy.data.objects.new("bomb", None)
    scene.collection.objects.link(body)
    steel = (0.33, 0.32, 0.30)
    rust = (0.24, 0.11, 0.05)
    green = paint("green", (0.085, 0.105, 0.045), rust, wear=0.55, roughness=0.42)
    yellow = paint("yellow", (0.72, 0.43, 0.03), rust, wear=0.6, roughness=0.5)
    metal = paint("metal", steel, rust, metallic=0.75, roughness=0.35, wear=0.57)
    dark = paint("dark", (0.02, 0.02, 0.02), (0.05, 0.05, 0.05), roughness=0.6)

    band = (8.0, 27.0)
    steps = [-40 + 90 * i / 90 for i in range(91)]
    lathe(scene, body, "tail", [(x, hull(x)) for x in steps if x <= band[0]], green)
    lathe(scene, body, "band", [(band[0], hull(band[0]))] + [(x, hull(x) + 0.5) for x in steps if band[0] <= x <= band[1]] + [(band[1], hull(band[1]))], yellow)
    lathe(scene, body, "front", [(x, hull(x)) for x in steps if x >= band[1] and x <= 43], green)
    lathe(scene, body, "nose", [(42.5, hull(42.5) + 0.8)] + [(x, hull(x) + 0.8) for x in (43, 45, 47, 48.5, 49.5)] + [(51, 0)], metal)
    for x in (-14.0, 34.0):
        lathe(scene, body, "seam", [(x - 1.1, hull(x)), (x - 0.8, hull(x) + 1.1), (x + 0.8, hull(x) + 1.1), (x + 1.1, hull(x))], metal)

    # Tail: four fins in a square shroud.
    size = 21.0
    for angle in range(4):
        turn = angle * math.pi / 2
        c, s = math.cos(turn), math.sin(turn)
        spin = lambda y, z: (y * c - z * s, y * s + z * c)
        def plate(name, corners, thick, mat):
            verts = []
            for side in (-thick / 2, thick / 2):
                for x, y, z in corners:
                    if name == "fin":
                        verts.append((x, *spin(y * 1.0 + side * 0.7, z - side * 0.7)))
                    else:
                        verts.append((x, *spin(y + side, z)))
            n = len(corners)
            faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            add(scene, body, name, verts, faces, mat, smooth=False)
        plate("side", [(-62, size, -size), (-43, size, -size), (-43, size, size), (-62, size, size)], 1.6, green)
        plate("fin", [(-60, 3, 3), (-22, 13, 13), (-43, size, size), (-60, size, size)], 1.8, green)
    lathe(scene, body, "cone", [(-40, hull(-40)), (-52, 5), (-52.5, 0)], metal)

    # The radiation sign on the band, on the side that shows.
    facing = math.radians(14)
    middle = 0.5 * (band[0] + band[1])
    def on_band(r, a, lift=0.95):
        x = middle + r * math.cos(a)
        turn = facing + r * math.sin(a) / hull(middle)
        reach = hull(x) + lift
        return (x, -reach * math.cos(turn), reach * math.sin(turn))
    blades = [(0, 2.4, 0, math.tau)] + [(3.9, 9.0, math.pi / 2 + k * math.tau / 3 - math.pi / 6, math.pi / 2 + k * math.tau / 3 + math.pi / 6) for k in range(3)]
    for low, high, start, end in blades:
        n = 14
        verts = [on_band(r, start + (end - start) * i / n) for r in (low, high) for i in range(n + 1)]
        faces = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        add(scene, body, "sign", verts, faces, dark)

    # The timer: a box with a dial strapped on top, its wires into the hull.
    top = hull(-3) - 1.5
    box(scene, body, "timer", (-14, -10, top), (8, 9, top + 8), metal)
    for x in (-10.5, 4.5):
        lathe(scene, body, "strap", [(x - 1.6, hull(x) + 0.2), (x - 1.6, hull(x) + 1.0), (x + 1.6, hull(x) + 1.0), (x + 1.6, hull(x) + 0.2)], paint("strap", (0.12, 0.055, 0.03), (0.2, 0.1, 0.05), roughness=0.8))
    dial = Vector((-5, -0.5, top + 8))
    ring = lambda r, z: [(dial.x + r * math.cos(math.tau * i / 48), dial.y + r * math.sin(math.tau * i / 48), dial.z + z) for i in range(48)]
    def rings(name, rows, mat):
        verts = [v for r, z in rows for v in ring(r, z)]
        add(scene, body, name, verts, [(row * 48 + i, row * 48 + (i + 1) % 48, (row + 1) * 48 + (i + 1) % 48, (row + 1) * 48 + i) for row in range(len(rows) - 1) for i in range(48)], mat)
    rings("rim", [(8.4, 0), (8.4, 3.6), (7.6, 4.4), (6.7, 3.6), (6.7, 2.4)], paint("chrome", (0.6, 0.6, 0.58), rust, metallic=0.9, roughness=0.25, wear=0.66))
    lit = paint("lit", (1.0, 0.015, 0.005), (1.0, 0.015, 0.005), metallic=0, glow=0.9) if ticking else paint("face", (0.62, 0.56, 0.4), (0.45, 0.38, 0.25), metallic=0, roughness=0.7)
    rings("face", [(6.8, 2.5), (0.01, 2.5)], lit)
    for angle, length, width in ((0.9, 5.6, 0.75), (2.6, 3.8, 0.95)):
        c, s = math.cos(angle), math.sin(angle)
        corner = lambda along, across: (dial.x + along * c - across * s, dial.y + along * s + across * c, dial.z + 2.9)
        add(scene, body, "hand", [corner(-1, -width), corner(length, -width * 0.6), corner(length, width * 0.6), corner(-1, width)], [(0, 1, 2, 3)], dark)
    bulb = paint("bulb", (1.0, 0.02, 0.01) if ticking else (0.3, 0.02, 0.01), (0.3, 0.02, 0.01), metallic=0, roughness=0.15, wear=0.9, glow=1.6 if ticking else 0)
    knob = [(math.cos(t) * 2.3, math.sin(t) * 2.3) for t in [i * math.pi / 2 / 8 for i in range(9)]]
    verts = [(5.2 + r * math.cos(math.tau * i / 24), -5.5 + r * math.sin(math.tau * i / 24), top + 8 + z) for r, z in knob for i in range(24)]
    add(scene, body, "bulb", verts, [(row * 24 + i, row * 24 + (i + 1) % 24, (row + 1) * 24 + (i + 1) % 24, (row + 1) * 24 + i) for row in range(8) for i in range(24)], bulb)
    red = paint("red", (0.55, 0.03, 0.02), (0.3, 0.02, 0.02), metallic=0)
    blue = paint("blue", (0.05, 0.13, 0.4), (0.03, 0.08, 0.2), metallic=0)
    h = lambda x, a, lift: (x, -(hull(x) + lift) * math.cos(a), (hull(x) + lift) * math.sin(a))
    wire(scene, body, [(8, -6, top + 4), (14, -8, top + 9), (22, -12, top + 5), (29, -14, top - 3), h(33, 0.75, 0)], red, 1.0)
    wire(scene, body, [(8, -2, top + 4), (16, -2, top + 11), (26, -3, top + 6), h(33, 1.35, 3), h(36, 1.3, 0)], blue, 1.0)
    wire(scene, body, [(-14, -7, top + 4), (-21, -11, top + 7), (-28, -13, top - 4), h(-27, 0.6, 1.5), h(-24, 0.5, 0)], red, 1.0)
    return body


def shoot(scene, body, path, width, height, span, tilt, turn, shift=(0, 0)):
    """An orthographic picture `span` units wide, from `tilt` degrees down."""
    body.rotation_euler = turn
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_end = 5000
    look = math.radians(tilt)
    cam.rotation_euler = (math.pi / 2 - look, 0, 0)
    cam.location = Vector((shift[0], -math.cos(look) * 1000, math.sin(look) * 1000)) + Vector((0, math.sin(look), math.cos(look))) * shift[1]
    scene.render.resolution_x = width * SCALE
    scene.render.resolution_y = height * SCALE
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    folder = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(folder, exist_ok=True)
    for ticking in (False, True):
        name = "ticking" if ticking else "idle"
        scene = reset()
        body = bomb(scene, ticking)
        lamp(scene, 4.6, (38, 0, -40), (1.0, 0.95, 0.86))
        lamp(scene, 1.6, (60, 0, 110), (0.65, 0.75, 1.0))
        shoot(scene, body, os.path.join(folder, f"inventory_{name}.png"), 96, 64, 122, 24, (math.radians(-6), math.radians(-14), math.radians(22)), (-7, 1))
        scene = reset()
        body = bomb(scene, ticking)
        lamp(scene, 5.0, (52, 0, 125), (1.0, 0.95, 0.86))
        lamp(scene, 2.2, (40, 0, -50))
        shoot(scene, body, os.path.join(folder, f"ground_{name}.png"), 48, 36, 158, 30, (0, 0, math.radians(27)), (-6, 0))


main()
