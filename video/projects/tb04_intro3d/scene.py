"""TaleBros #4 - 3D intro: builds the strange room + the trio in Blender (bpy module), animates everything
and renders the frames with Cycles.

python3 projects/tb04_intro3d/scene.py [first_frame last_frame] [--pct 67] [--samples 24]
Frames go to output/tb04_frames/f####.png; label anchors for the freeze frame to output/tb04_frames/anchors.json.
"""
import json, math, os, sys, time

import bpy
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import bros3d as B  # noqa: E402
from bros3d import rot, loc, key, key_expr, blink, walk, mat, hexrgb  # noqa: E402

FPS = 30
F_END = 358            # last rendered frame (the freeze frame is composited afterwards)
F_PRESS = 198          # Jax presses the button (6.6 s)
F_ALARM = 201
OUTDIR = os.path.join(ROOT, "output", "tb04_frames")
FONT = os.path.join(ROOT, "assets", "fonts", "LuckiestGuy-Regular.ttf")
BTN = (2.7, 1.6)


def s2f(t):
    return int(round(t * FPS))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, F_END


# ------------------------------------------------------------------ the strange room
def room():
    floor = B.mat("floor_base", "#2a2238", 0.35)
    floor.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.4
    nt = floor.node_tree
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 9.0
    chk.inputs["Color1"].default_value = hexrgb("#3a2d55")
    chk.inputs["Color2"].default_value = hexrgb("#1c1628")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -4, 0))
    f = bpy.context.active_object
    f.scale = (12, 20, 1)
    f.data.materials.append(floor)
    wall = mat("wall", "#1d3a44", 0.8)
    for name, l, sc in (("back", (0, 5.2, 4), (12, 0.2, 8)), ("left", (-5.6, -4, 4), (0.2, 20, 8)),
                        ("right", (5.6, -4, 4), (0.2, 20, 8)), ("front", (0, -14, 4), (12, 0.2, 8)),
                        ("ceil", (0, -4, 7.2), (12, 20, 0.2))):
        B.box("wall_" + name, wall, None, l, sc, bevel=0)
    # neon strips on the walls
    cy = mat("neon_cyan", "#38e8ff", 0.3, emit="#38e8ff", strength=6)
    mg = mat("neon_mag", "#ff3bd0", 0.3, emit="#ff3bd0", strength=6)
    for i, x in enumerate((-4.6, -3.4, 3.4, 4.6)):
        B.box(f"strip{i}", cy if i % 2 else mg, None, (x, 5.05, 3.4), (0.08, 0.05, 5.2), bevel=0)
    for i, y in enumerate((-8, -5, -2, 1, 4)):
        B.box(f"lstrip{i}", mg if i % 2 else cy, None, (-5.45, y, 3.4), (0.05, 0.08, 5.2), bevel=0)
        B.box(f"rstrip{i}", cy if i % 2 else mg, None, (5.45, y, 3.4), (0.05, 0.08, 5.2), bevel=0)
    # odd round porthole door on the left wall
    B.torus("porthole", mat("brass", "#c9a75a", 0.3, metal=0.9), None, (-5.4, -1.5, 2.3), 1.0, 0.12,
            rot=(0, math.pi / 2, 0))
    B.cyl("portglass", mat("portglass", "#0b1c22", 0.1, emit="#1d6f7a", strength=0.6), None, (-5.43, -1.5, 2.3),
          0.95, 0.05, rot=(0, math.pi / 2, 0))
    # floating shapes drifting under the ceiling
    shapes = []
    gl = [mat("float_a", "#ffd23a", 0.2, coat=1), mat("float_b", "#38e8ff", 0.2, coat=1),
          mat("float_c", "#ff5aa0", 0.2, coat=1)]
    specs = [("ico", (-3.2, 3.2, 4.6), 0.45), ("tor", (3.4, 2.5, 4.9), 0.5), ("cube", (-1.4, 4.2, 5.6), 0.4),
             ("ico", (1.6, 4.0, 5.9), 0.3), ("cube", (4.0, -1.0, 5.4), 0.35), ("tor", (-4.0, -2.5, 5.3), 0.4)]
    for i, (kind, p, r) in enumerate(specs):
        if kind == "ico":
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=p)
            o = bpy.context.active_object
        elif kind == "tor":
            o = B.torus(f"ftor{i}", None, None, p, r, r * 0.35)
        else:
            o = B.box(f"fcube{i}", None, None, p, (r * 1.4,) * 3, bevel=0.05)
        o.data.materials.append(gl[i % 3])
        shapes.append(o)
    # hanging lamps
    lamps = []
    for i, x in enumerate((-2.2, 0.0, 2.2)):
        pivot = B.empty(f"lamp{i}", None, (x, -0.5, 7.1))
        B.cyl(f"lampcord{i}", mat("ink", B.INKC, 0.4), pivot, (0, 0, -0.6), 0.015, 1.2)
        B.cone(f"lampshade{i}", mat("shade", "#d8322a", 0.4), pivot, (0, 0, -1.35), 0.38, 0.12, 0.35)
        B.sphere(f"lampbulb{i}", mat("bulb", "#fff1b8", 0.2, emit="#ffe2a0", strength=12), pivot, (0, 0, -1.5), 0.12)
        lt = bpy.data.lights.new(f"lamplight{i}", "POINT")
        lt.energy, lt.color, lt.shadow_soft_size = 220, (1.0, 0.82, 0.6), 0.15
        lo = bpy.data.objects.new(f"lamplight{i}", lt)
        bpy.context.collection.objects.link(lo)
        lo.parent = pivot
        lo.location = (0, 0, -1.62)
        lamps.append(pivot)
    return shapes, lamps


