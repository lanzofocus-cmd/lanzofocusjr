"""TaleBros #6 (hybrid): the 3D landscape (land.py) with the flat 2D bros standing in it on camera-facing cards
(story.py), lit by a real sun so they cast shadows, plus the glowing line of sight for the perspective reveal.
Rendered with Cycles.

python3 projects/tb06_bridge_illusion/scene.py [first last] [--pct 50] [--samples 12]
Writes output/tb06_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners on screen,
front/back flag per bro, a few projected 3D points for the overlays).
Env: FRAMES=1,2,3 renders just those frames; FORCE=1 re-renders existing ones.
"""
import json, math, os, sys, time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import story as S  # noqa: E402

FPS = S.FPS
OUTDIR = os.path.join(ROOT, "output", "tb06_frames")
SPRITES = os.path.join(ROOT, "output", "tb06_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import land  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END
FAR0 = (0.0, land.FAR_Y0, land.FAR_Z0 + 0.3)
CREST = (0.0, land.CREST_Y1, land.CREST_Z + 0.05)
POINTS = {"eye": land.E, "crest": CREST, "far": FAR0, "valley": (0.0, 80.0, -38.0),
          "farmid": (0.0, 230.0, float(land.far_road_z(230.0)) + 1)}


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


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


def place_cards(cs, fr, cam):
    t = fr / FPS
    cp = cam.matrix_world.translation
    backs = {}
    for who, (o, img) in cs.items():
        (x, y), face, p, ex = S.state(who, t)
        back = (face[0] * (cp.x - x) + face[1] * (cp.y - y)) < -0.3 or bool(p.get("back"))
        backs[who] = back
        o.location = (x, y, S.ground(x, y))
        o.rotation_euler = (0, 0, math.atan2(cp.x - x, -(cp.y - y)))   # local -Y faces the camera
        path = os.path.join(SPRITES, f"{who}_{fr:04d}{'b' if back else ''}.png")
        if not os.path.exists(path):
            S.sprite(who, t, 0.6, back).save(path)
        img.filepath = path
        img.source = "FILE"
        img.reload()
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


# ------------------------------------------------------------------ the line of sight (reveal shot)
def glow_mat(name, col, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m, em


def sight_objects():
    m, em = glow_mat("sight", (1.0, 0.82, 0.2), 0.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=1.0)
    beam = bpy.context.active_object
    beam.name = "sight"
    beam.data.materials.append(m)
    beam.visible_shadow = False
    rings = []
    for nm, loc, r in (("ring_crest", CREST, 2.6), ("ring_far", FAR0, 11.0)):
        mr, emr = glow_mat(nm, (1.0, 0.82, 0.2), 0.0)
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.06, location=loc)
        o = bpy.context.active_object
        o.name = nm
        o.data.materials.append(mr)
        o.visible_shadow = False
        rings.append((o, emr))
    return beam, em, rings


def update_sight(beam, em, rings, t):
    a = Vector(land.E) + Vector((0, 0, -0.15))
    b = Vector(FAR0)
    a = a + (b - a).normalized() * 3.0   # start ahead of the eye: C8's camera passes through E
    u = seg(t, S.T_SIDE0 + 0.3, S.T_SIDE0 + 1.2)   # grows once the camera has left the eye
    on = S.shot_at(t) == "C8" and u > 0
    if not on:
        beam.hide_render = True
        for o, e in rings:
            o.hide_render = True
        return
    beam.hide_render = False
    end = a + (b - a) * u
    d = end - a
    beam.location = (a + end) / 2
    beam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    beam.scale = (0.18, 0.18, max(0.01, d.length))
    em.inputs["Strength"].default_value = 9.0
    for i, (o, e) in enumerate(rings):
        k = seg(t, S.T_SIDE0 + 0.2 + 0.5 * i, S.T_SIDE0 + 0.6 + 0.5 * i)
        o.hide_render = k <= 0.02
        e.inputs["Strength"].default_value = 7.0
        o.scale = (k, k, k)
        o.rotation_euler = (math.radians(90), 0, 0)


# ------------------------------------------------------------------ cameras
CAMS = {}


def make_cam(name, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    cam.data.clip_start = 0.05
    cam.data.clip_end = 5000
    tgt = bpy.data.objects.new(name + "_tgt", None)
    bpy.context.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    return cam, tgt


def key_loc(o, fr, p):
    o.location = p
    o.keyframe_insert("location", frame=fr)


def cameras():
    starts = [t for t, _ in S.SHOTS] + [S.T_FREEZE + 0.1]

    def shot(name, pkeys, tkeys, lens):
        """pkeys/tkeys: [(t, (x, y, z)), ...]; a 2-key list spans the whole shot when t is None."""
        i = [n for _, n in S.SHOTS].index(name)
        t0, t1 = starts[i], starts[i + 1]
        cam, tgt = make_cam(name, lens)
        for keys, obj in ((pkeys, cam), (tkeys, tgt)):
            if not (len(keys[0]) == 2 and isinstance(keys[0][1], tuple)):
                keys = [(t0, keys[0]), (t1, keys[1])]
            for t, p in keys:
                key_loc(obj, s2f(t), p)
        CAMS[name] = cam

    shot("C1", [(0.5, -11.0, 3.7), land.E], [(0.0, 140, 17), (0.0, 140, 17.5)], 35)
    shot("C2", [(-0.6, 3.6, 1.5), (-0.5, 3.1, 1.45)], [(0, 0.3, 1.3), (0, 0.3, 1.35)], 32)
    # tracking: keyed every 0.25 s on the running group (ahead and to the side of them)
    pk, tk = [], []
    tt_ = 4.5
    while tt_ <= 7.65:
        ps = [S.state(w, tt_)[0] for w in ("rex", "jax")]
        gx, gy = sum(p[0] for p in ps) / 2, sum(p[1] for p in ps) / 2
        gz = S.ground(gx, gy)
        pk.append((tt_, (gx - 4.2, gy + 4.6, gz + 1.7)))
        tk.append((tt_, (gx + 0.3, gy - 0.6, gz + 1.0)))
        tt_ += 0.25
    shot("C3", pk, tk, 28)
    shot("C4", [(0.5, 20.2, 2.9), (0.4, 19.8, 2.85)], [(0, 16.4, 3.3), (0, 16.5, 3.4)], 26)
    shot("C5", [(0.8, 12.4, 6.4), (0.5, 13.4, 6.8)], [(0, 95, -36), (0, 105, -28)], 26)
    shot("C6", [(-1.6, 19.3, 4.0), (-1.4, 18.9, 3.95)], [(-1.15, 16.6, 3.8), (-1.15, 16.6, 3.85)], 32)
    shot("C7", [(1.7, 19.2, 3.95), (1.5, 18.8, 3.9)], [(1.15, 16.3, 3.75), (1.15, 16.3, 3.8)], 32)
    shot("C8", [(13.6, (0.3, -9.0, 3.6)), (S.T_SIDE0, land.E), (16.6, (16.0, -22.0, 20.0)),
                (S.T_SIDE1, (42.0, -78.0, 80.0)), (19.3, (45.0, -82.0, 84.0))],
         [(13.6, (0.0, 140, 17)), (S.T_SIDE0, (0.0, 140, 17.5)), (16.6, (0.0, 110, 0.0)),
          (S.T_SIDE1, (0.0, 72, -16.0)), (19.3, (0.0, 72, -16.0))], 32)
    shot("C9", [(-2.2, 19.6, 3.9), (-1.9, 19.2, 3.85)], [(0.2, 16.9, 3.6), (0.3, 16.9, 3.6)], 30)
    shot("C10", [(-2.6, 19.4, 3.8), (-2.4, 19.0, 3.7)], [(-0.7, 16.8, 3.4), (-0.7, 16.8, 3.4)], 28)
    shot("C11", [(0.3, 22.0, 4.6), (0.2, 21.3, 4.4)], [(0.0, 16.6, 3.5), (0.0, 16.6, 3.5)], 26)
    shot("C12", [(24.2, (1.2, 22.6, 4.5)), (S.T_ZOOM, (1.1, 22.1, 4.4)), (S.T_FREEZE + 0.1, (1.4, 21.9, 4.35))],
         [(24.2, (0.8, 16.6, 3.4)), (S.T_ZOOM, (0.8, 16.6, 3.4)), (S.T_FREEZE + 0.1, (1.2, 16.5, 3.3))], 24)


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
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.blur_glossy = 1.0
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.film_transparent = False   # sky stays opaque; the holdout still cuts alpha holes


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
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 12
    nums = [int(a) for i, a in enumerate(args) if a.isdigit() and (i == 0 or args[i - 1] not in ("--pct", "--samples"))]
    a, b = (nums[0], nums[1]) if len(nums) >= 2 else (0, S.F_END)
    t_build = time.time()
    clouds = land.build()
    land.lights(scene)
    cs = cards()
    beam, bem, rings = sight_objects()
    cameras()
    setup_render(pct, samples)
    print(f"built in {time.time() - t_build:.1f}s", flush=True)
    base = [(o, o.location.x) for o in clouds]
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
        for o, x0 in base:   # clouds drift
            o.location.x = x0 + t * 0.6
        backs = place_cards(cs, fr, cam)
        update_sight(beam, bem, rings, t)
        json.dump({"cards": card_proj(cs, cam), "back": backs, "pts": project_points(cam)}, open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
