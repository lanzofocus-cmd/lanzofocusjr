"""TaleBros #5 (hybrid): the 3D cave (cave.py) with the flat 2D bros standing in it on camera-facing cards
(story.py), Theo's lantern as a real light, and the echo demo's sound waves as glowing 3D wavefronts.
Rendered with Cycles.

python3 projects/tb05_cave_echo/scene.py [first last] [--pct 50] [--samples 14]
Writes output/tb05_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners on screen,
front/back flag per bro, a few projected 3D points for the overlays).
"""
import json, math, os, sys, time

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import story as S  # noqa: E402

FPS = S.FPS
OUTDIR = os.path.join(ROOT, "output", "tb05_frames")
SPRITES = os.path.join(ROOT, "output", "tb05_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import cave  # noqa: E402  (after the factory reset)

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END
POINTS = {"tunnel": (-0.2, 11.0, 1.8), "tunnel_far": (-0.6, 17.0, 1.6), "mouth": S.JAX_MOUTH,
          "wall": (-(cave.WALL_X - 0.3), 0.0, 1.55), "air": (-0.6, 2.5, 3.0)}
WALL = -(cave.WALL_X - 0.3)      # the echo-demo wall (chamber -X side)


def s2f(t):
    return int(round(t * FPS))


# ------------------------------------------------------------------ 2D bros on cards
def cards():
    out = {}
    w = (S.CARD_R - S.CARD_L) / S.PX_PER_M
    h = (S.CARD_B - S.CARD_T) / S.PX_PER_M
    for who in S.WHO:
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
        lp = nt.nodes.new("ShaderNodeLightPath")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        hold = nt.nodes.new("ShaderNodeHoldout")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 0.5
        thr = nt.nodes.new("ShaderNodeMath")
        thr.operation = "GREATER_THAN"
        thr.inputs[1].default_value = 0.5
        mix_cam, mix_other, mix = (nt.nodes.new("ShaderNodeMixShader") for _ in range(3))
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
        for v in o.data.vertices:
            x, y, _ = v.co
            v.co = (S.CARD_L / S.PX_PER_M + (x + 0.5) * w, 0, -S.CARD_B / S.PX_PER_M + (y + 0.5) * h)
        o.data.materials.append(m)
        o.visible_diffuse = False
        out[who] = (o, img)
    return out


def place_cards(cs, fr, cam, lantern):
    t = fr / FPS
    cp = cam.matrix_world.translation
    backs = {}
    for who, (o, img) in cs.items():
        (x, y), face, p, ex = S.state(who, t)
        back = (face[0] * (cp.x - x) + face[1] * (cp.y - y)) < -0.3
        backs[who] = back
        o.location = (x, y, 0)
        o.rotation_euler = (0, 0, math.atan2(cp.x - x, -(cp.y - y)))   # local -Y faces the camera
        path = os.path.join(SPRITES, f"{who}_{fr:04d}{'b' if back else ''}.png")
        if not os.path.exists(path):
            S.sprite(who, t, 0.6, back).save(path)
        img.filepath = path
        img.source = "FILE"
        img.reload()
        if ex.get("lantern"):
            bpy.context.view_layer.update()
            lx, ly = S.lantern_pos(p)
            lx += p.get("x", 0)
            ly -= p.get("bob", 0)
            lantern.location = o.matrix_world @ Vector((lx / S.PX_PER_M, -0.12, -ly / S.PX_PER_M))
            lantern.data.energy = 150 * (1 + 0.06 * math.sin(t * 17) + 0.04 * math.sin(t * 29))
    return backs


def card_proj(cs, cam):
    bpy.context.view_layer.update()
    out = {}
    for who, (o, _) in cs.items():
        mw = o.matrix_world
        pts = []
        for ux, uy in ((S.CARD_L, 0), (S.CARD_R, 0), (S.CARD_L, S.CARD_T)):
            v = world_to_camera_view(scene, cam, mw @ Vector((ux / S.PX_PER_M, 0, -uy / S.PX_PER_M)))
            pts.append((v.x, 1 - v.y, v.z))
        out[who] = pts
    return out


# ------------------------------------------------------------------ sound waves (echo demo)
WAVE_SPEED = abs(WALL - S.JAX_MOUTH[0]) / (S.T_HIT - S.T_CLAP)


def wave_objects():
    objs = []
    for i in range(6):
        m = bpy.data.materials.new(f"wave{i}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.35, 0.95, 1.0, 1) if i < 3 else (1.0, 0.75, 0.25, 1)
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        me = bpy.data.meshes.new(f"wave{i}")
        o = bpy.data.objects.new(f"wave{i}", me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(m)
        o.visible_shadow = False
        objs.append((o, em))
    return objs


def arc_tubes(bm, center, r, dirx, xlim, rad=0.03):
    """Three stacked arcs of a spherical wavefront of radius r around `center`, opening toward +X (dirx=1)
    or -X (dirx=-1), clipped at x=xlim."""
    for el in (-16, 0, 16):
        pts = []
        for k in range(41):
            az = math.radians(-42 + 84 * k / 40)
            ce = math.cos(math.radians(el))
            p = Vector((center[0] + dirx * r * ce * math.cos(az), center[1] + r * ce * math.sin(az),
                        center[2] + r * math.sin(math.radians(el))))
            if (dirx > 0 and p.x < xlim) or (dirx < 0 and p.x > xlim):
                pts.append(p)
        if len(pts) < 2:
            continue
        rings = []
        for k, p in enumerate(pts):
            tng = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
            n1 = tng.cross(Vector((0, 0, 1))).normalized()
            if n1.length < 0.5:
                n1 = Vector((1, 0, 0))
            n2 = tng.cross(n1).normalized()
            ring = [bm.verts.new(p + (n1 * math.cos(a) + n2 * math.sin(a)) * rad)
                    for a in (2 * math.pi * q / 6 for q in range(6))]
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for q in range(6):
                bm.faces.new((a[q], a[(q + 1) % 6], b[(q + 1) % 6], b[q]))


def update_waves(objs, t, wall_light):
    sx, sy, sz = S.JAX_MOUTH
    wall = WALL
    D = abs(wall - sx)
    mirror = (2 * wall - sx, sy, sz)
    for i, (o, em) in enumerate(objs):
        bm = bmesh.new()
        lag = (i % 3) * 0.13
        r = (t - S.T_CLAP - lag) * WAVE_SPEED
        strength = 0.0
        if i < 3 and 0.05 < r < D:                       # outgoing
            arc_tubes(bm, (sx, sy, sz), r, -1, wall - 0.05)
            strength = 7.0 * (1 - 0.3 * r / D) * (1 - i * 0.25)
        elif i >= 3 and D < r < 2 * D - 0.1:            # reflected: centred on the mirror image of the source
            arc_tubes(bm, mirror, r, 1, wall + 0.02)
            strength = 6.0 * (1 - 0.35 * (r - D) / D) * (1 - (i - 3) * 0.25)
        bm.to_mesh(o.data)
        bm.free()
        em.inputs["Strength"].default_value = strength
    h = seg(t, S.T_HIT - 0.05, S.T_HIT + 0.6)
    wall_light.data.energy = 0 if not (S.T_HIT - 0.05 < t < S.T_HIT + 0.6) else 400 * math.sin(math.pi * h)


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


# ------------------------------------------------------------------ cameras
CAMS = {}


def make_cam(name, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    cam.data.clip_start = 0.05
    tgt = bpy.data.objects.new(name + "_tgt", None)
    bpy.context.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    return cam, tgt


def key_loc(o, fr, p):
    o.location = p
    o.keyframe_insert("location", frame=fr)


def cameras():
    import random
    rnd = random.Random(7)
    starts = [t for t, _ in S.SHOTS] + [S.T_FREEZE + 0.1]

    def shot(name, p0, p1, t0_, t1_, lens, shakes=(), tkeys=None):
        i = [n for _, n in S.SHOTS].index(name)
        f0, f1 = s2f(starts[i]), s2f(starts[i + 1])
        cam, tgt = make_cam(name, lens)
        mx = lambda p: None if p is None else (-p[0], p[1], p[2])   # staging is mirrored in x
        p0, p1, t0_, t1_ = mx(p0), mx(p1), mx(t0_), mx(t1_)
        tkeys = [(fr, mx(tp)) for fr, tp in tkeys] if tkeys else None
        key_loc(cam, f0, p0)
        key_loc(cam, f1, p1)
        for fr, tp in (tkeys or [(f0, t0_), (f1, t1_)]):
            key_loc(tgt, fr, tp)
        for ts, d, a in shakes:   # decaying shakes on the shouts
            for fr in range(s2f(ts), s2f(ts + d), 1):
                u = (fr - f0) / max(1, f1 - f0)
                k = a * (1 - (fr - s2f(ts)) / max(1, s2f(d)))
                base = [p0[j] + (p1[j] - p0[j]) * u for j in range(3)]
                key_loc(cam, fr, (base[0] + rnd.uniform(-k, k), base[1], base[2] + rnd.uniform(-k, k)))
            fr = s2f(ts + d)
            u = (fr - f0) / max(1, f1 - f0)
            key_loc(cam, fr, tuple(p0[j] + (p1[j] - p0[j]) * u for j in range(3)))
        CAMS[name] = cam

    # 1 hook: behind the trio, pushing in toward the dark tunnel
    shot("C1", (0.1, -7.2, 1.8), (0.0, -6.0, 1.75), (0.0, 6, 1.7), (0.0, 6, 1.6), 24)
    # 2 HELLO! front of Jax, from the tunnel side
    shot("C2", (1.55, 3.6, 1.5), (1.35, 3.1, 1.55), (0.95, 0, 1.5), (0.95, 0, 1.55), 34, shakes=[(3.3, 0.5, 0.03)])
    # 2b the echoes roll away into the dark (over Jax's shoulder)
    shot("C2b", (2.9, -2.6, 2.0), (2.5, -1.8, 1.9), (0.0, 12, 1.5), (-0.3, 13, 1.5), 30)
    # 2c who's copying me? front three-shot
    shot("C2c", (-0.2, 6.2, 1.65), (0.2, 5.5, 1.6), (0.1, 0, 1.2), (0.2, 0, 1.2), 26)
    # 3 Rex: low hero angle
    shot("C3", (-0.25, 3.15, 0.65), (-0.05, 2.75, 0.75), (0.05, 0.9, 1.6), (0.05, 0.9, 1.5), 24, shakes=[(8.2, 0.6, 0.05)])
    # 3b Rex argues with the dark, side angle
    shot("C3b", (3.9, 2.6, 1.6), (3.4, 2.2, 1.5), (0.5, 1.2, 1.25), (0.5, 1.1, 1.25), 28,
         shakes=[(10.45, 0.4, 0.03), (12.65, 0.6, 0.06)])
    # 4 Theo explains (close)
    shot("C4", (-1.6, 3.1, 1.55), (-1.4, 2.6, 1.55), (-0.9, -0.05, 1.4), (-0.9, -0.05, 1.4), 32)
    # 4b the demo: high angle behind Jax, the rock wall at the top of frame
    shot("C4b", (-2.4, -0.7, 4.3), (-2.1, -0.6, 4.1), (4.1, 0, 0.45), (4.3, 0, 0.5), 26)
    # 4c That's called an echo.
    shot("C4c", (-0.6, 4.3, 1.55), (-0.45, 3.8, 1.5), (-0.5, 0.3, 1.3), (-0.45, 0.3, 1.3), 28)
    # 5 Jax whispers (close)
    shot("C5", (1.6, 2.8, 1.55), (1.45, 2.45, 1.55), (0.95, 0, 1.5), (0.95, 0, 1.5), 34)
    # 5b I am the smartest bro! low push
    shot("C5b", (0.8, 2.9, 0.7), (0.9, 2.4, 0.8), (1.0, 0, 1.5), (1.0, 0, 1.5), 30)
    # 5c SMART... BRO... wide; the others slowly turn
    shot("C5c", (0.0, 7.2, 1.8), (0.0, 6.5, 1.75), (0.0, 0.3, 1.2), (0.0, 0.3, 1.2), 24,
         shakes=[(25.3, 0.5, 0.02)])
    # 6 push on Rex + Theo, then a whip to Jax
    f0, f1 = s2f(27.3), s2f(S.T_FREEZE + 0.1)
    shot("C6", (-0.5, 4.2, 1.55), (-0.3, 3.6, 1.55), None, None, 30,
         tkeys=[(f0, (-0.45, 0.4, 1.35)), (s2f(28.85), (-0.45, 0.4, 1.35)), (s2f(29.1), (0.95, 0.1, 1.4)),
                (f1, (0.95, 0.1, 1.4))])


def camera_at(fr):
    return CAMS[S.shot_at(fr / FPS)]


# ------------------------------------------------------------------ render
def setup_render(pct, samples):
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.blur_glossy = 1.0
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.film_transparent = True


def project_points(cam):
    out = {}
    for k, p in POINTS.items():
        v = world_to_camera_view(scene, cam, Vector(p))
        out[k] = (v.x, 1 - v.y, v.z)
    return out


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(SPRITES, exist_ok=True)
    args = sys.argv[1:]
    pct = int(args[args.index("--pct") + 1]) if "--pct" in args else 50
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 14
    nums = [int(a) for i, a in enumerate(args) if a.isdigit() and (i == 0 or args[i - 1] not in ("--pct", "--samples"))]
    a, b = (nums[0], nums[1]) if len(nums) >= 2 else (0, S.F_END)
    motes = cave.build()
    lantern = cave.lights(scene)
    wl = bpy.data.lights.new("wallflash", "POINT")
    wl.color, wl.shadow_soft_size = (0.4, 0.95, 1.0), 0.4
    wall_light = bpy.data.objects.new("wallflash", wl)
    bpy.context.collection.objects.link(wall_light)
    wall_light.location = (WALL + 0.6, 0.0, 1.55)
    cs = cards()
    waves = wave_objects()
    cameras()
    setup_render(pct, samples)
    frames = [int(x) for x in os.environ.get("FRAMES", "").split(",") if x] or list(range(a, b + 1))
    for fr in frames:
        out = os.path.join(OUTDIR, f"f{fr:04d}.png")
        if os.path.exists(out) and not os.environ.get("FORCE"):
            continue
        t0 = time.time()
        t = fr / FPS
        scene.frame_set(fr)
        cam = camera_at(fr)
        scene.camera = cam
        for o, ph, sp in motes:   # dust drifts
            o.location.z += math.sin(t * sp * 6 + ph) * 0.002
        backs = place_cards(cs, fr, cam, lantern)
        update_waves(waves, t, wall_light)
        json.dump({"cards": card_proj(cs, cam), "back": backs, "pts": project_points(cam)}, open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
