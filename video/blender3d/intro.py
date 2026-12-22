"""The v01 intro rendered in Blender (bpy): part A (0 - 4.33 s) the rocket-and-trampoline gag with a rigged human,
part B (4.33 - 9.2 s) the same man in a spotlight who looks up and points at the viewer. Captions are added later by
the project's scenes.py. Everything is a function of video time, so any frame can be rendered on its own.

  /tmp/bvenv/bin/python -I blender3d/intro.py --part A --avatar <Male_Adult_17 dir> --out <dir>
        [--frames 0,31,64]  render only these video frames      [--scale 0.4] [--samples 16]  quick previews

The avatar is from Microsoft Rocketbox (MIT licence), see blender3d/fetch_assets.sh.
Needs: python3.11 venv with `bpy==4.5.*`, numpy, pillow.
"""
import argparse, math, os, random, sys, time

import bpy  # first: it puts Blender's own modules (addon_utils, mathutils) on the path
import addon_utils
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from PIL import Image, ImageFilter

FPS = 30
# narration times (seconds), from projects/v01/words.json + intro offset
FIRE, HIT, MAXD, REL, BACK, BOOM, END_A = 1.04, 2.14, 2.74, 2.98, 3.5, 4.02, 4.33
END_B = 9.2
LZ, LY = 1.5, -0.235         # height and side offset of the launcher / rocket line
MX, DMAX = 7.5, 2.1         # trampoline mat plane (x) and how far it stretches
MAT_R, FRAME_R = 1.12, 1.42


# ------------------------------------------------------------------------------------------------- little maths
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, t0, d):
    return clamp((t - t0) / d)


def ease(u):
    u = clamp(u); return u * u * (3 - 2 * u)


def eout(u, p=2.0):
    return 1 - (1 - clamp(u)) ** p


def lerp(a, b, u):
    if isinstance(a, (tuple, list, Vector)):
        return Vector(a).lerp(Vector(b), u)
    return a + (b - a) * u


