"""TaleBros #16 "The Ancient Computer Hidden Underwater" (hybrid): the 3D night street, cut-away tunnel, vault and radio room
(bank.py) with the flat 2D bros / constables / radio amateur on camera-facing cards (story.py). Cycles, persistent
data: only the animated parts are re-synced each frame.

python3 projects/tb16_mary_celeste/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb16_frames/f####.png (RGBA: the characters are holdout holes) + f####.json (card corners, back flags,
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
OUTDIR = os.environ.get("OUTDIR", os.path.join(ROOT, "output", "tb16_frames"))
SPRITES = os.path.join(ROOT, "output", "tb16_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import sea as K  # noqa: E402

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
    out = {}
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


def far(t, ks):
    return keys(t, ks)


def far(t, ks):
    return keys(t, ks)


LAB_C = (500.0, 0.03, 1.45)
T = S.T


def span(name):
    return S.shot_span(name)


def U(name, t, e=True):
    t0, t1 = span(name)
    u = seg(t, t0, t1)
    return ease(u) if e else u


def group(t):
    ps = [S.state(w, t)[0] for w in S.WHO]
    return (sum(p[0] for p in ps) / 3.0, sum(p[1] for p in ps) / 3.0)


@cam_fn("H1")
def _h1(t):
    u = U("H1", t)
    a = math.radians(S.lerp(-125.0, -62.0, u))
    r = S.lerp(1.5, 0.8, u)
    return (LAB_C[0] + r * math.cos(a), LAB_C[1] + r * math.sin(a), 1.7 - 0.2 * u), (LAB_C[0] + 0.02, LAB_C[1], 1.45), S.lerp(22, 30, u)


@cam_fn("H2")
def _h2(t):
    u = U("H2", t)
    return L((-3.0, -13.0, 7.5), (-1.5, -9.0, 2.7), u), L((0.5, 3.0, 0.5), (1.0, 1.5, 0.6), u), 16


@cam_fn("A1")
def _a1(t):
    u = U("A1", t, False)
    gx, gy = group(t)
    z = S.floor_z("sea", gx, gy)
    return (gx + S.lerp(-4.2, 2.2, ease(u)), gy - 6.0, z + 1.2), (gx, gy, z + 1.05), 19


@cam_fn("A2")
def _a2(t):
    u = U("A2", t)
    gx, gy = group(t)
    z = S.floor_z("sea", gx, gy)
    return (gx + S.lerp(-3.6, 2.4, u), gy - S.lerp(6.6, 5.6, u), z + S.lerp(1.5, 1.9, u)), (gx, gy, z + 1.05), 18


@cam_fn("B1")
def _b1(t):
    u = U("B1", t)
    return L((-0.6, -7.2, 0.6), (2.3, -3.6, 0.5), u), L((3.0, -1.2, 0.5), (3.0, -1.2, 0.42), u), 19


@cam_fn("B2")
def _b2(t):
    u = U("B2", t)
    return L((1.0, -4.8, 1.0), (2.6, -4.0, 1.25), u), L((3.5, -0.9, 0.95), (3.6, -1.1, 1.0), u), 22


@cam_fn("C0")
def _c0(t):
    u = U("C0", t)
    return L((499.9, -4.5, 1.7), (500.0, -3.4, 1.6), u), L((500.0, 0.8, 1.35), (500.0, 0.2, 1.4), u), 17


@cam_fn("C2")
def _c2(t):
    u = U("C2", t)
    return L((501.3, -2.2, 1.55), (500.9, -1.9, 1.5), u), L((500.0, 0.4, 1.35), (500.0, 0.4, 1.35), u), 27


@cam_fn("D1")
def _d1(t):
    u = U("D1", t)
    return L((-1011.0, -0.3, 1.5), (-1010.0, -0.3, 1.5), u), L((-1000.0, 0.0, 6.5), (-1000.0, 0.0, 8.0), u), 12


@cam_fn("D2")
def _d2(t):
    u = U("D2", t)
    return L((-1010.0, -0.3, 1.5), (-1011.0, -0.3, 1.6), u), L((-1000.0, 0.0, 8.0), (-1000.0, 0.0, 7.0), u), 12


@cam_fn("D3")
def _d3(t):
    u = U("D3", t)
    return L((-1008.6, -0.6, 1.3), (-1017.0, -4.5, 5.0), u), L((-1004.0, 0.0, 1.5), (-1002.0, 0.0, 3.2), u), 13


@cam_fn("E1")
def _e1(t):
    u = U("E1", t)
    return L((500.0, -2.4, 2.2), (499.0, -4.6, 3.1), u), L((500.0, 0.0, 1.4), (500.0, 0.4, 1.3), u), 19


@cam_fn("E2")
def _e2(t):
    u = U("E2", t)
    return L((500.0, -2.7, 2.15), (500.0, -2.3, 2.05), u), L((500.0, 1.3, 1.15), (500.0, 1.3, 1.15), u), 20


@cam_fn("BLACK")
def _blk(t):
    return (500.0, -2.3, 2.05), (500.0, 1.3, 1.15), 20


# per-line close-up camera: (arc start deg, arc end deg, dist start, dist end, lens, extra height). Mixed sides, pushes, pulls
CU_ARC = {
    "j1": (-18, 6, 3.0, 2.6, 1.7, 1.4, 0.0), "t1": (20, 8, 2.6, 2.8, 1.6, 1.3, 0.0), "j2": (0, 0, 2.4, 2.4, 1.5, 1.15, 0.1),
    "r1": (-14, 10, 2.8, 2.4, 1.6, 1.3, 0.0), "j3": (-22, -8, 2.6, 2.2, 1.6, 1.25, 0.1), "r2": (15, -10, 2.6, 2.6, 1.7, 1.45, 0.0),
    "t3": (-25, -10, 2.4, 2.2, 1.5, 1.2, 0.0), "j4": (22, 6, 2.6, 2.2, 1.5, 1.2, 0.1), "r3": (-15, 15, 2.6, 2.6, 1.6, 1.4, 0.0),
    "j5": (-8, 12, 2.8, 2.2, 1.8, 1.25, 0.0), "t4": (25, 10, 2.6, 2.3, 1.6, 1.3, 0.0),
    "j6": (-30, -12, 2.6, 2.2, 1.6, 1.25, 0.0), "t5": (12, 0, 2.4, 2.1, 1.5, 1.2, 0.0),
}
CU_SIDE = {"rex": -0.5, "theo": 0.55, "jax": 0.1}
CU_LAB_X = {"theo": -1.6, "rex": 1.1, "jax": -1.2}


def make_cu(name):
    line = name[3:]
    who = S.SPEAKER[line]
    mode = S.MODE[name]
    var = S.CU_VAR.get(line, "single")
    partner = S.PARTNER.get(line)

    def f(t):
        u = U(name, t, False)
        (x, y), _, _, ex = S.state(who, t)
        fz = ex["z"]
        if var == "two":
            (px, py), _, _, _ = S.state(partner, t)
            mx, my = (x + px) / 2, (y + py) / 2
            if mode == "coast":
                d = (abs(y - py) + 1.7) * 1.93 * S.lerp(1.0, 0.92, u)
                return (mx + d, my, fz + 1.2), (mx, my, fz + 0.85), 26
            d = (abs(x - px) + 1.7) * 1.93 * S.lerp(1.0, 0.92, u)
            if mode == "lab":
                return (mx, my - d, 1.95), (mx, my, 0.85), 26
            return (mx, my - d, fz + 1.2), (mx, my, fz + 0.85), 26
        if var == "low":
            d = S.lerp(2.3, 1.9, u)
            if mode == "coast":
                return (x + d, y, fz + 0.3), (x, y, fz + 1.15), 22
            return (x + CU_SIDE[who] * 1.2, y - d, fz + 0.3), (x, y, fz + 1.15), 22
        a0, a1, d0, d1, w0, w1, dz = CU_ARC.get(line, (0.0, 0.0, 2.7, 2.3, 1.5, 1.3, 0.0))
        a = math.radians(S.lerp(a0, a1, u))
        d = S.lerp(d0, d1, u)
        ln = d * 13.5 / S.lerp(w0, w1, u)
        if mode == "sea":
            return (x + d * math.sin(a), y - d * math.cos(a), fz + 1.08 + dz), (x, y, fz + 0.95), ln
        if mode == "lab":
            d *= 0.9
            a = math.radians(S.lerp(34, 26, u)) * (1 if CU_LAB_X[who] > 0 else -1)
            return (x + d * math.sin(a), y - d * math.cos(a), 1.8 + dz), (x, y, 0.95), ln * 1.3
        d *= 0.9
        return (x + d * math.cos(a), y + d * math.sin(a), fz + 1.08 + dz), (x, y, fz + 0.95), ln
    return f


for _n in [n for _, n, _ in S.SHOTS if n.startswith("CU_")]:
    CAM_FN[_n] = make_cu(_n)


def cameras():
    for name, f in CAM_FN.items():
        if name not in S.MODE:
            continue
        t0, t1 = S.shot_span(name) if name != "BLACK" else (S.T_BLACK, S.T_BLACK + 6.0)
        cam, tgt = make_cam(name, f(t0)[2])
        for fr in range(s2f(t0), s2f(t1) + 1):
            p, tg, lens = f(fr / FPS)
            key_loc(cam, fr, p)
            key_loc(tgt, fr, tg)
            cam.data.lens = lens
            cam.data.keyframe_insert("lens", frame=fr)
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
        st["cam"] = (cp.x, cp.y, cp.z)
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
