"""TaleBros #13 "The Bank Robbery Through a Tunnel" (hybrid): the 3D night street, cut-away tunnel, vault and radio room
(bank.py) with the flat 2D bros / constables / radio amateur on camera-facing cards (story.py). Cycles, persistent
data: only the animated parts are re-synced each frame.

python3 projects/tb13_baker_street/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb13_frames/f####.png (RGBA: the characters are holdout holes) + f####.json (card corners, back flags,
projected 3D points for the overlays). Env: FRAMES=1,2,3 renders just those frames; FORCE=1 re-renders; OUTDIR.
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
OUTDIR = os.environ.get("OUTDIR", os.path.join(ROOT, "output", "tb13_frames"))
SPRITES = os.path.join(ROOT, "output", "tb13_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import bank as K  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def points(t):
    out = {"radio": (-2.8, 3.2, 12.6), "lab_shop": (-18.0, 0.0, 2.3), "lab_rest": (-8.0, 0.0, 2.3),
           "lab_bank": (4.0, 0.0, 2.3), "lab_tun": (-6.0, 0.0, -2.3), "lab_vault": (6.3, 0.0, -0.5)}
    for i, x in enumerate((-18.0, -15.0, -10.0, -5.0, 0.0, 2.4, 4.0, 6.3)):
        out[f"tun{i}"] = (x, 0.0, -2.3)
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


def keys(t, ks):
    """piecewise path through [(t, pos, tgt), ...] with ease between keys."""
    if t <= ks[0][0]:
        return ks[0][1], ks[0][2]
    for (t0, p0, g0), (t1, p1, g1) in zip(ks, ks[1:]):
        if t <= t1:
            u = ease(seg(t, t0, t1))
            return L(p0, p1, u), L(g0, g1, u)
    return ks[-1][1], ks[-1][2]


RX = K.RX
TZ = K.CAV_Z0 + 0.06


@cam_fn("H1")
def _h1(t):
    u = ease(seg(t, 0.0, 2.15))
    return L((4.0, -1.0, 0.95), (3.4, -6.2, 2.2), u), L((4.0, 3.0, 1.6), (4.0, 3.0, 2.8), u), 20


@cam_fn("H2")
def _h2(t):
    p, g = keys(t, [(2.15, (3.0, -6.0, 1.4), (1.0, 3.0, 1.8)), (3.35, (-17.0, -3.0, 1.9), (-18.0, 2.0, 0.4)),
                    (3.7, (-18.0, 0.8, 1.5), (-18.0, 1.0, 0.0)), (4.0, (-18.0, 1.0, -1.4), (-17.0, 1.2, -2.6)),
                    (4.25, (-16.8, 1.45, -2.3), (-9.0, 1.45, -2.3))])
    return p, g, 20


@cam_fn("A1")
def _a1(t):
    u = ease(seg(t, 4.25, 6.95))
    return L((-60.0, -52.0, 58.0), (-16.0, -12.5, 3.4), u), L((-6.0, 0.0, 6.0), (-17.0, 3.0, 2.4), u), 20


@cam_fn("A2")
def _a2(t):
    xr = -26.0 + 3.2 * (t - 6.95) - 1.5
    return (xr, -5.2, 1.5), (xr + 0.4, 1.5, 1.3), 17


@cam_fn("S1")
def _s1(t):
    u = ease(seg(t, 9.45, 11.9))
    return L((-18.4, 9.5, 1.75), (-18.1, 8.4, 1.7), u), L((-17.8, 3.5, 1.35), (-17.9, 3.5, 1.4), u), 16


@cam_fn("S2a")
def _s2a(t):
    xc = L((-17.0,), (1.0,), ease(seg(t, 11.9, 13.4)))[0]
    return (xc, -12.5, -0.2), (xc, 3.0, -0.2), 18


@cam_fn("S2b")
def _s2b(t):
    xc = -8.0 + 2.6 * (t - 13.4) + 0.6
    return (xc, -5.0, -2.0), (xc, 1.4, -2.1), 22


@cam_fn("V1")
def _v1(t):
    u = ease(seg(t, 15.2, 18.0))
    return L((3.9, 2.2, -1.75), (5.4, 2.0, -1.8), u), L((5.2, 6.0, -2.0), (6.8, 6.0, -2.0), u), 16


@cam_fn("V2")
def _v2(t):
    u = seg(t, 18.0, 20.85)
    return L((8.6, 0.9, -1.9), (8.0, 0.7, -1.95), u), (6.2, 5.5, -1.9), 13


@cam_fn("R0")
def _r0(t):
    u = seg(t, 20.85, 21.95)
    return L((-2.9, 0.1, 12.45), (-2.8, 0.6, 12.4), u), (-2.8, 3.7, 12.2), 22


@cam_fn("R1")
def _r1(t):
    u = ease(seg(t, 21.95, 23.45))
    return L((-26.0, -26.0, 36.0), (-12.0, -20.0, 30.0), u), (-3.0, 3.0, 11.0), 18


@cam_fn("R2")
def _r2(t):
    u = ease(seg(t, 23.45, 25.2))
    return L((RX + 3.5, 0.8, 1.35), (RX + 3.3, 1.4, 1.3), u), (RX + 1.8, 3.3, 1.0), 20


@cam_fn("R3")
def _r3(t):
    u = ease(seg(t, 25.2, 26.0))
    return L((RX + 3.2, 1.2, 1.35), (RX + 2.9, 2.0, 1.35), u), L((RX + 1.7, 3.0, 1.05), (RX + 1.7, 2.6, 1.3), u), 28


@cam_fn("R4")
def _r4(t):
    u = ease(seg(t, 26.0, 27.5))
    return L((-6.0, -9.0, 1.3), (-1.0, -7.5, 1.3), u), L((-6.0, -1.0, 1.4), (2.0, 2.0, 1.6), u), 18


@cam_fn("R5a")
def _r5a(t):
    u = seg(t, 27.5, 28.5)
    return L((2.2, -3.4, 1.3), (2.6, -2.6, 1.4), u), (4.1, 2.8, 1.8), 20


@cam_fn("R5b")
def _r5b(t):
    u = seg(t, 28.5, 29.3)
    return L((3.6, 1.6, -2.2), (3.9, 1.8, -2.2), u), (5.9, 4.1, -2.4), 14


@cam_fn("E1")
def _e1(t):
    u = ease(seg(t, 29.3, 31.0))
    return L((4.3, -8.5, -2.2), (1.0, -13.2, 11.0), u), L((4.5, 3.0, -2.2), (1.0, 3.0, 8.5), u), 17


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
    scene.view_settings.exposure = 0.0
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