def keys(t, pts):
    """Piecewise eased interpolation over [(time, value), ...]; values may be vectors."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return pts[-1][1]


def pulse(t, t0, up=0.05, down=0.3):
    if t < t0 - up:
        return 0.0
    if t < t0:
        return (t - t0 + up) / up
    return math.exp(-(t - t0) / down * 3)


# ------------------------------------------------------------------------------------------------- blender helpers
def link(o):
    bpy.context.scene.collection.objects.link(o); return o


def empty(name, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None)); o.location = loc; return o


def material(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, spec=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if spec is not None:
        b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def detail(m, scale, bump, vary):
    """Fine surface grain: noise drives a small bump and a little roughness variation, so paint reads as a real surface."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    co = nt.nodes.new("ShaderNodeTexCoord")
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 5
    nt.links.new(co.outputs["Object"], no.inputs["Vector"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.01
    nt.links.new(no.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    r = b.inputs["Roughness"].default_value
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.35, 0.65
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = max(0.0, r - vary), min(1.0, r + vary)
    nt.links.new(no.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def mesh_obj(name, verts, faces, mats=(), parent=None, smooth=True, mat_index=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in mats:
        me.materials.append(m)
    if mat_index is not None:
        for p, i in zip(me.polygons, mat_index):
            p.material_index = i
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(40))    # crisp edges, smooth curves
    o = link(bpy.data.objects.new(name, me))
    if parent:
        o.parent = parent
    return o


def lathe(name, profile, mats, parent=None, n=96, matfn=None):
    """Surface of revolution around the X axis; profile = [(x, radius), ...]."""
    verts, faces, mi = [], [], []
    for x, r in profile:
        for j in range(n):
            a = 2 * math.pi * j / n
            verts.append((x, r * math.cos(a), r * math.sin(a)))
    for i in range(len(profile) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
            mi.append(matfn((profile[i][0] + profile[i + 1][0]) / 2) if matfn else 0)
    o = mesh_obj(name, verts, faces, mats, parent, mat_index=mi)
    mod = o.modifiers.new("edge", "EDGE_SPLIT"); mod.split_angle = math.radians(38)
    return o


def cylinder(name, p0, p1, r, mat, parent=None, n=48):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0; L = d.length
    verts = [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for z in (0, L) for j in range(n)]
    faces = [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    o = mesh_obj(name, verts, faces, [mat], parent)
    o.location = p0
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    mod = o.modifiers.new("edge", "EDGE_SPLIT"); mod.split_angle = math.radians(38)
    return o


def box(name, size, loc, mat, parent=None, rot=(0, 0, 0), bevel=0.012):
    sx, sy, sz = [s / 2 for s in size]
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, [mat], parent, smooth=True)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        mod = o.modifiers.new("b", "BEVEL"); mod.width = bevel; mod.segments = 3
    return o


def torus(name, center, R, r, mat, parent=None, n=96, m=16):
    """Ring in the YZ plane (facing along X)."""
    cx, cy, cz = center
    verts, faces = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m):
            b = 2 * math.pi * j / m
            rr = R + r * math.cos(b)
            verts.append((cx + r * math.sin(b), cy + rr * math.cos(a), cz + rr * math.sin(a)))
    for i in range(n):
        for j in range(m):
            a, b = i * m + j, ((i + 1) % n) * m + j
            faces.append((a, b, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m))
    return mesh_obj(name, verts, faces, [mat], parent)


def light(name, kind, loc, power, color=(1, 1, 1), size=0.2, rot=None, look=None, spot=None):
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = color
    if kind == "AREA":
        l.size = size
    elif kind == "SPOT":
        l.spot_size, l.spot_blend = spot or (math.radians(40), 0.6)
        l.shadow_soft_size = size
    else:
        l.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if rot is not None:
        o.rotation_euler = rot
    return o


def node(tree, kind, **inputs):
    n = tree.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def math_node(tree, op, a, b=None):
    n = tree.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            tree.links.new(v, n.inputs[i])
    return n.outputs[0]


def grid_material(name, base, line, line_strength, spacing, width, rough, spec=0.5):
    m = material(name, base, rough, spec=spec)
    t = m.node_tree
    tc = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(tc.outputs["Object"], sep.inputs[0])
    masks = []
    for axis in (0, 1):
        u = math_node(t, "MULTIPLY", sep.outputs[axis], 1 / spacing)
        u = math_node(t, "FRACT", u)
        u = math_node(t, "ABSOLUTE", math_node(t, "SUBTRACT", u, 0.5))
        masks.append(math_node(t, "GREATER_THAN", u, 0.5 - width / spacing / 2))
    mask = math_node(t, "MAXIMUM", masks[0], masks[1])
    em = node(t, "ShaderNodeEmission", Color=(*line, 1), Strength=line_strength)
    mix = t.nodes.new("ShaderNodeMixShader")
    t.links.new(mask, mix.inputs[0])
    t.links.new(t.nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    t.links.new(em.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


def plane(name, w, h, mat, loc, rot=(0, 0, 0)):
    o = mesh_obj(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)],
                 [mat], smooth=False)
    o.location = loc; o.rotation_euler = rot
    return o


# ------------------------------------------------------------------------------------------------- textures
def save_png(arr, path):
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(path)
    im = bpy.data.images.load(path, check_existing=False)
    return im


def fbm(n, seed, octaves=5):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = 4 * 2 ** o
        small = Image.fromarray((rng.random((k, k)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
        out += np.asarray(small, np.float32) / 255 * amp; tot += amp; amp *= 0.55
    return out / tot


def smoke_texture(tmp, seed):
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1) * 2 - 1
    r = np.sqrt(xx * xx + yy * yy)
    noise = fbm(n, seed)
    a = np.clip((1.0 - r - (noise - 0.5) * 0.9) * 1.6, 0, 1) ** 1.3
    a *= np.clip((0.98 - r) / 0.15, 0, 1)
    rgba = np.zeros((n, n, 4), np.float32)
    rgba[..., :3] = (0.55 + 0.45 * fbm(n, seed + 7))[..., None]
    rgba[..., 3] = a
    return save_png(rgba, os.path.join(tmp, "smoke%d.png" % seed))


def bullseye_texture(tmp):
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1) * 2 - 1
    r = np.sqrt(xx * xx + yy * yy)
    col = np.zeros((n, n, 3), np.float32) + np.array([0.035, 0.037, 0.045], np.float32)
    weave = ((np.sin(xx * 520) * np.sin(yy * 520)) > 0.35).astype(np.float32)
    col += weave[..., None] * 0.035
    red, white = np.array([0.85, 0.05, 0.04]), np.array([0.92, 0.92, 0.9])
    for lo, hi, c in ((0.0, 0.085, red), (0.085, 0.155, white), (0.155, 0.235, red), (0.34, 0.375, white), (0.55, 0.575, red)):
        col[(r >= lo) & (r < hi)] = c
    col[(r > 0.93) & (r < 0.96)] = white * 0.6
    return save_png(col, os.path.join(tmp, "bullseye.png"))


# ------------------------------------------------------------------------------------------------- the person
class Rig:
    """Poses a Rocketbox biped procedurally: all rotations are computed in armature space from world directions."""

    def __init__(self, folder):
        name = os.path.basename(os.path.normpath(folder))
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, "Export", name + "_facial.fbx"), use_anim=False)
        new = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in new if o.type == "ARMATURE")
        self.mesh = next(o for o in new if o.type == "MESH")
        self.arm.animation_data_clear()
        self.root = empty("man")
        self.arm.parent = self.root
        self.pb = self.arm.pose.bones
        for b in self.pb:
            b.rotation_mode = "QUATERNION"
        self.up()
        self.used = set()
        self.keys = self.mesh.data.shape_keys.key_blocks
        self.used_keys = set()
        self.rest_head = {b.name: (self.arm.matrix_world @ b.head).copy() for b in self.pb}
        self.soot = self._materials(os.path.join(folder, "Textures"))

    def _materials(self, tex):
        files = os.listdir(tex)
        soot_value = None
        for m in self.mesh.data.materials:
            part = "head" if "head" in m.name else "body"
            find = lambda kind: os.path.join(tex, next(f for f in files if f.endswith("%s_%s.tga" % (part, kind))))
            t = m.node_tree
            t.nodes.clear()
            out = t.nodes.new("ShaderNodeOutputMaterial")
            b = t.nodes.new("ShaderNodeBsdfPrincipled")
            col = t.nodes.new("ShaderNodeTexImage"); col.image = bpy.data.images.load(find("color"))
            nor = t.nodes.new("ShaderNodeTexImage"); nor.image = bpy.data.images.load(find("normal"))
            nor.image.colorspace_settings.name = "Non-Color"
            spe = t.nodes.new("ShaderNodeTexImage"); spe.image = bpy.data.images.load(find("specular"))
            spe.image.colorspace_settings.name = "Non-Color"
            nmap = t.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.8
            t.links.new(nor.outputs["Color"], nmap.inputs["Color"])
            t.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
            rough = math_node(t, "SUBTRACT", 0.82, math_node(t, "MULTIPLY", spe.outputs["Color"], 0.55))
            t.links.new(rough, b.inputs["Roughness"])
            b.inputs["Specular IOR Level"].default_value = 0.35
            colour = col.outputs["Color"]
            if part == "head":   # soot from the explosion: dark blotches, amount keyed over time
                tc = t.nodes.new("ShaderNodeTexCoord")
                noise = node(t, "ShaderNodeTexNoise", Scale=9.0, Detail=5.0, Roughness=0.65)
                t.links.new(tc.outputs["UV"], noise.inputs["Vector"])
                blot = math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", noise.outputs["Fac"], 0.42), 6.0)
                blot.node.use_clamp = True
                soot_value = t.nodes.new("ShaderNodeValue"); soot_value.outputs[0].default_value = 0.0
                amt = math_node(t, "MULTIPLY", blot, soot_value.outputs[0])
                mix = t.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"   # colour sockets are 6/7, output 2
                t.links.new(amt, mix.inputs[0])
                t.links.new(colour, mix.inputs[6])
                mix.inputs[7].default_value = (0.012, 0.01, 0.009, 1)
                colour = mix.outputs[2]
            t.links.new(colour, b.inputs["Base Color"])
            t.links.new(b.outputs["BSDF"], out.inputs["Surface"])
        return soot_value

    # -- primitives
    def up(self):
        bpy.context.view_layer.update()

    def reset(self, loc=(0, 0, 0), yaw=0.0):
        self.root.location = loc
        self.root.rotation_euler = (0, 0, yaw)
        for b in self.pb:
            b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
        self.up()

    def head(self, n):
        return self.arm.matrix_world @ self.pb[n].head

    def _local(self, v):
        return (self.arm.matrix_world.to_3x3().inverted() @ Vector(v)).normalized()

    def _rotate(self, n, q):
        p = self.pb[n]
        m = p.matrix.copy(); h = m.to_translation()
        p.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m
        p.scale = (1, 1, 1)     # decomposing the matrix leaves rounding error in scale, which compounds over frames
        self.used.add(n)
        self.up()

    def rot(self, n, axis, deg):
        if abs(deg) > 1e-4:
            self._rotate(n, Quaternion(self._local(axis), math.radians(deg)))

    def aim(self, n, child, direction):
        cur = (self.pb[child].head - self.pb[n].head).normalized()
        self._rotate(n, cur.rotation_difference(self._local(direction)))

    def ik(self, a, b, c, target, pole):
        s = self.head(a); e = self.head(b); h = self.head(c)
        l1, l2 = (e - s).length, (h - e).length
        d = Vector(target) - s
        dist = max(abs(l1 - l2) + 1e-3, min(d.length, (l1 + l2) * 0.998)); u = d.normalized()
        x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        k = math.sqrt(max(0.0, l1 * l1 - x * x))
        pv = Vector(pole) - s; pv -= u * pv.dot(u); pv.normalize()
        elbow = s + u * x + pv * k
        self.aim(a, b, elbow - s)
        self.aim(b, c, (s + u * dist) - self.head(b))

    # -- arms, hands, legs
    def arm_to(self, side, target, pole):
        p = "Bip01 %s " % side
        self.ik(p + "UpperArm", p + "Forearm", p + "Hand", target, pole)

    def leg_to(self, side, ankle, knee_pole, toe_dir):
        p = "Bip01 %s " % side
        self.ik(p + "Thigh", p + "Calf", p + "Foot", ankle, knee_pole)
        self.aim(p + "Foot", p + "Toe0", toe_dir)

    def palm_normal(self, side):
        p = "Bip01 %s " % side
        h = self.head(p + "Hand")
        n = (self.head(p + "Finger1") - h).cross(self.head(p + "Finger4") - h).normalized()
        return n if side == "R" else -n

    def hand(self, side, fingers, palm):
        """Point the hand along `fingers` with the palm facing `palm`."""
        p = "Bip01 %s " % side
        f = Vector(fingers).normalized()
        self.aim(p + "Hand", p + "Finger2", f)
        cur = self.palm_normal(side); cur -= f * cur.dot(f); cur.normalize()
        want = Vector(palm) - f * Vector(palm).dot(f); want.normalize()
        ang = math.atan2(cur.cross(want).dot(f), cur.dot(want))
        self.rot(p + "Hand", f, math.degrees(ang))

    def index_to(self, side, direction, weight):
        """Swing the hand so that the (straight) index finger itself points along `direction`."""
        p = "Bip01 %s " % side
        cur = (self.head(p + "Finger11") - self.head(p + "Finger1")).normalized()
        axis, angle = cur.rotation_difference(Vector(direction).normalized()).to_axis_angle()
        self.rot(p + "Hand", axis, math.degrees(angle) * weight)

    def curl(self, side, amounts):
        """amounts = (thumb, index, middle, ring, pinky), each 0 (straight) .. 1 (fist)."""
        p = "Bip01 %s " % side
        for i, amt in enumerate(amounts):
            if amt <= 0:
                continue
            chain = [p + "Finger%d" % i, p + "Finger%d1" % i, p + "Finger%d2" % i]
            if i == 0 and amt > 0.5:     # a folded thumb rests across the middle finger, not below the fist
                rest = self.head(p + "Finger21") + self.palm_normal(side) * 0.012
                for n, nxt in zip(chain, chain[1:]):
                    cur = (self.head(nxt) - self.head(n)).normalized()
                    self.aim(n, nxt, cur.lerp((rest - self.head(n)).normalized(), min(1.0, amt)))
                continue
            # one hinge axis per finger, taken from the straight finger (recomputing it mid-curl flips the outer joints)
            straight = (self.head(chain[1]) - self.head(chain[0])).normalized()
            axis = straight.cross(self.palm_normal(side)).normalized()
            for n, bend in zip(chain, (20, 28, 28) if i == 0 else (75, 92, 60)):
                self.rot(n, axis, bend * amt)

    def face(self, **values):
        short = {k.split("_", 2)[2]: k for k in self.keys.keys() if k.startswith("AK_")}
        for k in self.used_keys:
            self.keys[k].value = 0
        for name, v in values.items():
            for full in ([name + "Left", name + "Right"] if name + "Left" in short else [name]):
                self.keys[short[full]].value = v; self.used_keys.add(short[full])


# ------------------------------------------------------------------------------------------------- particles
class Puffs:
    """Camera-facing smoke / fire sprites; each one is described analytically, so any time can be evaluated."""

    def __init__(self, tmp):
        self.items = []
        imgs = [smoke_texture(tmp, s) for s in (1, 2, 3)]
        self.mats = {}
        for kind in ("smoke", "dark", "fire"):
            for i, img in enumerate(imgs):
                m = bpy.data.materials.new("%s%d" % (kind, i)); m.use_nodes = True
                t = m.node_tree; t.nodes.clear()
                out = t.nodes.new("ShaderNodeOutputMaterial")
                tex = t.nodes.new("ShaderNodeTexImage"); tex.image = img
                info = t.nodes.new("ShaderNodeObjectInfo")
                sep = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(info.outputs["Color"], sep.inputs[0])
                alpha = math_node(t, "MULTIPLY", tex.outputs["Alpha"], sep.outputs[0])
                if kind == "fire":
                    sh = t.nodes.new("ShaderNodeEmission")
                    ramp = t.nodes.new("ShaderNodeValToRGB")
                    ramp.color_ramp.elements[0].position = 0.2; ramp.color_ramp.elements[0].color = (0.9, 0.08, 0.01, 1)
                    ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.2, 1)
                    t.links.new(tex.outputs["Alpha"], ramp.inputs["Fac"])
                    t.links.new(ramp.outputs["Color"], sh.inputs["Color"])
                    sh.inputs["Strength"].default_value = 7.0
                else:
                    sh = t.nodes.new("ShaderNodeBsdfDiffuse")
                    c = 0.62 if kind == "smoke" else 0.045
                    sh.inputs["Color"].default_value = (c, c, c * 1.04, 1)
                tr = t.nodes.new("ShaderNodeBsdfTransparent")
                mix = t.nodes.new("ShaderNodeMixShader")
                t.links.new(alpha, mix.inputs[0])
                t.links.new(tr.outputs[0], mix.inputs[1]); t.links.new(sh.outputs[0], mix.inputs[2])
                t.links.new(mix.outputs[0], out.inputs["Surface"])
                self.mats[kind, i] = m

    def add(self, kind, t0, life, p, v=(0, 0, 0), size=(0.1, 0.5), opacity=0.8, drag=2.5, spin=0.0, lift=0.0, i=None):
        i = len(self.items) % 3 if i is None else i
        o = mesh_obj("puff", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], [self.mats[kind, i]], smooth=False)
        uv = o.data.uv_layers.new()
        for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[k].uv = c
        o.visible_shadow = False
        o.rotation_mode = "QUATERNION"
        self.items.append(dict(o=o, t0=t0, life=life, p=Vector(p), v=Vector(v), size=size, op=opacity, drag=drag,
                               spin=spin, roll=random.uniform(0, 6.28), lift=lift))

    def update(self, t, cam_q):
        for it in self.items:
            o = it["o"]; a = (t - it["t0"]) / it["life"]
            if a < 0 or a >= 1:
                o.scale = (0, 0, 0); o.hide_render = True; o.location = it["p"]; o.color = (0, 0, 0, 1)
                continue
            o.hide_render = False
            age = t - it["t0"]; k = it["drag"]
            d = (1 - math.exp(-k * age)) / k
            o.location = it["p"] + it["v"] * d + Vector((0, 0, it["lift"] * age))
            s = lerp(it["size"][0], it["size"][1], eout(a, 2.2))
            o.scale = (s, s, s)
            fade = min(1.0, a / 0.08) * (1 - a) ** 1.3
            o.color = (it["op"] * fade, 0, 0, 1)
            o.rotation_quaternion = cam_q @ Quaternion((0, 0, 1), it["roll"] + it["spin"] * age)