def sign():
    B.box("sign_frame", mat("signframe", "#2b2f36", 0.4, metal=0.6), None, (0, 5.0, 4.1), (5.6, 0.25, 1.5), bevel=0.06)
    B.box("sign_back", mat("signback", "#120c10", 0.6), None, (0, 4.86, 4.1), (5.2, 0.05, 1.2), bevel=0)
    font = bpy.data.fonts.load(FONT)
    cu = bpy.data.curves.new("signtext", "FONT")
    cu.body = "DO NOT PRESS"
    cu.font = font
    cu.size = 0.82
    cu.extrude = 0.05
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    o = bpy.data.objects.new("signtext", cu)
    bpy.context.collection.objects.link(o)
    o.location = (0, 4.8, 4.08)
    o.rotation_euler = (math.pi / 2, 0, 0)
    m = bpy.data.materials.new("signglow")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb("#140707")
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = hexrgb("#ff2a1a")
    o.data.materials.append(m)
    em = b.inputs["Emission Strength"]
    for f, v in ((0, 0.0), (F_ALARM - 1, 0.0), (F_ALARM, 14.0), (F_ALARM + 2, 1.0), (F_ALARM + 4, 16.0),
                 (F_ALARM + 6, 3.0), (F_ALARM + 8, 18.0)):
        em.default_value = v
        em.keyframe_insert("default_value", frame=f)
    # a red glow light in front of the sign
    lt = bpy.data.lights.new("signlight", "AREA")
    lt.size, lt.color = 5.0, (1.0, 0.15, 0.1)
    lo = bpy.data.objects.new("signlight", lt)
    bpy.context.collection.objects.link(lo)
    lo.location = (0, 4.2, 4.1)
    lo.rotation_euler = (math.radians(-90), 0, 0)
    for f, v in ((0, 0.0), (F_ALARM - 1, 0.0), (F_ALARM, 900.0), (F_ALARM + 2, 100.0), (F_ALARM + 4, 1100.0),
                 (F_ALARM + 6, 300.0), (F_ALARM + 8, 1200.0)):
        lt.energy = v
        lt.keyframe_insert("energy", frame=f)


