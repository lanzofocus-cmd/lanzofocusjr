"""TaleBros #9 (hybrid): the 3D salt lake (lake.py) with the flat 2D bros on camera-facing cards (story.py): they
wade in from the beach, pop up and float (the water hides/refracts what is below the water line), plus the egg
experiment in the two glass tanks. Rendered with Cycles.

python3 projects/tb09_salt_lake/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb09_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners, back flags,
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
OUTDIR = os.path.join(ROOT, "output", "tb09_frames")
SPRITES = os.path.join(ROOT, "output", "tb09_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import lake as K  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def points(t):
    st = S.lake_state(t)
    gy = K.TABLE[1]
    out = {}
    for kind, x in K.TANK_X.items():
        out["tank_top_" + kind] = (x, gy, K.TABLE_Z + K.TANK_H + 0.02)
        out["tank_bot_" + kind] = (x, gy, K.TABLE_Z - 0.03)
        out["tank_mid_" + kind] = (x, gy, K.TANK_Z + K.WATER_IN * 0.5)
        out["surf_" + kind] = (x, gy, K.TANK_Z + K.WATER_IN)
        out["egg_" + kind] = (x, gy, st["egg_" + kind])
    for who in S.WHO:
        (x, y), _, _, ex = S.state(who, t)
        out["wl_" + who] = (x, y - 0.02, 0.0)
    out["sign"] = (2.4, 2.86, K.bed(2.9) + 1.25)
    out["tower"] = (-3.0, 3.0, K.bed(3.6) + 2.2)
    out["rope_l"] = (-K.ROPE_X, -1.0, 0.05)
    out["rope_r"] = (K.ROPE_X, -1.0, 0.05)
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
        o.location = (x, y, ex.get("z", S.ground(x, y)))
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
    cam.data.clip_start = 0.01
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

    def track(t0, t1, who, off, aim, step=0.25):
        pk, tk = [], []
        tt_ = t0
        while tt_ <= t1 + 1e-6:
            (x, y), _, _, _ = S.state(who, tt_)
            pk.append((tt_, (x + off[0], y + off[1], off[2])))
            tk.append((tt_, (x + aim[0], y + aim[1], aim[2])))
            tt_ += step
        return pk, tk

    gx, gy = K.TABLE
    tz = K.TABLE_Z
    # C1 hook: wide, low over the lake toward the salt beach; the bros wade in (slow push + rise)
    shot("C1", [(0.55, -5.6, 0.5), (0.5, -4.8, 0.62)], [(0.35, 3.0, 0.95), (0.4, 2.6, 0.9)], 22)
    shot("C2", [(1.45, -3.0, 0.9), (1.32, -2.6, 0.84)], [(0.95, 0.4, 0.72), (0.95, 0.2, 0.66)], 24)
    shot("C3", [(1.15, -2.3, 0.82), (1.1, -2.1, 0.82)], [(0.95, 0.1, 0.7), (0.95, 0.1, 0.72)], 26)
    shot("C4", [(0.22, -2.6, 0.82), (0.14, -2.35, 0.78)], [(0.0, 0.2, 0.68), (0.0, 0.2, 0.66)], 24)
    shot("C5", [(-2.4, -3.4, 0.34), (-1.7, -3.7, 0.38)], [(0.0, 0.25, 0.55), (0.2, 0.25, 0.55)], 20)
    shot("C6", [(-0.72, -2.45, 0.84), (-0.8, -2.25, 0.82)], [(-0.95, 0.35, 0.7), (-0.95, 0.35, 0.7)], 26)
    shot("C7", [(gx + 0.1, gy - 1.45, tz + 0.32), (gx + 0.06, gy - 1.28, tz + 0.29)],
         [(gx, gy, tz + 0.17), (gx, gy, tz + 0.16)], 26)
    shot("C8", [(1.4, -2.5, 0.6), (1.25, -2.3, 0.64)], [(0.95, 0.1, 0.72), (0.95, 0.1, 0.72)], 24)
    shot("C9", [(0.8, -2.6, 0.85), (0.72, -2.45, 0.82)], [(0.45, 0.15, 0.66), (0.45, 0.15, 0.66)], 22)
    shot("C10", [(22.3, (0.0, -4.9, 1.6)), (S.T_FREEZE + 0.1, (0.0, -4.4, 1.45))],
         [(22.3, (0.0, 1.6, 0.85)), (S.T_FREEZE + 0.1, (0.0, 1.4, 0.8))], 18)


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
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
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
        cam = camera_at(fr)
        scene.camera = cam
        K.update(D, S.lake_state(t))
        backs = place_cards(cs, fr, cam)
        json.dump({"cards": card_proj(cs, cam), "back": backs, "pts": project_points(cam, t)}, open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