# ------------------------------------------------------------------------------------------------- props
def build_rocket():
    root = empty("rocket")
    white = material("rk_white", (0.72, 0.7, 0.64), 0.28, 0.15)
    red = material("rk_red", (0.55, 0.012, 0.008), 0.24, 0.1)
    black = material("rk_black", (0.012, 0.012, 0.014), 0.35, 0.4)
    metal = material("rk_metal", (0.16, 0.14, 0.12), 0.36, 1.0)
    prof = [(-0.56, 0.082), (-0.47, 0.058), (-0.45, 0.108), (-0.36, 0.11), (-0.30, 0.11), (0.0, 0.11), (0.22, 0.11),
            (0.29, 0.11), (0.31, 0.11)]
    for i in range(1, 13):
        u = i / 12
        prof.append((0.31 + 0.32 * u, 0.11 * math.sqrt(max(0.0, 1 - u ** 1.9)) + 0.004 * (1 - u)))
    detail(white, 60, 0.12, 0.08); detail(red, 60, 0.12, 0.08); detail(black, 90, 0.2, 0.1); detail(metal, 45, 0.25, 0.14)
    fn = lambda x: 3 if x < -0.455 else 2 if (-0.36 < x < -0.30 or 0.22 < x < 0.29) else 1 if x > 0.305 else 0
    lathe("rk_body", prof, [white, red, black, metal], root, matfn=fn)
    lathe("rk_cap", [(-0.56, 0.0), (-0.555, 0.082)], [black], root)
    fins = empty("fins"); fins.parent = root
    for k in range(4):
        a = math.radians(45 + 90 * k)
        pts = [(-0.45, 0.10), (-0.17, 0.10), (-0.40, 0.29), (-0.55, 0.29), (-0.52, 0.10)]
        th = 0.008
        ca, sa = math.cos(a), math.sin(a)
        verts = [(x, r * ca - s * th * sa, r * sa + s * th * ca) for s in (-1, 1) for x, r in pts]
        n = len(pts)
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        mesh_obj("fin", verts, faces, [red], fins, smooth=False)
    # flame: two nested glowing cones that fade towards the tip
    flame = empty("flame", (-0.56, 0, 0)); flame.parent = root
    for rad, length, col, col2, strength in ((0.085, 0.75, (1.0, 0.28, 0.02), (1.0, 0.08, 0.0), 9.0),
                                             (0.05, 0.42, (1.0, 0.9, 0.55), (1.0, 0.55, 0.12), 26.0)):
        m = bpy.data.materials.new("flame"); m.use_nodes = True
        t = m.node_tree; t.nodes.clear()
        out = t.nodes.new("ShaderNodeOutputMaterial")
        tc = t.nodes.new("ShaderNodeTexCoord")
        sep = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(tc.outputs["Object"], sep.inputs[0])
        u = math_node(t, "MULTIPLY", sep.outputs[0], -1 / length)
        fac = math_node(t, "POWER", math_node(t, "SUBTRACT", 1.0, u), 1.3)
        mixc = t.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"
        t.links.new(u, mixc.inputs[0]); mixc.inputs[6].default_value = (*col, 1); mixc.inputs[7].default_value = (*col2, 1)
        em = node(t, "ShaderNodeEmission", Strength=strength); t.links.new(mixc.outputs[2], em.inputs["Color"])
        tr = t.nodes.new("ShaderNodeBsdfTransparent")
        lw = t.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        soft = math_node(t, "MULTIPLY", fac, math_node(t, "SUBTRACT", 1.0, lw.outputs["Facing"]))
        mix = t.nodes.new("ShaderNodeMixShader")
        t.links.new(soft, mix.inputs[0]); t.links.new(tr.outputs[0], mix.inputs[1]); t.links.new(em.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs["Surface"])
        prof = [(0.0, rad * 0.8), (-0.12 * length, rad), (-0.5 * length, rad * 0.65), (-length, 0.002)]
        o = lathe("flame_cone", prof, [m], flame); o.modifiers.clear(); o.visible_shadow = False
    glow = light("rk_light", "POINT", (-0.85, 0, 0), 0.0, (1.0, 0.45, 0.12), 0.12); glow.parent = root
    return root, fins, flame, glow


