"""TaleBros "The Ocean That Disappeared": the 3D world (bay, beach town, exposed seabed, hill, tsunami).

Layout (metres, z up, normal sea level z=0). The coastline runs along X at y~0; land is north (+Y), the sea south
(-Y). Beach (sand, huts, umbrellas, lifeguard tower, a pier at x=PIER_X) from y=0 to ~32, then a grassy HILL rising
to a plateau (~19-21 m) with a wooden LOOKOUT at its south edge; a dirt PATH climbs diagonally from the beach to the
lookout past a TSUNAMI EVACUATION ROUTE sign. South of the shore the seabed slopes gently (~-7 m at y=-95, deeper
beyond): when the sea drops to SEA_LOW it is exposed (wet sand ripples, rocks, seaweed, starfish, tide pools,
flopping fish, stranded boats, the pier's piles). The TSUNAMI is a per-frame mesh (crest profile swept along X,
foam/glow attributes) whose back plateau becomes the flood.
Pure-python geometry (height, path) is shared with story.py; build() needs bpy.
"""
import math, os, random

SEA_LOW = -7.0
PIER_X = 26.0
PATH_A, PATH_B = (-12.0, 30.0), (9.5, 56.0)     # dirt path: beach end -> lookout
LOOKOUT = (14.5, 58.0)
LK_Z = 20.4
SIGN = (-15.2, 31.5)
HUTS = [(-44, 21, 0.10), (-33, 23, -0.05), (-22, 20, 0.08), (8, 22, -0.12), (19, 20.5, 0.05), (36, 23, 0.0), (48, 21, -0.08)]
BOATS = [(-17.0, -27.0, 25.0, "#2f7fb5"), (9.0, -44.0, 160.0, "#d8432c"), (-31.0, -63.0, 80.0, "#e9e2d0"),
         (38.0, -52.0, -35.0, "#2e8b57"), (-4.0, -78.0, 120.0, "#f2b134")]
POOL = (-2.6, -11.2)
FISH = [(-1.6, -12.4), (1.5, -14.0), (4.0, -17.5), (-2.5, -19.0), (6.5, -22.0), (-5.0, -12.5), (2.0, -27.0), (-8.0, -24.0), (9.5, -15.5)]
OCEAN_TILE = 40.0
WAVE_BASE = -7.6
WAVE_HB = 0.45            # flood plateau height as a fraction of the wave height


def sm(a, b, v):
    u = max(0.0, min(1.0, (v - a) / (b - a)))
    return u * u * (3 - 2 * u)


def path_x(y):
    (x0, y0), (x1, y1) = PATH_A, PATH_B
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def path_mask(x, y):
    if y < PATH_A[1] - 3 or y > PATH_B[1] + 2:
        return 0.0
    return 1.0 - sm(1.6, 2.6, abs(x - path_x(y)) * 0.81)   # 0.81 ~ cos of the path angle


def seabed(x, y):
    z = -8.5 * (1 - math.exp(y / 55.0)) - 14.0 * sm(-150, -280, y)
    z += (0.35 * math.sin(x * 0.07 + 1.3) * math.sin(y * 0.09) + 0.2 * math.sin(x * 0.19 + y * 0.13)) * sm(-2, -12, y)
    return z


def height(x, y):
    if y < 0:
        return seabed(x, y)
    beach = 0.055 * min(y, 30.0) + 0.02 * max(0.0, y - 30.0)
    yy = y + 5.0 * math.sin(x * 0.035 + 0.6) + 2.5 * math.sin(x * 0.09)
    uh = max(0.0, min(1.0, (yy - 33.0) / 30.0))
    hill = 19.0 * (sm(0.0, 0.25, uh) * uh ** 1.5 / max(1e-6, 1.0) ) + 1.6 * sm(64, 110, yy)
    bumps = (0.8 * math.sin(x * 0.11 + 1) * math.sin(y * 0.13 + 2) + 0.4 * math.sin(x * 0.31 + y * 0.23)) * sm(36, 60, yy)
    h = beach + hill + bumps
    pm = path_mask(x, y)                                   # the path is cut as a smooth ramp
    if pm > 0:
        u = (y - PATH_A[1]) / (PATH_B[1] - PATH_A[1])
        pz = 1.65 + (LK_Z - 0.1 - 1.65) * sm(-0.05, 1.0, u) if u > 0 else beach
        h = h + (pz - h) * pm
    lm = 1.0 - sm(3.5, 5.5, math.hypot(x - LOOKOUT[0], y - LOOKOUT[1]))    # flat pad for the lookout
    return h + (LK_Z - h) * lm


