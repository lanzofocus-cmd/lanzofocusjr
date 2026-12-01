"""TaleBros #10: the 3D winter park for "Why metal feels colder than wood".

Layout (metres, z up, ground z=0): a paved path runs along X; the bros stand on it facing -Y (toward the cameras).
Behind the path (+Y) a stone curb edges a canal (water at z=-0.6). On the curb: a painted-steel RAILING from
x=RAIL_X0 to the right; to the left a low hedge. In front of the hedge: a wooden park BENCH (x BENCH_X0..BENCH_X1).
Rex stands between the bench and the railing; Theo left of the bench, Jax right (by the railing).
Across the canal: far bank with bare trees, evergreens and a row of city buildings. Cold, clear morning light.
For Theo's explanation the railing's top rail and the bench's top back slat glow where a hand touches them: the
glow spreads along the metal fast (HEAT_M) and barely into the wood (HEAT_W). Jax later wraps the railing in his
scarf (SCARF rings appear one by one).
Pure-python constants are shared with story.py; build() needs bpy.
"""
import math, random

CURB_Y0, CURB_Y1 = 0.62, 0.95
CANAL_Z = -0.6
RAIL_Y = 0.78
RAIL_X0, RAIL_X1 = 0.15, 9.0
RAIL_Z, RAIL_R = 1.0, 0.028
POSTS = [RAIL_X0 + 1.1 * k for k in range(9)]
BENCH_X0, BENCH_X1 = -1.45, -0.05
BENCH_BACK_Y = 0.53
BENCH_TOP_Z = 0.86
WOOD_C = (-0.17, BENCH_BACK_Y - 0.02, BENCH_TOP_Z)      # where the hand touches the wood
METAL_C = (0.44, RAIL_Y, RAIL_Z + RAIL_R)               # where the hand touches the metal
SCARF_X = (1.52, 1.84)
N_RINGS = 6


def ground(x, y):
    return 0.0


