import os
"""TaleBros "The Island That Moved": the 3D world (ocean, jungle island, ruins, boat, creature).

Layout (metres, z up, sea level z=0). The island is centred on the origin (shore radius R(theta) ~ 50-66 m) and
everything on it is parented to the empty ISL, which rises when the creature lifts it. Its south side (-Y) has the
landing beach; a jungle path runs north from the beach (y~-40) to a round stone PLAZA (centre PLAZA_C, carved glyph
ring = the countdown); behind the plaza the ancient TOWER rises out of the ground. Three WATCHER trees (knot-hole
"eyes") stand beside the path at y~-24. Under the island: the creature's barnacled SHELL; its HEAD lies in the
water off the east shore (eye on its south flank). A small wooden BOAT (local +X forward) carries the bros.
The ocean is a Blender ocean-modifier patch that snaps to the camera in whole wave tiles (seamless), plus a far
ring. Fog is per-material (camera distance + height) so it costs nothing extra.
Pure-python geometry (height, R, path) is shared with story.py; build() needs bpy.
"""
import math, random

PLAZA_C = (0.0, -6.0)
PLAZA_R = 5.4
PLAZA_Z = 3.2
TOWER_C = (0.0, 6.5)
HEAD_C = (80.0, -8.0)
HEAD_YAW = math.radians(-28)          # head points +X, turned a little toward the south-east cameras
EYE_LOCAL = (5.2, -6.2, 1.3)          # eye centre in head space (head scale applied separately)
WATCHERS = [(-4.4, -35.5, -60.0), (4.6, -37.6, 70.0), (-3.9, -40.3, -115.0)]   # x, y, start yaw (deg)
N_GLYPH = 12
OCEAN_TILE = 40.0
OCEAN_HALF = 7 * OCEAN_TILE


def sm(a, b, v):
    u = max(0.0, min(1.0, (v - a) / (b - a)))
    return u * u * (3 - 2 * u)


def R(th):
    return 58 + 6 * math.sin(2 * th + 0.7) + 4 * math.sin(3 * th + 2.1) + 2.5 * math.sin(5 * th + 0.3)


def path_x(y):
    return 2.2 * math.sin(y * 0.09)


def masks(x, y):
    """(path, plaza) weights 0..1"""
    mp = 0.0
    if -46 < y < -4:
        mp = math.exp(-((x - path_x(y)) ** 2) / (2 * 2.2 ** 2)) * sm(-46, -40, y)
    pl = 1 - sm(PLAZA_R + 0.8, PLAZA_R + 7.5, math.hypot(x - PLAZA_C[0], y - PLAZA_C[1]))
    tw = 1 - sm(4.0, 9.5, math.hypot(x - TOWER_C[0], y - TOWER_C[1]))
    return mp, max(pl, tw)


def height(x, y):
    """Island terrain height in island space (before the creature lifts it)."""
    r = math.hypot(x, y)
    s = r / R(math.atan2(y, x))
    hill = 11 * math.exp(-((x - 16) ** 2 + (y - 26) ** 2) / (2 * 19 ** 2)) \
        + 6 * math.exp(-((x + 24) ** 2 + (y - 10) ** 2) / (2 * 13 ** 2))
    bumps = 0.7 * math.sin(x * 0.21 + 1) * math.sin(y * 0.17 + 2) + 0.35 * math.sin(x * 0.47 + y * 0.31)
    mp, pl = masks(x, y)
    inland = PLAZA_Z + (hill + bumps) * (1 - max(mp, pl))
    pathz = 1.7 + (PLAZA_Z - 1.7) * sm(-42, -16, y)
    inland = inland * (1 - mp) + pathz * mp if pl < 0.5 else inland
    h = inland + (1.6 - inland) * sm(0.70, 0.84, s)
    h = h + (-0.5 - h) * sm(0.84, 1.03, s)
    h = h + (-10.0 - h) * sm(1.0, 1.45, s)
    h = h - 20.0 * sm(1.25, 1.9, s)          # deeper sea floor: stays under water when the creature lifts the island
    return h


