"""Small Blender helper kit for the TaleBros #15 world: node builder, materials, mesh builder (many boxes -> one
object per material), sign textures. Needs bpy."""
import math, os, random

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "..", "output", "tb15_tex")
os.makedirs(TEX, exist_ok=True)


class NB:
    def __init__(self, m):
        self.m, self.nt = m, m.node_tree
        self.N, self.L = self.nt.nodes, self.nt.links

    def node(self, typ, **kw):
        n = self.N.new(typ)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def _in(self, sock, v):
        if hasattr(v, "is_output") or hasattr(v, "links"):
            self.L.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(self, op, a, b=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(n.inputs[0], a)
        if b is not None:
            self._in(n.inputs[1], b)
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        ins = [s for s in n.inputs if s.type == "RGBA"]
        self._in(n.inputs[0], fac)
        self._in(ins[0], a if not isinstance(a, tuple) else (*a, 1))
        self._in(ins[1], b if not isinstance(b, tuple) else (*b, 1))
        return [s for s in n.outputs if s.type == "RGBA"][0]

    def noise(self, vec, scale, detail=4, rough=0.5):
        n = self.node("ShaderNodeTexNoise")
        self._in(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs

    def ramp(self, fac, stops):
        n = self.node("ShaderNodeValToRGB")
        el = n.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (p, c) in zip(el, stops):
            e.position = p
            e.color = (*c, 1)
        self._in(n.inputs[0], fac)
        return n.outputs[0]

    def sep(self, v):
        n = self.node("ShaderNodeSeparateXYZ")
        self._in(n.inputs[0], v)
        return n.outputs

    def bsdf(self):
        return self.N["Principled BSDF"]


def hexc(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))     # sRGB -> linear


class Kit:
    def __init__(self, coll):
        self.coll = coll
        self.mats = {}

    # ------------------------------------------------------------ materials
    def mat(self, name, col=(0.5, 0.5, 0.5), rough=0.6, metal=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        self.mats[name] = m
        return m, NB(m), b

    def noisy(self, name, c1, c2, scale=6.0, rough=0.7, bump=0.3, lo=0.3, hi=0.7, coord="Object", metal=0.0, stretch=None):
        m, nb, b = self.mat(name, c1, rough, metal)
        tc = nb.node("ShaderNodeTexCoord")
        vec = tc.outputs[coord]
        if stretch:
            mp = nb.node("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = stretch
            nb.L.new(vec, mp.inputs["Vector"])
            vec = mp.outputs[0]
        nz = nb.noise(vec, scale, 6)
        nb.L.new(nb.ramp(nz[0], [(lo, c1), (hi, c2)]), b.inputs["Base Color"])
        if bump:
            bp = nb.node("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            nb.L.new(nz[0], bp.inputs["Height"])
            nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m

    def emis(self, name, col, strength):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (*col, 1)
        e.inputs["Strength"].default_value = strength
        nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        self.mats[name] = m
        return m, e

    def image_mat(self, name, path, emit=0.0, rough=0.5, alpha=False):
        """textured sign: image colour -> base colour (+ optional emission of the same colour)."""
        m, nb, b = self.mat(name, rough=rough)
        tex = nb.node("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path)
        tex.extension = "CLIP"
        nb.L.new(tex.outputs["Color"], b.inputs["Base Color"])
        if emit > 0:
            nb.L.new(tex.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emit
        if alpha:
            nb.L.new(tex.outputs["Alpha"], b.inputs["Alpha"])
        return m, b

    # ------------------------------------------------------------ objects
    def obj(self, name, verts, faces, mats=(), mi=None, smooth=False, uv=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        for m_ in mats:
            me.materials.append(m_)
        if mi is not None:
            me.polygons.foreach_set("material_index", mi)
        if uv is not None:
            layer = me.uv_layers.new(name="UVMap")
            for li, loop in enumerate(me.loops):
                layer.data[li].uv = uv[loop.vertex_index] if isinstance(uv, dict) else uv[li]
        if smooth:
            me.shade_smooth()
        o = bpy.data.objects.new(name, me)
        self.coll.objects.link(o)
        return o

    def prim(self, kind, name, loc, mat_=None, rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, **kw):
        getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(location=loc, rotation=rot, **kw)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        if mat_:
            o.data.materials.append(mat_)
        if smooth:
            o.data.shade_smooth()
        return o

    def empty(self, name, loc=(0, 0, 0)):
        e = bpy.data.objects.new(name, None)
        self.coll.objects.link(e)
        e.location = loc
        return e

    def light(self, name, kind, loc, power, col=(1, 1, 1), size=0.2, rot=None, spot=None, blend=0.5):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = power
        ld.color = col
        if kind == "POINT":
            ld.shadow_soft_size = size
        elif kind == "AREA":
            ld.size = size
        elif kind == "SPOT":
            ld.shadow_soft_size = size
            ld.spot_size = spot or 1.0
            ld.spot_blend = blend
        o = bpy.data.objects.new(name, ld)
        o.location = loc
        if rot:
            o.rotation_euler = rot
        self.coll.objects.link(o)
        return o


class MB:
    """mesh builder: boxes / quads accumulated per material, finished into one object per material."""

    def __init__(self, kit, name):
        self.kit, self.name = kit, name
        self.g = {}

    def _grp(self, m):
        return self.g.setdefault(m.name, [m, [], [], []])

    def box(self, x0, x1, y0, y1, z0, z1, m, uvs=True):
        g = self._grp(m)
        v = g[1]
        b = len(v)
        v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        g[2] += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                 (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
        return self

    def quad(self, p0, p1, p2, p3, m, uv=True):
        """quad with UV (0,0)(1,0)(1,1)(0,1) over p0..p3."""
        g = self._grp(m)
        b = len(g[1])
        g[1] += [p0, p1, p2, p3]
        g[2].append((b, b + 1, b + 2, b + 3))
        g[3] += [(0, 0), (1, 0), (1, 1), (0, 1)]
        return self

    def build(self, smooth=False):
        out = []
        for key, (m, verts, faces, uvs) in self.g.items():
            if not verts:
                continue
            uv = None
            if uvs and len(uvs) == 4 * len(faces):
                uv = uvs
            o = self.kit.obj(f"{self.name}_{key}", verts, faces, [m], smooth=smooth, uv=uv)
            out.append(o)
        return out


# ------------------------------------------------------------------ sign textures (PIL)
def sign_png(name, text, w, h, bg, fg, font="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", border=None,
             lines=None, size=None):
    from PIL import Image, ImageDraw, ImageFont
    path = os.path.join(TEX, name + ".png")
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    if border:
        d.rectangle([6, 6, w - 7, h - 7], outline=border, width=max(4, h // 28))
    rows = lines or [text]
    fs = size or int(h * (0.62 if len(rows) == 1 else 0.36))
    f = ImageFont.truetype(font, fs)
    while max(d.textlength(r, font=f) for r in rows) > w * 0.9 and fs > 10:
        fs -= 4
        f = ImageFont.truetype(font, fs)
    tot = fs * 1.15 * len(rows)
    y = (h - tot) / 2
    for r in rows:
        tw = d.textlength(r, font=f)
        d.text(((w - tw) / 2, y), r, font=f, fill=fg)
        y += fs * 1.15
    im.save(path)
    return path
