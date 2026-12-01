"""TaleBros #7 (hybrid): the 3D kitchen (kitchen.py) with the flat 2D bros standing behind the island on
camera-facing cards (story.py), plus the animated science props (ice falling + melting, salt, meltwater, frosting
bowl, thermometer, bottle, soda puddles). Rendered with Cycles.

python3 projects/tb07_salty_ice/scene.py [first last] [--pct 50] [--samples 16]
Writes output/tb07_frames/f####.png (RGBA: the bros are holdout holes) + f####.json (card corners, back flags,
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
OUTDIR = os.path.join(ROOT, "output", "tb07_frames")
SPRITES = os.path.join(ROOT, "output", "tb07_sprites")

bpy.ops.wm.read_factory_settings(use_empty=True)
import kitchen as K  # noqa: E402

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, S.F_END


def s2f(t):
    return int(round(t * FPS))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def points(t):
    st = S.bowl_state(t)
    bx, by, bz = K.BOWL
    tx, ty = K.THERMO
    c2 = st["cubes"][9]
    return {"bowl": (bx, by, bz + K.BOWL_H), "bowl_in": (bx, by + 0.03, bz + 0.05),
            "temp": (tx, ty, K.temp_z(st["temp"])), "zero": (tx, ty, K.temp_z(0)), "m12": (tx, ty, K.temp_z(-12)),
            "cube": c2[0] if c2 else (bx, by, bz),
            "grain": (c2[0][0], c2[0][1], c2[0][2] + 0.024) if c2 else (bx, by, bz),
            "water": (bx - 0.06, by - 0.11, bz + 0.012 + st["water"]),
            "bottle": (K.BOTTLE[0], K.BOTTLE[1], bz + 0.12), "wall": (bx - 0.175, by - 0.02, bz + 0.07)}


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

    bx, by, bz = K.BOWL
    # C1 hook macro: thermometer plunging, frost, ice + salt; slow push
    shot("C1", [(0.30, -0.62, 1.22), (0.21, -0.47, 1.17)], [(0.06, -0.1, 1.08), (0.07, -0.11, 1.08)], 32)
    shot("C2", [(0.35, -3.0, 1.66), (0.2, -2.45, 1.6)], [(0.0, 0.5, 1.3), (0.0, 0.5, 1.32)], 20)
    shot("C3", [(0.25, -1.25, 1.42), (0.18, -1.1, 1.42)], [(-0.05, 0.8, 1.22), (-0.05, 0.8, 1.24)], 28)
    shot("C4", [(0.04, -0.55, 1.5), (0.03, -0.47, 1.46)], [(0.0, -0.02, 1.0), (0.0, -0.03, 1.0)], 30)
    shot("C5", [(0.3, -1.0, 1.36), (0.26, -0.88, 1.34)], [(0.18, 0.25, 1.12), (0.18, 0.25, 1.12)], 24)
    shot("C6", [(-0.55, -1.15, 1.45), (-0.6, -1.0, 1.45)], [(-0.68, 0.8, 1.32), (-0.68, 0.8, 1.33)], 30)
    shot("C7", [(-0.16, -0.62, 1.27), (-0.1, -0.5, 1.22)], [(0.02, -0.08, 1.03), (0.03, -0.08, 1.03)], 30)
    shot("C8", [(0.45, -1.05, 1.38), (0.42, -0.95, 1.38)], [(0.42, 0.6, 1.25), (0.42, 0.6, 1.27)], 24)
    shot("C9", [(0.38, -1.6, 1.5), (0.35, -1.45, 1.48)], [(0.36, 0.8, 1.25), (0.36, 0.8, 1.25)], 24)
    c0 = K.CUBES[9]
    shot("C10", [(c0[0] - 0.04, c0[1] - 0.17, c0[2] + 0.1), (c0[0] - 0.03, c0[1] - 0.13, c0[2] + 0.085)],
         [(c0[0], c0[1], c0[2]), (c0[0], c0[1] + 0.005, c0[2])], 34)
    tx, ty = K.THERMO
    shot("C11", [(tx + 0.07, ty - 0.2, K.temp_z(-6) + 0.02), (tx + 0.05, ty - 0.16, K.temp_z(-6) + 0.015)],
         [(tx, ty, K.temp_z(-6)), (tx, ty, K.temp_z(-6))], 34)
    shot("C12", [(15.3, (-0.42, -0.72, 1.3)), (17.0, (-0.05, -0.8, 1.32)), (18.6, (0.35, -0.72, 1.3))],
         [(15.3, (0.0, -0.05, 1.07)), (17.0, (0.0, -0.05, 1.07)), (18.6, (0.02, -0.05, 1.07))], 26)
    shot("C13", [(0.85, -1.55, 1.62), (0.8, -1.4, 1.62)], [(0.66, 0.8, 1.6), (0.66, 0.8, 1.6)], 26)
    shot("C14", [(1.75, -2.25, 1.62), (1.65, -2.12, 1.62)], [(-0.12, 0.8, 1.45), (-0.12, 0.8, 1.45)], 24)
    shot("C15", [(21.6, (-1.85, -2.35, 1.62)), (S.T_FREEZE + 0.1, (-1.7, -2.15, 1.6))],
         [(21.6, (0.05, 0.8, 1.45)), (S.T_FREEZE + 0.1, (0.05, 0.8, 1.45))], 24)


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
    scene.cycles.transmission_bounces = 4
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
    K.lights(scene)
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
        K.update(D, S.bowl_state(t))
        backs = place_cards(cs, fr, cam)
        json.dump({"cards": card_proj(cs, cam), "back": backs, "pts": project_points(cam, t)}, open(out[:-4] + ".json", "w"))
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"frame {fr} {time.time() - t0:.1f}s", flush=True)