def build(seed=11):
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Vector, Matrix

    rnd = random.Random(seed)
    coll = bpy.context.collection
    D = {"fogmats": []}

    # ---------------------------------------------------------- node helpers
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

        def val(self, v):
            n = self.node("ShaderNodeValue")
            n.outputs[0].default_value = v
            return n

        def rgbn(self, col):
            n = self.node("ShaderNodeRGB")
            n.outputs[0].default_value = (*col, 1)
            return n

        def mix(self, fac, a, b):
            n = self.node("ShaderNodeMix", data_type="RGBA")
            ins = [s for s in n.inputs if s.type == "RGBA"]
            self._in(n.inputs[0], fac)
            self._in(ins[0], a if not isinstance(a, tuple) else (*a, 1))
            self._in(ins[1], b if not isinstance(b, tuple) else (*b, 1))
            return [s for s in n.outputs if s.type == "RGBA"][0]

        def sep(self, v):
            n = self.node("ShaderNodeSeparateXYZ")
            self._in(n.inputs[0], v)
            return n.outputs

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

        def bsdf(self):
            return self.N["Principled BSDF"]

    def mat(name, col=(0.5, 0.5, 0.5), rough=0.6, fog=True):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = rough
        if fog:
            D["fogmats"].append(m)
        return m, NB(m), b

    def noisy(name, c1, c2, scale=6.0, rough=0.7, bump=0.3, coord="Object", lo=0.3, hi=0.7, rand_tint=0.0):
        m, nb, b = mat(name, c1, rough)
        tc = nb.node("ShaderNodeTexCoord")
        nz = nb.noise(tc.outputs[coord], scale, 6)
        col = nb.ramp(nz[0], [(lo, c1), (hi, c2)])
        if rand_tint:
            oi = nb.node("ShaderNodeObjectInfo")
            col = nb.mix(nb.math("MULTIPLY", oi.outputs["Random"], rand_tint), col,
                         tuple(min(1, x * 1.35) for x in c2))
        nb.L.new(col, b.inputs["Base Color"])
        if bump:
            bp = nb.node("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            nb.L.new(nz[0], bp.inputs["Height"])
            nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m

    def emis(name, col, strength, fog=False):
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
        if fog:
            D["fogmats"].append(m)
        return m, e

    def obj_from(name, verts, faces, mats=(), smooth=False, parent=None, mi=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        for m_ in mats:
            me.materials.append(m_)
        if mi is not None:
            me.polygons.foreach_set("material_index", mi)
        if smooth:
            me.shade_smooth()
        if parent:
            o.parent = parent
        return o

    def prim(kind, name, loc, mat_, parent=None, rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, **kw):
        getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(location=loc, rotation=rot, **kw)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        if mat_:
            o.data.materials.append(mat_)
        if smooth:
            o.data.shade_smooth()
        if parent:
            o.parent = parent
        return o

    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None)
        coll.objects.link(e)
        e.location = loc
        if parent:
            e.parent = parent
        return e

    def displace_mesh(o, amp, freq, seed_=0):
        r = random.Random(seed_)
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for v in o.data.vertices:
            x, y, z = v.co
            n = v.normal
            d = amp * (math.sin(x * freq + ph[0]) * math.sin(y * freq * 1.3 + ph[1]) * math.sin(z * freq * 0.9 + ph[2])
                       + 0.5 * math.sin(x * freq * 2.7 + ph[3] + y * 2.1) * math.sin(z * freq * 2.3 + ph[4]))
            v.co = (x + n.x * d, y + n.y * d, z + n.z * d)

    # ---------------------------------------------------------- materials
    sand = noisy("sand", (0.78, 0.66, 0.46), (0.9, 0.8, 0.6), 30, 0.9, 0.15)
    m_terr, nb, b = mat("terrain", rough=0.9)
    tc = nb.node("ShaderNodeTexCoord")
    xyz = nb.sep(tc.outputs["Object"])
    nz = nb.noise(tc.outputs["Object"], 0.35, 6)
    nz2 = nb.noise(tc.outputs["Object"], 2.5, 4)
    floor_c = nb.ramp(nz[0], [(0.35, (0.10, 0.16, 0.05)), (0.65, (0.20, 0.25, 0.09))])
    dirt_c = nb.ramp(nz2[0], [(0.3, (0.30, 0.21, 0.12)), (0.7, (0.42, 0.31, 0.18))])
    sand_c = nb.ramp(nz2[0], [(0.3, (0.74, 0.62, 0.43)), (0.7, (0.88, 0.78, 0.58))])
    wet_c = (0.42, 0.34, 0.24)
    attr = nb.node("ShaderNodeAttribute", attribute_name="mask")
    am = nb.sep(attr.outputs["Vector"])
    k_sand = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("SUBTRACT", xyz[2], 1.75), 2.5), clamp=True)
    k_wet = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("SUBTRACT", xyz[2], 0.25), 4.0), clamp=True)
    c = nb.mix(am[0], floor_c, dirt_c)
    c = nb.mix(k_sand, c, sand_c)
    c = nb.mix(k_wet, c, wet_c)
    geo = nb.node("ShaderNodeNewGeometry")
    ns = nb.sep(geo.outputs["Normal"])
    k_rock = nb.math("MULTIPLY", nb.math("SUBTRACT", 0.82, ns[2]), 6.0, clamp=True)
    c = nb.mix(k_rock, c, (0.28, 0.27, 0.25))
    mps = nb.node("ShaderNodeMapping")
    mps.inputs["Scale"].default_value = (1.3, 1.3, 0.22)
    nb.L.new(tc.outputs["Object"], mps.inputs["Vector"])
    D["stream_off"] = mps.inputs["Location"]
    nzs_ = nb.noise(mps.outputs[0], 1.0, 4)
    strm_v = nb.val(0.0)
    D["stream_v"] = strm_v.outputs[0]
    below = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("ADD", xyz[2], 0.1), 3.0), clamp=True)
    strm = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("SUBTRACT", nzs_[0], 0.5), 6.0, clamp=True), below), strm_v.outputs[0])
    c = nb.mix(strm, c, (0.85, 0.92, 0.95))
    nb.L.new(c, b.inputs["Base Color"])
    nb.L.new(nb.math("SUBTRACT", nb.math("SUBTRACT", 0.92, nb.math("MULTIPLY", k_wet, 0.6)), nb.math("MULTIPLY", below, nb.math("MULTIPLY", strm_v.outputs[0], 0.25))), b.inputs["Roughness"])
    bp = nb.node("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    nb.L.new(nz2[0], bp.inputs["Height"])
    nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])

    bark = noisy("bark", (0.24, 0.17, 0.11), (0.38, 0.29, 0.19), 9, 0.85, 0.6)
    palmbark = noisy("palmbark", (0.36, 0.29, 0.2), (0.5, 0.42, 0.3), 14, 0.85, 0.5)
    frond = noisy("frond", (0.10, 0.30, 0.06), (0.25, 0.45, 0.10), 3, 0.55, 0.0, rand_tint=0.6)
    leaf = noisy("leaf", (0.06, 0.20, 0.04), (0.17, 0.36, 0.07), 2.2, 0.6, 0.4, rand_tint=0.5)
    leaf2 = noisy("leaf2", (0.12, 0.26, 0.05), (0.28, 0.40, 0.09), 2.6, 0.6, 0.4, rand_tint=0.5)
    stone = noisy("stone", (0.36, 0.35, 0.31), (0.52, 0.5, 0.45), 3.5, 0.85, 0.6)
    moss_st = noisy("mossstone", (0.25, 0.30, 0.17), (0.45, 0.45, 0.38), 1.6, 0.85, 0.6, lo=0.45, hi=0.6)
    rock = noisy("rock", (0.16, 0.15, 0.14), (0.32, 0.31, 0.28), 1.2, 0.8, 0.8)
    wood = noisy("boatwood", (0.42, 0.26, 0.13), (0.55, 0.36, 0.2), 4, 0.6, 0.2)

    # ---------------------------------------------------------- fog group (shared params)
    fg = bpy.data.node_groups.new("FOG", "ShaderNodeTree")
    fg.interface.new_socket("Fac", in_out="OUTPUT", socket_type="NodeSocketFloat")
    fg.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    gi = fg.nodes.new("NodeGroupOutput")
    gL = fg.nodes.new("ShaderNodeValue"); gL.outputs[0].default_value = 600.0
    gH = fg.nodes.new("ShaderNodeValue"); gH.outputs[0].default_value = 40.0
    gM = fg.nodes.new("ShaderNodeValue"); gM.outputs[0].default_value = 0.85
    gC = fg.nodes.new("ShaderNodeRGB"); gC.outputs[0].default_value = (0.7, 0.75, 0.8, 1)
    cam = fg.nodes.new("ShaderNodeCameraData")
    gp = fg.nodes.new("ShaderNodeNewGeometry")
    sxyz = fg.nodes.new("ShaderNodeSeparateXYZ")
    fg.links.new(gp.outputs["Position"], sxyz.inputs[0])

    def gm(op, a, b_=None, clamp=False):
        n = fg.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b_)):
            if v is None:
                continue
            if hasattr(v, "is_output"):
                fg.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    dd = gm("DIVIDE", cam.outputs["View Distance"], gL.outputs[0])
    f1 = gm("SUBTRACT", 1.0, gm("EXPONENT", gm("MULTIPLY", dd, -1.0)))
    hz = gm("EXPONENT", gm("MULTIPLY", gm("DIVIDE", gm("MAXIMUM", sxyz.outputs[2], 0.0), gH.outputs[0]), -1.0))
    fac = gm("MULTIPLY", gm("MULTIPLY", f1, hz), gM.outputs[0], clamp=True)
    fg.links.new(fac, gi.inputs[0])
    fg.links.new(gC.outputs[0], gi.inputs[1])
    D["fog"] = dict(L=gL.outputs[0], H=gH.outputs[0], M=gM.outputs[0], C=gC.outputs[0])

    def fogify(m):
        nt = m.node_tree
        out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
        if not out.inputs["Surface"].links:
            return
        src = out.inputs["Surface"].links[0].from_socket
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree = fg
        em = nt.nodes.new("ShaderNodeEmission")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(g.outputs["Color"], em.inputs["Color"])
        nt.links.new(g.outputs["Fac"], mx.inputs[0])
        nt.links.new(src, mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])

    # ---------------------------------------------------------- island root + terrain
    ISL = empty("ISL")
    D["isl"] = ISL
    n = 300
    xs = np.linspace(-95, 95, n)
    verts, mvals = [], []
    for y in xs:
        for x in xs:
            verts.append((float(x), float(y), height(x, y)))
            mp, pl = masks(x, y)
            mvals.append(max(mp, pl * 0.9))
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    terr = obj_from("terrain", verts, faces, [m_terr], smooth=True, parent=ISL)
    ca = terr.data.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(mvals):
        ca.data[i].color = (v, 0, 0, 1)

    # ---------------------------------------------------------- palms (3 variants, linked duplicates)
    def palm_mesh(name, H, bend, nfr=9, flen=3.9):
        V, F, MI = [], [], []
        rings, sides = 16, 9
        cen = lambda u: (bend * u * u, 0.0, H * u)
        for i in range(rings + 1):
            u = i / rings
            cx, cy, cz = cen(u)
            rr = (0.24 - 0.1 * u) * (1.06 if i % 2 else 0.94)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                V.append((cx + rr * math.cos(a), cy + rr * math.sin(a), cz))
        for i in range(rings):
            for k in range(sides):
                a0, a1 = i * sides + k, i * sides + (k + 1) % sides
                F.append((a0, a1, a1 + sides, a0 + sides))
                MI.append(0)
        top = Vector(cen(1.0))
        for f in range(nfr):
            ang = 2 * math.pi * f / nfr + rnd.uniform(-0.2, 0.2)
            dirv = Vector((math.cos(ang), math.sin(ang), 0))
            perp = Vector((-math.sin(ang), math.cos(ang), 0))
            L = flen * rnd.uniform(0.85, 1.15)
            lift = rnd.uniform(0.6, 1.3)
            segs = 12
            base = len(V)
            for j in range(segs + 1):
                v = j / segs
                p = top + dirv * (L * v) + Vector((0, 0, L * (lift * 0.45 * v - 0.75 * v * v)))
                w = 0.62 * math.sin(math.pi * min(1, v * 1.08)) * (1.0 if j % 2 == 0 else 0.55) + 0.02
                for sd in (-1, 0, 1):
                    q = p + perp * (w * sd) + Vector((0, 0, 0.12 * (1 - abs(sd)) - 0.05 * abs(sd)))
                    V.append(tuple(q))
            for j in range(segs):
                r0, r1 = base + j * 3, base + (j + 1) * 3
                F += [(r0, r0 + 1, r1 + 1, r1), (r0 + 1, r0 + 2, r1 + 2, r1 + 1)]
                MI += [1, 1]
        for k in range(3):                         # coconuts
            a = 2 * math.pi * k / 3
            c0 = top + Vector((0.22 * math.cos(a), 0.22 * math.sin(a), -0.25))
            b0 = len(V)
            for (dx, dy, dz) in ((0.14, 0, 0), (-0.14, 0, 0), (0, 0.14, 0), (0, -0.14, 0), (0, 0, 0.14), (0, 0, -0.14)):
                V.append(tuple(c0 + Vector((dx, dy, dz))))
            for tri in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
                F.append(tuple(b0 + t for t in tri))
                MI.append(2)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F)
        me.update()
        for m_ in (palmbark, frond, bark):
            me.materials.append(m_)
        me.polygons.foreach_set("material_index", MI)
        me.shade_smooth()
        return me

    palms = [palm_mesh("palm%d" % i, H, bd) for i, (H, bd) in enumerate(((8.5, 1.2), (10.5, 2.0), (7.0, 0.6), (12.0, 2.6)))]

    # bushes / canopy blobs
    def blob_mesh(name, sub, seed_, amp):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1.0)
        o = bpy.context.active_object
        displace_mesh(o, amp, 2.2, seed_)
        me = o.data
        me.name = name
        me.shade_smooth()
        bpy.data.objects.remove(o)
        return me
    bushes = [blob_mesh("bush%d" % i, 3, i, 0.22) for i in range(3)]
    for me_ in bushes:
        me_.materials.append(leaf)
    canopy = []
    for i in range(3):                              # broadleaf trees: trunk + 4-6 blobs, one mesh
        bm = bmesh.new()
        Ht = 6 + 2 * i
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.38, radius2=0.2, depth=Ht,
                              matrix=Matrix.Translation((0, 0, Ht / 2)))
        for k in range(4 + i):
            a = 2 * math.pi * k / (4 + i)
            rr = rnd.uniform(1.6, 2.6)
            m4 = Matrix.Translation((1.5 * math.cos(a), 1.5 * math.sin(a), Ht + rnd.uniform(-0.6, 1.0))) @ \
                Matrix.Diagonal((rr, rr, rr * 0.7, 1))
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m4)
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = 1
        me = bpy.data.meshes.new("canopy%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bark)
        me.materials.append(leaf2)
        me.shade_smooth()
        canopy.append(me)
    fern_me = []
    for i in range(2):                              # small fern fans for the path edges
        V, F = [], []
        for f in range(7):
            ang = 2 * math.pi * f / 7 + i
            d = Vector((math.cos(ang), math.sin(ang), 0))
            pp = Vector((-math.sin(ang), math.cos(ang), 0))
            b0 = len(V)
            for j in range(7):
                v = j / 6
                p = d * (1.1 * v) + Vector((0, 0, 0.7 * v - 0.75 * v * v))
                w = 0.18 * math.sin(math.pi * min(1, v * 1.1)) + 0.01
                V += [tuple(p - pp * w), tuple(p + pp * w)]
            for j in range(6):
                F.append((b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * j + 3, b0 + 2 * j + 2))
        me = bpy.data.meshes.new("fern%d" % i)
        me.from_pydata(V, [], F)
        me.update()
        me.materials.append(frond)
        me.shade_smooth()
        fern_me.append(me)

    def inst(me, name, x, y, s, yaw, tilt=(0, 0)):
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.parent = ISL
        o.location = (x, y, height(x, y) - 0.1)
        o.rotation_euler = (tilt[0], tilt[1], yaw)
        o.scale = (s, s, s)
        return o

    def free(x, y, path_clear, plaza_clear=11.0):
        if abs(x - path_x(y)) < path_clear and -48 < y < -2:
            return False
        if math.hypot(x - PLAZA_C[0], y - PLAZA_C[1]) < plaza_clear:
            return False
        if math.hypot(x - TOWER_C[0], y - TOWER_C[1]) < plaza_clear - 1:
            return False
        if abs(x) < 9 and -64 < y < -36:        # landing beach stays open
            return False
        for wx, wy, _ in WATCHERS:
            if math.hypot(x - wx, y - wy) < 3.2:
                return False
        return True

    count = {"palm": 0, "bush": 0, "can": 0, "fern": 0}
    tries = 0
    while tries < 20000 and (count["palm"] < 240 or count["bush"] < 520 or count["can"] < 110):
        tries += 1
        x, y = rnd.uniform(-75, 75), rnd.uniform(-75, 75)
        s = math.hypot(x, y) / R(math.atan2(y, x))
        if s > 0.9:
            continue
        if count["palm"] < 240 and (0.55 < s < 0.86 or rnd.random() < 0.18) and free(x, y, 3.4):
            out = math.atan2(y, x)
            o = inst(rnd.choice(palms), "palm", x, y, rnd.uniform(0.8, 1.2), out + rnd.uniform(-0.5, 0.5))
            count["palm"] += 1
            continue
        if s < 0.8 and count["can"] < 110 and rnd.random() < 0.35 and free(x, y, 4.2):
            inst(rnd.choice(canopy), "tree", x, y, rnd.uniform(0.85, 1.35), rnd.uniform(0, 6.28))
            count["can"] += 1
            continue
        if s < 0.82 and count["bush"] < 520 and free(x, y, 2.6, 7.0):
            sc = rnd.uniform(0.7, 1.9)
            o = inst(rnd.choice(bushes), "bush", x, y, sc, rnd.uniform(0, 6.28))
            o.scale = (sc * rnd.uniform(1, 1.5), sc, sc * 0.75)
            count["bush"] += 1
    for k in range(220):                            # ferns + bushes lining the path
        y = rnd.uniform(-44, -10)
        side = rnd.choice((-1, 1))
        x = path_x(y) + side * rnd.uniform(2.0, 4.0)
        inst(rnd.choice(fern_me), "fern", x, y, rnd.uniform(0.8, 1.6), rnd.uniform(0, 6.28))
        if k % 3 == 0:
            x2 = path_x(y) + side * rnd.uniform(3.6, 6.0)
            inst(rnd.choice(bushes), "pbush", x2, y, rnd.uniform(0.8, 1.5), rnd.uniform(0, 6.28))
    for k in range(70):                             # extra palms along the path corridor for the fly-through
        y = rnd.uniform(-46, -8)
        x = path_x(y) + rnd.choice((-1, 1)) * rnd.uniform(4.5, 9)
        if free(x, y, 4.2, 9.0):
            inst(rnd.choice(palms), "ppalm", x, y, rnd.uniform(0.75, 1.1), rnd.uniform(0, 6.28))
    for k in range(26):                             # beach rocks + driftwood
        a = rnd.uniform(0, 2 * math.pi)
        r = R(a) * rnd.uniform(0.86, 0.98)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x) < 6 and y < 0:
            continue
        o = prim("ico_sphere", "brock", (x, y, height(x, y)), rock, ISL, subdivisions=2, radius=1,
                 scale=(rnd.uniform(0.5, 1.6), rnd.uniform(0.5, 1.4), rnd.uniform(0.3, 0.9)))
        displace_mesh(o, 0.15, 3, k)

    # ---------------------------------------------------------- watcher trees (they turn to look at the bros)
    D["watchers"] = []
    m_eye, nbx, bx = mat("knot", (0.05, 0.03, 0.02), 0.5)
    eyev = nbx.val(0.0)
    nbx.L.new(eyev.outputs[0], bx.inputs["Emission Strength"])
    bx.inputs["Emission Color"].default_value = (1.0, 0.55, 0.12, 1)
    D["eyes"] = eyev.outputs[0]
    for i, (wx, wy, yaw0) in enumerate(WATCHERS):
        root = empty("watch%d" % i, (wx, wy, height(wx, wy) - 0.15), ISL)
        bm = bmesh.new()
        rings, sides, Ht = 14, 12, 9.0
        for r_ in range(rings + 1):
            u = r_ / rings
            rr = 0.75 - 0.45 * u + 0.35 * max(0, 0.15 - u) * 6
            tw = u * 1.6
            for k in range(sides):
                a = 2 * math.pi * k / sides + tw
                bulge = 1 + 0.12 * math.sin(a * 3 + u * 9)
                bm.verts.new((0.4 * u * u * math.sin(i) + rr * bulge * math.cos(a), rr * bulge * math.sin(a), Ht * u))
        bm.verts.ensure_lookup_table()
        for r_ in range(rings):
            for k in range(sides):
                a0, a1 = r_ * sides + k, r_ * sides + (k + 1) % sides
                bm.faces.new((bm.verts[a0], bm.verts[a1], bm.verts[a1 + sides], bm.verts[a0 + sides]))
        for k in range(6):                         # canopy blobs
            a = 2 * math.pi * k / 6
            rr = rnd.uniform(1.8, 2.5)
            m4 = Matrix.Translation((1.7 * math.cos(a), 1.7 * math.sin(a), Ht + rnd.uniform(-0.5, 0.9))) @ \
                Matrix.Diagonal((rr, rr, rr * 0.7, 1))
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m4)
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = 1
        for k in range(4):                         # buttress roots
            a = 2 * math.pi * k / 4 + 0.4
            m4 = Matrix.Translation((0.8 * math.cos(a), 0.8 * math.sin(a), 0.3)) @ \
                Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.9, 0.18, 0.6, 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m4)
        me = bpy.data.meshes.new("watcher%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bark)
        me.materials.append(leaf)
        me.shade_smooth()
        tr = bpy.data.objects.new("watcher%d" % i, me)
        coll.objects.link(tr)
        tr.parent = root
        for sx in (-1, 1):                         # knot-hole eyes on the trunk's -Y face
            prim("uv_sphere", "knot", (sx * 0.26, -0.66, 2.55), m_eye, tr, segments=16, ring_count=8, radius=1,
                 scale=(0.13, 0.06, 0.2 if sx < 0 else 0.17), rot=(0, sx * 0.25, 0))
            prim("torus", "knotrim", (sx * 0.26, -0.62, 2.55), bark, tr, major_radius=0.17, minor_radius=0.06,
                 rot=(math.pi / 2, 0, 0), scale=(0.95, 1.25, 1.0))
        root.rotation_euler = (0, 0, math.radians(yaw0))
        D["watchers"].append((root, tr, yaw0))

    # ---------------------------------------------------------- plaza + glyph ring (the countdown)
    pz = prim("cylinder", "plaza", (PLAZA_C[0], PLAZA_C[1], PLAZA_Z - 0.2), None, ISL, vertices=64,
              radius=PLAZA_R, depth=0.5, smooth=False)
    m_pl, nbp, bpl = mat("plaza", rough=0.85)
    tcp = nbp.node("ShaderNodeTexCoord")
    vor = nbp.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    vor.inputs["Scale"].default_value = 1.1
    nbp.L.new(tcp.outputs["Object"], vor.inputs["Vector"])
    grout = nbp.math("LESS_THAN", vor.outputs["Distance"], 0.05)
    nzp = nbp.noise(tcp.outputs["Object"], 1.2, 6)
    stc = nbp.ramp(nzp[0], [(0.35, (0.36, 0.35, 0.31)), (0.62, (0.5, 0.48, 0.43))])
    mossk = nbp.math("GREATER_THAN", nbp.noise(tcp.outputs["Object"], 0.6, 3)[0], 0.56)
    stc = nbp.mix(mossk, stc, (0.2, 0.27, 0.12))
    stc = nbp.mix(grout, stc, (0.12, 0.14, 0.08))
    nbp.L.new(stc, bpl.inputs["Base Color"])
    bpp = nbp.node("ShaderNodeBump")
    bpp.inputs["Strength"].default_value = 0.5
    nbp.L.new(nbp.math("SUBTRACT", 1.0, grout), bpp.inputs["Height"])
    nbp.L.new(bpp.outputs["Normal"], bpl.inputs["Normal"])
    pz.data.materials.append(m_pl)
    for k in range(10):                             # broken pillar stubs round the plaza edge
        a = 2 * math.pi * (k + 0.5) / 10
        x, y = PLAZA_C[0] + (PLAZA_R + 0.6) * math.cos(a), PLAZA_C[1] + (PLAZA_R + 0.6) * math.sin(a)
        if -2.7 < a < -0.45:                        # open toward the path and the cameras (south)
            continue
        hgt = rnd.uniform(0.8, 2.6)
        o = prim("cylinder", "stub", (x, y, PLAZA_Z + hgt / 2 - 0.2), moss_st, ISL, vertices=12, radius=0.45,
                 depth=hgt, rot=(rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), 0))
    D["glyph"] = []
    gcol = (0.25, 1.0, 0.85)

    def glow_mat(name, col):
        m_, nbg, bg_ = mat(name, (0.2, 0.2, 0.19), 0.7)
        v = nbg.val(0.0)
        rg = nbg.rgbn(col)
        nbg.L.new(v.outputs[0], bg_.inputs["Emission Strength"])
        nbg.L.new(rg.outputs[0], bg_.inputs["Emission Color"])
        return m_, v.outputs[0], rg.outputs[0]

    gz = PLAZA_Z + 0.06
    for i in range(N_GLYPH):
        m_, v, rg = glow_mat("glyph%d" % i, gcol)
        a = math.pi / 2 - 2 * math.pi * i / N_GLYPH       # clockwise from the top (north)
        cx, cy = PLAZA_C[0] + 3.7 * math.cos(a), PLAZA_C[1] + 3.7 * math.sin(a)
        g = empty("glyph%d" % i, (cx, cy, gz), ISL)
        g.rotation_euler = (0, 0, a - math.pi / 2)
        r2 = random.Random(100 + i)
        strokes = [((0, 0), (0, 0.7))] + [((r2.uniform(-0.3, 0.3), r2.uniform(0, 0.7)),
                                            (r2.uniform(-0.3, 0.3), r2.uniform(0, 0.7))) for _ in range(2 + i % 2)]
        for (x0, y0), (x1, y1) in strokes:
            L_ = math.hypot(x1 - x0, y1 - y0) + 0.08
            o = prim("cube", "stroke", ((x0 + x1) / 2, (y0 + y1) / 2 - 0.35, 0), m_, g, size=1,
                     scale=(0.08, L_, 0.04), rot=(0, 0, math.atan2(-(x1 - x0), y1 - y0)), smooth=False)
        D["glyph"].append(v)
    m_ring, ringv, ringc = glow_mat("ring", gcol)
    D["ring_v"], D["ring_c"] = ringv, ringc
    for rr in (2.55, 4.75):
        prim("torus", "gring", (PLAZA_C[0], PLAZA_C[1], gz - 0.01), m_ring, ISL, major_radius=rr, minor_radius=0.05,
             major_segments=96, minor_segments=6, scale=(1, 1, 0.5))
    # centre symbol: an eye (foreshadowing)
    eye_v = []
    for sgn in (1, -1):
        for k in range(14):
            u0, u1 = k / 14, (k + 1) / 14
            p0 = (-1.6 + 3.2 * u0, sgn * 0.9 * math.sin(math.pi * u0))
            p1 = (-1.6 + 3.2 * u1, sgn * 0.9 * math.sin(math.pi * u1))
            L_ = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.05
            prim("cube", "eyes", (PLAZA_C[0] + (p0[0] + p1[0]) / 2, PLAZA_C[1] + (p0[1] + p1[1]) / 2, gz), m_ring, ISL,
                 size=1, scale=(L_, 0.1, 0.04), rot=(0, 0, math.atan2(p1[1] - p0[1], p1[0] - p0[0])), smooth=False)
    prim("torus", "pupil", (PLAZA_C[0], PLAZA_C[1], gz - 0.01), m_ring, ISL, major_radius=0.42, minor_radius=0.07,
         scale=(1, 1, 0.5))
    prim("cylinder", "pupil2", (PLAZA_C[0], PLAZA_C[1], gz - 0.01), m_ring, ISL, vertices=16, radius=0.14,
         depth=0.04, scale=(0.6, 1.6, 1))

    # ---------------------------------------------------------- the tower (rises out of the ground)
    TW = empty("tower", (TOWER_C[0], TOWER_C[1], PLAZA_Z - 16.0), ISL)
    D["tower"] = TW
    m_tl, towv, towc = glow_mat("towerglow", gcol)
    D["tower_v"] = towv
    zc = 0.0
    for k, (w_, h_) in enumerate(((5.2, 4.0), (4.4, 4.0), (3.6, 3.6), (2.8, 3.2))):
        prim("cube", "tblock", (0, 0, zc + h_ / 2), moss_st if k == 0 else stone, TW, size=1, scale=(w_, w_, h_),
             smooth=False)
        for side in range(4):                       # glowing carved band on each face
            a = side * math.pi / 2
            dx, dy = math.sin(a), -math.cos(a)
            prim("cube", "band", (dx * (w_ / 2 + 0.01), dy * (w_ / 2 + 0.01), zc + h_ * 0.78), m_tl, TW, size=1,
                 scale=(abs(dy) * w_ * 0.8 + 0.05, abs(dx) * w_ * 0.8 + 0.05, 0.12), smooth=False)
        zc += h_
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0, radius2=0, depth=2.4, location=(0, 0, zc + 1.2),
                                    rotation=(0, 0, math.pi / 4))
    cap = bpy.context.active_object
    cap.data.materials.append(stone)
    cap.parent = TW
    for sgn in (1, -1):                             # big eye carved on the south face
        for k in range(10):
            u0, u1 = k / 10, (k + 1) / 10
            p0 = (-1.4 + 2.8 * u0, sgn * 0.7 * math.sin(math.pi * u0))
            p1 = (-1.4 + 2.8 * u1, sgn * 0.7 * math.sin(math.pi * u1))
            L_ = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.05
            prim("cube", "teye", ((p0[0] + p1[0]) / 2, -2.62, 6.0 + (p0[1] + p1[1]) / 2), m_tl, TW, size=1,
                 scale=(L_, 0.05, 0.12), rot=(0, -math.atan2(p1[1] - p0[1], p1[0] - p0[0]), 0), smooth=False)
    prim("uv_sphere", "teyep", (0, -2.6, 6.0), m_tl, TW, segments=16, ring_count=8, radius=0.32, scale=(1, 0.3, 1))
    D["rubble"] = []
    for k in range(16):                             # ground slabs that heave up round the base
        a = 2 * math.pi * k / 16 + rnd.uniform(-0.1, 0.1)
        rr = rnd.uniform(3.2, 4.6)
        x, y = TOWER_C[0] + rr * math.cos(a), TOWER_C[1] + rr * math.sin(a)
        o = prim("cube", "slab", (x, y, PLAZA_Z - 0.35), stone, ISL, size=1,
                 scale=(rnd.uniform(0.8, 1.6), rnd.uniform(0.6, 1.2), 0.45), rot=(0, 0, a), smooth=False)
        D["rubble"].append((o, a, (x, y)))

    # ---------------------------------------------------------- the creature: shell, head, eye
    m_sh, nbs, bsh = mat("shell", rough=0.55)
    tcs = nbs.node("ShaderNodeTexCoord")
    vs = nbs.node("ShaderNodeTexVoronoi")
    vs.inputs["Scale"].default_value = 0.12
    nbs.L.new(tcs.outputs["Object"], vs.inputs["Vector"])
    vb = nbs.node("ShaderNodeTexVoronoi")
    vb.inputs["Scale"].default_value = 1.4
    nbs.L.new(tcs.outputs["Object"], vb.inputs["Vector"])
    nzs = nbs.noise(tcs.outputs["Object"], 0.25, 6)
    shc = nbs.ramp(nzs[0], [(0.35, (0.08, 0.09, 0.08)), (0.65, (0.2, 0.21, 0.17))])
    sxs = nbs.sep(tcs.outputs["Object"])
    algae = nbs.math("MULTIPLY", nbs.math("ADD", sxs[2], 0.3), 0.8, clamp=True)
    shc = nbs.mix(algae, shc, (0.12, 0.2, 0.08))
    barn = nbs.math("LESS_THAN", vb.outputs["Distance"], 0.25)
    shc = nbs.mix(nbs.math("MULTIPLY", barn, 0.8), shc, (0.62, 0.6, 0.54))
    nbs.L.new(shc, bsh.inputs["Base Color"])
    hgt_ = nbs.math("ADD", vs.outputs["Distance"], nbs.math("MULTIPLY", barn, 0.6))
    bps = nbs.node("ShaderNodeBump")
    bps.inputs["Strength"].default_value = 0.9
    nbs.L.new(hgt_, bps.inputs["Height"])
    nbs.L.new(bps.outputs["Normal"], bsh.inputs["Normal"])
    shell = prim("uv_sphere", "shell", (0, 0, -22.0), m_sh, ISL, segments=96, ring_count=48, radius=1,
                 scale=(92, 88, 24))
    for v in shell.data.vertices:                   # plate ridges
        x, y, z = v.co
        a = math.atan2(y, x)
        v.co = (x, y, z * (1 + 0.06 * math.sin(a * 9) * max(0, z)))
    # waterfall curtain round the rim (scaled by the lift)
    m_fall, nbf, _ = mat("falls", fog=True)
    nbf.N.remove(nbf.N["Principled BSDF"])
    tcf = nbf.node("ShaderNodeTexCoord")
    mapf = nbf.node("ShaderNodeMapping")
    mapf.inputs["Scale"].default_value = (0.9, 0.9, 1.4)
    nbf.L.new(tcf.outputs["Object"], mapf.inputs["Vector"])
    D["falls_off"] = mapf.inputs["Location"]
    nzf = nbf.node("ShaderNodeTexNoise")
    nzf.inputs["Scale"].default_value = 1.0
    nzf.inputs["Detail"].default_value = 5
    nbf.L.new(mapf.outputs[0], nzf.inputs["Vector"])
    fk = nbf.math("MULTIPLY", nbf.math("SUBTRACT", nzf.outputs[0], 0.47), 5.0, clamp=True)
    fallv = nbf.val(0.0)
    D["falls_v"] = fallv.outputs[0]
    fk = nbf.math("MULTIPLY", fk, fallv.outputs[0])
    dif = nbf.node("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (0.9, 0.95, 1.0, 1)
    trn = nbf.node("ShaderNodeBsdfTransparent")
    mxf = nbf.node("ShaderNodeMixShader")
    nbf.L.new(fk, mxf.inputs[0])
    nbf.L.new(trn.outputs[0], mxf.inputs[1])
    nbf.L.new(dif.outputs[0], mxf.inputs[2])
    nbf.L.new(mxf.outputs[0], nbf.N["Material Output"].inputs["Surface"])
    falls = prim("cylinder", "falls", (0, 0, -1.0), m_fall, None, vertices=128, radius=86, depth=2.0, end_fill_type="NOTHING")
    falls.hide_render = True
    D["falls"] = falls

    HEAD = empty("head", (HEAD_C[0], HEAD_C[1], -6.0))
    HEAD.rotation_euler = (0, 0, HEAD_YAW)
    D["head"] = HEAD
    m_skin = noisy("skin", (0.035, 0.045, 0.04), (0.12, 0.13, 0.1), 0.9, 0.42, 1.0, lo=0.35, hi=0.7)
    hd = prim("uv_sphere", "skull", (0, 0, 0), m_sh, HEAD, segments=64, ring_count=32, radius=1, scale=(13, 8, 6.5))
    displace_mesh(hd, 0.05, 6, 3)
    prim("uv_sphere", "brow", (4.6, -4.4, 3.4), m_skin, HEAD, segments=32, ring_count=16, radius=1,
         scale=(4.2, 2.0, 1.3), rot=(0.3, 0, -0.35))
    prim("uv_sphere", "snout", (10.5, 0, -1.0), m_sh, HEAD, segments=48, ring_count=24, radius=1, scale=(5, 6.2, 4.6))
    for k in range(9):                              # rock plates on the crown
        o = prim("ico_sphere", "plate", (rnd.uniform(-8, 7), rnd.uniform(-4, 4), rnd.uniform(4.5, 6.2)), rock, HEAD,
                 subdivisions=2, radius=1, scale=(rnd.uniform(1.2, 2.6), rnd.uniform(1, 2), rnd.uniform(0.6, 1.2)))
        displace_mesh(o, 0.2, 2.5, 30 + k)
    EYE = empty("eye", EYE_LOCAL, HEAD)
    EYE.rotation_euler = (0, 0, math.radians(20))
    m_ey, nbe, bey = mat("eyeball", (0.05, 0.04, 0.02), 0.35)
    tce = nbe.node("ShaderNodeTexCoord")
    se = nbe.sep(tce.outputs["Object"])
    rad = nbe.math("SQRT", nbe.math("ADD", nbe.math("POWER", se[0], 2.0), nbe.math("POWER", se[2], 2.0)))
    front = nbe.math("LESS_THAN", se[1], -0.2)
    iris = nbe.math("MULTIPLY", nbe.math("LESS_THAN", rad, 0.62), front)
    slit_w = nbe.math("MULTIPLY", 0.13, nbe.math("SUBTRACT", 1.0, nbe.math("POWER", nbe.math("DIVIDE", se[2], 0.62), 2.0), clamp=True))
    pupil = nbe.math("MULTIPLY", nbe.math("LESS_THAN", nbe.math("ABSOLUTE", se[0]), slit_w), iris)
    irisglow = nbe.math("MULTIPLY", iris, nbe.math("SUBTRACT", 1.0, pupil))
    ring = nbe.math("SUBTRACT", 1.0, nbe.math("MULTIPLY", rad, 1.3))
    eyec = nbe.mix(irisglow, (0.12, 0.07, 0.02), (1.0, 0.5, 0.05))
    nbe.L.new(eyec, bey.inputs["Base Color"])
    egl = nbe.val(0.0)
    D["eye_glow"] = egl.outputs[0]
    nbe.L.new(nbe.math("MULTIPLY", nbe.math("MULTIPLY", irisglow, egl.outputs[0]), nbe.math("ADD", ring, 0.6)),
              bey.inputs["Emission Strength"])
    bey.inputs["Emission Color"].default_value = (1.0, 0.55, 0.06, 1)
    eb = prim("uv_sphere", "eyeball", (0, 0, 0), m_ey, EYE, segments=48, ring_count=24, radius=1.0)
    EYE.scale = (2.5, 2.5, 2.5)
    D["lids"] = []
    for sgn in (1, -1):                             # upper / lower lid: half shells hinged on the eye's X axis
        piv = empty("lidpiv", (0, 0, 0), EYE)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.12)
        lid = bpy.context.active_object
        bm = bmesh.new()
        bm.from_mesh(lid.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z * sgn < -0.02], context="VERTS")
        bm.to_mesh(lid.data)
        bm.free()
        lid.data.materials.append(m_skin)
        lid.data.shade_smooth()
        lid.parent = piv
        mod = lid.modifiers.new("sol", "SOLIDIFY")
        mod.thickness = 0.12
        D["lids"].append((piv, sgn))
    D["eye"] = EYE

    # ---------------------------------------------------------- boat
    BOAT = empty("boat")
    D["boat"] = BOAT
    nu, nv = 26, 14
    V, F = [], []
    for i in range(nu + 1):
        u = i / nu
        x = -2.1 + 4.3 * u
        w = 0.82 * math.sin(math.pi * (0.2 + 0.8 * u)) ** 0.6 + (0.1 if u < 0.05 else 0)
        dep = 0.55 - 0.15 * u
        zt = 0.28 * u ** 3
        for j in range(nv + 1):
            ph = -math.pi / 2 + math.pi * j / nv
            V.append((x, w * math.sin(ph), -dep * math.cos(ph) ** 0.8 + zt))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            F.append((a, a + nv + 1, a + nv + 2, a + 1))
    m_hull, nbh, bhl = mat("hull", rough=0.55)
    tch = nbh.node("ShaderNodeTexCoord")
    shz = nbh.sep(tch.outputs["Object"])
    wv = nbh.node("ShaderNodeTexWave", bands_direction="Z")
    wv.inputs["Scale"].default_value = 1.6
    nbh.L.new(tch.outputs["Object"], wv.inputs["Vector"])
    hc = nbh.ramp(wv.outputs["Fac"], [(0.0, (0.07, 0.24, 0.32)), (0.9, (0.1, 0.33, 0.42))])
    hc = nbh.mix(nbh.math("GREATER_THAN", shz[2], -0.12), hc, (0.75, 0.2, 0.12))
    nbh.L.new(hc, bhl.inputs["Base Color"])
    hull = obj_from("hull", V, F, [m_hull], smooth=True, parent=BOAT)
    hull.modifiers.new("sol", "SOLIDIFY").thickness = 0.05
    prim("cube", "fl", (-0.5, 0, -0.33), wood, BOAT, size=1, scale=(2.2, 0.6, 0.04), smooth=False)
    for sx in (-0.75, 0.45):
        prim("cube", "seat", (sx, 0, -0.08), wood, BOAT, size=1, scale=(0.32, 1.5, 0.05), smooth=False)
    m_mot, _, _ = mat("motor", (0.06, 0.06, 0.07), 0.35)
    prim("cube", "motor", (-2.35, 0, 0.22), m_mot, BOAT, size=1, scale=(0.45, 0.36, 0.5), smooth=False)
    prim("cylinder", "shaft", (-2.4, 0, -0.35), m_mot, BOAT, vertices=12, radius=0.06, depth=0.8)
    prim("cylinder", "tiller", (-1.95, 0, 0.35), m_mot, BOAT, vertices=8, radius=0.03, depth=0.8, rot=(0, math.pi / 2.3, 0))
    m_flag, _, _ = mat("flag", (0.85, 0.15, 0.1), 0.6)
    prim("cylinder", "pole", (2.05, 0, 0.6), wood, BOAT, vertices=8, radius=0.025, depth=1.0)
    prim("cube", "flagc", (1.83, 0, 0.96), m_flag, BOAT, size=1, scale=(0.42, 0.01, 0.26), smooth=False)

    # ---------------------------------------------------------- ocean
    m_w, nbw, bw = mat("water", rough=0.06)
    bw.inputs["IOR"].default_value = 1.33
    gw = nbw.node("ShaderNodeNewGeometry")
    pw = nbw.sep(gw.outputs["Position"])
    dist = nbw.math("SQRT", nbw.math("ADD", nbw.math("POWER", pw[0], 2.0), nbw.math("POWER", pw[1], 2.0)))
    shallow = nbw.math("SUBTRACT", 1.0, nbw.math("DIVIDE", nbw.math("SUBTRACT", dist, 58.0), 45.0), clamp=True)
    wc = nbw.mix(shallow, (0.004, 0.035, 0.06), (0.02, 0.32, 0.33))
    fa = nbw.node("ShaderNodeAttribute", attribute_name="foam")
    foam = nbw.math("MULTIPLY", nbw.math("SUBTRACT", fa.outputs["Fac"], 0.35), 1.8, clamp=True)
    # spiral swirl round the island
    ang = nbw.math("ARCTAN2", pw[1], pw[0])
    lr = nbw.math("LOGARITHM", nbw.math("MAXIMUM", dist, 1.0), 2.718)
    swt = nbw.val(0.0)
    sww = nbw.val(0.0)
    D["swirl_t"], D["swirl"] = swt.outputs[0], sww.outputs[0]
    sp = nbw.math("SINE", nbw.math("ADD", nbw.math("MULTIPLY", ang, 4.0), nbw.math("SUBTRACT", nbw.math("MULTIPLY", lr, 9.0), swt.outputs[0])))
    nzw = nbw.noise(gw.outputs["Position"], 0.08, 4)
    spm = nbw.math("MULTIPLY", nbw.math("SUBTRACT", nbw.math("ADD", sp, nbw.math("MULTIPLY", nzw[0], 0.8)), 0.95), 3.0, clamp=True)
    band = nbw.math("MULTIPLY", nbw.math("GREATER_THAN", dist, 66.0), nbw.math("LESS_THAN", dist, 240.0))
    spm = nbw.math("MULTIPLY", nbw.math("MULTIPLY", spm, band), sww.outputs[0])
    # churn at the island edge + round the head
    chv = nbw.val(0.0)
    D["churn"] = chv.outputs[0]
    ring_m = nbw.math("SUBTRACT", 1.0, nbw.math("DIVIDE", nbw.math("ABSOLUTE", nbw.math("SUBTRACT", dist, 80.0)), 16.0), clamp=True)
    churn = nbw.math("MULTIPLY", nbw.math("MULTIPLY", ring_m, nbw.math("GREATER_THAN", nzw[0], 0.47)), chv.outputs[0])
    hfv = nbw.val(0.0)
    D["head_foam"] = hfv.outputs[0]
    hd_ = nbw.math("SQRT", nbw.math("ADD", nbw.math("POWER", nbw.math("SUBTRACT", pw[0], HEAD_C[0] + 3), 2.0),
                                     nbw.math("POWER", nbw.math("SUBTRACT", pw[1], HEAD_C[1] - 3), 2.0)))
    hfm = nbw.math("MULTIPLY", nbw.math("MULTIPLY", nbw.math("SUBTRACT", 1.0, nbw.math("DIVIDE", hd_, 22.0), clamp=True),
                                        nbw.math("GREATER_THAN", nzw[0], 0.44)), hfv.outputs[0])
    foam = nbw.math("MAXIMUM", nbw.math("MAXIMUM", foam, spm), nbw.math("MAXIMUM", churn, hfm))
    wc = nbw.mix(foam, wc, (0.85, 0.9, 0.92))
    nbw.L.new(wc, bw.inputs["Base Color"])
    nbw.L.new(nbw.math("ADD", 0.06, nbw.math("MULTIPLY", foam, 0.7)), bw.inputs["Roughness"])
    bpw = nbw.node("ShaderNodeBump")
    bpw.inputs["Strength"].default_value = 0.15
    nzb = nbw.noise(gw.outputs["Position"], 1.5, 3)
    nbw.L.new(nzb[0], bpw.inputs["Height"])
    nbw.L.new(bpw.outputs["Normal"], bw.inputs["Normal"])
    # no water inside the boat: transparent where the point is inside the hull (boat space)
    tcb = nbw.node("ShaderNodeTexCoord")
    tcb.object = BOAT
    bs = nbw.sep(tcb.outputs["Object"])
    ell = nbw.math("ADD", nbw.math("POWER", nbw.math("DIVIDE", nbw.math("SUBTRACT", bs[0], 0.0), 1.85), 2.0),
                   nbw.math("POWER", nbw.math("DIVIDE", bs[1], 0.52), 2.0))
    # only above the floorboards: in a trough the waterline narrows and a cut there would expose the dark hull bottom
    inside = nbw.math("MULTIPLY", nbw.math("LESS_THAN", ell, 1.0), nbw.math("GREATER_THAN", bs[2], -0.38))
    out = nbw.N["Material Output"]
    trw = nbw.node("ShaderNodeBsdfTransparent")
    mxw = nbw.node("ShaderNodeMixShader")
    nbw.L.new(inside, mxw.inputs[0])
    nbw.L.new(bw.outputs[0], mxw.inputs[1])
    nbw.L.new(trw.outputs[0], mxw.inputs[2])
    nbw.L.new(mxw.outputs[0], out.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=2)
    ocean = bpy.context.active_object
    ocean.name = "ocean"
    om = ocean.modifiers.new("ocean", "OCEAN")
    om.resolution = 10
    om.spatial_size = int(OCEAN_TILE)
    om.wave_scale = 1.15
    om.choppiness = 1.4
    om.wind_velocity = 11
    om.repeat_x = om.repeat_y = 14
    om.use_foam = True
    om.foam_layer_name = "foam"
    om.foam_coverage = 0.25
    ocean.data.materials.append(m_w)
    ocean.data.shade_smooth()
    D["ocean"], D["ocean_mod"] = ocean, om
    # far ring (flat, beyond the patch)
    V, F = [], []
    segs = 96
    for k in range(segs):
        a = 2 * math.pi * k / segs
        V += [(270 * math.cos(a), 270 * math.sin(a), -0.6), (30000 * math.cos(a), 30000 * math.sin(a), -0.6)]
    for k in range(segs):
        a, b_ = 2 * k, 2 * ((k + 1) % segs)
        F.append((a, b_, b_ + 1, a + 1))
    far = obj_from("farsea", V, F, [m_w])
    D["far"] = far

    # wake: a strip behind the boat, shrink-wrapped onto the waves
    m_wk, nbk, _ = mat("wake")
    nbk.N.remove(nbk.N["Principled BSDF"])
    tck = nbk.node("ShaderNodeTexCoord")
    sk = nbk.sep(tck.outputs["Object"])
    nzk = nbk.noise(tck.outputs["Object"], 2.2, 5)
    edge = nbk.math("SUBTRACT", 1.0, nbk.math("ABSOLUTE", nbk.math("DIVIDE", sk[1], nbk.math("ADD", 0.5, nbk.math("MULTIPLY", sk[0], -0.09)))), clamp=True)
    fade = nbk.math("ADD", 1.0, nbk.math("DIVIDE", sk[0], 26.0), clamp=True)
    wk = nbk.math("MULTIPLY", nbk.math("MULTIPLY", nbk.math("MULTIPLY", nbk.math("SUBTRACT", nzk[0], 0.38), 3.5, clamp=True), edge), fade)
    wakev = nbk.val(1.0)
    D["wake_v"] = wakev.outputs[0]
    wk = nbk.math("MULTIPLY", wk, wakev.outputs[0])
    dk = nbk.node("ShaderNodeBsdfDiffuse")
    dk.inputs["Color"].default_value = (0.9, 0.93, 0.95, 1)
    tk = nbk.node("ShaderNodeBsdfTransparent")
    mk = nbk.node("ShaderNodeMixShader")
    nbk.L.new(wk, mk.inputs[0])
    nbk.L.new(tk.outputs[0], mk.inputs[1])
    nbk.L.new(dk.outputs[0], mk.inputs[2])
    nbk.L.new(mk.outputs[0], nbk.N["Material Output"].inputs["Surface"])
    V, F = [], []
    for i in range(41):
        x = 0.5 - 26 * i / 40
        w = 0.5 + 0.09 * (-x)
        for j in range(5):
            V.append((x, -w + 2 * w * j / 4, 0))
    for i in range(40):
        for j in range(4):
            a = i * 5 + j
            F.append((a, a + 1, a + 6, a + 5))
    wake = obj_from("wake", V, F, [m_wk])
    sw = wake.modifiers.new("sw", "SHRINKWRAP")
    sw.target = ocean
    sw.wrap_method = "PROJECT"
    sw.use_project_z = True
    sw.use_negative_direction = True
    sw.use_positive_direction = True
    sw.offset = 0.04
    wake.location = (0, 0, 3)
    D["wake"] = wake

    for m_ in D["fogmats"]:
        fogify(m_)
    for m_ in bpy.data.materials:                     # glowing bits: visible, but not sampled as lights (cheap)
        if m_.name.startswith(("glyph", "ring", "towerglow", "knot", "eyeball")):
            m_.cycles.emission_sampling = "NONE"
    return D