def build(seed=10):
    import bpy
    import bmesh  # noqa: F401
    import numpy as np

    rnd = random.Random(seed)
    coll = bpy.context.collection

    # ---------------------------------------------------------- material helpers
    def principled(name, col, rough=0.6, metal=0.0, spec=0.5):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        try:
            b.inputs["Specular IOR Level"].default_value = spec
        except KeyError:
            pass
        return m, b

    def noisy(name, col, col2, scale=8.0, rough=0.6, coord="Object", bump=0.0, lo=0.35, hi=0.68):
        m, b = principled(name, col, rough)
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = lo, hi
        ramp.color_ramp.elements[0].color = (*col, 1)
        ramp.color_ramp.elements[1].color = (*col2, 1)
        nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m

    def emis(name, col, strength):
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
        return m

    def obj_from(name, verts, faces, mat=None, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        if mat:
            me.materials.append(mat)
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        return o

    def box(name, loc, size, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        o.scale = size
        o.data.materials.append(mat)
        return o

    def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=24):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        return o

    def sphere(name, loc, r, mat, scale=(1, 1, 1), sub=3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = True
        return o

    def grid(name, x0, x1, y0, y1, nx, ny, zf, mat):
        xs = np.linspace(x0, x1, nx)
        ys = np.linspace(y0, y1, ny)
        verts = [(float(x), float(y), float(zf(x, y))) for y in ys for x in xs]
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
                 for j in range(ny - 1) for i in range(nx - 1)]
        return obj_from(name, verts, faces, mat, smooth=True)

    D = {}

    # ---------------------------------------------------------- materials
    grass = noisy("frost_grass", (0.33, 0.40, 0.26), (0.72, 0.78, 0.74), 2.5, 0.9, bump=0.2, lo=0.3, hi=0.8)
    paving = bpy.data.materials.new("paving")
    paving.use_nodes = True
    nt = paving.node_tree
    pb = nt.nodes["Principled BSDF"]
    pb.inputs["Roughness"].default_value = 0.8
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.55, 0.53, 0.5, 1)
    br.inputs["Color2"].default_value = (0.47, 0.45, 0.43, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.29, 0.28, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 0.4
    br.inputs["Row Height"].default_value = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], pb.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.3
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], pb.inputs["Normal"])
    stone = noisy("curb_stone", (0.62, 0.61, 0.58), (0.74, 0.73, 0.7), 6.0, 0.75, bump=0.15)
    wall = noisy("canal_wall", (0.36, 0.33, 0.3), (0.48, 0.45, 0.4), 3.0, 0.85, bump=0.2)
    hedge = noisy("hedge", (0.08, 0.17, 0.08), (0.17, 0.3, 0.12), 14.0, 0.9, bump=0.6)
    bark = noisy("bark", (0.16, 0.12, 0.1), (0.27, 0.21, 0.17), 20.0, 0.9, bump=0.4)
    pine = noisy("pine", (0.05, 0.14, 0.09), (0.12, 0.24, 0.14), 6.0, 0.9, bump=0.3)
    lamp_m, _ = principled("lamp_iron", (0.05, 0.06, 0.06), 0.45, 0.6)
    bin_m, _ = principled("bin_green", (0.06, 0.24, 0.14), 0.5, 0.3)
    leaf_ms = [principled(f"leaf{i}", c, 0.7)[0] for i, c in
               enumerate(((0.75, 0.3, 0.04), (0.82, 0.5, 0.08), (0.55, 0.16, 0.05), (0.7, 0.42, 0.12)))]
    glass_m = emis("lamp_glass", (1.0, 0.85, 0.6), 1.2)

    def heat_mat(name, base_col, rough, metal, key, line, stripes=False):
        """Base BSDF + an emissive 'heat' glow around a contact point. line=True: the glow spreads along X
        (a rail); otherwise a blob around the point. Values D[key+'_L'] (spread, m) and D[key+'_on'] (0..1)."""
        m, b = principled(name, base_col, rough, metal)
        nt = m.node_tree
        outn = nt.nodes["Material Output"]
        if stripes:   # wood grain
            tc = nt.nodes.new("ShaderNodeTexCoord")
            wv = nt.nodes.new("ShaderNodeTexWave")
            wv.wave_type = "BANDS"
            wv.bands_direction = "Y"
            wv.inputs["Scale"].default_value = 3.0
            wv.inputs["Distortion"].default_value = 6.0
            wv.inputs["Detail"].default_value = 3.0
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (*[c * 0.72 for c in base_col], 1)
            ramp.color_ramp.elements[1].color = (*base_col, 1)
            nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
            nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        c = METAL_C if line else WOOD_C
        cvec = nt.nodes.new("ShaderNodeCombineXYZ")
        for i in range(3):
            cvec.inputs[i].default_value = c[i]
        sub = nt.nodes.new("ShaderNodeVectorMath")
        sub.operation = "SUBTRACT"
        nt.links.new(geo.outputs["Position"], sub.inputs[0])
        nt.links.new(cvec.outputs[0], sub.inputs[1])
        if line:
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(sub.outputs[0], sep.inputs[0])
            dist = nt.nodes.new("ShaderNodeMath")
            dist.operation = "ABSOLUTE"
            nt.links.new(sep.outputs[0], dist.inputs[0])
            dist_out = dist.outputs[0]
        else:
            ln = nt.nodes.new("ShaderNodeVectorMath")
            ln.operation = "LENGTH"
            nt.links.new(sub.outputs[0], ln.inputs[0])
            dist_out = ln.outputs["Value"]
        L = nt.nodes.new("ShaderNodeValue")
        L.outputs[0].default_value = 0.001
        on = nt.nodes.new("ShaderNodeValue")
        on.outputs[0].default_value = 0.0
        div = nt.nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        nt.links.new(dist_out, div.inputs[0])
        nt.links.new(L.outputs[0], div.inputs[1])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.use_clamp = True
        inv.inputs[0].default_value = 1.0
        nt.links.new(div.outputs[0], inv.inputs[1])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.0, (0.85, 0.05, 0.01, 1)
        cr.elements[1].position, cr.elements[1].color = 1.0, (1.0, 0.45, 0.06, 1)
        nt.links.new(inv.outputs[0], ramp.inputs["Fac"])
        stren = nt.nodes.new("ShaderNodeMath")
        stren.operation = "MULTIPLY"
        nt.links.new(inv.outputs[0], stren.inputs[0])
        nt.links.new(on.outputs[0], stren.inputs[1])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.001
        nt.links.new(stren.outputs[0], gt.inputs[0])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 2.5
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        fac = nt.nodes.new("ShaderNodeMath")
        fac.operation = "MULTIPLY"
        fac.inputs[1].default_value = 0.85
        nt.links.new(stren.outputs[0], fac.inputs[0])
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac.outputs[0], mx.inputs[0])
        nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], outn.inputs["Surface"])
        D[key + "_L"] = L
        D[key + "_on"] = on
        return m

    steel = heat_mat("rail_steel", (0.62, 0.65, 0.68), 0.26, 1.0, "hm", True)
    wood = heat_mat("bench_wood", (0.58, 0.34, 0.17), 0.55, 0.0, "hw", False, stripes=True)
    wood_plain = noisy("bench_leg", (0.33, 0.2, 0.11), (0.42, 0.27, 0.15), 12.0, 0.6)

    # ---------------------------------------------------------- ground: grass, path, curb, canal
    def gz(x, y):
        if y > -1.5:
            return -0.02
        return -0.02 + 0.03 * math.sin(x * 0.7) * math.sin(y * 0.9) + max(0.0, (-y - 4) * 0.05)

    grid("grass_near", -30, 30, -30, -1.3, 61, 30, gz, grass)
    box("path", (0, (-1.35 + CURB_Y0) / 2, -0.02), (60, CURB_Y0 + 1.35, 0.04), paving)
    box("path_edge", (0, -1.36, 0.0), (60, 0.08, 0.04), stone)
    box("curb", (0, (CURB_Y0 + CURB_Y1) / 2, 0.03), (60, CURB_Y1 - CURB_Y0, 0.1), stone)
    box("canal_wall_n", (0, CURB_Y1 + 0.1, -0.45), (60, 0.2, 0.9), wall)
    wm, wb = principled("canal_water", (0.03, 0.07, 0.08), 0.04, 0.0, 0.6)
    nt = wm.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wt = nt.nodes.new("ShaderNodeValue")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(wt.outputs[0], nz.inputs["W"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], wb.inputs["Normal"])
    D["water_t"] = wt
    box("canal", (0, 6.0, CANAL_Z - 0.05), (80, 10.0, 0.1), wm)
    box("canal_wall_s", (0, 11.0, -0.2), (80, 0.25, 1.0), wall)

    def fz(x, y):
        return 0.3 + 0.15 * math.sin(x * 0.3) + max(0.0, y - 20) * 0.04

    grid("far_bank", -45, 45, 11.1, 50, 46, 20, fz, grass)

    # ---------------------------------------------------------- hedge behind the bench (left of the railing)
    for i in range(14):
        x = -0.2 - i * 0.42
        sphere(f"hedge{i}", (x, 0.82, 0.38), 0.36, hedge, (1.25, 0.65, 0.95), sub=2)

    # ---------------------------------------------------------- railing (steel)
    cyl("rail_top", ((RAIL_X0 + RAIL_X1) / 2, RAIL_Y, RAIL_Z), RAIL_R, RAIL_X1 - RAIL_X0, steel, (0, math.pi / 2, 0), 32)
    cyl("rail_mid", ((RAIL_X0 + RAIL_X1) / 2, RAIL_Y, 0.55), 0.02, RAIL_X1 - RAIL_X0, steel, (0, math.pi / 2, 0), 24)
    cyl("rail_low", ((RAIL_X0 + RAIL_X1) / 2, RAIL_Y, 0.18), 0.016, RAIL_X1 - RAIL_X0, steel, (0, math.pi / 2, 0), 20)
    for i, x in enumerate(POSTS):
        cyl(f"post{i}", (x, RAIL_Y, (RAIL_Z + 0.08) / 2), 0.032, RAIL_Z + 0.08, steel, verts=24)
        sphere(f"finial{i}", (x, RAIL_Y, RAIL_Z + 0.1), 0.045, steel)
        cyl(f"post_base{i}", (x, RAIL_Y, 0.1), 0.055, 0.04, steel, verts=24)

    # ---------------------------------------------------------- wooden bench
    bx = (BENCH_X0 + BENCH_X1) / 2
    blen = BENCH_X1 - BENCH_X0
    for k in range(4):
        y = 0.16 + k * 0.1
        box(f"seat{k}", (bx, y, 0.45), (blen, 0.085, 0.035), wood)
    for k, z in enumerate((0.6, 0.72, 0.835)):
        box(f"back{k}", (bx, BENCH_BACK_Y + (z - 0.6) * 0.12, z), (blen, 0.03, 0.09 if k < 2 else 0.05), wood,
            rot=(math.radians(-8), 0, 0))
    for sx in (-1, 1):
        x = bx + sx * (blen / 2 - 0.12)
        box(f"leg_f{sx}", (x, 0.15, 0.215), (0.07, 0.07, 0.43), wood_plain)
        box(f"leg_b{sx}", (x, BENCH_BACK_Y - 0.02, 0.43), (0.07, 0.07, 0.86), wood_plain, rot=(math.radians(-8), 0, 0))
        box(f"arm{sx}", (bx + sx * (blen / 2 - 0.04), 0.33, 0.63), (0.06, 0.42, 0.05), wood_plain)
        box(f"arm_post{sx}", (bx + sx * (blen / 2 - 0.04), 0.15, 0.54), (0.05, 0.05, 0.18), wood_plain)
        box(f"rail_under{sx}", (x, 0.33, 0.4), (0.06, 0.4, 0.06), wood_plain)

    # ---------------------------------------------------------- lamp posts, bin, leaves
    for i, x in enumerate((-3.4, 3.6, -9.5, 10.0)):
        cyl(f"lamp_pole{i}", (x, 0.45, 1.6), 0.045, 3.2, lamp_m, verts=16)
        cyl(f"lamp_base{i}", (x, 0.45, 0.15), 0.1, 0.3, lamp_m, verts=16)
        box(f"lamp_head{i}", (x, 0.45, 3.32), (0.22, 0.22, 0.3), glass_m)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.22, radius2=0.03, depth=0.16, location=(x, 0.45, 3.55),
                                        rotation=(0, 0, math.pi / 4))
        o = bpy.context.active_object
        o.data.materials.append(lamp_m)
    cyl("bin", (-2.5, 0.4, 0.38), 0.22, 0.76, bin_m, verts=24)
    cyl("bin_rim", (-2.5, 0.4, 0.77), 0.24, 0.04, lamp_m, verts=24)
    for i in range(260):
        x = rnd.uniform(-7, 7)
        y = rnd.uniform(-4, 0.6)
        if BENCH_X0 - 0.2 < x < BENCH_X1 + 0.2 and y > 0.05:
            continue
        s = rnd.uniform(0.035, 0.06)
        z = 0.002 if y > -1.3 else gz(x, y) + 0.01
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z), rotation=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 6.3)))
        o = bpy.context.active_object
        o.scale = (s, s * 0.7, 1)
        o.data.materials.append(leaf_ms[i % 4])

    # ---------------------------------------------------------- trees
    def bare_tree(name, x, y, z0, h, r):
        cyl(name, (x, y, z0 + h * 0.35), r, h * 0.7, bark, verts=10)
        def branch(p, d, l, rr, depth):
            if depth == 0 or l < 0.15:
                return
            e = (p[0] + d[0] * l, p[1] + d[1] * l, p[2] + d[2] * l)
            mid = ((p[0] + e[0]) / 2, (p[1] + e[1]) / 2, (p[2] + e[2]) / 2)
            yaw = math.atan2(d[1], d[0])
            pitch = math.acos(max(-1, min(1, d[2])))
            cyl(f"{name}_b", mid, rr, l, bark, (0, pitch, yaw), verts=6)
            for _ in range(2 if depth > 1 else 3):
                a = rnd.uniform(0, 6.28)
                spread = rnd.uniform(0.35, 0.7)
                nd = (d[0] * 0.6 + math.cos(a) * spread, d[1] * 0.6 + math.sin(a) * spread, d[2] * 0.75 + 0.25)
                n = math.sqrt(sum(v * v for v in nd))
                branch(e, tuple(v / n for v in nd), l * 0.68, rr * 0.62, depth - 1)
        top = (x, y, z0 + h * 0.65)
        for _ in range(3):
            a = rnd.uniform(0, 6.28)
            d = (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.8)
            n = math.sqrt(sum(v * v for v in d))
            branch(top, tuple(v / n for v in d), h * 0.3, r * 0.7, 3)

    def pine_tree(name, x, y, z0, h):
        cyl(name + "_t", (x, y, z0 + h * 0.1), h * 0.035, h * 0.2, bark, verts=8)
        for k in range(3):
            bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=h * (0.3 - 0.07 * k), radius2=0.0, depth=h * 0.5,
                                            location=(x, y, z0 + h * (0.38 + 0.2 * k)))
            o = bpy.context.active_object
            o.data.materials.append(pine)

    for i, (x, y) in enumerate(((-6.0, 14.0), (-1.5, 15.5), (3.5, 13.8), (8.0, 15.0), (-11, 16), (13, 14.5),
                                (0.8, 19), (-4, 21), (6, 22))):
        bare_tree(f"tree_far{i}", x, y, fz(x, y), rnd.uniform(5, 7.5), 0.16)
    for i, (x, y) in enumerate(((-8.5, 13.0), (-3.0, 17.5), (5.5, 16.5), (10.5, 13.5), (-14, 14), (16, 17))):
        pine_tree(f"pine{i}", x, y, fz(x, y), rnd.uniform(4, 6))
    for i, (x, y) in enumerate(((-5.2, -2.6), (6.4, -2.2), (-9.0, -5.0), (9.5, -4.6))):
        bare_tree(f"tree_near{i}", x, y, gz(x, y), rnd.uniform(5.5, 7), 0.18)

    # ---------------------------------------------------------- city buildings across the canal
    def facade(name, wallc, winc):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.7
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.0
        br.inputs["Color1"].default_value = (*winc, 1)
        br.inputs["Color2"].default_value = (*[c * 0.8 for c in winc], 1)
        br.inputs["Mortar"].default_value = (*wallc, 1)
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = 0.55
        br.inputs["Brick Width"].default_value = 1.6
        br.inputs["Row Height"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
        return m

    cols = [((0.62, 0.36, 0.28), (0.12, 0.16, 0.2)), ((0.78, 0.72, 0.62), (0.14, 0.18, 0.24)),
            ((0.45, 0.5, 0.56), (0.1, 0.13, 0.17)), ((0.7, 0.55, 0.4), (0.13, 0.15, 0.2)),
            ((0.85, 0.83, 0.78), (0.16, 0.2, 0.27))]
    fms = [facade(f"facade{i}", *c) for i, c in enumerate(cols)]
    x = -42.0
    i = 0
    while x < 42:
        w = rnd.uniform(5, 9)
        h = rnd.uniform(9, 24)
        y = rnd.uniform(25, 30)
        o = box(f"bld{i}", (x + w / 2, y, fz(x, y) + h / 2 - 0.5), (w - 0.3, 6, h), fms[i % len(fms)])
        x += w
        i += 1

    # ---------------------------------------------------------- Jax's scarf (wrapped round the top rail)
    knit = bpy.data.materials.new("scarf")
    knit.use_nodes = True
    nt = knit.node_tree
    kb = nt.nodes["Principled BSDF"]
    kb.inputs["Roughness"].default_value = 0.9
    try:
        kb.inputs["Sheen Weight"].default_value = 0.6
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 6.0
    wv.inputs["Distortion"].default_value = 0.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.08, 0.32, 0.85, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1)
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], kb.inputs["Base Color"])
    rings = []
    for k in range(N_RINGS):
        u = (k + 0.5) / N_RINGS
        x = SCARF_X[0] + (SCARF_X[1] - SCARF_X[0]) * u
        bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.026, major_segments=24, minor_segments=10,
                                         location=(x, RAIL_Y, RAIL_Z), rotation=(0, math.pi / 2 + 0.35, 0))
        o = bpy.context.active_object
        o.name = f"scarf_ring{k}"
        o.data.materials.append(knit)
        for p in o.data.polygons:
            p.use_smooth = True
        o.scale = (0, 0, 0)
        rings.append(o)
    # the hanging tail with a fringe (stripes across it)
    knit2 = knit.copy()
    for n in knit2.node_tree.nodes:
        if n.type == "TEX_WAVE":
            n.bands_direction = "Z"
            n.inputs["Scale"].default_value = 4.0
    tail = box("scarf_tail", (SCARF_X[1] + 0.03, RAIL_Y - 0.03, RAIL_Z - 0.2), (0.11, 0.025, 0.4), knit2,
               rot=(0.12, 0.18, 0))
    tail.scale = (0, 0, 0)
    D["rings"] = rings
    D["tail"] = tail
    return D


