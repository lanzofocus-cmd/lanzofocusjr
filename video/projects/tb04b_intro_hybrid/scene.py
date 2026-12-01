"""TaleBros #4 (hybrid) - the 3D strange room in Blender (bpy module) with the flat 2D bros standing in it on
camera-facing cards (chars2d.py), rendered with Cycles.

python3 projects/tb04b_intro_hybrid/scene.py [first_frame last_frame] [--pct 67] [--samples 24]
Frames go to output/tb04h_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners on screen).
"""
import json, math, os, sys, time

import bpy
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import bros3d as B  # noqa: E402
from bros3d import loc, mat, hexrgb  # noqa: E402
import chars2d as C  # noqa: E402
from mathutils import Vector  # noqa: E402

FPS = 30
F_END = 358            # last rendered frame (the freeze frame is composited afterwards)
F_PRESS = 198          # Jax presses the button (6.6 s)
F_ALARM = 201
OUTDIR = os.path.join(ROOT, "output", "tb04h_frames")
SPRITES = os.path.join(ROOT, "output", "tb04h_sprites")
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


# ------------------------------------------------------------------ the 2D bros on camera-facing cards
def cards():
    """One vertical card per bro. Camera rays see a holdout (the crisp vector bro is composited into that hole
    by film.py); shadow rays and reflections see the sprite, so the flat bros cast real shadows and show up
    in the glossy floor."""
    out = {}
    w = (C.CARD_R - C.CARD_L) / C.PX_PER_M
    h = (C.CARD_B - C.CARD_T) / C.PX_PER_M
    for who in C.WHO:
        img = bpy.data.images.new("spr_" + who, 4, 4, alpha=True)
        m = bpy.data.materials.new("card_" + who)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        outn = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Linear"
        lp = nt.nodes.new("ShaderNodeLightPath")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        hold = nt.nodes.new("ShaderNodeHoldout")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 0.9
        thr = nt.nodes.new("ShaderNodeMath")
        thr.operation = "GREATER_THAN"
        thr.inputs[1].default_value = 0.5
        mix_cam = nt.nodes.new("ShaderNodeMixShader")
        mix_other = nt.nodes.new("ShaderNodeMixShader")
        mix = nt.nodes.new("ShaderNodeMixShader")
        L = nt.links.new
        L(tex.outputs["Alpha"], thr.inputs[0])
        L(thr.outputs[0], mix_cam.inputs[0])
        L(trans.outputs[0], mix_cam.inputs[1])
        L(hold.outputs[0], mix_cam.inputs[2])
        L(tex.outputs["Color"], em.inputs["Color"])
        L(tex.outputs["Alpha"], mix_other.inputs[0])
        L(trans.outputs[0], mix_other.inputs[1])
        L(em.outputs[0], mix_other.inputs[2])
        L(lp.outputs["Is Camera Ray"], mix.inputs[0])
        L(mix_other.outputs[0], mix.inputs[1])
        L(mix_cam.outputs[0], mix.inputs[2])
        L(mix.outputs[0], outn.inputs["Surface"])
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.active_object
        o.name = "card_" + who
        # vertical plane in local XZ, origin at the feet
        for v in o.data.vertices:
            x, y, _ = v.co
            v.co = (C.CARD_L / C.PX_PER_M + (x + 0.5) * w, 0, -C.CARD_B / C.PX_PER_M + (y + 0.5) * h)
        o.data.materials.append(m)
        o.visible_diffuse = False
        out[who] = (o, img)
    return out


def place_cards(cs, fr, cam):
    """Move the cards to the bros' positions at frame fr, turn them to the camera, load the sprites."""
    t = fr / FPS
    cp = cam.matrix_world.translation
    for who, (o, img) in cs.items():
        (x, y), _, _ = C.state(who, t)
        o.location = (x, y, 0)
        o.rotation_euler = (0, 0, math.atan2(cp.x - x, -(cp.y - y)))  # local -Y faces the camera
        path = os.path.join(SPRITES, f"{who}_{fr:04d}.png")
        if not os.path.exists(path):
            C.sprite(who, t, 1.0).save(path)
        img.filepath = path
        img.source = "FILE"
        img.reload()


def card_proj(cs, cam):
    """Screen positions (0..1, y down) of each card's feet-left, feet-right and top-left corners."""
    bpy.context.view_layer.update()
    out = {}
    for who, (o, _) in cs.items():
        mw = o.matrix_world
        pts = []
        for ux, uy in ((C.CARD_L, 0), (C.CARD_R, 0), (C.CARD_L, C.CARD_T)):
            p = mw @ Vector((ux / C.PX_PER_M, 0, -uy / C.PX_PER_M))
            v = world_to_camera_view(scene, cam, p)
            pts.append((v.x, 1 - v.y, v.z))
        out[who] = pts
    return out


def room_motion(shapes, lamps):
    import random
    rnd = random.Random(4)
    for o in shapes:  # slow drift before the press
        for fr in (0, F_ALARM - 1):
            o.rotation_euler = (fr * 0.02, fr * 0.015, fr * 0.01)
            o.keyframe_insert("rotation_euler", frame=fr)
    for fr in range(F_ALARM, s2f(9.2), 2):
        a = 1.0 if fr < s2f(8.6) else max(0.0, 1 - (fr - s2f(8.6)) / 18)
        for o in shapes:
            o.rotation_euler = (fr * 0.05 + rnd.uniform(-0.1, 0.1) * a, fr * 0.04, fr * 0.03)
            o.keyframe_insert("rotation_euler", frame=fr)
        for i, lp in enumerate(lamps):
            lp.rotation_euler = (math.radians(18 * a * math.sin(fr / 5 + i)), math.radians(14 * a * math.cos(fr / 6 + i)), 0)
            lp.keyframe_insert("rotation_euler", frame=fr)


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
    shot("C3", f(6.0), F_ALARM + 3, (5.25, 4.85, 2.5), (4.85, 4.35, 2.25), (2.45, 1.75, 1.3), (2.45, 1.75, 1.3), 26)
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
    r.image_settings.color_mode = "RGBA"
    r.film_transparent = True


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    args = [a for a in sys.argv[1:]]
    pct = int(args[args.index("--pct") + 1]) if "--pct" in args else 67
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 24
    nums = [int(a) for a in args if a.isdigit() and (args.index(a) == 0 or args[args.index(a) - 1] not in ("--pct", "--samples"))]
    a, b = (nums[0], nums[1]) if len(nums) >= 2 else (0, F_END)
    os.makedirs(SPRITES, exist_ok=True)
    shapes, lamps = room()
    sign()
    button()
    lights()
    cs = cards()
    room_motion(shapes, lamps)
    cameras()
    setup_render(pct, samples)
    frames = [int(x) for x in os.environ.get("FRAMES", "").split(",") if x] or list(range(a, b + 1))
    for fr in frames:
        out = os.path.join(OUTDIR, f"f{fr:04d}.png")
        if os.path.exists(out) and not os.environ.get("FORCE"):
            continue
        t0 = time.time()
        scene.frame_set(fr)
        cam = camera_at(fr)
        scene.camera = cam
        place_cards(cs, fr, cam)
        json.dump(card_proj(cs, cam), open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