def build_launcher():
    root = empty("launcher")
    olive = material("lc_olive", (0.055, 0.085, 0.028), 0.42, 0.3)
    dark = material("lc_dark", (0.012, 0.014, 0.012), 0.5, 0.4)
    wood = material("lc_wood", (0.16, 0.055, 0.015), 0.45)
    detail(olive, 55, 0.3, 0.14); detail(dark, 90, 0.35, 0.12); detail(wood, 25, 0.35, 0.15)
    lathe("lc_tube", [(-0.66, 0.0), (-0.66, 0.18), (-0.62, 0.176), (-0.5, 0.124), (0.70, 0.124), (0.74, 0.148), (0.80, 0.152),
                      (0.80, 0.13), (0.70, 0.115)], [olive, dark], root, matfn=lambda x: 1 if x > 0.745 else 0)
    for x, w in ((-0.47, 0.05), (-0.06, 0.035), (0.33, 0.035), (0.62, 0.05)):
        lathe("lc_band", [(x, 0.125), (x + 0.004, 0.135), (x + w, 0.135), (x + w + 0.004, 0.125)], [dark], root)
    lathe("lc_wrap", [(-0.40, 0.126), (-0.39, 0.138), (-0.13, 0.138), (-0.12, 0.126)], [wood], root)
    box("grip1", (0.05, 0.035, 0.15), (0.17, 0.0, -0.183), dark, root, rot=(0, math.radians(14), 0))
    box("trigger", (0.1, 0.025, 0.02), (0.22, 0.0, -0.152), dark, root)
    box("grip2", (0.048, 0.035, 0.13), (0.37, 0.0, -0.176), wood, root, rot=(0, math.radians(-6), 0))
    box("sight_base", (0.16, 0.04, 0.03), (0.2, 0.0, 0.139), dark, root)
    box("sight", (0.11, 0.05, 0.065), (0.2, 0.0, 0.182), olive, root)
    lathe("lc_lens", [(0.256, 0.0), (0.258, 0.02)], [material("lens", (0.02, 0.2, 0.35), 0.05, 0.9)], root).location = (0, 0, 0.182)
    return root


def cone_profile(u):
    eps = 0.13
    ue = (math.sqrt(u * u + eps * eps) - eps) / (math.sqrt(1 + eps * eps) - eps)
    return max(0.0, 1 - ue) ** 2.0


