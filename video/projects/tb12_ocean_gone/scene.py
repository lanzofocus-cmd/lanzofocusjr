"""TaleBros "The Ocean That Disappeared" (hybrid): the 3D coast (coast.py) with the flat 2D bros on
camera-facing cards (story.py). Rendered with Cycles (persistent data: only the ocean, wave, cards and animated
parts are re-synced each frame).

python3 projects/tb12_ocean_gone/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb12_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners, back flags,
projected 3D points for the overlays). Env: FRAMES=1,2,3 renders just those frames; FORCE=1 re-renders.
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
OUTDIR = os.environ.get("OUTDIR", os.path.join(ROOT, "output", "tb12_frames"))
SPRITES = os.path.join(ROOT, "output", "tb12_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import coast as K  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def points(t):
    ws = S.world_state(t)
    out = {}
    for i, x in enumerate(range(-80, 81, 10)):
        out[f"crest{i}"] = (x, ws["wave_y"] - 0.2 * ws["wave_H"], K.WAVE_BASE + ws["wave_H"] * (1.05 - 0.55 * ws["wave_m"]))
    out["shore_l"], out["shore_r"] = (-70.0, 0.0, 0.05), (70.0, 0.0, 0.05)
    sy = S.shore_y(t)
    out["water_l"], out["water_r"] = (-70.0, sy, S.sea_level(t)), (70.0, sy, S.sea_level(t))
    out["mid_shore"], out["mid_water"] = (0.0, 0.0, 0.05), (0.0, sy, S.sea_level(t))
    for who in S.WHO:
        (x, y), _, _, ex = S.state(who, t)
        out["foot_" + who] = (x, y, ex["z"])
    return out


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
        o.location = (x, y, ex["z"])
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


# ------------------------------------------------------------------ cameras
CAMS = {}


def make_cam(name, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    cam.data.clip_start = 0.05
    cam.data.clip_end = 40000
    tgt = bpy.data.objects.new(name + "_tgt", None)
    bpy.context.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    return cam, tgt


def key_loc(o, fr, p):
    o.location = p
    o.keyframe_insert("location", frame=fr)


CAM_FN = {}       # shot -> f(t) = (cam pos, target, lens) ; sampled every frame (no interpolation surprises)


def cam_fn(name):
    def deco(f):
        CAM_FN[name] = f
        return f
    return deco


def L(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def ease(u):
    return u * u * (3 - 2 * u)


def shaken(p, t):
    k = S.world_state(t)["shake"]
    if k <= 0:
        return p
    return (p[0] + k * 0.35 * math.sin(t * 47), p[1] + k * 0.25 * math.cos(t * 39), p[2] + k * 0.3 * math.sin(t * 53 + 1))


def G(x, y):
    return K.height(x, y)


@cam_fn("H1")
def _h1(t):
    u = ease(seg(t, 0.0, 5.0))
    return L((58.0, 48.0, 36.0), (36.0, 18.0, 21.0), u), L((0.0, -40.0, -2.0), (-2.0, -58.0, -5.0), u), 20


@cam_fn("D1")
def _d1(t):
    u = seg(t, 5.0, 8.0)
    return L((-0.6, -14.6, G(-0.6, -14.6) + 1.3), (-0.5, -13.4, G(-0.5, -13.4) + 1.35), u), (0.1, -3.0, G(0.1, -3.0) + 1.5), 21


@cam_fn("D2")
def _d2(t):
    u = t - 8.0
    yj = -10.0 - 7.0 * u
    return (10.5, yj - 3.5, G(10.5, yj) + 1.5), (2.0, yj + 2.2, G(2.0, yj) + 1.0), 22


@cam_fn("D3")
def _d3(t):
    u = ease(seg(t, 10.1, 12.4))
    return L((-1.1, -7.2, G(-1.1, -7.2) + 1.25), (-1.6, -6.1, G(-1.6, -6.1) + 1.25), u), (-2.25, -2.6, G(-2.25, -2.6) + 1.25), 26


@cam_fn("W1")
def _w1(t):
    u = ease(seg(t, 12.4, 15.6))
    p = L((1.4, -15.8), (0.9, -15.0), u)
    return (p[0], p[1], G(*p) + 0.75 - 0.1 * u), (-1.3, -11.2, G(-1.3, -11.2) + 0.55), 22


@cam_fn("W2")
def _w2(t):
    u = ease(seg(t, 15.6, 19.6))
    p = L((1.0, -6.0, G(1.0, -6.0) + 2.4), (12.0, 24.0, 36.0), u)
    tg = L((-1.0, -11.5, G(-1.0, -11.5) + 0.8), (-6.0, -46.0, -5.0), u)
    return p, tg, 20


@cam_fn("W3a")
def _w3a(t):
    u = seg(t, 19.6, 21.0)
    x, y = -0.6, -11.5
    return (x + 1.0, y + 5.2 - 0.5 * u, G(x, y) + 1.8), (x - 1.6, y - 60.0, G(x, y) + 0.6), 24


@cam_fn("W3b")
def _w3b(t):
    u = ease(seg(t, 21.0, 22.2))
    x, y = -0.6, -11.5
    return L((x + 0.2, y - 3.4, G(x, y) + 1.3), (x + 0.1, y - 2.4, G(x, y) + 1.35), u), (x, y, G(x, y) + 1.5), 28


@cam_fn("R1")
def _r1(t):
    u = seg(t, 22.2, 24.8)
    p = (6.0 - 0.6 * u, -7.4 + 0.3 * u)
    return (p[0], p[1], G(*p) + 1.7), (-12.0, -24.0, G(-12.0, -24.0) + 1.0), 22


@cam_fn("R2")
def _r2(t):
    u = seg(t, 24.8, 27.8)
    return (-6.6, 6.2 - 0.4 * u, G(-6.6, 6.0) + 1.5), (-9.0, -30.0, 1.2), 22


@cam_fn("R3")
def _r3(t):
    (x, y), _, _, ex = S.state("rex", t)
    # in front of the runners, higher up the path, looking back down at them and the sea behind
    dx, dy = 0.637, 0.771
    cx, cy = x + 6.0 * dx + 0.6, y + 6.0 * dy - 0.3
    cz = max(ex["z"] + 2.4, G(cx, cy) + 1.9)
    return (cx, cy, cz), (x - 9.0 * dx, y - 9.0 * dy, ex["z"] - 1.5), 20


@cam_fn("P1")
def _p1(t):
    u = ease(seg(t, 32.0, 35.05))
    return L((40.0, 30.0, 26.0), (35.0, 25.0, 22.0), u), (0.0, -80.0, 4.0 + 4.0 * u), 20


@cam_fn("P2")
def _p2(t):
    u = seg(t, 35.05, S.T_HIT)
    return shaken((14.5, 14.0 - 0.6 * u, G(14.5, 14.0) + 2.4), t), (8.0, -60.0, 9.0 + 6.0 * u), 16


@cam_fn("P3")
def _p3(t):
    u = ease(seg(t, 36.9, 38.7))
    return shaken(L((14.5, 64.6, K.LK_Z + 3.6), (14.5, 63.8, K.LK_Z + 3.4), u), t), (14.0, 0.0, 3.0), 20


@cam_fn("P4")
def _p4(t):
    u = ease(seg(t, 38.7, 43.0))
    return L((15.2, 46.2, K.LK_Z + 2.6), (15.0, 47.2, K.LK_Z + 2.5), u), (14.5, 56.4, K.LK_Z + 1.4), 26


def cameras():
    for name, f in CAM_FN.items():
        t0, t1 = S.shot_span(name)
        cam, tgt = make_cam(name, f(t0)[2])
        for fr in range(s2f(t0), s2f(t1) + 1):
            p, tg, lens = f(fr / FPS)
            key_loc(cam, fr, p)
            key_loc(tgt, fr, tg)
        CAMS[name] = cam


def cam_target(t):
    return CAM_FN[S.shot_at(t)](t)[1]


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
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 12
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.blur_glossy = 1.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.4
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.film_transparent = False
    r.use_persistent_data = True


def project_points(cam, t):
    out = {}
    for k, p in points(t).items():
        v = world_to_camera_view(scene, cam, Vector(p))
        out[k] = (v.x, 1 - v.y, v.z)
    return out


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(SPRITES, exist_ok=True)
    args = sys.argv[1:]
    pct = int(args[args.index("--pct") + 1]) if "--pct" in args else 50
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 16
    nums = [int(a) for i, a in enumerate(args) if a.isdigit() and (i == 0 or args[i - 1] not in ("--pct", "--samples"))]
    a, b = (nums[0], nums[1]) if len(nums) >= 2 else (0, S.F_END)
    t_build = time.time()
    D = K.build()
    K.lights(scene, D, el=26.0, az=50.0)
    cs = cards()
    cameras()
    setup_render(pct, samples)
    for o in bpy.data.objects:                       # debug: HIDE=prefix1,prefix2 hides objects
        if os.environ.get("HIDE") and o.name.startswith(tuple(os.environ["HIDE"].split(","))):
            o.hide_render = True
    print(f"built in {time.time() - t_build:.1f}s", flush=True)
    frames = [int(x) for x in os.environ.get("FRAMES", "").split(",") if x] or list(range(a, b + 1))
    for fr in frames:
        out = os.path.join(OUTDIR, f"f{fr:04d}.png")
        if os.path.exists(out) and not os.environ.get("FORCE"):
            continue
        t0 = time.time()
        t = fr / FPS
        scene.frame_set(fr)
        t1 = time.time()
        cam = camera_at(fr)
        scene.camera = cam
        st = S.world_state(t)
        cp = cam.matrix_world.translation
        tg = cam_target(t)
        sh = S.shot_at(t)
        st["cam"] = (cp.x, cp.y, cp.z)
        st["ocean_at"] = (0.0, -200.0 if t < 4.4 else -300.0)
        st["ocean_q"] = "wide"
        t2 = time.time()
        K.update(D, st)
        t3 = time.time()
        backs = place_cards(cs, fr, cam)
        t4 = time.time()
        json.dump({"cards": card_proj(cs, cam), "back": backs, "pts": project_points(cam, t)}, open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        t5 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s  (frame_set {t1 - t0:.1f}, state {t2 - t1:.1f}, update {t3 - t2:.1f},"
              f" cards {t4 - t3:.1f}, json {t5 - t4:.1f}, render {time.time() - t5:.1f})", flush=True)