def button():
    B.cyl("pedestal", mat("pedestal", "#3c3f48", 0.3, metal=0.7), None, (BTN[0], BTN[1], 0.55), 0.28, 1.1)
    B.cyl("pedtop", mat("pedtop", "#c9a75a", 0.25, metal=0.9), None, (BTN[0], BTN[1], 1.12), 0.34, 0.06)
    dome_m = mat("btn", "#e8281e", 0.12, emit="#ff2a1a", strength=1.5, coat=1.0)
    dome = B.sphere("btn", dome_m, None, (BTN[0], BTN[1], 1.15), 0.17, (1, 1, 0.7))
    em = dome_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f in range(0, F_END + 1, 10):  # slow, tempting pulse
        em.default_value = 1.2 + 1.3 * (0.5 + 0.5 * math.sin(f / 30 * 4))
        em.keyframe_insert("default_value", frame=f)
    loc(dome, F_PRESS - 2, (BTN[0], BTN[1], 1.15))
    loc(dome, F_PRESS, (BTN[0], BTN[1], 1.10))
    loc(dome, F_PRESS + 4, (BTN[0], BTN[1], 1.15))
    lt = bpy.data.lights.new("btnlight", "POINT")
    lt.energy, lt.color, lt.shadow_soft_size = 40, (1, 0.2, 0.15), 0.05
    lo = bpy.data.objects.new("btnlight", lt)
    bpy.context.collection.objects.link(lo)
    lo.location = (BTN[0], BTN[1] - 0.3, 1.5)