def build_trampoline(tmp):
    cy, cz = LY, LZ
    chrome = material("tr_chrome", (0.55, 0.57, 0.62), 0.22, 1.0)
    pad = material("tr_pad", (0.005, 0.08, 0.55), 0.38, 0.0, emit=(0.0, 0.05, 0.4), strength=0.15)
    foot = material("tr_foot", (0.015, 0.015, 0.018), 0.6)
    detail(pad, 160, 0.35, 0.1); detail(chrome, 30, 0.04, 0.05); detail(foot, 90, 0.3, 0.1)
    torus("tr_frame", (MX + 0.02, cy, cz), FRAME_R, 0.05, chrome)
    torus("tr_pad", (MX - 0.02, cy, cz), FRAME_R - 0.015, 0.085, pad)
    # stand: an A-frame on each side
    for s in (-1, 1):
        top = []
        for ang in (-38, -68):
            a = math.radians(ang if s > 0 else 180 - ang)
            top.append((MX + 0.03, cy + FRAME_R * math.cos(a), cz + FRAME_R * math.sin(a)))
        y = top[0][1]
        feet = [(MX - 0.75, y + 0.05 * s, 0.04), (MX + 0.85, y + 0.05 * s, 0.04)]
        cylinder("leg", top[0], feet[0], 0.045, chrome)
        cylinder("leg", top[0], feet[1], 0.045, chrome)
        cylinder("leg", top[1], (MX + 0.03, top[1][1], 0.04), 0.035, chrome)
        cylinder("base", feet[0], feet[1], 0.045, chrome)
        for f in feet:
            cylinder("shoe", (f[0], f[1], 0.0), (f[0], f[1], 0.085), 0.07, foot)
    # mat (with a shape key for the stretch)
    nr, na = 48, 120
    verts, uvs, faces = [(MX, cy, cz)], [(0.5, 0.5)], []
    for i in range(1, nr + 1):
        r = MAT_R * i / nr
        for j in range(na):
            a = 2 * math.pi * j / na
            verts.append((MX, cy + r * math.cos(a), cz + r * math.sin(a)))
            uvs.append((0.5 + math.cos(a) * i / nr / 2, 0.5 + math.sin(a) * i / nr / 2))
    for j in range(na):
        faces.append((0, 1 + j, 1 + (j + 1) % na))
    for i in range(nr - 1):
        for j in range(na):
            a, b = 1 + i * na + j, 1 + i * na + (j + 1) % na
            faces.append((a, a + na, b + na, b))
    m = material("tr_mat", (0.05, 0.05, 0.06), 0.42, spec=0.4)
    t = m.node_tree
    tex = t.nodes.new("ShaderNodeTexImage"); tex.image = bullseye_texture(tmp)
    t.links.new(tex.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
    t.links.new(tex.outputs["Color"], t.nodes["Principled BSDF"].inputs["Emission Color"])
    t.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.22
    matobj = mesh_obj("tr_matmesh", verts, faces, [m])
    uvl = matobj.data.uv_layers.new()
    for loop in matobj.data.loops:
        uvl.data[loop.index].uv = uvs[loop.vertex_index]
    matobj.shape_key_add(name="Basis")
    key = matobj.shape_key_add(name="cone")
    key.slider_min, key.slider_max = -1.0, 1.2
    for i, v in enumerate(matobj.data.vertices):
        u = min(1.0, math.hypot(v.co.y - cy, v.co.z - cz) / MAT_R)
        key.data[i].co = (v.co.x + DMAX * cone_profile(u), v.co.y, v.co.z)
    # springs
    curve = bpy.data.curves.new("spring", "CURVE"); curve.dimensions = "3D"; curve.bevel_depth = 0.0075; curve.bevel_resolution = 3
    sp = curve.splines.new("POLY")
    turns, seg = 9, 14
    pts = []
    for k in range(turns * seg + 1):
        u = k / (turns * seg)
        ramp = min(1.0, u * 8, (1 - u) * 8)
        pts.append((u, 0.024 * ramp * math.cos(2 * math.pi * turns * u), 0.024 * ramp * math.sin(2 * math.pi * turns * u)))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    curve.materials.append(chrome)
    springs = []
    for k in range(44):
        a = 2 * math.pi * (k + 0.5) / 44
        o = link(bpy.data.objects.new("spring", curve))
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(Vector((0, math.cos(a), math.sin(a))))
        springs.append((o, a))

    def pose(d):
        key.value = d / DMAX
        r0 = MAT_R * (1 - 0.07 * min(1.0, abs(d) / DMAX))     # the mat pulls in, the springs stretch
        matobj.scale = (1, r0 / MAT_R, r0 / MAT_R)
        matobj.location = (0, cy * (1 - r0 / MAT_R), cz * (1 - r0 / MAT_R))
        for o, a in springs:
            o.location = (MX, cy + math.cos(a) * r0, cz + math.sin(a) * r0)
            o.scale = (FRAME_R - 0.075 - r0, 1, 1)
    return pose, key, matobj, [o for o, _ in springs]


def build_room():
    floor = grid_material("floor", (0.012, 0.11, 0.42), (0.75, 0.88, 1.0), 0.85, 0.8, 0.022, 0.16)
    wall = grid_material("wall", (0.0016, 0.0042, 0.011), (0.03, 0.27, 0.8), 0.75, 0.8, 0.016, 0.5, spec=0.15)
    plane("floor", 40, 24, floor, (3, 0, 0))
    plane("wall_back", 40, 10, wall, (3, 6.2, 5), (math.radians(90), 0, 0))
    plane("wall_end", 14, 10, wall, (13.5, -0.8, 5), (math.radians(90), 0, math.radians(-90)))
    plane("wall_start", 14, 10, wall, (-11, -0.8, 5), (math.radians(90), 0, math.radians(90)))


# ------------------------------------------------------------------------------------------------- part A
def mat_depth(t):
    if t < HIT:
        return 0.0
    if t < MAXD:
        return DMAX * eout((t - HIT) / (MAXD - HIT), 2.4)
    if t < REL:
        return DMAX * (1 + 0.018 * math.sin((t - MAXD) * 2 * math.pi * 5.5))
    a = t - REL
    return DMAX * math.cos(2 * math.pi * 3.1 * a) * math.exp(-11 * a)


SEP = REL + 0.085            # the rocket leaves the mat
NOSE = 0.66


def rocket_state(t):
    """(position, pitch in degrees: 0 = flying +X, 180 = flying -X, burning, visible)"""
    x0 = 0.42
    if t < FIRE:
        return Vector((x0, LY, LZ)), 0, False, True
    if t < HIT:
        u = (t - FIRE) / (HIT - FIRE)
        x = x0 + (MX - NOSE - x0) * (0.5 * u + 0.5 * (1 - (1 - u) ** 1.7))
        return Vector((x, LY, LZ)), 0, True, True
    if t < SEP:
        flip = 180 * ease((t - REL) / (SEP - REL)) if t > REL else 0
        return Vector((MX - NOSE + mat_depth(t), LY, LZ)), flip, t < HIT + 0.2, True
    xs = MX - NOSE + mat_depth(SEP)
    t1, t2, w = BACK - 0.06, BACK + 0.36, 0.07
    v1, v2, v3 = (xs - 1.25) / (t1 - SEP), 2.2 / (t2 - t1), 4.65 / (BOOM - t2)

    tt = min(t, BOOM)

    def blend(tc):      # integral of a smoothstep from 0 to 1 centred on tc
        u = clamp((tt - (tc - w)) / (2 * w))
        return 2 * w * (u ** 3 - u ** 4 / 2) if u < 1 else tt - tc

    x = xs - (v1 * (tt - SEP) + (v2 - v1) * blend(t1) + (v3 - v2) * blend(t2))
    return Vector((x, LY, LZ)), 180, True, t < BOOM


def camera_a(t):
    """(position, look-at, lens mm)"""
    if t < 0.46:                        # the hook frame: his face, the launcher on the far shoulder
        a = math.radians(lerp(31.0, 24.0, t / 0.46)); r = lerp(2.62, 2.35, eout(t / 0.46))
        return Vector((r * math.cos(a), -0.2 + r * math.sin(a), 1.66)), Vector((0.2, -0.14, 1.47)), 55
    if t < 1.26:                        # over the shoulder: the target
        u = prog(t, 0.46, 0.8)
        return lerp((-2.8, -1.12, 2.05), (-2.45, -1.0, 1.98), eout(u)), Vector((3.0, -0.46, 1.15)), 29 - 1.5 * prog(t, FIRE, 0.2)
    if t < HIT - 0.03:                  # fly with the rocket, the trampoline ahead
        r = rocket_state(t)[0]
        u = ease(prog(t, 1.26, HIT - 1.29))
        off = Vector((lerp(-2.6, -2.0, u), lerp(-0.95, -1.9, u), lerp(0.62, 0.4, u)))
        return r + off, r + Vector((0.3, 0.02, -0.1)), 30
    if t < REL:
        u = eout(prog(t, HIT - 0.03, REL - HIT), 1.6)
        return lerp((5.3, -6.3, 2.1), (6.2, -5.3, 1.85), u), lerp((8.0, -0.2, 1.35), (8.6, -0.2, 1.4), u), 46
    if t < 3.2:
        u = prog(t, REL, 0.22)
        return lerp((-1.95, -1.1, 1.82), (-1.7, -1.0, 1.77), u), Vector((3.0, -0.3, 1.4)), 40
    if t < 3.43:
        u = prog(t, 3.2, 0.23)
        return lerp((1.45, 0.82, 1.56), (1.22, 0.72, 1.52), u), Vector((-0.12, -0.05, 1.48)), 62
    if t < 3.98:
        u = ease(prog(t, 3.43, 0.55))
        return lerp((0.25, -3.45, 1.22), (-0.3, -3.2, 1.2), u), lerp((-0.1, -0.1, 1.12), (-0.3, -0.1, 1.15), u), 46
    u = eout(prog(t, 3.98, 0.35))
    return lerp((2.7, -1.45, 1.5), (2.4, -1.3, 1.52), u), Vector((-0.6, -0.12, 1.36)), 46


def shake(t, events):
    s = Vector((0, 0, 0))
    for t0, amp, dec in events:
        if t >= t0:
            e = amp * math.exp(-(t - t0) * dec)
            s += Vector((math.sin(t * 47) * e, math.sin(t * 39 + 1.3) * e, math.sin(t * 55 + 2.1) * e))
    return s


class PartA:
    frames = range(0, int(round(END_A * FPS)))
    cut_times = (0.46, 1.26, HIT - 0.03, REL, 3.2, 3.43, 3.98)
    jump_times = (3.43,)    # cuts where the pose itself jumps (see pose): no motion blur across them

    def __init__(self, avatar, tmp):
        random.seed(7)
        build_room()
        self.man = Rig(avatar)
        self.rocket, self.fins, self.flame, self.glow = build_rocket()
        self.launcher = build_launcher()
        self.tramp_pose, self.cone_key, self.matobj, self.springs = build_trampoline(tmp)
        self.puffs = Puffs(tmp)
        w = bpy.context.scene.world
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.008, 0.018, 1)
        light("key", "AREA", (1.6, -3.4, 4.3), 170, (1.0, 0.94, 0.86), 2.2, look=(0.2, 0, 1.2))
        light("rim", "AREA", (-1.8, 2.6, 3.2), 150, (0.45, 0.68, 1.0), 1.2, look=(0, 0, 1.3))
        light("fill", "AREA", (-3.0, -3.0, 1.6), 30, (0.6, 0.75, 1.0), 2.5, look=(1, 0, 1.0))
        light("range", "AREA", (4.4, -2.2, 4.6), 180, (0.85, 0.92, 1.0), 2.5, look=(5.0, 0, 0.6))
        light("target", "AREA", (5.6, -2.8, 3.6), 130, (1.0, 0.95, 0.9), 1.5, look=(7.6, -0.2, 1.2))
        light("back", "AREA", (10.6, 2.4, 3.6), 160, (0.3, 0.55, 1.0), 1.5, look=(7.5, 0, 1.4))
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.data.type == "AREA":
                o.visible_glossy = False
        self.face = light("face", "AREA", (2.3, 1.7, 2.3), 0, (1.0, 0.9, 0.82), 1.2, look=(0, -0.05, 1.6))
        self.face.visible_glossy = False
        self.muzzle = light("muzzle", "POINT", (1.15, -0.45, 1.5), 0, (1.0, 0.62, 0.25), 0.2)
        self.blast = light("blast", "POINT", (-4.4, -0.1, 1.8), 0, (1.0, 0.45, 0.12), 0.5)
        self.cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
        self.spawn()

    def spawn(self):
        P = self.puffs
        u = random.uniform
        for k in range(26):   # back-blast out of the rear of the tube
            P.add("smoke", FIRE + u(0, 0.09), u(1.0, 1.9), (-0.7, LY + u(-.05, .05), LZ + u(-.05, .05)),
                  (-u(1.2, 6.0), u(-1.1, 1.1), u(-0.9, 1.0)), (0.07, u(0.3, 0.6)), u(0.45, 0.8), 2.6, u(-1, 1), 0.08)
        for k in range(10):   # muzzle puff
            P.add("smoke", FIRE + u(0, 0.05), u(0.5, 1.0), (1.05, LY, LZ), (u(0.3, 2.2), u(-1, 1), u(-.7, 1)), (0.05, u(.2, .34)),
                  0.55, 3.2, u(-1, 1))
        for k in range(9):    # muzzle flash
            P.add("fire", FIRE - 0.005, u(0.09, 0.17), (u(.95, 1.25), LY + u(-.08, .08), LZ + u(-.08, .08)), (u(0, 2), 0, 0),
                  (0.08, u(.22, .42)), 1.0, 3)
        for k in range(7):
            P.add("fire", FIRE - 0.005, u(0.08, 0.14), (u(-1.05, -.75), LY + u(-.08, .08), LZ + u(-.08, .08)), (-u(1, 4), 0, 0),
                  (0.08, u(.2, .36)), 1.0, 3)
        t = FIRE + 0.02      # smoke trail, out and back
        while t < BOOM - 0.02:
            pos, pitch, burn, _ = rocket_state(t)
            if burn and not (HIT < t < SEP) and not (pitch > 90 and -1.8 < pos.x < 2.2):
                back = -0.75 if pitch < 90 else 0.75
                P.add("smoke", t, u(0.45, 0.8), pos + Vector((back, u(-.03, .03), u(-.03, .03))),
                      (u(-.3, .3), u(-.3, .3), u(-.2, .3)), (0.05, u(0.17, 0.28)), 0.42, 2.0, u(-1, 1), 0.05)
            t += 0.016
        for k in range(16):   # dust when the mat catches the rocket
            a = u(0, 6.283)
            P.add("smoke", HIT + u(0, .03), u(0.22, 0.4), (MX - 0.15, LY + 0.3 * math.cos(a), LZ + 0.3 * math.sin(a)),
                  (-u(0.6, 2.2), 4.0 * math.cos(a), 4.0 * math.sin(a)), (0.05, u(.18, .3)), 0.16, 4.5)
        for k in range(34):   # explosion
            d = Vector((u(-1, 1), u(-1, 1), u(-.6, 1))).normalized() * u(0.6, 5.0)
            P.add("fire", BOOM + u(0, .05), u(0.28, 0.6), (-4.6, -0.1, 1.55), d, (0.25, u(.8, 1.6)), 1.0, 3.2, u(-2, 2), 0.6)
        for k in range(30):
            d = Vector((u(-1, 1), u(-1, 1), u(-.4, 1))).normalized() * u(1.0, 5.0)
            P.add("dark", BOOM + u(.03, .12), u(1.0, 1.6), (-4.6, -0.1, 1.55), d, (0.2, u(.6, 1.2)), 0.8, 2.8, u(-1, 1), 0.25)

    # -- the whole frame
    def pose(self, t):
        man = self.man
        F, U = Vector((1, 0, 0)), Vector((0, 0, 1))
        right = Vector((0, -1, 0))
        close = t < 3.43    # face close-up: only a flinch and the launcher held, so nothing swings across his face
        dodge = 0.12 * ease(prog(t, 3.3, 0.12)) if close else keys(t, [(3.3, 0.0), (3.55, 1.0), (3.9, 1.0), (4.22, 0.0)])
        rec = pulse(t, FIRE + 0.02, 0.02, 0.35)
        breathe = math.sin(t * 6.5) * 0.004
        man.reset((0.02 + 0.2 * dodge - 0.04 * rec, 0, -0.07 - 0.25 * dodge + breathe), math.radians(90))
        twist = -14 * (1 - dodge) * (1 - prog(t, 4.0, 0.2))
        man.rot("Bip01 Spine1", U, twist * 0.5); man.rot("Bip01 Spine2", U, twist * 0.5)
        # lean back (head towards -X) for the dodge; a little forward lean while aiming
        lean = 4 * (1 - dodge) - 62 * dodge - 7 * rec
        for bone, w in (("Bip01 Spine", 0.4), ("Bip01 Spine1", 0.34), ("Bip01 Spine2", 0.26)):
            man.rot(bone, Vector((0, 1, 0)), lean * w)
        aim = 1 - prog(t, 3.0, 0.22)
        man.rot("Bip01 Neck", Vector((0, 1, 0)), 14 * dodge)
        man.rot("Bip01 Head", Vector((1, 0, 0)), 4 * aim)
        man.rot("Bip01 Head", Vector((0, 1, 0)), 5 * aim + 6 * dodge)
        look_cam = ease(prog(t, 4.04, 0.2))
        man.rot("Bip01 Neck", U, -22 * look_cam); man.rot("Bip01 Head", U, -30 * look_cam)
        # legs: braced stance, feet stay planted
        for side, ankle in (("L", (0.25, 0.16, 0.10)), ("R", (-0.22, -0.19, 0.10))):
            man.leg_to(side, ankle, (ankle[0] + 1.5, ankle[1], 0.55), (1, 0.12 if side == "L" else -0.3, -0.45))
        # launcher: on the right shoulder, recoils, then drops when he dodges
        held = Vector((0.0 - 0.09 * rec, LY, LZ))
        pitch = -4 * rec
        fall = 0.0 if close else prog(t, 3.38, 0.65)   # flung up and over, behind him
        lpos = held + Vector((-0.7 * fall, 1.7 * fall, 2.4 * fall - 2.6 * fall * fall))
        self.launcher.location = lpos
        self.launcher.rotation_euler = (math.radians(120 * fall), math.radians(pitch + 250 * fall), math.radians(-35 * fall))
        lm = self.launcher.rotation_euler.to_matrix()
        # hands
        sh_r, sh_l = man.head("Bip01 R UpperArm"), man.head("Bip01 L UpperArm")
        hold_r = lpos + lm @ Vector((0.115, -0.035, -0.212))
        hold_l = lpos + lm @ Vector((0.32, 0.035, -0.205))
        flail = 0.0 if close else ease(prog(t, 3.36, 0.2))
        stand = ease(prog(t, 3.95, 0.28))
        air_r = sh_r + Vector((0.36 + 0.05 * math.sin(t * 17), -0.26, 0.16 + 0.07 * math.sin(t * 14)))
        air_l = sh_l + Vector((0.4 + 0.05 * math.sin(t * 15 + 1), 0.22, 0.05 + 0.07 * math.sin(t * 16 + 2)))
        hang_r, hang_l = sh_r + Vector((0.08, -0.1, -0.52)), sh_l + Vector((0.08, 0.1, -0.52))
        tr = hold_r.lerp(air_r, flail).lerp(hang_r, stand)
        tl = hold_l.lerp(air_l, flail).lerp(hang_l, stand)
        man.arm_to("R", tr, sh_r + Vector((-0.15, -0.55, -0.6)))
        man.arm_to("L", tl, sh_l + Vector((0.05, 0.35, -0.75)))
        if flail < 0.5:
            man.hand("R", (0.9, 0.12, 0.32), (0.0, 1.0, 0.1)); man.curl("R", (0.6, 0.45, 0.85, 0.9, 0.9))
            man.hand("L", (0.55, -0.75, 0.25), (0.0, 0.1, 1.0)); man.curl("L", (0.35, 0.6, 0.6, 0.65, 0.7))
        else:
            man.hand("R", (0.55, -0.4, 0.55 - stand * 1.6), (1, 0.3, 0.1)); man.curl("R", (0.1, 0.12, 0.15, 0.2, 0.2))
            man.hand("L", (0.55, 0.4, 0.55 - stand * 1.6), (1, -0.3, 0.1)); man.curl("L", (0.1, 0.12, 0.15, 0.2, 0.2))
        # face
        shock = ease(prog(t, 3.19, 0.13))
        confident = (1 - prog(t, 0.85, 0.2))
        aimf = prog(t, 0.85, 0.2) * (1 - shock)
        after = prog(t, 4.02, 0.1)
        blink = max(pulse(t, 0.42, 0.05, 0.09), pulse(t, 4.19, 0.04, 0.08))
        man.face(MouthSmile=0.55 * confident, BrowDown=0.45 * confident + 0.7 * aimf,
                 EyeSquint=0.45 * confident + 0.6 * aimf, MouthPress=0.6 * aimf,
                 EyeWide=shock * (1 - 0.35 * after), JawOpen=shock * (0.72 - 0.45 * after), BrowInnerUp=shock * 0.95,
                 BrowOuterUp=shock * 0.7, MouthFunnel=shock * (0.45 - 0.45 * after), MouthFrown=0.55 * after,
                 MouthStretch=0.3 * after, EyeLookUp=0.85 * dodge * (1 - after), EyeBlink=min(1.0, blink))
        man.soot.outputs[0].default_value = 0.85 * prog(t, BOOM + 0.04, 0.16)
        # rocket
        pos, rp, burn, visible = rocket_state(t)
        self.rocket.location = pos
        self.rocket.rotation_euler = (0, math.radians(-rp), 0)
        for o in [self.rocket] + list(self.rocket.children_recursive):
            o.hide_render = not visible
        for o in self.fins.children_recursive:
            o.hide_render = (t < REL and pos.x < 1.42) or not visible
        for o in self.flame.children_recursive:
            o.hide_render = not (burn and visible)
        flick = 1 + 0.18 * math.sin(t * 190) + 0.1 * math.sin(t * 317)
        self.flame.scale = (flick * (1.25 if t > FIRE + 0.05 else 0.5), 1, 1)
        self.glow.data.energy = 45 * (0.5 + 0.5 * flick) if burn and visible else 0
        d = mat_depth(t)
        self.tramp_pose(d)
        self.muzzle.data.energy = 650 * pulse(t, FIRE, 0.02, 0.16)
        self.face.data.energy = 55 if t < 0.46 else 40 if 3.2 <= t < 3.43 else 0
        self.blast.data.energy = 5000 * pulse(t, BOOM, 0.02, 0.35)
        cpos, look, lens = camera_a(t)
        sh = shake(t, [(FIRE, 0.035, 8), (HIT, 0.05, 7), (REL, 0.045, 8), (BOOM, 0.09, 6)])
        self.cam.location = cpos + sh
        self.cam.rotation_euler = (look + sh * 0.35 - cpos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        self.cam.data.dof.focus_distance = max(0.5, (look - cpos).length)
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.aperture_fstop = 2.2 if 3.2 <= t < 3.43 else 2.8
        self.puffs.update(t, self.cam.rotation_euler.to_quaternion())

    def post(self, t):
        flash = max(0.28 * pulse(t, FIRE, 0.01, 0.1), 0.22 * pulse(t, HIT, 0.01, 0.1), 0.28 * pulse(t, BOOM, 0.01, 0.12))
        return flash, ease(prog(t, 4.22, 0.11))

    def keyed(self):
        objs = [self.cam, self.man.root, self.rocket, self.launcher, self.flame, self.matobj] + self.springs + \
               [it["o"] for it in self.puffs.items]
        hidden = [self.rocket] + list(self.rocket.children_recursive) + [it["o"] for it in self.puffs.items]
        lights = [self.glow, self.muzzle, self.blast, self.face]
        return objs, hidden, lights


# ------------------------------------------------------------------------------------------------- part B
class PartB:
    frames = range(int(round(END_A * FPS)), int(round(END_B * FPS)))
    point_palm, point_off = (0.25, 0.0, -1.0), (0.06, 0.0, 0.09)   # the "you" gesture: palm down, index at the viewer

    def __init__(self, avatar, tmp):
        random.seed(11)
        self.man = Rig(avatar)
        w = bpy.context.scene.world
        w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
        self.key = light("spot", "SPOT", (0.7, -1.7, 3.9), 330, (1.0, 0.9, 0.78), 0.25, look=(0, 0, 1.2),
                         spot=(math.radians(34), 0.75))
        self.rim1 = light("rim1", "AREA", (-1.5, 1.2, 2.5), 75, (0.3, 0.55, 1.0), 0.6, look=(0, 0, 1.45))
        self.rim2 = light("rim2", "AREA", (1.6, 1.0, 2.0), 45, (1.0, 0.35, 0.25), 0.5, look=(0, 0, 1.4))
        self.fill = light("fill", "AREA", (-0.6, -2.6, 1.0), 18, (0.55, 0.7, 1.0), 1.5, look=(0, 0, 1.5))
        self.puffs = Puffs(tmp)
        for k in range(26):   # slow dust in the beam
            p = (random.uniform(-0.9, 0.9), random.uniform(-1.2, 0.9), random.uniform(0.7, 2.5))
            self.puffs.add("smoke", random.uniform(2.5, 6.0), random.uniform(4.0, 7.0), p,
                           (random.uniform(-.02, .02), 0, random.uniform(.0, .05)), (0.006, 0.009), 0.9, 0.2, 0.0)
        self.cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))

    def pose(self, t):
        man = self.man
        U, X = Vector((0, 0, 1)), Vector((1, 0, 0))
        sad = 1 - ease(prog(t, 5.0, 0.45))
        point = ease(prog(t, 5.82, 0.38))
        wag = ease(prog(t, 8.04, 0.24))
        drop = ease(prog(t, 8.82, 0.3))
        jab = pulse(t, 6.24, 0.08, 0.2) + pulse(t, 7.5, 0.08, 0.22)
        nod = pulse(t, 7.14, 0.12, 0.25)
        breathe = math.sin(t * 3.1) * 0.006
        man.reset((0, 0, breathe - 0.015 * sad), 0.0)
        # posture: slumped, then upright and leaning in
        lean = 9 * sad - 3 * point - 4 * jab
        for bone, w in (("Bip01 Spine", 0.4), ("Bip01 Spine1", 0.35), ("Bip01 Spine2", 0.25)):
            man.rot(bone, X, lean * w)
        man.rot("Bip01 Spine2", U, 9 * point * (1 - wag * 0.6))       # right shoulder forward when pointing
        man.rot("Bip01 Neck", X, 10 * sad + 4 * nod)
        man.rot("Bip01 Head", X, 20 * sad + 9 * nod - 2 * point)
        man.rot("Bip01 Head", U, -6 * sad + 5 * pulse(t, 7.55, 0.2, 0.6))
        for side, x in (("L", 0.13), ("R", -0.13)):
            man.leg_to(side, (x, 0.02, 0.10), (x, -1.5, 0.55), (0.25 if side == "L" else -0.25, -1, -0.45))
        sh_r, sh_l = man.head("Bip01 R UpperArm"), man.head("Bip01 L UpperArm")
        hang_l = sh_l + Vector((0.065, 0.01, -0.535))
        man.arm_to("L", hang_l, sh_l + Vector((0.25, 0.5, -0.4)))
        man.hand("L", (0.08, -0.08, -1), (-1, 0, 0)); man.curl("L", (0.2, 0.25, 0.32, 0.38, 0.42))
        hang_r = sh_r + Vector((-0.065, 0.01, -0.535))
        aim_r = Vector((-0.14, -0.49 - 0.05 * jab, 1.455))
        swing = math.sin((t - 8.12) * 2 * math.pi * 2.7) if t > 8.12 else 0.0
        wag_r = Vector((-0.25 + 0.03 * swing, -0.33, 1.43))
        tr = hang_r.lerp(aim_r, point).lerp(wag_r, wag).lerp(hang_r, drop)
        man.arm_to("R", tr, sh_r + Vector((-0.55, 0.05, -0.55)))
        to_cam = (self.cam_pos(t) - tr).normalized()
        fdir = Vector((-0.08, -0.08, -1)).lerp(to_cam, point)
        fdir = fdir.lerp(Vector((0.3 * swing, -0.12, 1.0)), wag).lerp(Vector((-0.08, -0.08, -1)), drop)
        palm = Vector((1, 0, 0)).lerp(Vector(self.point_palm), point).lerp(Vector((0.15, -1.0, -0.1)), wag).lerp(Vector((1, 0, 0)), drop)
        man.hand("R", fdir, palm)
        man.index_to("R", to_cam + Vector(self.point_off), point * (1 - wag) * (1 - drop))
        rest = 1 - max(point, wag) * (1 - drop)
        man.curl("R", (0.2 + 0.7 * (1 - rest), 0.25 * rest, lerp(0.32, 1.0, 1 - rest), lerp(0.38, 1.0, 1 - rest), lerp(0.42, 1.0, 1 - rest)))
        blink = max(pulse(t, 4.72, 0.05, 0.09), pulse(t, 5.55, 0.05, 0.09), pulse(t, 6.86, 0.05, 0.09), pulse(t, 8.55, 0.05, 0.09))
        smirk = ease(prog(t, 7.4, 0.2)) * (1 - ease(prog(t, 8.0, 0.2)))
        serious = ease(prog(t, 8.05, 0.2))
        man.face(EyeLookDown=0.9 * sad + 0.55 * (1 - sad), MouthFrown=0.45 * sad + 0.15 * serious, BrowInnerUp=0.55 * sad + 0.2 * jab,
                 BrowOuterUp=0.5 * jab, EyeWide=0.12 * jab, BrowDown=0.3 * point * (1 - smirk) + 0.45 * serious,
                 MouthSmileLeft=0.75 * smirk, MouthSmileRight=0.3 * smirk, EyeSquint=0.22 + 0.2 * smirk + 0.1 * serious,
                 MouthPress=0.3 * serious, JawOpen=0.06 * jab, EyeBlink=max(0.2, min(1.0, blink)))
        man.soot.outputs[0].default_value = 0.3
        cpos, look, lens = self.camera(t)
        self.cam.location = cpos
        self.cam.rotation_euler = (look - cpos).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.lens = lens
        self.cam.data.dof.use_dof = True
        self.cam.data.dof.focus_distance = (Vector((0, -0.1, 1.66)) - cpos).length
        self.cam.data.dof.aperture_fstop = 1.8
        up = ease(prog(t, 4.33, 0.5))
        out = 1 - ease(prog(t, 8.78, 0.34))
        self.key.data.energy = 330 * up * out * (1 + 0.35 * jab)
        self.rim1.data.energy = 75 * up * out * (1 + 0.8 * jab)
        self.rim2.data.energy = 45 * up * out * (1 + 0.8 * jab)
        self.fill.data.energy = 18 * up * out
        self.puffs.update(t, self.cam.rotation_euler.to_quaternion())

    def camera(self, t):
        look = keys(t, [(4.33, Vector((0, 0, 1.36))), (5.8, Vector((0, 0, 1.40))), (6.3, Vector((-0.03, 0, 1.42))),
                        (7.3, Vector((-0.02, 0, 1.45))), (7.55, Vector((0, 0, 1.52))), (8.3, Vector((-0.04, 0, 1.44)))])
        dist = keys(t, [(4.33, 3.2), (5.8, 2.7), (6.1, 2.66), (6.28, 2.2), (7.3, 2.1), (7.52, 1.78), (8.0, 1.75),
                        (8.3, 2.15), (9.2, 2.0)])
        side = keys(t, [(4.33, 0.35), (5.8, 0.12), (6.3, 0.0), (7.5, 0.1), (8.3, -0.08), (9.2, 0.0)])
        return Vector((side, -dist, look.z + 0.04)), look, 58.0

    def cam_pos(self, t):
        return self.camera(t)[0]

    def post(self, t):
        return 0.14 * pulse(t, 6.24, 0.02, 0.12), 0.0

    def keyed(self):
        objs = [self.cam, self.man.root] + [it["o"] for it in self.puffs.items]
        hidden = [it["o"] for it in self.puffs.items]
        lights = [self.key, self.rim1, self.rim2, self.fill]
        return objs, hidden, lights