def update(D, st):
    D["water_t"].outputs[0].default_value = st["t"] * 0.15
    D["hm_L"].outputs[0].default_value = max(0.001, st["hm_L"])
    D["hm_on"].outputs[0].default_value = st["hm_on"]
    D["hw_L"].outputs[0].default_value = max(0.001, st["hw_L"])
    D["hw_on"].outputs[0].default_value = st["hw_on"]
    n = st["scarf"] * N_RINGS
    for k, o in enumerate(D["rings"]):
        s = max(0.0, min(1.0, (n - k) * 1.5))
        o.scale = (s, s, s)
    s = max(0.0, min(1.0, st["scarf"] * N_RINGS - N_RINGS + 0.1)) if st["scarf"] >= 1 else 0.0
    D["tail"].scale = (0.11 * s, 0.025 * s, 0.4 * s) if s > 0 else (0, 0, 0)
    if st["scarf"] >= 1:
        D["tail"].scale = (0.11, 0.025, 0.4)


def lights(scene, D):
    import bpy
    from mathutils import Vector
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(22)
    sky.sun_rotation = math.radians(-120)
    sky.altitude = 200
    sky.air_density = 1.0
    sky.aerosol_density = 0.4
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.32
    D["world"] = bg
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.2
    sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.88, 0.72)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = Vector((0.55, 1.0, -0.45)).to_track_quat("-Z", "Y").to_euler()
    D["sun"] = so