def lights():
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.01, 0.02, 1)
    tgt = B.empty("light_tgt", None, (0.3, -0.5, 1.4))

    def area(name, p, energy, color, size):
        lt = bpy.data.lights.new(name, "AREA")
        lt.energy, lt.color, lt.size = energy, color, size
        o = bpy.data.objects.new(name, lt)
        bpy.context.collection.objects.link(o)
        o.location = p
        c = o.constraints.new("TRACK_TO")
        c.target = tgt
        return lt

    area("key", (-3.5, -6.0, 6.0), 1300, (1.0, 0.9, 0.8), 3.5)
    area("rim_cyan", (4.5, 3.5, 4.0), 700, (0.35, 0.85, 1.0), 2.0)
    area("rim_mag", (-4.5, 3.0, 3.5), 600, (1.0, 0.3, 0.8), 2.0)
    area("fill", (2.5, -7.0, 2.0), 250, (0.7, 0.75, 1.0), 4.0)
    # red alarm beacons that start flashing after the press
    for i, x in enumerate((-4.8, 4.8)):
        B.sphere(f"beacon{i}", mat("beacon", "#ff2a1a", 0.2, emit="#ff2a1a", strength=0.0), None, (x, 4.6, 6.4), 0.25)
        lt = bpy.data.lights.new(f"alarm{i}", "POINT")
        lt.color, lt.shadow_soft_size = (1, 0.1, 0.05), 0.2
        o = bpy.data.objects.new(f"alarm{i}", lt)
        bpy.context.collection.objects.link(o)
        o.location = (x, 4.2, 6.2)
        for f in range(0, F_END + 1, 3):
            on = f >= F_ALARM and ((f // 9) + i) % 2 == 0
            lt.energy = 2600.0 if on else 0.0
            lt.keyframe_insert("energy", frame=f)


# ------------------------------------------------------------------ cast + performance
def cast():
    rex = B.build_bro("rex", (0, 0, 0))
    theo = B.build_bro("theo", (-1.3, 0, 0))
    jax = B.build_bro("jax", (1.3, 0, 0))
    return rex, theo, jax


def map_prop(theo):
    """Folding map held by Theo: two halves hinged in the middle."""
    from PIL import Image, ImageDraw
    path = os.path.join(OUTDIR, "map.png")
    im = Image.new("RGB", (512, 380), (234, 214, 168))
    d = ImageDraw.Draw(im)
    d.line([(40, 320), (140, 250), (200, 280), (300, 160), (420, 120)], fill=(150, 60, 40), width=8)
    for x, y in ((40, 320), (140, 250), (200, 280), (300, 160)):
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(150, 60, 40))
    d.line([(400, 100), (440, 140)], fill=(220, 30, 30), width=12)
    d.line([(440, 100), (400, 140)], fill=(220, 30, 30), width=12)
    d.rectangle([4, 4, 507, 375], outline=(120, 80, 40), width=8)
    d.polygon([(60, 60), (110, 40), (150, 90), (90, 120)], outline=(90, 120, 60), width=5)
    im.save(path)
    img = bpy.data.images.load(path)
    m = bpy.data.materials.new("map")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    holder = B.empty("map_holder", theo["body"], (0, -0.62, 1.42))
    halves = []
    for sgn in (-1, 1):
        hinge = B.empty(f"map_hinge{sgn}", holder, (0, 0, 0))
        bpy.ops.mesh.primitive_plane_add(size=1)
        pl = bpy.context.active_object
        pl.name = f"map_half{sgn}"
        pl.scale = (0.32, 0.45, 1)
        bpy.ops.object.transform_apply(scale=True)
        # UVs: left half shows the left side of the image
        uv = pl.data.uv_layers.active.data
        for li, lp in enumerate(pl.data.loops):
            u, v = uv[li].uv
            uv[li].uv = ((u * 0.5) + (0.5 if sgn > 0 else 0.0), v)
        pl.location = (sgn * 0.16, 0, 0)
        pl.parent = hinge
        pl.data.materials.append(m)
        halves.append(hinge)
    holder.rotation_euler = (math.radians(55), 0, 0)  # tilted up towards his face
    return holder, halves


def perform(rex, theo, jax, holder, halves, shapes, lamps):
    f = s2f
    # --- scene 1: standing together, idle
    key_expr(rex, 0, "smirk")
    key_expr(theo, 0, "skeptical")
    key_expr(jax, 0, "grin")
    for R in (rex, theo, jax):
        rot(R["shL"], 0, 0, 8, 0)
        rot(R["shR"], 0, 0, -8, 0)
        rot(R["elL"], 0, -10, 0, 0)
        rot(R["elR"], 0, -10, 0, 0)
        loc(R["root"], 0, tuple(R["root"].location))
        rot(R["root"], 0, 0, 0, 0)
        rot(R["head"], 0, 0, 0, 0)
    # Rex: arms crossed-ish, chin up. Jax bounces. Theo holds the map at his side.
    for side, sx in (("L", 1), ("R", -1)):
        rot(rex["sh" + side], 0, -40, sx * 6, 0)
        rot(rex["el" + side], 0, -95, 0, sx * 35)
    rot(rex["head"], 0, -6, 0, 0)
    for i in range(0, f(3.0), 8):
        loc(jax["body"], i, (0, 0, 0.0))
        loc(jax["body"], i + 4, (0, 0, 0.05))
    rot(jax["head"], f(1.0), 0, 0, -12)
    rot(jax["head"], f(1.8), 0, 0, 12)
    rot(jax["head"], f(2.6), 0, 0, 0)
    blink(theo, f(1.3))
    blink(rex, f(2.2))
    for h in halves:
        rot(h, 0, 0, 0, 0)
    key(holder, "scale", 0, (0.001, 0.001, 0.001))
    key(holder, "scale", f(3.0), (0.001, 0.001, 0.001))

    # --- scene 2: Rex strides ahead, Theo follows reading the map, Jax spots the button
    walk(rex, f(3.1), f(5.4), (0, 0), (-0.45, -1.9), face_deg=0, swing=30, bob=0.08)
    for side in ("L", "R"):
        rot(rex["el" + side], f(3.0), -95, 0, (35 if side == "L" else -35))
        rot(rex["el" + side], f(3.3), -15, 0, 0)
    rot(rex["head"], f(3.3), -10, 0, 0)  # chin up, confident
    key_expr(rex, f(3.3), "smirk")
    # Theo pulls out the map
    key(holder, "scale", f(3.15), (1, 1, 1))
    for side, sx in (("L", -1), ("R", 1)):
        rot(theo["sh" + side], f(3.0), 0, -sx * 8, 0)
        rot(theo["sh" + side], f(3.3), -62, sx * 18, 0)
        rot(theo["el" + side], f(3.3), -55, 0, 0)
    rot(theo["head"], f(3.3), 22, 0, 0)  # head down into the map
    key_expr(theo, f(3.3), "neutral", look=(0, -0.02))
    rl = theo["root"]
    loc(rl, f(3.5), (-1.3, 0, 0))
    loc(rl, f(5.6), (-1.35, -1.15, 0))
    n = 6
    for i in range(n + 1):
        fr = f(3.5) + (f(5.6) - f(3.5)) * i / n
        s = 0 if i in (0, n) else (20 if i % 2 else -20)
        rot(theo["hipL"], fr, s, 0, 0)
        rot(theo["hipR"], fr, -s, 0, 0)
    for side, sx in (("L", -1), ("R", 1)):  # keep the map up while walking
        rot(theo["sh" + side], f(5.6), -62, sx * 18, 0)
    # Jax notices the shiny red button
    rot(jax["head"], f(3.6), 0, 0, 0)
    rot(jax["head"], f(4.1), -8, 0, 65)
    key_expr(jax, f(3.9), "grin")
    key_expr(jax, f(4.15), "shock")
    key_expr(jax, f(4.5), "grin", look=(0.03, 0))
    rot(jax["root"], f(4.6), 0, 0, 0)
    rot(jax["root"], f(4.9), 0, 0, 139)
    rot(jax["head"], f(4.9), 0, 0, 0)
    walk(jax, f(4.9), f(6.2), (1.3, 0), (2.08, 0.95), face_deg=139, swing=24, bob=0.06)
    rot(jax["root"], f(6.2), 0, 0, 139)

    # --- scene 3: the press
    rot(jax["shR"], f(6.2), 0, -6, 0)
    rot(jax["elR"], f(6.2), -10, 0, 0)
    rot(jax["shR"], F_PRESS - 5, -112, 8, 0)
    rot(jax["elR"], F_PRESS - 5, -18, 0, 0)
    rot(jax["shR"], F_PRESS, -88, 8, 0)
    rot(jax["elR"], F_PRESS, -30, 0, 0)
    rot(jax["shR"], F_PRESS + 6, -95, 8, 0)
    key_expr(jax, F_PRESS - 6, "happy")
    key_expr(jax, F_PRESS + 4, "grin")
    # shake: everyone stumbles, shapes jitter, lamps swing
    import random
    rnd = random.Random(4)
    for fr in range(F_ALARM, f(9.2), 2):
        a = 1.0 if fr < f(8.6) else max(0.0, 1 - (fr - f(8.6)) / 18)
        for R in (rex, theo, jax):
            rot(R["body"], fr, rnd.uniform(-4, 4) * a, rnd.uniform(-5, 5) * a, 0)
        for o in shapes:
            o.rotation_euler = (fr * 0.05 + rnd.uniform(-0.1, 0.1) * a, fr * 0.04, fr * 0.03)
            o.keyframe_insert("rotation_euler", frame=fr)
        for i, lp in enumerate(lamps):
            lp.rotation_euler = (math.radians(18 * a * math.sin(fr / 5 + i)), math.radians(14 * a * math.cos(fr / 6 + i)), 0)
            lp.keyframe_insert("rotation_euler", frame=fr)
    for R in (rex, theo, jax):
        rot(R["body"], f(9.3), 0, 0, 0)
    key_expr(rex, F_ALARM + 3, "shock")
    key_expr(theo, F_ALARM + 3, "shock")
    for side, sx in (("L", -1), ("R", 1)):  # Rex braces, arms out
        rot(rex["sh" + side], F_ALARM + 4, -20, -sx * 55, 0)
        rot(rex["el" + side], F_ALARM + 4, -20, 0, 0)
    # Jax turns back towards the others, beaming
    rot(jax["root"], f(7.6), 0, 0, 139)
    rot(jax["root"], f(8.2), 0, 0, -28)
    walk(jax, f(8.25), f(9.05), (2.08, 0.95), (1.25, -0.45), face_deg=-28, swing=20, bob=0.05)
    key_expr(jax, f(7.9), "grin")
    rot(jax["shR"], f(7.6), -95, 8, 0)
    rot(jax["shR"], f(8.2), 0, -6, 0)
    rot(jax["elR"], f(8.2), -10, 0, 0)
    # floating shapes drift slowly the whole time (before + after the shake)
    for o in shapes:
        for fr in (0, F_ALARM - 1):
            o.rotation_euler = (fr * 0.02, fr * 0.015, fr * 0.01)
            o.keyframe_insert("rotation_euler", frame=fr)

    # --- scene 4: the slow turn, the folded map, the innocent smile
    rot(rex["root"], f(9.2), 0, 0, 0)
    rot(rex["root"], f(10.1), 0, 0, 32)        # slooowly turns towards Jax
    rot(rex["head"], f(9.2), 0, 0, 0)
    rot(rex["head"], f(10.1), 0, 0, 34)
    for side, sx in (("L", 1), ("R", -1)):
        rot(rex["sh" + side], f(9.2), -20, -sx * -55, 0)
        rot(rex["sh" + side], f(9.6), -40, sx * 6, 0)   # arms cross
        rot(rex["el" + side], f(9.6), -95, 0, sx * 35)
    key_expr(rex, f(9.3), "shock")
    key_expr(rex, f(9.8), "unimpressed", look=(0.03, 0))
    # Theo closes the map and lowers it
    key_expr(theo, f(9.3), "shock")
    rot(halves[0], f(9.55), 0, 0, 0)
    rot(halves[1], f(9.55), 0, 0, 0)
    rot(halves[0], f(9.85), 0, -175, 0)
    rot(halves[1], f(9.85), 0, 0, 0)
    rot(theo["head"], f(9.6), 22, 0, 0)
    rot(theo["head"], f(10.0), 4, 0, 25)
    for side, sx in (("L", -1), ("R", 1)):
        rot(theo["sh" + side], f(9.9), -62, sx * 18, 0)
        rot(theo["sh" + side], f(10.3), -25, sx * 10, 0)
        rot(theo["el" + side], f(10.3), -40, 0, 0)
    key_expr(theo, f(10.0), "disappointed", look=(0.03, 0))
    rot(theo["head"], f(10.6), 6, 0, 18)   # slow disappointed head shake
    rot(theo["head"], f(11.0), 6, 0, 30)
    rot(theo["head"], f(11.4), 6, 0, 20)
    # Jax: innocent smile, hands behind his back, little sway
    for side, sx in (("L", -1), ("R", 1)):
        rot(jax["sh" + side], f(9.6), 0, -sx * 6, 0)
        rot(jax["sh" + side], f(10.0), 35, sx * 12, 0)
        rot(jax["el" + side], f(10.0), -60, 0, 0)
    key_expr(jax, f(9.9), "happy")
    for i, fr in enumerate(range(f(10.0), F_END + 1, 12)):
        rot(jax["body"], fr, 0, 4 if i % 2 else -4, 0)
    rot(jax["head"], f(10.0), 0, 10, 0)
    blink(rex, f(10.9))


# ------------------------------------------------------------------ cameras
def make_cam(name, lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    tgt = B.empty(name + "_tgt")
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    return cam, tgt


SHOTS = []  # (first_frame, camera)


def cameras():
    f = s2f
    import random
    rnd = random.Random(9)

    def shot(name, f0, f1, p0, p1, t0, t1, lens=35, shake=None):
        cam, tgt = make_cam(name, lens)
        loc(cam, f0, p0)
        loc(cam, f1, p1)
        loc(tgt, f0, t0)
        loc(tgt, f1, t1)
        if shake:
            for fr in range(max(f0, shake[0]), min(f1, shake[1]), 2):
                a = shake[2] * (1 if fr < shake[1] - 15 else (shake[1] - fr) / 15)
                u = (fr - f0) / max(1, f1 - f0)
                base = [p0[i] + (p1[i] - p0[i]) * u for i in range(3)]
                loc(cam, fr, (base[0] + rnd.uniform(-a, a), base[1] + rnd.uniform(-a, a) * 0.5,
                              base[2] + rnd.uniform(-a, a)))
        SHOTS.append((f0, cam))
        return cam

    shot("C1", 0, f(3.0), (0.2, -13.0, 2.9), (0.0, -8.2, 2.1), (0, 0, 1.75), (0, 0, 1.7), 35)
    shot("C2", f(3.0), f(4.6), (-3.0, -8.8, 2.4), (-2.4, -7.6, 2.2), (-0.5, -0.6, 1.6), (-0.8, -1.4, 1.6), 35)
    shot("C2b", f(4.6), f(6.0), (-1.2, -5.2, 2.5), (-0.4, -4.2, 2.3), (1.8, 0.6, 1.4), (2.5, 1.3, 1.3), 30)
    shot("C3", f(6.0), F_ALARM + 3, (4.9, 4.3, 2.4), (4.5, 3.8, 2.2), (2.35, 1.25, 1.55), (2.4, 1.3, 1.45), 30)
    shot("C3b", F_ALARM + 3, f(9.0), (0.3, -10.8, 0.9), (0.3, -10.2, 1.0), (0.3, 2.0, 2.7), (0.3, 2.0, 2.8), 26,
         shake=(F_ALARM + 3, f(9.0), 0.09))
    shot("C4", f(9.0), F_END + 1, (-0.1, -9.8, 2.15), (-0.1, -8.6, 2.0), (-0.15, -0.9, 1.75), (-0.15, -0.9, 1.7), 26)


def camera_at(fr):
    cam = SHOTS[0][1]
    for f0, c in SHOTS:
        if fr >= f0:
            cam = c
    return cam


# ------------------------------------------------------------------ render
def setup_render(pct, samples):
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.blur_glossy = 1.0
    r.use_motion_blur = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [
        x.name for x in bpy.types.ColorManagedViewSettings.bl_rna.properties["look"].enum_items] else "None"
    r.image_settings.file_format = "PNG"


def anchors(rex, theo, jax):
    fr = F_END
    scene.frame_set(fr)
    cam = camera_at(fr)
    out = {}
    for name, R in (("rex", rex), ("theo", theo), ("jax", jax)):
        p = R["head"].matrix_world.translation.copy()
        p.z += 0.9
        v = world_to_camera_view(scene, cam, p)
        out[name] = (v.x, 1 - v.y)
    json.dump(out, open(os.path.join(OUTDIR, "anchors.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    args = [a for a in sys.argv[1:]]
    pct = int(args[args.index("--pct") + 1]) if "--pct" in args else 67
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 24
    nums = [int(a) for a in args if a.isdigit() and (args.index(a) == 0 or args[args.index(a) - 1] not in ("--pct", "--samples"))]
    a, b = (nums[0], nums[1]) if len(nums) >= 2 else (0, F_END)
    shapes, lamps = room()
    sign()
    button()
    lights()
    rex, theo, jax = cast()
    holder, halves = map_prop(theo)
    perform(rex, theo, jax, holder, halves, shapes, lamps)
    cameras()
    setup_render(pct, samples)
    anchors(rex, theo, jax)
    frames = [int(x) for x in os.environ.get("FRAMES", "").split(",") if x] or list(range(a, b + 1))
    for fr in frames:
        out = os.path.join(OUTDIR, f"f{fr:04d}.png")
        if os.path.exists(out) and not os.environ.get("FORCE"):
            continue
        t0 = time.time()
        scene.frame_set(fr)
        scene.camera = camera_at(fr)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