# ------------------------------------------------------------------------------------------------- bake and render
def bake(part, frames):
    """Evaluate the pose for every frame first, then write keyframes (needed for real motion blur)."""
    man = part.man
    man.mesh.hide_viewport = True
    rec = []
    objs, hidden, lights = part.keyed()
    for f in frames:
        part.pose(f / FPS)
        cam = part.cam
        rec.append(dict(
            o=[(o.location.copy(), o.rotation_quaternion.copy() if o.rotation_mode == "QUATERNION" else o.rotation_euler.copy(),
                o.scale.copy(), tuple(o.color)) for o in objs],
            h=[o.hide_render for o in hidden],
            l=[l.data.energy for l in lights],
            b={n: (man.pb[n].rotation_quaternion.copy(), man.pb[n].location.copy()) for n in man.used},
            k={k: man.keys[k].value for k in man.used_keys},
            lens=cam.data.lens, focus=cam.data.dof.focus_distance, fstop=cam.data.dof.aperture_fstop,
            soot=man.soot.outputs[0].default_value,
            cone=getattr(part, "cone_key", None) and part.cone_key.value))
    bones = set().union(*[r["b"].keys() for r in rec])
    shapes = set().union(*[r["k"].keys() for r in rec])
    prev = {}
    for f, r in zip(frames, rec):
        for i, (o, (loc, rot, scl, col)) in enumerate(zip(objs, r["o"])):
            if o.rotation_mode == "QUATERNION":
                if ("o", i) in prev and rot.dot(prev["o", i]) < 0:
                    rot.negate()
                prev["o", i] = rot
                o.rotation_quaternion = rot; o.keyframe_insert("rotation_quaternion", frame=f)
            else:
                o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
            o.location = loc; o.scale = scl; o.color = col
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f); o.keyframe_insert("color", frame=f)
        for o, h in zip(hidden, r["h"]):
            o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
        for l, e in zip(lights, r["l"]):
            l.data.energy = e; l.data.keyframe_insert("energy", frame=f)
        for n in bones:
            q, loc = r["b"].get(n, (Quaternion(), Vector()))
            if n in prev and q.dot(prev[n]) < 0:
                q.negate()
            prev[n] = q
            p = man.pb[n]; p.rotation_quaternion = q; p.location = loc
            p.keyframe_insert("rotation_quaternion", frame=f); p.keyframe_insert("location", frame=f)
        for k in shapes:
            man.keys[k].value = r["k"].get(k, 0); man.keys[k].keyframe_insert("value", frame=f)
        cam = part.cam.data
        cam.lens = r["lens"]; cam.keyframe_insert("lens", frame=f)
        cam.dof.focus_distance = r["focus"]; cam.keyframe_insert("dof.focus_distance", frame=f)
        cam.dof.aperture_fstop = r["fstop"]; cam.keyframe_insert("dof.aperture_fstop", frame=f)
        man.soot.outputs[0].default_value = r["soot"]; man.soot.outputs[0].keyframe_insert("default_value", frame=f)
        if r["cone"] is not None:
            part.cone_key.value = r["cone"]; part.cone_key.keyframe_insert("value", frame=f)
    # hold the camera on the last frame before each cut, so motion blur never blends two shots
    cuts = {math.ceil(t * FPS - 1e-6) for t in getattr(part, "cut_times", ())}
    for idb in (part.cam, part.cam.data):
        for layer in idb.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "CONSTANT" if round(k.co.x) + 1 in cuts else "LINEAR"
                        fc.update()
    hold = {math.ceil(t * FPS - 1e-6) - 1 for t in getattr(part, "jump_times", ())}
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            if round(k.co.x) in hold:
                                k.interpolation = "CONSTANT"
                        fc.update()
    man.mesh.hide_viewport = False


