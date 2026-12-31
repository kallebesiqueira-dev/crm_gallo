"""Renders the 3D still lifes used on the landing page.

    pip install bpy==5.* && python frontend/art/render.py <out-dir> [scene ...]

Everything is modelled in code, so the set can be re-lit or resized without
a .blend file. Scenes: egg, pearl, nest, row, chat, quote, clock, cookie.
"""

import math
import random
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
SCALE = 1.0


def reset(width, height, transparent=False, samples=72):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.render.resolution_x, s.render.resolution_y = int(width * SCALE), int(height * SCALE)
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Punchy"
    sky(s)
    return s


def sky(s):
    """The camera sees night; polished surfaces reflect a sunrise."""
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links.new
    night = n["Background"]
    night.inputs[0].default_value = (0.012, 0.006, 0.022, 1)
    coords, axes, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    link(coords.outputs["Generated"], axes.inputs[0])
    lift = n.new("ShaderNodeMath")
    lift.operation = "MULTIPLY_ADD"
    lift.inputs[1].default_value = lift.inputs[2].default_value = 0.5
    link(axes.outputs["Z"], lift.inputs[0])
    link(lift.outputs[0], ramp.inputs[0])
    stops = ((0.0, (0.32, 0.09, 0.07)), (0.4, (0.55, 0.13, 0.08)), (0.52, (1.0, 0.34, 0.1)),
             (0.62, (1.0, 0.62, 0.3)), (0.78, (0.5, 0.2, 0.42)), (1.0, (0.12, 0.05, 0.3)))
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i, (at, color) in enumerate(stops):
        e = ramp.color_ramp.elements[0] if i == 0 else ramp.color_ramp.elements.new(at)
        e.position, e.color = at, (*color, 1)
    dawn_bg, mix, ray = n.new("ShaderNodeBackground"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
    dawn_bg.inputs[1].default_value = 0.95
    link(ramp.outputs[0], dawn_bg.inputs[0])
    link(ray.outputs["Is Glossy Ray"], mix.inputs[0])
    link(night.outputs[0], mix.inputs[1])
    link(dawn_bg.outputs[0], mix.inputs[2])
    link(mix.outputs[0], n["World Output"].inputs[0])


def material(name, color, rough=0.3, metal=0.0, **extra):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    for key, value in extra.items():
        p.inputs[key.replace("_", " ")].default_value = value
    return m


def gold():
    return material("gold", (1.0, 0.6, 0.14), 0.16, 1.0)


def porcelain(color=(0.9, 0.82, 0.76)):
    return material("porcelain", color, 0.22, 0, Coat_Weight=0.6, Coat_Roughness=0.05)


def ink():
    return material("ink", (0.02, 0.012, 0.035), 0.28, 0, Coat_Weight=0.5)


def smooth(o):
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def give(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def egg(at, size, m, tilt=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64)
    o = bpy.context.object
    for v in o.data.vertices:
        z = v.co.z
        taper = 1 - 0.16 * z - 0.05 * z * z
        v.co.x *= 0.76 * taper
        v.co.y *= 0.76 * taper
    o.scale = (size,) * 3
    o.location = at
    o.rotation_euler = tilt
    return give(smooth(o), m)


def rounded_box(at, dims, m, radius=0.1, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot)
    o = bpy.context.object
    o.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = radius, 10
    b.limit_method = "NONE"
    return give(smooth(o), m)


def cylinder(at, r, depth, m, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=r, depth=depth, location=at, rotation=rot)
    o = bpy.context.object
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, 6, "ANGLE"
    return give(smooth(o), m)


def torus(at, r, thick, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        location=at, rotation=rot, major_radius=r, minor_radius=thick, major_segments=160, minor_segments=24
    )
    return give(smooth(bpy.context.object), m)


def area(at, target, size, power, color, ratio=1.0):
    light = bpy.data.lights.new("l", "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = size, size * ratio
    light.energy, light.color = power, color
    o = bpy.data.objects.new("l", light)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


CORAL, AMBER, VIOLET = (1.0, 0.27, 0.15), (1.0, 0.62, 0.25), (0.36, 0.14, 1.0)


def dawn(target=(0, 0, 0.8), k=1.0):
    """Low sun on the left, night leaving on the right."""
    area((-5, -1.5, 1.8), target, 3.2, 620 * k, CORAL, 1.6)
    area((-2.4, -4.5, 5), target, 3.0, 430 * k, AMBER)
    area((5, -0.5, 2.6), target, 3.0, 640 * k, VIOLET, 1.8)
    area((0.5, 4.5, 3.4), target, 5.0, 520 * k, (1.0, 0.42, 0.3), 0.5)


def stage(m=None):
    """Seamless floor that curves up behind the subject."""
    verts, faces, n = [], [], 40
    for i in range(n + 1):
        t = i / n
        if t < 0.5:
            y, z = -14 + t * 2 * 20, 0
        else:
            a = (t - 0.5) * 2 * math.pi / 2
            y, z = 6 + 6 * math.sin(a), 6 - 6 * math.cos(a)
        verts += [(-26, y, z), (26, y, z)]
    for i in range(n):
        a = i * 2
        faces.append((a, a + 1, a + 3, a + 2))
    me = bpy.data.meshes.new("s")
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("s", me)
    bpy.context.collection.objects.link(o)
    return give(smooth(o), m or material("floor", (0.035, 0.018, 0.06), 0.34))


def camera(at, target, lens=70):
    c = bpy.data.cameras.new("c")
    c.lens = lens
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    c.dof.use_dof = True
    c.dof.focus_distance = (Vector(target) - Vector(at)).length
    c.dof.aperture_fstop = 4
    bpy.context.scene.camera = o


def scene_egg():
    reset(900, 1100, True, 96)
    egg((0, 0, 0), 1, gold(), (0, math.radians(8), 0))
    dawn((0, 0, 0), 1.1)
    area((-1.5, -4, 1.5), (0, 0, 0), 1.2, 160, (1, 0.9, 0.78), 2.4)
    camera((0, -8, 0.6), (0, 0, 0), 105)


def scene_pearl():
    reset(900, 1100, True, 96)
    egg((0, 0, 0), 1, porcelain((0.92, 0.85, 0.82)), (0, math.radians(-10), 0))
    dawn((0, 0, 0), 1.0)
    camera((0, -8, 0.6), (0, 0, 0), 105)


def scene_nest():
    reset(1200, 1200)
    stage()
    random.seed(7)
    mats = [ink(), gold(), material("copper", (0.85, 0.3, 0.16), 0.25, 1.0), ink(), ink()]
    for i in range(190):
        curve = bpy.data.curves.new("t", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = random.uniform(0.012, 0.028)
        curve.bevel_resolution = 4
        sp = curve.splines.new("NURBS")
        n = 9
        sp.points.add(n - 1)
        start, sweep = random.uniform(0, math.tau), random.uniform(0.9, 2.2)
        ring = random.uniform(1.0, 1.55)
        height = 0.08 + (ring - 1.0) * 1.15
        for k in range(n):
            a = start + sweep * k / (n - 1)
            r = ring + random.uniform(-0.09, 0.09)
            sp.points[k].co = (r * math.cos(a), r * math.sin(a), height + random.uniform(-0.1, 0.13), 1)
        sp.use_endpoint_u = True
        o = bpy.data.objects.new("t", curve)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mats[i % len(mats)])
    egg((0.05, -0.1, 0.92), 0.86, gold(), (0, math.radians(10), 0))
    egg((-0.66, 0.42, 0.66), 0.62, porcelain(), (0.2, math.radians(-24), 0))
    egg((0.7, 0.46, 0.64), 0.6, porcelain((0.24, 0.07, 0.85)), (0.2, math.radians(26), 0))
    dawn(k=1.1)
    camera((0, -8.4, 3.5), (0, 0, 0.62), 82)


def scene_row():
    reset(1920, 1000)
    stage()
    tints = [(0.92, 0.86, 0.82), (1.0, 0.42, 0.12), (0.95, 0.13, 0.07), (0.24, 0.07, 0.85)]
    for i, tint in enumerate(tints):
        x = -3.5 + i * 1.62
        size = 0.6 + i * 0.07
        cylinder((x, 0, 0.09 + i * 0.05), 0.62, 0.18 + i * 0.1, ink(), bevel=0.05)
        egg((x, 0, 0.17 + i * 0.1 + size * 0.98), size, porcelain(tint))
    cylinder((3.2, 0, 0.36), 0.86, 0.72, ink(), bevel=0.06)
    torus((3.2, 0, 0.72), 0.8, 0.02, gold())
    egg((3.2, 0, 0.72 + 1.02), 1.04, gold())
    dawn((0.4, 0, 0.8), 1.5)
    camera((0.1, -14.5, 2.7), (0.1, 0, 1.15), 52)


def scene_chat():
    reset(1200, 1200)
    stage()
    glass = material("glass", (0.36, 0.14, 1.0), 0.06, 0, Transmission_Weight=0.72, IOR=1.4, Coat_Weight=1.0)
    rounded_box((0.42, 0.5, 1.95), (2.3, 0.42, 1.36), glass, 0.2, (0, math.radians(3), math.radians(-10)))
    front = porcelain((0.98, 0.16, 0.07))
    rounded_box((-0.36, -0.42, 1.12), (2.36, 0.46, 1.34), front, 0.22, (0, math.radians(-3), math.radians(8)))
    egg((-1.2, -0.52, 0.42), 0.27, front, (0, math.radians(-150), 0))
    for i in range(3):
        a = math.radians(8)
        x = (i - 1) * 0.56
        egg((-0.36 + x * math.cos(a), -0.76 + x * math.sin(a), 1.12 + x * 0.05), 0.2, gold())
    dawn((0, 0, 1.2), 1.0)
    camera((0.4, -8.4, 2.5), (0, 0, 1.28), 76)


def scene_quote():
    reset(1200, 1200)
    stage()
    paper = material("paper", (0.86, 0.79, 0.74), 0.55)
    for i in range(5):
        rounded_box(
            (0.05 * i, 0.03 * i, 0.05 + i * 0.075), (2.2, 2.9, 0.045), paper, 0.02, (0, 0, math.radians(-15 + i * 6.5))
        )
    top = 0.05 + 4 * 0.075 + 0.04
    turn = math.radians(11)
    for i, width in enumerate((1.3, 0.95, 1.12, 0.7)):
        dx, dy = -0.85 + width / 2, 1.0 - i * 0.32
        x = 0.2 + dx * math.cos(turn) - dy * math.sin(turn)
        y = 0.12 + dx * math.sin(turn) + dy * math.cos(turn)
        rounded_box((x, y, top), (width, 0.1, 0.03), ink() if i else porcelain((0.98, 0.16, 0.07)), 0.014, (0, 0, turn))
    cylinder((0.62, -0.72, top + 0.05), 0.42, 0.12, gold(), bevel=0.04)
    torus((0.62, -0.72, top + 0.11), 0.33, 0.022, gold())
    egg((0.62, -0.72, top + 0.36), 0.27, gold())
    cylinder((-1.45, -0.5, 0.075), 0.075, 2.3, ink(), (math.radians(90), 0, math.radians(-16)), 0.02)
    torus((-1.57, -0.92, 0.075), 0.077, 0.016, gold(), (math.radians(90), 0, math.radians(-16)))
    dawn((0, 0, 0.4), 0.9)
    camera((1.0, -7.2, 5.6), (0.02, 0, 0.18), 74)


def scene_clock():
    reset(1200, 1200)
    stage()
    face_x = math.radians(90)
    cylinder((0, 0, 1.42), 1.06, 0.62, porcelain((0.98, 0.16, 0.07)), (face_x, 0, 0), 0.12)
    cylinder((0, -0.3, 1.42), 0.88, 0.08, porcelain((0.95, 0.88, 0.82)), (face_x, 0, 0), 0.02)
    torus((0, -0.33, 1.42), 0.92, 0.055, gold(), (face_x, 0, 0))
    for i in range(12):
        a = i * math.tau / 12
        length = 0.16 if i % 3 == 0 else 0.08
        rounded_box(
            (0.73 * math.sin(a), -0.355, 1.42 + 0.73 * math.cos(a)), (0.035, 0.02, length), ink(), 0.008, (0, a, 0)
        )
    for angle, length, width in ((-150, 0.42, 0.075), (0, 0.6, 0.05)):
        a = math.radians(angle)
        rounded_box(
            (length / 2 * math.sin(a), -0.39, 1.42 + length / 2 * math.cos(a)), (width, 0.03, length), ink(), 0.012, (0, a, 0)
        )
    egg((0, -0.42, 1.42), 0.085, gold())
    for side in (-1, 1):
        tilt = math.radians(34) * side
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.44)
        bell = bpy.context.object
        for v in bell.data.vertices:
            v.co.z = max(v.co.z, 0) * 0.92
        bell.location = (1.06 * math.sin(tilt) * 1.16, 0, 1.42 + 1.06 * math.cos(tilt) * 1.16)
        bell.rotation_euler = (0, tilt, 0)
        give(smooth(bell), gold())
        egg((bell.location.x + 0.45 * math.sin(tilt), 0, bell.location.z + 0.45 * math.cos(tilt)), 0.07, ink())
        cylinder((0.68 * side, 0, 0.32), 0.075, 0.74, gold(), (0, math.radians(-30) * side, 0), 0.03)
    # The comb: three drops, the biggest in the middle.
    comb = porcelain((0.9, 0.12, 0.1))
    for x, size, lean in ((-0.17, 0.2, -18), (0, 0.27, 0), (0.17, 0.2, 18)):
        egg((x, 0, 2.62 + size * 0.5), size, comb, (0, math.radians(lean), 0))
    dawn((0, 0, 1.4), 1.0)
    camera((1.7, -8.6, 2.3), (0, 0, 1.52), 70)


def scene_cookie():
    """A biscuit in the shape of an egg, with a bite out of it."""
    reset(900, 900, True, 96)
    dough = material("dough", (0.72, 0.33, 0.12), 0.62, 0, Coat_Weight=0.12, Coat_Roughness=0.4)
    crumb = material("crumb", (0.86, 0.5, 0.22), 0.85)
    biscuit = egg((0, 0, 0), 1.32, dough)
    biscuit.data.materials.append(crumb)
    biscuit.scale = (1.42, 0.42, 1.3)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sub = biscuit.modifiers.new("s", "SUBSURF")
    sub.levels = sub.render_levels = 1
    for scale, strength in ((0.55, 0.1), (0.13, 0.035)):
        noise = bpy.data.textures.new("n", "CLOUDS")
        noise.noise_scale = scale
        bumps = biscuit.modifiers.new("d", "DISPLACE")
        bumps.texture, bumps.strength = noise, strength
    for x, z, r in ((0.98, 1.0, 0.4), (0.62, 1.28, 0.36), (1.12, 0.52, 0.27)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=(x, 0, z))
        tooth = give(bpy.context.object, crumb)
        tooth.scale = (1, 3, 1)
        tooth.hide_render = True
        cut = biscuit.modifiers.new("b", "BOOLEAN")
        cut.operation, cut.object, cut.solver = "DIFFERENCE", tooth, "EXACT"
        cut.material_mode = "TRANSFER"
    chips = ((-0.5, 0.42, 0.2, 20), (0.08, 0.62, 0.17, -35), (0.45, 0.08, 0.2, 50), (-0.12, -0.02, 0.22, -15),
             (-0.66, -0.3, 0.17, 70), (0.2, -0.62, 0.2, 10), (0.7, -0.42, 0.16, -40), (-0.34, -0.8, 0.16, 35))
    for i, (x, z, size, lean) in enumerate(chips):
        depth = -0.46 * math.sqrt(max(0.05, 1 - (x / 1.0) ** 2 - (z / 1.3) ** 2))
        egg((x, depth, z), size, gold() if i in (3, 6) else ink(), (0, math.radians(lean), 0))
    dawn((0, 0, 0), 0.8)
    area((-1.5, -5, 2.5), (0, 0, 0), 2.2, 210, (1, 0.9, 0.78), 1.4)
    camera((-1.9, -8, 1.1), (0, 0, 0), 92)


SCENES = {n[6:]: f for n, f in list(globals().items()) if n.startswith("scene_")}

if __name__ == "__main__":
    wanted = [a for a in sys.argv[2:] if a in SCENES] or list(SCENES)
    for a in sys.argv[2:]:
        if a.startswith("scale="):
            SCALE = float(a[6:])
    for name in wanted:
        SCENES[name]()
        bpy.context.scene.render.filepath = f"{OUT}/{name}.png"
        bpy.ops.render.render(write_still=True)