def wave_profile():
    """(u, h) in wave-height units: from the far back plateau over the crest, round the curling lip and down the
    face to the front foot (u=0, h=0). u > 0 is toward the land."""
    back = [(-40.0, WAVE_HB), (-14.0, WAVE_HB), (-6.0, 0.5), (-2.4, 0.62), (-1.1, 0.8), (-0.6, 0.94)]
    crest = [(-0.36, 1.02), (-0.2, 1.06), (-0.02, 1.03), (0.1, 0.96), (0.15, 0.87), (0.1, 0.8), (0.0, 0.79),
             (-0.12, 0.8), (-0.2, 0.74), (-0.25, 0.62), (-0.24, 0.46), (-0.19, 0.3), (-0.11, 0.14), (-0.04, 0.05), (0.0, 0.0)]
    return back + crest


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

    # ---------------------------------------------------------- materials
    def wetsand_mat(name):
        m, nb, b = mat(name, rough=0.85)
        tc = nb.node("ShaderNodeTexCoord")
        xyz = nb.sep(tc.outputs["Object"])
        nz = nb.noise(tc.outputs["Object"], 0.25, 5)
        nz2 = nb.noise(tc.outputs["Object"], 3.0, 4)
        nz3 = nb.noise(tc.outputs["Object"], 0.06, 3)
        dry_c = nb.ramp(nz2[0], [(0.3, (0.80, 0.68, 0.48)), (0.7, (0.92, 0.82, 0.62))])
        wet_c = nb.ramp(nz2[0], [(0.3, (0.15, 0.12, 0.085)), (0.7, (0.23, 0.18, 0.12))])
        deep_c = nb.ramp(nz[0], [(0.3, (0.13, 0.14, 0.11)), (0.7, (0.22, 0.21, 0.16))])
        weed_c = (0.13, 0.17, 0.07)
        grass_c = nb.ramp(nz[0], [(0.3, (0.14, 0.26, 0.06)), (0.7, (0.27, 0.40, 0.11))])
        dirt_c = nb.ramp(nz2[0], [(0.3, (0.36, 0.25, 0.14)), (0.7, (0.48, 0.35, 0.2))])
        attr = nb.node("ShaderNodeAttribute", attribute_name="mask")
        am = nb.sep(attr.outputs["Vector"])
        k_wet = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("SUBTRACT", xyz[2], 0.15), 3.0), clamp=True)
        k_deep = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("ADD", xyz[2], 1.2), 0.45), clamp=True)
        k_grass = nb.math("MULTIPLY", nb.math("SUBTRACT", xyz[2], 2.3), 1.2, clamp=True)
        c = nb.mix(k_wet, dry_c, wet_c)
        c = nb.mix(k_deep, c, deep_c)
        k_weed = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("SUBTRACT", nz3[0], 0.5), 6.0, clamp=True), k_deep)
        c = nb.mix(k_weed, c, weed_c)
        c = nb.mix(k_grass, c, grass_c)
        c = nb.mix(am[0], c, dirt_c)
        geo = nb.node("ShaderNodeNewGeometry")
        ns = nb.sep(geo.outputs["Normal"])
        k_rock = nb.math("MULTIPLY", nb.math("SUBTRACT", 0.8, ns[2]), 5.0, clamp=True)
        c = nb.mix(k_rock, c, (0.32, 0.30, 0.27))
        nb.L.new(c, b.inputs["Base Color"])
        nb.L.new(nb.math("SUBTRACT", 0.9, nb.math("MULTIPLY", k_wet, 0.5)), b.inputs["Roughness"])
        # sand ripples (wave bands across the shore) + fine grain
        wv = nb.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y")
        wv.inputs["Scale"].default_value = 1.1
        wv.inputs["Distortion"].default_value = 6.0
        wv.inputs["Detail Scale"].default_value = 0.6
        nb.L.new(tc.outputs["Object"], wv.inputs["Vector"])
        rip = nb.math("MULTIPLY", wv.outputs["Fac"], k_wet)
        bh = nb.math("ADD", nb.math("MULTIPLY", rip, 0.7), nb.math("MULTIPLY", nz2[0], 0.3))
        bp = nb.node("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.4
        bp.inputs["Distance"].default_value = 0.05
        nb.L.new(bh, bp.inputs["Height"])
        nb.L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    m_terr = wetsand_mat("terrain")

    bark = noisy("bark", (0.24, 0.17, 0.11), (0.38, 0.29, 0.19), 9, 0.85, 0.6)
    palmbark = noisy("palmbark", (0.36, 0.29, 0.2), (0.5, 0.42, 0.3), 14, 0.85, 0.5)
    frond = noisy("frond", (0.10, 0.30, 0.06), (0.25, 0.45, 0.10), 3, 0.55, 0.0, rand_tint=0.6)
    leaf = noisy("leaf", (0.06, 0.20, 0.04), (0.17, 0.36, 0.07), 2.2, 0.6, 0.4, rand_tint=0.5)
    leaf2 = noisy("leaf2", (0.12, 0.26, 0.05), (0.28, 0.40, 0.09), 2.6, 0.6, 0.4, rand_tint=0.5)
    rock = noisy("rock", (0.16, 0.15, 0.14), (0.32, 0.31, 0.28), 1.2, 0.8, 0.8)
    barn = noisy("barnrock", (0.22, 0.22, 0.2), (0.5, 0.48, 0.42), 6.0, 0.8, 0.9, lo=0.45, hi=0.62)
    wood = noisy("wood", (0.42, 0.28, 0.15), (0.56, 0.4, 0.24), 4, 0.7, 0.3)
    pilewood = noisy("pilewood", (0.18, 0.15, 0.11), (0.3, 0.26, 0.19), 5, 0.8, 0.5)
    weed = noisy("seaweed", (0.08, 0.12, 0.04), (0.2, 0.22, 0.07), 4, 0.35, 0.2)
    m_star, _, _ = mat("starfish", (0.85, 0.35, 0.12), 0.6)
    m_fish, nbf, bf = mat("fish", (0.55, 0.62, 0.68), 0.25)
    bf.inputs["Metallic"].default_value = 0.6
    m_puddle, _, bpd = mat("puddle", (0.08, 0.1, 0.11), 0.06)
    white = noisy("paintwhite", (0.86, 0.85, 0.8), (0.95, 0.94, 0.9), 6, 0.6, 0.1)
    redp = noisy("paintred", (0.7, 0.14, 0.1), (0.82, 0.22, 0.14), 6, 0.55, 0.1)
    roof = noisy("roof", (0.45, 0.2, 0.12), (0.6, 0.3, 0.17), 3, 0.7, 0.3)

    # ---------------------------------------------------------- terrain
    nx, ny = 257, 345
    xs = np.linspace(-160, 160, nx)
    ys = np.linspace(-280, 150, ny)
    verts, mvals = [], []
    for y in ys:
        for x in xs:
            verts.append((float(x), float(y), height(x, y)))
            mvals.append(path_mask(x, y))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    terr = obj_from("terrain", verts, faces, [m_terr], smooth=True)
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

    def inst(me, name, x, y, s, yaw, tilt=(0, 0), dz=-0.1):
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.location = (x, y, height(x, y) + dz)
        o.rotation_euler = (tilt[0], tilt[1], yaw)
        o.scale = (s, s, s)
        return o

    def free(x, y, clear=3.0):
        if path_mask(x, y) > 0 or abs(x - path_x(y)) < clear and PATH_A[1] - 4 < y < PATH_B[1] + 3:
            return False
        if math.hypot(x - LOOKOUT[0], y - LOOKOUT[1]) < 12:
            return False
        if 37 < y < 64 and abs(x - LOOKOUT[0]) < 0.7 * (64 - y) + 9 and clear > 3.0:
            return False
        if math.hypot(x - SIGN[0], y - SIGN[1]) < 3:
            return False
        for hx, hy, _ in HUTS:
            if abs(x - hx) < 4.5 and abs(y - hy) < 4.5:
                return False
        return True

    # palms along the back of the beach, trees + bushes on the hill
    for k in range(140):
        x, y = rnd.uniform(-150, 150), rnd.uniform(25, 40)
        if free(x, y, 3.5):
            inst(rnd.choice(palms), "palm", x, y, rnd.uniform(0.8, 1.15), rnd.uniform(-0.6, 0.6) - math.pi / 2,
                 (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08)))
    cnt = {"tree": 0, "bush": 0, "fern": 0}
    tries = 0
    while tries < 30000 and (cnt["tree"] < 260 or cnt["bush"] < 700 or cnt["fern"] < 900):
        tries += 1
        x, y = rnd.uniform(-155, 155), rnd.uniform(38, 148)
        if not free(x, y, 3.2):
            continue
        r = rnd.random()
        if r < 0.55 and not free(x, y, 3.3):
            continue
        if r < 0.22 and cnt["tree"] < 260:
            inst(rnd.choice(canopy + palms[:1]), "tree", x, y, rnd.uniform(0.8, 1.3), rnd.uniform(0, 6.28))
            cnt["tree"] += 1
        elif r < 0.55 and cnt["bush"] < 700:
            sc = rnd.uniform(0.7, 1.8)
            o = inst(rnd.choice(bushes), "bush", x, y, sc, rnd.uniform(0, 6.28))
            o.scale = (sc * rnd.uniform(1, 1.5), sc, sc * 0.7)
            cnt["bush"] += 1
        elif cnt["fern"] < 900:
            inst(rnd.choice(fern_me), "fern", x, y, rnd.uniform(0.8, 1.7), rnd.uniform(0, 6.28))
            cnt["fern"] += 1
    for k in range(160):                              # ferns + bushes lining the path
        y = rnd.uniform(PATH_A[1] + 2, PATH_B[1] - 1)
        side = rnd.choice((-1, 1))
        x = path_x(y) + side * rnd.uniform(2.6, 4.2)
        if math.hypot(x - SIGN[0], y - SIGN[1]) > 2.5:
            inst(rnd.choice(fern_me), "pfern", x, y, rnd.uniform(0.7, 1.3), rnd.uniform(0, 6.28))
        if k % 4 == 0 and math.hypot(path_x(y) - LOOKOUT[0], y - LOOKOUT[1]) > 13:
            x2 = path_x(y) + side * rnd.uniform(4.5, 7.0)
            inst(rnd.choice(bushes), "pbush", x2, y, rnd.uniform(0.8, 1.4), rnd.uniform(0, 6.28))

    # ---------------------------------------------------------- beach town
    hut_cols = [noisy("hut%d" % i, c1, c2, 5, 0.7, 0.15) for i, (c1, c2) in enumerate((
        ((0.55, 0.75, 0.82), (0.65, 0.84, 0.9)), ((0.9, 0.78, 0.5), (0.96, 0.86, 0.6)), ((0.86, 0.5, 0.45), (0.93, 0.6, 0.55)),
        ((0.6, 0.8, 0.6), (0.7, 0.88, 0.7)), ((0.92, 0.9, 0.84), (0.98, 0.97, 0.92))))]
    for i, (hx, hy, yaw) in enumerate(HUTS):
        g = height(hx, hy)
        root = empty("hut%d" % i, (hx, hy, g))
        root.rotation_euler = (0, 0, yaw)
        prim("cube", "hutbody", (0, 0, 1.25), hut_cols[i % 5], root, size=1, scale=(3.6, 3.0, 2.5), smooth=False)
        V = [(-2.0, -1.8, 2.5), (2.0, -1.8, 2.5), (2.0, 1.8, 2.5), (-2.0, 1.8, 2.5), (-2.0, 0, 3.7), (2.0, 0, 3.7)]
        F = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)]
        r_ = obj_from("hutroof", V, F, [roof], parent=root)
        r_.modifiers.new("s", "SOLIDIFY").thickness = 0.12
        prim("cube", "hutdoor", (0.6, -1.52, 0.95), pilewood, root, size=1, scale=(0.8, 0.06, 1.7), smooth=False)
        prim("cube", "hutwin", (-0.9, -1.52, 1.5), m_puddle, root, size=1, scale=(0.7, 0.05, 0.6), smooth=False)
        prim("cube", "hutdeck", (0, -2.2, 0.15), wood, root, size=1, scale=(3.8, 1.4, 0.12), smooth=False)
    # lifeguard tower
    LG = empty("lifeguard", (6.0, 9.5, height(6.0, 9.5)))
    for sx in (-0.9, 0.9):
        for sy in (-0.9, 0.9):
            prim("cylinder", "lgleg", (sx, sy, 1.4), white, LG, vertices=8, radius=0.08, depth=2.8)
    prim("cube", "lgcab", (0, 0, 3.4), redp, LG, size=1, scale=(2.2, 2.2, 1.3), smooth=False)
    prim("cube", "lgroof", (0, 0, 4.2), white, LG, size=1, scale=(2.6, 2.6, 0.15), smooth=False)
    prim("cube", "lgramp", (0, -2.0, 1.4), wood, LG, size=1, scale=(0.7, 3.2, 0.08), rot=(0.75, 0, 0), smooth=False)
    # umbrellas + towels
    ucols = [noisy("umb%d" % i, c, tuple(min(1, v * 1.15) for v in c), 8, 0.6, 0.0) for i, c in enumerate((
        (0.85, 0.2, 0.15), (0.15, 0.45, 0.8), (0.95, 0.75, 0.1), (0.2, 0.65, 0.4)))]
    for k in range(11):
        x, y = rnd.uniform(-40, 42), rnd.uniform(4, 14)
        if abs(x - 6) < 3 or abs(x - PIER_X) < 4:
            continue
        g = height(x, y)
        prim("cylinder", "upole", (x, y, g + 1.1), white, None, vertices=8, radius=0.04, depth=2.3, rot=(rnd.uniform(-0.12, 0.12), 0, 0))
        prim("cone", "ucanopy", (x, y, g + 2.2), ucols[k % 4], None, vertices=10, radius1=1.4, radius2=0.05, depth=0.55, smooth=False)
        prim("cube", "towel", (x + 1.2, y - 0.4, g + 0.02), ucols[(k + 1) % 4], None, size=1,
             scale=(0.9, 1.8, 0.02), rot=(0, 0, rnd.uniform(-0.5, 0.5)), smooth=False)
    # pier: deck on piles, out to y=-80 (the piles stand fully exposed once the sea is gone)
    deck_z = 1.9
    prim("cube", "pierdeck", (PIER_X, -37.0, deck_z), wood, None, size=1, scale=(2.6, 86.0, 0.16), smooth=False)
    for k in range(23):
        y = 5.0 - k * 4.0
        for sx in (-1.15, 1.15):
            x = PIER_X + sx
            gz = height(x, y)
            h = deck_z - gz + 0.2
            o = prim("cylinder", "pile", (x, y, gz + h / 2 - 0.3), pilewood, None, vertices=10, radius=0.16, depth=h + 0.6)
        if k % 2 == 0:
            for sx in (-1.25, 1.25):
                prim("cylinder", "rail", (PIER_X + sx, y, deck_z + 0.5), pilewood, None, vertices=6, radius=0.05, depth=0.9)
    prim("cube", "railbar1", (PIER_X - 1.25, -37.0, deck_z + 0.95), pilewood, None, size=1, scale=(0.08, 86, 0.08), smooth=False)
    prim("cube", "railbar2", (PIER_X + 1.25, -37.0, deck_z + 0.95), pilewood, None, size=1, scale=(0.08, 86, 0.08), smooth=False)

    # evacuation route sign at the foot of the path (texture drawn here with PIL)
    from PIL import Image, ImageDraw, ImageFont
    tex_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "output", "tb12_tex")
    os.makedirs(tex_dir, exist_ok=True)
    W_, H_ = 512, 640
    im = Image.new("RGB", (W_, H_), (24, 78, 160))
    dr = ImageDraw.Draw(im)
    dr.rectangle([10, 10, W_ - 11, H_ - 11], outline=(255, 255, 255), width=12)
    fdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts")
    fonts = sorted(f for f in os.listdir(fdir) if f.lower().endswith((".ttf", ".otf")))
    fnt = ImageFont.truetype(os.path.join(fdir, fonts[0]), 64)
    # wave icon + running figure + arrow
    dr.pieslice([60, 70, 300, 310], 180, 330, fill=(255, 255, 255))
    dr.pieslice([110, 120, 250, 260], 180, 360, fill=(24, 78, 160))
    dr.polygon([(330, 300), (430, 120), (455, 140), (370, 300)], fill=(255, 255, 255))
    dr.ellipse([400, 80, 450, 130], fill=(255, 255, 255))
    for i, line in enumerate(("TSUNAMI", "EVACUATION", "ROUTE")):
        w = dr.textlength(line, font=fnt)
        dr.text(((W_ - w) / 2, 330 + i * 72), line, font=fnt, fill=(255, 255, 255))
    dr.polygon([(256, 560 - 2), (196, 600), (226, 600), (226, 625), (286, 625), (286, 600), (316, 600)], fill=(255, 255, 255))
    sign_png = os.path.join(tex_dir, "evac_sign.png")
    im.save(sign_png)
    m_sign, nbs, bs_ = mat("sign", rough=0.5)
    tx = nbs.node("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(sign_png)
    nbs.L.new(tx.outputs["Color"], bs_.inputs["Base Color"])
    sg = empty("sign", (SIGN[0], SIGN[1], height(*SIGN)))
    sg.rotation_euler = (0, 0, math.radians(-20))
    prim("cylinder", "signpost", (0, 0.02, 1.2), white, sg, vertices=8, radius=0.06, depth=2.4)
    me = bpy.data.meshes.new("signplate")
    me.from_pydata([(-0.6, -0.05, 1.5), (0.6, -0.05, 1.5), (0.6, -0.05, 3.0), (-0.6, -0.05, 3.0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        me.uv_layers[0].data[li.index].uv = uv
    me.materials.append(m_sign)
    so = bpy.data.objects.new("signplate", me)
    coll.objects.link(so)
    so.parent = sg
    prim("cube", "signback", (0, 0.0, 2.25), white, sg, size=1, scale=(1.24, 0.06, 1.54), smooth=False)

    # lookout: deck + railing on the south edge of the plateau
    LK = empty("lookout", (LOOKOUT[0], LOOKOUT[1], LK_Z))
    prim("cube", "lkdeck", (0, 0, 0.12), wood, LK, size=1, scale=(8.0, 5.0, 0.24), smooth=False)
    for k in range(9):
        x = -3.9 + k * 0.975
        prim("cylinder", "lkpost", (x, -2.45, 0.7), wood, LK, vertices=8, radius=0.07, depth=1.2)
    for sx in (-3.95, 3.95):
        for k in range(5):
            prim("cylinder", "lkpost", (sx, -2.45 + k * 1.2, 0.7), wood, LK, vertices=8, radius=0.07, depth=1.2)
    prim("cube", "lkrail", (0, -2.45, 1.28), wood, LK, size=1, scale=(8.1, 0.12, 0.1), smooth=False)
    prim("cube", "lkrailw", (-3.95, 0, 1.28), wood, LK, size=1, scale=(0.12, 5.0, 0.1), smooth=False)
    prim("cube", "lkraile", (3.95, 0, 1.28), wood, LK, size=1, scale=(0.12, 5.0, 0.1), smooth=False)

    # ---------------------------------------------------------- seabed life
    for k in range(70):                               # rocks (barnacled below the old waterline)
        x, y = rnd.uniform(-90, 90), rnd.uniform(-110, -6)
        if abs(x - PIER_X) < 4 or abs(x) < 7 and y > -32:
            continue
        sc = rnd.uniform(0.4, 1.8)
        o = prim("ico_sphere", "srock", (x, y, height(x, y) - 0.15 * sc), barn if rnd.random() < 0.7 else rock, None,
                 subdivisions=2, radius=1, scale=(sc * rnd.uniform(0.8, 1.6), sc * rnd.uniform(0.7, 1.3), sc * rnd.uniform(0.35, 0.8)))
        displace_mesh(o, 0.18, 3, k)
    # seaweed: limp ribbons lying on the sand
    for k in range(150):
        x, y = rnd.uniform(-70, 70), rnd.uniform(-90, -4)
        a = rnd.uniform(0, 6.28)
        V, F = [], []
        L = rnd.uniform(0.6, 1.6)
        for j in range(9):
            v = j / 8
            px = v * L
            py = 0.18 * math.sin(v * 7 + k)
            for sd in (-1, 1):
                V.append((px, py + sd * 0.07 * (1 - 0.6 * v), 0.03 + 0.05 * math.sin(v * 3.1)))
        for j in range(8):
            F.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        o = obj_from("weed", V, F, [weed], smooth=True)
        o.location = (x, y, height(x, y) + 0.02)
        o.rotation_euler = (0, 0, a)
    # starfish
    V, F = [(0, 0, 0.06)], []
    for i in range(10):
        a = math.pi * i / 5
        r = 0.32 if i % 2 == 0 else 0.11
        V.append((r * math.cos(a), r * math.sin(a), 0.02))
    for i in range(10):
        F.append((0, 1 + i, 1 + (i + 1) % 10))
    star_me = bpy.data.meshes.new("star")
    star_me.from_pydata(V, [], F)
    star_me.materials.append(m_star)
    for k in range(40):
        x, y = rnd.uniform(-30, 40), rnd.uniform(-45, -4)
        o = bpy.data.objects.new("star", star_me)
        coll.objects.link(o)
        o.location = (x, y, height(x, y) + 0.01)
        o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        s_ = rnd.uniform(0.7, 1.4)
        o.scale = (s_, s_, s_)
    # tide pools: flat mirror discs in hollows
    for k in range(30):
        x, y = rnd.uniform(-45, 50), rnd.uniform(-70, -6)
        if abs(x - PIER_X) < 3 or math.hypot(x - POOL[0], y - POOL[1]) < 6 or abs(x) < 6 and y > -30:
            continue
        sc = rnd.uniform(0.5, 1.6)
        o = prim("circle", "pool", (x, y, height(x, y) + 0.05), m_puddle, None, vertices=20, radius=1, fill_type="NGON",
                 scale=(sc * rnd.uniform(1, 1.8), sc, 1), rot=(0, 0, rnd.uniform(0, 6.28)), smooth=False)
    o = prim("circle", "pool0", (POOL[0], POOL[1], height(*POOL) + 0.06), m_puddle, None, vertices=24, radius=1, fill_type="NGON",
             scale=(1.7, 1.1, 1), rot=(0, 0, 0.4), smooth=False)
    for k in range(7):                                # pebbles round Theo's tide pool
        a = k * 0.9
        x, y = POOL[0] + 1.9 * math.cos(a), POOL[1] + 1.3 * math.sin(a)
        o = prim("ico_sphere", "peb", (x, y, height(x, y)), barn, None, subdivisions=1, radius=1,
                 scale=(rnd.uniform(0.15, 0.35), rnd.uniform(0.15, 0.3), rnd.uniform(0.1, 0.2)))
    # fish (flop in update)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1)
    fo = bpy.context.active_object
    for v in fo.data.vertices:
        x, y, z = v.co
        v.co = (x * 0.24, y * 0.06, z * 0.09)
    fish_me = fo.data
    bm2 = bmesh.new()
    bm2.from_mesh(fish_me)
    t0 = bm2.verts.new((-0.2, 0, 0))
    t1 = bm2.verts.new((-0.38, 0, 0.1))
    t2 = bm2.verts.new((-0.38, 0, -0.1))
    bm2.faces.new((t0, t1, t2))
    bm2.to_mesh(fish_me)
    bm2.free()
    fish_me.materials.append(m_fish)
    bpy.data.objects.remove(fo)
    D["fish"] = []
    for k, (x, y) in enumerate(FISH):
        o = bpy.data.objects.new("fish", fish_me)
        coll.objects.link(o)
        o.location = (x, y, height(x, y) + 0.08)
        o.rotation_euler = (math.pi / 2, 0, rnd.uniform(0, 6.28))
        D["fish"].append((o, (x, y, height(x, y)), rnd.uniform(0, 6.28), o.rotation_euler[2]))

    # ---------------------------------------------------------- stranded boats
    nu, nv = 26, 14
    HV, HF = [], []
    for i in range(nu + 1):
        u = i / nu
        x = -2.1 + 4.3 * u
        w = 0.82 * math.sin(math.pi * (0.2 + 0.8 * u)) ** 0.6 + (0.1 if u < 0.05 else 0)
        dep = 0.55 - 0.15 * u
        zt = 0.28 * u ** 3
        for j in range(nv + 1):
            ph = -math.pi / 2 + math.pi * j / nv
            HV.append((x, w * math.sin(ph), -dep * math.cos(ph) ** 0.8 + zt))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            HF.append((a, a + nv + 1, a + nv + 2, a + 1))
    m_mot, _, _ = mat("motor", (0.06, 0.06, 0.07), 0.35)

    def hexc(h):
        h = h.lstrip("#")
        return tuple((int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))
    D["boats"] = []
    for bi, (bx, by, yaw, col) in enumerate(BOATS):
        B = empty("boat%d" % bi)
        c1 = hexc(col)
        m_h, nbh, bhl = mat("hull%d" % bi, rough=0.55)
        tch = nbh.node("ShaderNodeTexCoord")
        shz = nbh.sep(tch.outputs["Object"])
        nzh = nbh.noise(tch.outputs["Object"], 3.0, 4)
        hc = nbh.mix(nbh.math("MULTIPLY", nzh[0], 0.3), c1, tuple(v * 0.6 for v in c1))
        hc = nbh.mix(nbh.math("GREATER_THAN", shz[2], -0.12), (0.12, 0.12, 0.13), hc)   # dark antifouling below
        nbh.L.new(hc, bhl.inputs["Base Color"])
        hull = obj_from("hull%d" % bi, HV, HF, [m_h], smooth=True, parent=B)
        hull.modifiers.new("sol", "SOLIDIFY").thickness = 0.05
        prim("cube", "fl", (-0.5, 0, -0.33), wood, B, size=1, scale=(2.2, 0.6, 0.04), smooth=False)
        for sx in (-0.75, 0.45):
            prim("cube", "seat", (sx, 0, -0.08), wood, B, size=1, scale=(0.32, 1.5, 0.05), smooth=False)
        prim("cube", "motor", (-2.35, 0, 0.22), m_mot, B, size=1, scale=(0.45, 0.36, 0.5), smooth=False)
        prim("cylinder", "shaft", (-2.4, 0, -0.35), m_mot, B, vertices=12, radius=0.06, depth=0.8)
        s_ = 1.0 + 0.25 * (bi % 3)
        B.scale = (s_, s_, s_)
        D["boats"].append((B, bx, by, yaw, s_))

    # ---------------------------------------------------------- ocean
    m_w, nbw, bw = mat("water", rough=0.05)
    bw.inputs["IOR"].default_value = 1.33
    gw = nbw.node("ShaderNodeNewGeometry")
    pw = nbw.sep(gw.outputs["Position"])
    shy = nbw.val(0.0)
    D["shore_y"] = shy.outputs[0]
    shallow = nbw.math("SUBTRACT", 1.0, nbw.math("DIVIDE", nbw.math("SUBTRACT", shy.outputs[0], pw[1]), 60.0), clamp=True)
    wc = nbw.mix(shallow, (0.006, 0.04, 0.065), (0.04, 0.33, 0.33))
    fa = nbw.node("ShaderNodeAttribute", attribute_name="foam")
    foam = nbw.math("MULTIPLY", nbw.math("SUBTRACT", fa.outputs["Fac"], 0.35), 1.8, clamp=True)
    nzw = nbw.noise(gw.outputs["Position"], 0.25, 4)
    surf = nbw.math("MULTIPLY", nbw.math("MULTIPLY", nbw.math("SUBTRACT", shallow, 0.93), 14.0, clamp=True),
                    nbw.math("GREATER_THAN", nzw[0], 0.45))
    foam = nbw.math("MAXIMUM", foam, surf)
    wc = nbw.mix(foam, wc, (0.86, 0.9, 0.92))
    nbw.L.new(wc, bw.inputs["Base Color"])
    nbw.L.new(nbw.math("ADD", 0.05, nbw.math("MULTIPLY", foam, 0.7)), bw.inputs["Roughness"])
    bpw = nbw.node("ShaderNodeBump")
    bpw.inputs["Strength"].default_value = 0.15
    nzb = nbw.noise(gw.outputs["Position"], 1.5, 3)
    nbw.L.new(nzb[0], bpw.inputs["Height"])
    nbw.L.new(bpw.outputs["Normal"], bw.inputs["Normal"])

    bpy.ops.mesh.primitive_plane_add(size=2)
    ocean = bpy.context.active_object
    ocean.name = "ocean"
    om = ocean.modifiers.new("ocean", "OCEAN")
    om.resolution = 8
    om.spatial_size = int(OCEAN_TILE)
    om.wave_scale = 0.7
    om.choppiness = 1.2
    om.wind_velocity = 9
    om.repeat_x = om.repeat_y = 10
    om.use_foam = True
    om.foam_layer_name = "foam"
    om.foam_coverage = 0.2
    ocean.data.materials.append(m_w)
    ocean.data.shade_smooth()
    D["ocean"], D["ocean_mod"] = ocean, om
    V, F = [], []
    segs = 96
    for k in range(segs):
        a = 2 * math.pi * k / segs
        V += [(270 * math.cos(a), 270 * math.sin(a), -0.5), (30000 * math.cos(a), 30000 * math.sin(a), -0.5)]
    for k in range(segs):
        a, b_ = 2 * k, 2 * ((k + 1) % segs)
        F.append((a, b_, b_ + 1, a + 1))
    far = obj_from("farsea", V, F, [m_w])
    D["far"] = far

    # ---------------------------------------------------------- the tsunami (per-frame mesh, see update)
    prof = wave_profile()
    NXW = 170
    wx = [-520 + 1040 * i / (NXW - 1) for i in range(NXW)]
    WV, WF = [], []
    for x in wx:
        for (u, h) in prof:
            WV.append((x, u, h))
    npf = len(prof)
    for i in range(NXW - 1):
        for j in range(npf - 1):
            a = i * npf + j
            WF.append((a, a + 1, a + npf + 1, a + npf))
    m_wv, nbv, bv = mat("wave", rough=0.12)
    bv.inputs["IOR"].default_value = 1.33
    tcv = nbv.node("ShaderNodeTexCoord")
    wmap = nbv.node("ShaderNodeMapping")
    wmap.inputs["Scale"].default_value = (0.9, 0.25, 0.16)
    nbv.L.new(tcv.outputs["Object"], wmap.inputs["Vector"])
    D["wave_t"] = wmap.inputs["Location"]
    nzv = nbv.noise(wmap.outputs[0], 3.0, 6, 0.6)
    nzv2 = nbv.noise(tcv.outputs["Object"], 0.12, 4)
    af = nbv.node("ShaderNodeAttribute", attribute_name="wfoam")
    ag = nbv.node("ShaderNodeAttribute", attribute_name="wglow")
    ah = nbv.node("ShaderNodeAttribute", attribute_name="wh")
    fm = nbv.math("MULTIPLY", nbv.math("SUBTRACT", nbv.math("ADD", af.outputs["Fac"], nbv.math("MULTIPLY", nzv[0], 0.7)), 0.75), 3.0, clamp=True)
    body = nbv.mix(nbv.math("MULTIPLY", ag.outputs["Fac"], 0.9), (0.004, 0.026, 0.036), (0.03, 0.28, 0.26))
    body = nbv.mix(nbv.math("MULTIPLY", nbv.math("SUBTRACT", nzv[0], 0.35), 1.2, clamp=True), body, (0.012, 0.075, 0.085))
    body = nbv.mix(nbv.math("SUBTRACT", 1.0, nbv.math("MULTIPLY", ah.outputs["Fac"], 2.6), clamp=True), body, (0.03, 0.03, 0.02))
    mudv = nbv.val(0.0)
    D["wave_mud"] = mudv.outputs[0]
    body = nbv.mix(nbv.math("MULTIPLY", mudv.outputs[0], nbv.math("SUBTRACT", 1.0, ag.outputs["Fac"])), body, (0.05, 0.055, 0.04))
    wcol = nbv.mix(fm, body, (0.88, 0.92, 0.94))
    nbv.L.new(nbv.math("ADD", nbv.math("ADD", 0.08, nbv.math("MULTIPLY", fm, 0.75)), nbv.math("MULTIPLY", mudv.outputs[0], 0.2)), bv.inputs["Roughness"])
    nbv.L.new(wcol, bv.inputs["Base Color"])
    nbv.L.new(nbv.math("MULTIPLY", ag.outputs["Fac"], 1.1), bv.inputs["Emission Strength"])
    bv.inputs["Emission Color"].default_value = (0.04, 0.42, 0.36, 1)
    bpv = nbv.node("ShaderNodeBump")
    bpv.inputs["Strength"].default_value = 0.5
    nbv.L.new(nbv.math("ADD", nzv[0], nbv.math("MULTIPLY", fm, 0.8)), bpv.inputs["Height"])
    nbv.L.new(bpv.outputs["Normal"], bv.inputs["Normal"])
    wave = obj_from("tsunami", WV, WF, [m_wv], smooth=True)
    wave.data.attributes.new("wfoam", "FLOAT", "POINT")
    wave.data.attributes.new("wglow", "FLOAT", "POINT")
    wave.data.attributes.new("wh", "FLOAT", "POINT")
    # spray mist: a soft band above the crest (alpha from noise x height), moved with the wave
    MV, MF = [], []
    for x in wx:
        for j in range(4):
            MV.append((x, 0.0, 0.0))
    for i in range(NXW - 1):
        for j in range(3):
            a = i * 4 + j
            MF.append((a, a + 1, a + 5, a + 4))
    m_mist = bpy.data.materials.new("mist")
    m_mist.use_nodes = True
    nbm = NB(m_mist)
    nbm.N.remove(nbm.N["Principled BSDF"])
    tcm = nbm.node("ShaderNodeTexCoord")
    mmap = nbm.node("ShaderNodeMapping")
    mmap.inputs["Scale"].default_value = (0.25, 0.25, 0.6)
    nbm.L.new(tcm.outputs["Object"], mmap.inputs["Vector"])
    D["mist_t"] = mmap.inputs["Location"]
    nzm = nbm.noise(mmap.outputs[0], 2.0, 5, 0.6)
    amv = nbm.node("ShaderNodeAttribute", attribute_name="mv")
    alpha = nbm.math("MULTIPLY", nbm.math("MULTIPLY", nbm.math("SUBTRACT", nzm[0], 0.35), 2.2, clamp=True), amv.outputs["Fac"])
    dm = nbm.node("ShaderNodeBsdfDiffuse")
    dm.inputs["Color"].default_value = (0.92, 0.95, 0.97, 1)
    tm = nbm.node("ShaderNodeBsdfTransparent")
    mxm = nbm.node("ShaderNodeMixShader")
    nbm.L.new(alpha, mxm.inputs[0])
    nbm.L.new(tm.outputs[0], mxm.inputs[1])
    nbm.L.new(dm.outputs[0], mxm.inputs[2])
    nbm.L.new(mxm.outputs[0], nbm.N["Material Output"].inputs["Surface"])
    mist = obj_from("mist", MV, MF, [m_mist], smooth=True)
    mist.data.attributes.new("mv", "FLOAT", "POINT")
    mist.visible_shadow = False
    D["mist"] = mist
    D["wave"], D["wave_x"], D["wave_prof"] = wave, wx, prof
    D["wave_rnd"] = [(rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)) for _ in range(3)]

    for m_ in D["fogmats"]:
        fogify(m_)
    m_wv.cycles.emission_sampling = "NONE"
    return D


_LAST = {}


def _set(key, obj, attr, val, tol=1e-5):
    """Assign only when the value changed (with persistent data untouched data is not re-synced)."""
    v = tuple(val) if isinstance(val, (tuple, list)) else (val,)
    old = _LAST.get(key)
    if old is not None and len(old) == len(v) and all(abs(x - y) <= tol for x, y in zip(old, v)):
        return
    _LAST[key] = v
    setattr(obj, attr, val)


def wave_front(x, front, rnd3):
    (a, b, c) = rnd3
    return front + 7.0 * math.sin(x * 0.011 + a[0]) + 3.0 * math.sin(x * 0.037 + b[0])


def update_wave(D, st):
    import numpy as np
    wave = D["wave"]
    vis = st["wave_on"]
    _set("wvh", wave, "hide_render", not vis)
    _set("mvh", D["mist"], "hide_render", not vis)
    if not vis:
        return
    key = (round(st["wave_y"], 3), round(st["wave_H"], 3), round(st["wave_m"], 3))
    if _LAST.get("wkey") == key:
        return
    _LAST["wkey"] = key
    prof, wx, rr = D["wave_prof"], D["wave_x"], D["wave_rnd"]
    H, m = st["wave_H"], st["wave_m"]
    co, fo, gl, wh, mco, mv = [], [], [], [], [], []
    for x in wx:
        f = wave_front(x, st["wave_y"], rr)
        hx = H * (1.0 + 0.09 * math.sin(x * 0.019 + rr[2][0]) + 0.04 * math.sin(x * 0.07))
        mh = WAVE_HB + (1.04 - WAVE_HB) * (1 - m)
        for j, (du, dh, a) in enumerate(((-0.3, 0.92, 0.0), (-0.42, 1.12, 0.9), (-0.6, 1.32, 0.55), (-0.9, 1.55, 0.0))):
            mco.extend((x, f + du * 1.6 * hx, WAVE_BASE + (dh - 1.04 + mh) * hx))
            mv.append(a * (1 - 0.6 * m))
        for (u, h) in prof:
            hh = h if h <= WAVE_HB else WAVE_HB + (h - WAVE_HB) * (1 - m)
            uu = u * (1.6 if u > -1.2 else 1.0) * (1 - 0.7 * m if u > -1.2 else 1.0)
            co.extend((x, f + uu * hx, WAVE_BASE + hh * hx))
            crest = sm(0.84, 1.0, hh) if u > -1.0 else 0.0
            foot = (1 - sm(0.0, 0.14, h)) if u > -0.5 else 0.0
            front_wash = sm(-3.0, -0.4, u) * 0.7 if u <= -0.36 else 0.0
            face = 0.62 * sm(0.5, 0.82, h) if -0.27 < u < 0.0 and h < 0.8 else 0.0
            fo.append(max(crest, foot, front_wash * (1 - 0.5 * m), face, m * 0.22 * sm(-12, -0.3, u)))
            gl.append(sm(0.35, 0.62, h) * (1 - sm(0.72, 0.8, h)) if -0.27 < u < -0.1 else 0.0)
            wh.append(hh)
    me = wave.data
    me.vertices.foreach_set("co", np.array(co, dtype=np.float32))
    me.attributes["wfoam"].data.foreach_set("value", np.array(fo, dtype=np.float32))
    me.attributes["wglow"].data.foreach_set("value", np.array(gl, dtype=np.float32))
    me.attributes["wh"].data.foreach_set("value", np.array(wh, dtype=np.float32))
    me.update()
    mm = D["mist"].data
    mm.vertices.foreach_set("co", np.array(mco, dtype=np.float32))
    mm.attributes["mv"].data.foreach_set("value", np.array(mv, dtype=np.float32))
    mm.update()


def update(D, st):
    t = st["t"]
    q = st.get("ocean_q", "near")
    om = D["ocean_mod"]
    _set("ohide", D["ocean"], "hide_render", q == "off")
    res, rep = (7, 14) if q == "wide" else (8, 8)
    _set("ores", om, "resolution", res)
    _set("orep", om, "repeat_x", rep)
    _set("orep2", om, "repeat_y", rep)
    if q != "off":
        _set("otime", om, "time", t * 0.9 + 10.0)
    half = rep * OCEAN_TILE / 2
    tx, ty = st.get("ocean_at", (st["cam"][0], st["cam"][1]))
    ox, oy = round(tx / OCEAN_TILE) * OCEAN_TILE, round(ty / OCEAN_TILE) * OCEAN_TILE
    sea = st["sea"]
    _set("oloc", D["ocean"], "location", (ox - half, oy - half, sea))
    _set("floc", D["far"], "location", (ox, oy, sea))
    fs = (half - 12) / 270.0
    _set("fscl", D["far"], "scale", (fs, fs, 1))
    _set("shy", D["shore_y"], "default_value", st["shore_y"], 1e-3)
    f = D["fog"]
    _set("fL", f["L"], "default_value", st["fog_L"])
    _set("fH", f["H"], "default_value", st["fog_H"])
    _set("fM", f["M"], "default_value", st["fog_M"])
    _set("fC", f["C"], "default_value", (*st["fog_C"], 1))
    for i, (B, bx, by, yaw, s_) in enumerate(D["boats"]):
        x, y, z, roll, pitch = st["boats"][i]
        _set("b%d" % i, B, "location", (x, y, z))
        _set("br%d" % i, B, "rotation_euler", (math.radians(roll), math.radians(pitch), math.radians(yaw)))
    for i, (o, (x, y, g), ph, yaw) in enumerate(D["fish"]):
        exposed = sea < g - 0.2
        k = abs(math.sin(t * 5.5 + ph)) if exposed and st["fish_on"] else 0.0
        _set("fl%d" % i, o, "location", (x, y, g + 0.08 + 0.32 * k))
        _set("fr%d" % i, o, "rotation_euler", (math.pi / 2 + (0.9 * math.sin(t * 11 + ph) if exposed and st["fish_on"] else 0),
                                              0.3 * math.sin(t * 7 + ph) * k, yaw))
    update_wave(D, st)
    _set("wvt", D["wave_t"], "default_value", (0, -t * 0.6, t * 0.15))
    _set("mud", D["wave_mud"], "default_value", st["wave_m"], 1e-3)
    _set("mst", D["mist_t"], "default_value", (t * 0.3, -t * 0.5, -t * 0.9))
    _set("sky", D["world"].inputs["Strength"], "default_value", st["sky"], 1e-3)
    _set("disc", D["skytex"], "sun_disc", bool(st.get("disc", True)))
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
    sky.aerosol_density = 0.35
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