_LAST = {}


def _set(key, obj, attr, val, tol=1e-5):
    """Assign only when the value changed: every assignment tags Blender data for re-sync (with persistent data,
    untouched objects/materials are not re-synced, which removes most of the per-frame overhead)."""
    v = tuple(val) if isinstance(val, (tuple, list)) else (val,)
    old = _LAST.get(key)
    if old is not None and len(old) == len(v) and all(abs(x - y) <= tol for x, y in zip(old, v)):
        return
    _LAST[key] = v
    setattr(obj, attr, val)


def update(D, st):
    """st: dict from story.world_state(t) + 'cam' (camera location) for the ocean snap; st['ocean_live'] False
    freezes the waves (shots where the sea is not visible)."""
    t = st["t"]
    q = st.get("ocean_q", "near")                     # "wide": big coarse patch, "near": finer, "off": hidden
    om = D["ocean_mod"]
    _set("ohide", D["ocean"], "hide_render", q == "off")
    res, rep = (7, 14) if q == "wide" else (8, 8)
    _set("ores", om, "resolution", res)
    _set("orep", om, "repeat_x", rep)
    _set("orep2", om, "repeat_y", rep)
    if q != "off":
        _set("otime", om, "time", t * 0.9 + 10.0)
    half = rep * OCEAN_TILE / 2
    cx, cy = st["cam"][0], st["cam"][1]
    tx, ty = st.get("ocean_at", (cx, cy))
    ox, oy = round(tx / OCEAN_TILE) * OCEAN_TILE, round(ty / OCEAN_TILE) * OCEAN_TILE
    _set("oloc", D["ocean"], "location", (ox - half, oy - half, 0))   # the grid grows toward +X/+Y
    _set("floc", D["far"], "location", (ox, oy, 0))
    fs = (half - 12) / 270.0                           # far ring's inner edge just inside the patch
    _set("fscl", D["far"], "scale", (fs, fs, 1))
    f = D["fog"]
    _set("fL", f["L"], "default_value", st["fog_L"])
    _set("fH", f["H"], "default_value", st["fog_H"])
    _set("fM", f["M"], "default_value", st["fog_M"])
    _set("fC", f["C"], "default_value", (*st["fog_C"], 1))
    _set("isl", D["isl"], "location", (0, 0, st["lift"]))
    for i, ((root, tr, yaw0), (yaw, lean)) in enumerate(zip(D["watchers"], st["watch"])):
        _set("w%d" % i, root, "rotation_euler", (math.radians(lean[0]), math.radians(lean[1]), math.radians(yaw)))
    _set("knot", D["eyes"], "default_value", st["knot"], 1e-3)
    for i, (v, g) in enumerate(zip(D["glyph"], st["glyphs"])):
        _set("g%d" % i, v, "default_value", g, 1e-3)
    _set("ring", D["ring_v"], "default_value", st["ring"], 1e-3)
    _set("ringc", D["ring_c"], "default_value", (*st["ring_col"], 1), 1e-3)
    _set("tower", D["tower"], "location", (TOWER_C[0] + st["shake"] * math.sin(t * 61), TOWER_C[1],
                                           PLAZA_Z - 16.0 + st["tower"]))
    _set("towv", D["tower_v"], "default_value", st["tower_glow"], 1e-3)
    k = st["rubble"]
    for i, (o, a, (x, y)) in enumerate(D["rubble"]):
        _set("rl%d" % i, o, "location", (x + math.cos(a) * 0.9 * k, y + math.sin(a) * 0.9 * k,
                                         PLAZA_Z - 0.35 + 0.3 * k + 0.06 * st["shake"] * math.sin(t * 50 + a * 7)))
        _set("rr%d" % i, o, "rotation_euler", (0.5 * k * math.sin(a * 3), 0.4 * k * math.cos(a * 2), a))
    _set("swirl", D["swirl"], "default_value", st["swirl"], 1e-3)
    if st["swirl"] > 0:
        _set("swt", D["swirl_t"], "default_value", t * 2.2)
    _set("churn", D["churn"], "default_value", st["churn"], 1e-3)
    _set("hfoam", D["head_foam"], "default_value", st["head_foam"], 1e-3)
    _set("head", D["head"], "location", st["head"])
    _set("headr", D["head"], "rotation_euler", (0, math.radians(-st["head_pitch"]), HEAD_YAW))
    _set("eyeg", D["eye_glow"], "default_value", st["eye_glow"], 1e-3)
    for i, (piv, sgn) in enumerate(D["lids"]):
        _set("lid%d" % i, piv, "rotation_euler", (-sgn * math.radians(st["lid"]), 0, 0))
    lift = st["lift"]
    _set("strv", D["stream_v"], "default_value", min(1.0, lift / 2.0), 1e-3)
    if lift > 0:
        _set("stro", D["stream_off"], "default_value", (0, 0, t * 1.6))
    bx, by, bz, yaw, pitch, roll = st["boat"]
    _set("boat", D["boat"], "location", (bx, by, bz))
    _set("boatr", D["boat"], "rotation_euler", (math.radians(roll), math.radians(pitch), math.radians(yaw)))
    _set("wake", D["wake"], "location", (bx, by, 3))
    _set("waker", D["wake"], "rotation_euler", (0, 0, math.radians(yaw)))
    _set("wakev", D["wake_v"], "default_value", st["wake"])
    _set("wakeh", D["wake"], "hide_render", st["wake"] <= 0 or bool(os.environ.get("TB_NOWAKE")))
    _set("wakem", D["wake"].modifiers["sw"], "show_render", st["wake"] > 0)
    _set("wakem2", D["wake"].modifiers["sw"], "show_viewport", st["wake"] > 0)
    _set("sky", D["world"].inputs["Strength"], "default_value", st["sky"], 1e-3)
    _set("disc", D["skytex"], "sun_disc", bool(st.get("disc", True)))   # no glaring sun glint at dusk
    _set("sun", D["sun_l"], "energy", st["sun"], 1e-3)


def lights(scene, D, el=13.0, az=-25.0):
    import bpy
    from mathutils import Vector
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(2.0)
    sky.sun_elevation = math.radians(el)
    sky.sun_rotation = math.radians(az)
    sky.altitude = 50
    sky.air_density = 1.0
    sky.aerosol_density = 0.7
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.3
    D["world"] = bg
    D["skytex"] = sky
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.6
    sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.82, 0.62)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    e, a = math.radians(el), math.radians(az)
    d = Vector((-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), -math.sin(e)))
    so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    D["sun"], D["sun_l"] = so, sun