def setup_render(scale, samples, noise, threads=0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = 48
    c.sample_clamp_indirect = 6.0
    c.use_light_tree = True
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * scale), int(1920 * scale)
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
    sc.render.motion_blur_position = "START"
    sc.render.use_persistent_data = True
    if threads:
        sc.render.threads_mode = "FIXED"; sc.render.threads = threads
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.15


_VIG = None


def post(src, dst, flash, fade, seed):
    global _VIG
    im = Image.open(src).convert("RGB")
    if im.size != (1080, 1920):
        im = im.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 70, 2))
    a = np.asarray(im, np.float32) / 255
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    bright = a * np.clip((lum - 0.62) / 0.3, 0, 1)[..., None]
    b = Image.fromarray((bright * 255).astype(np.uint8)).resize((270, 480), Image.BILINEAR)
    halo = np.asarray(b.filter(ImageFilter.GaussianBlur(3)).resize((1080, 1920), Image.BILINEAR), np.float32) / 255
    wide = np.asarray(b.filter(ImageFilter.GaussianBlur(14)).resize((1080, 1920), Image.BILINEAR), np.float32) / 255
    a = 1 - (1 - a) * (1 - halo * 0.45) * (1 - wide * 0.4)
    grey = (a @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    a = grey + (a - grey) * 1.12
    if _VIG is None:
        yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float32)
        r = np.sqrt(((xx - 540) / 540) ** 2 + ((yy - 960) / 960) ** 2)
        _VIG = (1 - 0.3 * np.clip(r - 0.5, 0, 1) ** 1.3)[..., None]
    a = np.clip(a * _VIG, 0, 1)
    a = a + (1 - a) * flash
    a = a * (1 - fade)
    a += np.random.default_rng(seed).normal(0, 0.005, a.shape[:2]).astype(np.float32)[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(dst, quality=97, subsampling=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices="AB", required=True)
    ap.add_argument("--avatar", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default="")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--noise", type=float, default=0.035)
    ap.add_argument("--range", default="", help="first-last video frame to render (existing frames are kept)")
    ap.add_argument("--threads", type=int, default=0)
    args = ap.parse_args()
    os.makedirs(os.path.join(args.out, "tmp"), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("io_scene_fbx")
    bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.use_nodes = True
    t0 = time.time()
    part = (PartA if args.part == "A" else PartB)(args.avatar, os.path.join(args.out, "tmp"))
    bpy.context.scene.camera = part.cam
    part.cam.data.sensor_fit = "VERTICAL"; part.cam.data.sensor_height = 36.0
    lo, hi = [int(x) for x in args.range.split("-")] if args.range else (part.frames[0], part.frames[-1])
    wanted = [int(x) for x in args.frames.split(",") if x] or [f for f in part.frames if lo <= f <= hi]
    need = sorted({g for f in wanted for g in (f - 1, f, f + 1) if part.frames[0] <= g <= part.frames[-1]})
    if not args.frames:
        need = list(part.frames)
    bake(part, need)
    setup_render(args.scale, args.samples, args.noise, args.threads)
    print("built and baked %d frames in %.0f s" % (len(need), time.time() - t0), flush=True)
    sc = bpy.context.scene
    for f in wanted:
        dst = os.path.join(args.out, "%05d.jpg" % f)
        if os.path.exists(dst) and not args.frames:
            continue
        t1 = time.time()
        sc.frame_set(f)
        sc.render.filepath = os.path.join(args.out, "tmp", "f%05d.png" % f)
        bpy.ops.render.render(write_still=True)
        flash, fade = part.post(f / FPS)
        post(sc.render.filepath, dst, flash, fade, f)
        os.remove(sc.render.filepath)
        print("frame %d  %.1f s" % (f, time.time() - t1), flush=True)


if __name__ == "__main__":
    main()
