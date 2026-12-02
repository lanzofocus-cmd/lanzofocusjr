"""TaleBros "The Island That Moved" (hybrid): the 3D island world (island.py) with the flat 2D bros on
camera-facing cards (story.py). Rendered with Cycles (persistent data: only the ocean, cards and animated parts
are re-synced each frame).

python3 projects/tb11_island_moved/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb11_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners, back flags,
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
OUTDIR = os.environ.get("OUTDIR", os.path.join(ROOT, "output", "tb11_frames"))
SPRITES = os.path.join(ROOT, "output", "tb11_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import island as K  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def eye_world(t):
    (hx, hy, hz), pitch = S.head_state(t)
    ex, ey, ez = K.EYE_LOCAL
    p = math.radians(-pitch)
    ex, ez = ex * math.cos(p) + ez * math.sin(p), -ex * math.sin(p) + ez * math.cos(p)
    c, s = math.cos(K.HEAD_YAW), math.sin(K.HEAD_YAW)
    return (hx + ex * c - ey * s, hy + ex * s + ey * c, hz + ez)


def points(t):
    out = {"eye": eye_world(t),
           "tower_base": (K.TOWER_C[0], K.TOWER_C[1] - 2.8, K.PLAZA_Z + S.lift(t)),
           "tower_top": (K.TOWER_C[0], K.TOWER_C[1], K.PLAZA_Z - 16 + S.world_state(t)["tower"] + 17.5 + S.lift(t)),
           "ring": (K.PLAZA_C[0], K.PLAZA_C[1], K.PLAZA_Z + 0.1 + S.lift(t)),
           "bow": S.boat_to_world(2.1, 0, 0.0, t), "stern": S.boat_to_world(-2.4, 0, -0.2, t),
           "head": (K.HEAD_C[0] + 8, K.HEAD_C[1] - 4, S.head_state(t)[0][2] + 2)}
    for i, (wx, wy, _) in enumerate(K.WATCHERS):
        out[f"watch{i}"] = (wx, wy, K.height(wx, wy) + 2.55)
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


@cam_fn("H1")
def _h1(t):
    u = seg(t, 0, 4.5)
    a = math.radians(-112 + 26 * u)
    r, z = 250 - 40 * u, 128 - 30 * u
    return (r * math.cos(a), r * math.sin(a), z), (0, 4, 2 - 2 * u), 26


@cam_fn("B1")
def _b1(t):
    x, y, z, *_ = S.boat_state(t)
    u = seg(t, 4.5, 7.4)
    return (x + 8.4 - 0.8 * u, y + 3.6 - 1.4 * u, 1.9), (x, y + 0.1, 1.05), 24


@cam_fn("B2")
def _b2(t):
    tx, ty, tz = S.boat_to_world(-0.3, 0, -0.33, t)
    u = seg(t, 7.4, 9.2)
    x, y, *_ = S.boat_state(t)
    return (x + 4.8 - 0.4 * u, ty + 2.2 - 0.3 * u, 1.75), (tx, ty, 1.3), 26


@cam_fn("B3")
def _b3(t):
    x, y, *_ = S.boat_state(t)
    u = seg(t, 9.2, 10.8)
    return (x + 1.8, y - 6.5 + 0.6 * u, 2.0 - 0.15 * u), (x - 4.5, y + 30.0, 2.0), 22


@cam_fn("J1")
def _j1(t):
    u = ease(seg(t, 10.8, 13.2))
    return L((-5.2, -44.0, 3.5), (-4.8, -44.8, 3.2), u), (1.2, -48.0, 1.4 + 0.3 * u), 20


@cam_fn("J2")
def _j2(t):
    u = ease(seg(t, 13.2, 16.4))
    y = -48.0 + 9.5 * u
    z = K.height(K.path_x(y), y) + 3.4 - 1.6 * u
    ty = y + 11
    return (K.path_x(y) + 0.3, y, z), (K.path_x(ty), ty, K.height(K.path_x(ty), ty) + 1.6), 20


@cam_fn("J3")
def _j3(t):
    u = seg(t, 16.4, 19.1)
    g = K.height(0.5, -31.5)
    return L((2.4, -28.6, g + 2.4), (2.25, -29.0, g + 2.3), u), (-0.3, -34.7, g + 1.7), 22


@cam_fn("M1")
def _m1(t):
    u = ease(seg(t, 19.1, 22.2))
    return L((-0.6, -19.8, 6.7), (-0.4, -19.0, 6.3), u), (0.2, -9.5, 3.6), 18


@cam_fn("M2")
def _m2(t):
    u = seg(t, 22.2, 24.7)
    return L((0.6, -11.8, 7.6), (0.5, -11.1, 7.0), u), (0.0, -5.4, 3.2), 22


@cam_fn("M3")
def _m3(t):
    u = seg(t, 24.7, 28.6)
    g = K.height(K.path_x(-19.0), -19.0)
    return L((K.path_x(-19.6) + 0.4, -19.6, g + 1.0), (K.path_x(-18.6) + 0.4, -18.6, g + 0.95), u), (0.7, -2.0, 7.2 + 1.5 * ease(seg(t, 25, 27.7))), 18


@cam_fn("T1")
def _t1(t):
    u = seg(t, 28.6, 32.6)
    k = u ** 1.6 * (3 - 2 * u) / (1 + 0.0 * u)
    k = min(1.0, ease(u) * 0.35 + (1 - (1 - u) ** 3) * 0.65)
    p = L((1.8, -26.0, 6.0), (110.0, -255.0, 160.0), k)
    tg = L((0.0, -8.0, 6.0), (10.0, 0.0, 0.0), ease(u))
    return p, tg, 22


@cam_fn("T2")
def _t2(t):
    u = seg(t, 32.6, 35.3)
    e = eye_world(t)
    return L((88.8, -32.4, 1.35), (87.9, -30.3, 1.3), u), (e[0], e[1], e[2] - 0.2), 38


@cam_fn("T3")
def _t3(t):
    g = K.height(0.4, -47.4) + S.lift(t)
    u = seg(t, 35.3, 37.2)
    return (1.0, -52.6 + 0.4 * u, g + 1.5), (0.25, -46.6, g + 1.55), 26


@cam_fn("R1")
def _r1(t):
    u = seg(t, 37.2, 39.7)
    y = -53.8 - 8.5 * u
    g = max(K.height(-2.6, y) + S.lift(t), 0.0)
    ty = -46.5 - 8.5 * u
    return (-2.8, y - 1.5, g + 1.45), (0.5, ty, K.height(0.5, ty) + S.lift(t) + 1.5), 20


@cam_fn("R2")
def _r2(t):
    u = seg(t, 39.7, 43.75)
    return L((30.0, -121.0, 6.0), (29.0, -116.0, 7.5), u), (55.0, -5.0, 14.0 + 4 * u), 20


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
    K.lights(scene, D)
    cs = cards()
    cameras()
    setup_render(pct, samples)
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
        st["ocean_at"] = (0.0, 0.0) if sh in ("H1", "T1", "R2") else ((cp.x + tg[0]) / 2, (cp.y + tg[1]) / 2)
        st["ocean_q"] = "off" if sh in ("J2", "M1", "M2", "M3") else "wide" if sh in ("H1", "T1", "R2") else "near"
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
