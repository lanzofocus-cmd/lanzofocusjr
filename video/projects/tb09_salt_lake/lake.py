"""TaleBros #9: the 3D salt lake for "The lake that made everyone float".

Layout (metres, z up): the WATER surface is z=0; the lake bed slopes from the SHORE line (y=SHORE_Y) down to a
shallow, flat swim area (depth DEPTH) toward -Y. Behind the shore (+Y): white salt-crust beach with salt lumps,
dunes and distant hazy mountains. The bros wade in from the beach and float facing -Y (toward the cameras):
Theo (left), Rex (middle), Jax (right). The swim area is marked by two buoy lines (x=+-ROPE_X), a lifeguard tower
(left) and a "SHALLOW SWIM AREA / LIFEGUARD ON DUTY" sign (right). On the beach (left): a small wooden table with
two glass tanks (ordinary water vs very salty water) and an egg dropped into each for Theo's explanation.
Pure-python constants/helpers are shared with story.py; build() needs bpy.
"""
import math, random

WATER_Z = 0.0
SHORE_Y = 2.2
DEPTH = 0.85
ROPE_X = 2.7
TABLE = (-2.05, 2.75)                     # tank table centre (x, y)
TANK_R, TANK_H = 0.1, 0.34
TANK_X = {"plain": TABLE[0] - 0.15, "salty": TABLE[0] + 0.15}
EGG = (0.032, 0.044)                      # egg radius (x/y, z)


def bed(y):
    """Lake bed / beach height along y."""
    if y < SHORE_Y:
        return -DEPTH * min(1.0, (SHORE_Y - y) / 2.7)
    z = 0.1 * min(y - SHORE_Y, 1.0) + 0.03 * max(0.0, min(y - SHORE_Y - 1.0, 3.0))
    if y > 8:
        z += (y - 8) * 0.07
    return z


TABLE_Z = bed(TABLE[1]) + 0.78             # table top
TANK_Z = TABLE_Z + 0.004                   # tank floor (inside bottom)
WATER_IN = TANK_H - 0.05                   # water height inside the tanks


def build(seed=9):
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
    salt = noisy("salt_crust", (0.86, 0.84, 0.79), (0.97, 0.96, 0.93), 3.0, 0.85, bump=0.25)
    sand = noisy("dune", (0.62, 0.47, 0.33), (0.74, 0.58, 0.42), 0.6, 0.9, bump=0.1)
    rock = noisy("mountain", (0.42, 0.30, 0.24), (0.62, 0.48, 0.38), 0.05, 0.9, lo=0.3, hi=0.75)
    lump = noisy("salt_lump", (0.90, 0.89, 0.86), (1.0, 1.0, 0.98), 9.0, 0.7, bump=0.45)
    wood, _ = principled("wood", (0.55, 0.36, 0.2), 0.6)
    wood_w, _ = principled("wood_white", (0.92, 0.92, 0.9), 0.55)
    red, _ = principled("red", (0.82, 0.08, 0.06), 0.4)
    yellow, _ = principled("yellow", (0.98, 0.72, 0.05), 0.4)
    white, _ = principled("white", (0.95, 0.95, 0.95), 0.4)
    blue, _ = principled("sign_blue", (0.04, 0.22, 0.62), 0.45)
    rope_m, _ = principled("rope", (0.9, 0.9, 0.85), 0.8)
    metal, _ = principled("pole", (0.75, 0.76, 0.78), 0.3, 1.0)

    # ---------------------------------------------------------- terrain: lake bed + salt beach + dunes
    def zf(x, y):
        z = bed(y)
        z += 0.008 * math.sin(x * 3.1 + y * 1.7) + 0.006 * math.sin(x * 7.3 - y * 5.1)
        if y > 6:
            k = min(1.0, (y - 6) / 6)
            z += k * (0.35 * math.sin(x * 0.21 + 1.3) + 0.22 * math.sin(x * 0.53 - y * 0.3) + 0.12 * math.sin(x * 1.3 + y))
        return z

    terr = grid("terrain", -40, 40, -30, 45, 161, 151, zf, salt)
    # dune colour beyond the salt flats: a second material on faces far behind
    terr.data.materials.append(sand)
    for p in terr.data.polygons:
        cy = sum(terr.data.vertices[v].co.y for v in p.vertices) / 4
        if cy > 11 + 2 * math.sin(p.center.x * 0.3):
            p.material_index = 1

    # distant mountains (hazy)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 12)

    def mz(x, y):
        z = 0.0
        for k in range(6):
            f = 0.012 * 2 ** k
            z += (26 / 2 ** k) * (0.5 + 0.5 * math.sin(x * f + ph[k]) * math.cos(y * f * 0.7 + ph[k + 6]))
        return z * min(1.0, (y - 55) / 25) - 2

    grid("mountains", -260, 260, 55, 170, 181, 46, mz, rock)

    # ---------------------------------------------------------- water (a box so the absorption volume is closed)
    wm = bpy.data.materials.new("water")
    wm.use_nodes = True
    nt = wm.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    outn = nt.nodes["Material Output"]
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.86, 0.98, 0.96, 1)
    b.inputs["Roughness"].default_value = 0.035
    b.inputs["IOR"].default_value = 1.34
    b.inputs["Transmission Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wt = nt.nodes.new("ShaderNodeValue")
    wt.name = "wt"
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 4
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(wt.outputs[0], nz.inputs["W"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.12
    bp.inputs["Distance"].default_value = 0.2
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # shadow rays pass straight through (tinted) so the shallow bed stays sunlit
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.9, 0.98, 0.97, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], outn.inputs["Surface"])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.35, 0.86, 0.80, 1)
    va.inputs["Density"].default_value = 0.9
    nt.links.new(va.outputs[0], outn.inputs["Volume"])
    D["water_t"] = wt
    water = box("water", (0, SHORE_Y - 100, -1.0), (400, 200 + 2 * 0.6, 2.0), wm)
    water.location = (0, (SHORE_Y + 0.6 - 200) / 2 + (SHORE_Y + 0.6) / 2 - (SHORE_Y + 0.6) / 2, -1.0)
    # top at z=0, y from -200 to SHORE_Y+0.6 (it disappears under the rising beach)
    water.scale = (400, 200 + SHORE_Y + 0.6, 2.0)
    water.location = (0, (SHORE_Y + 0.6 - 200) / 2, -1.0)

    # ---------------------------------------------------------- salt lumps on the shore + salt pillars in the water
    def blob(name, loc, r, sc, mat=lump):
        o = sphere(name, loc, r, mat, sc, sub=3)
        for v in o.data.vertices:
            n = v.co.normalized()
            v.co *= 1 + 0.18 * math.sin(n.x * 7 + rnd.random()) * math.cos(n.y * 6) + 0.08 * rnd.random()
        return o

    placed = 0
    while placed < 70:
        x = rnd.uniform(-9, 9)
        y = SHORE_Y + rnd.uniform(-0.25, 3.2)
        if abs(x) < 1.45 and y < 5.5:
            continue                                   # the bros' path down to the water
        if math.dist((x, y), TABLE) < 0.9 or math.dist((x, y), (-3.0, 3.6)) < 1.2 or math.dist((x, y), (2.4, 2.9)) < 0.7:
            continue
        r = rnd.uniform(0.06, 0.22)
        blob("salt_lump", (x, y, bed(y) - r * 0.25), r, (rnd.uniform(1, 2.2), rnd.uniform(0.8, 1.6), rnd.uniform(0.4, 0.7)))
        placed += 1
    for x, y, h in ((-4.3, 0.6, 0.55), (4.1, -0.4, 0.45), (5.6, 1.3, 0.7), (-5.9, -1.4, 0.5), (-7.5, 1.6, 0.8),
                    (7.6, -2.4, 0.6), (-3.8, -3.6, 0.35)):
        z0 = bed(y)
        cyl("salt_stem", (x, y, (z0 + h * 0.75) / 2), 0.11 + 0.05 * h, h * 0.75 - z0, lump, verts=16)
        blob("salt_cap", (x, y, h * 0.8), 0.35 + 0.15 * h, (1.0, 1.0, 0.45))

    # ---------------------------------------------------------- swim area: buoy lines
    for side in (-1, 1):
        x = side * ROPE_X
        y0, y1 = SHORE_Y - 0.1, -9.0
        cyl("rope", (x, (y0 + y1) / 2, 0.03), 0.012, y0 - y1, rope_m, rot=(math.pi / 2, 0, 0), verts=8)
        n = int((y0 - y1) / 0.45)
        for k in range(n):
            y = y0 - 0.2 - k * 0.45
            sphere("buoy", (x, y, 0.03), 0.075, red if k % 2 == 0 else white, (1, 1, 0.8), sub=2)
        cyl("rope_post", (x, SHORE_Y + 0.15, 0.25), 0.03, 0.6, wood)
    cyl("rope_far", (0, -9.0, 0.03), 0.012, 2 * ROPE_X, rope_m, rot=(0, math.pi / 2, 0), verts=8)
    for k in range(int(2 * ROPE_X / 0.45)):
        sphere("buoy", (-ROPE_X + 0.2 + k * 0.45, -9.0, 0.03), 0.075, red if k % 2 == 0 else white, (1, 1, 0.8), sub=2)

    # ---------------------------------------------------------- lifeguard tower (left)
    tx, ty = -3.0, 3.6
    tz = bed(ty)
    for dx in (-0.45, 0.45):
        for dy in (-0.4, 0.4):
            box("tower_leg", (tx + dx, ty + dy, tz + 0.85), (0.09, 0.09, 1.7), wood_w,
                rot=(-dy * 0.12, dx * 0.12, 0))
    box("tower_deck", (tx, ty, tz + 1.7), (1.25, 1.15, 0.08), wood_w)
    box("tower_cabin", (tx, ty + 0.15, tz + 2.15), (1.05, 0.75, 0.82), wood_w)
    box("tower_window", (tx, ty - 0.23, tz + 2.2), (0.75, 0.02, 0.4), principled("cabin_glass", (0.12, 0.2, 0.26), 0.15)[0])
    box("tower_roof", (tx, ty + 0.1, tz + 2.62), (1.35, 1.1, 0.08), red)
    box("tower_rail", (tx, ty - 0.55, tz + 1.95), (1.25, 0.05, 0.05), wood_w)
    box("cross_v", (tx + 0.38, ty - 0.245, tz + 2.2), (0.08, 0.01, 0.28), red)
    box("cross_h", (tx + 0.38, ty - 0.245, tz + 2.2), (0.28, 0.01, 0.08), red)
    for k in range(7):                                # ladder
        box("rung", (tx + 0.1, ty - 0.75 - k * 0.04, tz + 0.2 + k * 0.22), (0.5, 0.05, 0.04), wood_w)
    for dx in (-0.15, 0.35):
        box("ladder_rail", (tx + dx, ty - 0.88, tz + 0.85), (0.05, 0.05, 1.75), wood_w, rot=(-0.25, 0, 0))
    cyl("flag_pole", (tx + 0.6, ty - 0.3, tz + 2.3), 0.02, 1.4, metal)
    flag = box("flag_red", (tx + 0.82, ty - 0.3, tz + 2.88), (0.42, 0.01, 0.13), red)
    box("flag_yel", (tx + 0.82, ty - 0.3, tz + 2.75), (0.42, 0.01, 0.13), yellow)
    D["flag"] = flag
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.05, location=(tx - 0.3, ty - 0.6, tz + 1.4),
                                     rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.active_object
    ring.data.materials.append(red)
    for p in ring.data.polygons:
        p.use_smooth = True

    # ---------------------------------------------------------- sign (right)
    sx, sy = 2.4, 2.9
    sz = bed(sy)
    for dx in (-0.5, 0.5):
        cyl("sign_post", (sx + dx, sy, sz + 0.7), 0.04, 1.4, wood)
    box("sign_board", (sx, sy - 0.04, sz + 1.25), (1.3, 0.05, 0.72), blue)
    box("sign_frame", (sx, sy - 0.035, sz + 1.25), (1.38, 0.04, 0.8), white)
    for txt, z, size in (("SHALLOW", 1.43, 0.17), ("SWIM AREA", 1.25, 0.15), ("LIFEGUARD ON DUTY", 1.07, 0.095)):
        cu = bpy.data.curves.new("sign_txt", "FONT")
        cu.body = txt
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = size
        cu.extrude = 0.004
        to = bpy.data.objects.new("sign_txt", cu)
        coll.objects.link(to)
        to.location = (sx, sy - 0.072, sz + z)
        to.rotation_euler = (math.pi / 2, 0, 0)
        to.data.materials.append(white if txt != "LIFEGUARD ON DUTY" else yellow)

    # ---------------------------------------------------------- beach life: umbrella, towels
    ux, uy = 3.9, 4.4
    cyl("umb_pole", (ux, uy, bed(uy) + 1.0), 0.025, 2.0, white)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.0, radius2=0.04, depth=0.35, location=(ux, uy, bed(uy) + 1.95))
    umb = bpy.context.active_object
    um = bpy.data.materials.new("umbrella")
    um.use_nodes = True
    ub = um.node_tree.nodes["Principled BSDF"]
    gr = um.node_tree.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "RADIAL"
    mth = um.node_tree.nodes.new("ShaderNodeMath")
    mth.operation = "PINGPONG"
    mth.inputs[1].default_value = 1 / 16
    mul = um.node_tree.nodes.new("ShaderNodeMath")
    mul.operation = "GREATER_THAN"
    mul.inputs[1].default_value = 1 / 32
    mix = um.node_tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.96, 0.96, 0.95, 1)
    mix.inputs["B"].default_value = (0.1, 0.55, 0.85, 1)
    um.node_tree.links.new(gr.outputs["Fac"], mth.inputs[0])
    um.node_tree.links.new(mth.outputs[0], mul.inputs[0])
    um.node_tree.links.new(mul.outputs[0], mix.inputs["Factor"])
    um.node_tree.links.new(mix.outputs["Result"], ub.inputs["Base Color"])
    umb.data.materials.append(um)
    for (x, y, col, rot) in ((3.3, 3.9, (0.95, 0.45, 0.1), 0.3), (4.6, 3.7, (0.2, 0.7, 0.45), -0.2),
                             (-1.9, 4.6, (0.85, 0.2, 0.4), 0.1)):
        tm, _ = principled("towel", col, 0.9)
        box("towel", (x, y, bed(y) + 0.01), (0.7, 1.5, 0.02), tm, rot=(0, 0, rot))

    # ---------------------------------------------------------- the experiment table (left of the path)
    gx, gy = TABLE
    gz = bed(gy)
    box("table_top", (gx, gy, TABLE_Z - 0.02), (0.82, 0.48, 0.04), wood)
    for dx in (-0.36, 0.36):
        for dy in (-0.19, 0.19):
            box("table_leg", (gx + dx, gy + dy, (gz + TABLE_Z - 0.04) / 2), (0.04, 0.04, TABLE_Z - 0.04 - gz), wood)
    glass = bpy.data.materials.new("glass")         # thin-walled glass: see-through + fresnel reflections
    glass.use_nodes = True
    gn = glass.node_tree
    for n in list(gn.nodes):
        if n.type != "OUTPUT_MATERIAL":
            gn.nodes.remove(n)
    gtr = gn.nodes.new("ShaderNodeBsdfTransparent")
    gtr.inputs["Color"].default_value = (0.96, 0.98, 0.98, 1)
    ggl = gn.nodes.new("ShaderNodeBsdfGlossy")
    ggl.inputs["Roughness"].default_value = 0.02
    gmx = gn.nodes.new("ShaderNodeMixShader")
    gmx.inputs[0].default_value = 0.1
    gn.links.new(gtr.outputs[0], gmx.inputs[1])
    gn.links.new(ggl.outputs[0], gmx.inputs[2])
    gn.links.new(gmx.outputs[0], gn.nodes["Material Output"].inputs["Surface"])

    def tank_water(name, tint, milky):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bb = nt.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (*tint, 1)
        bb.inputs["Roughness"].default_value = 0.02 + milky * 0.1
        bb.inputs["IOR"].default_value = 1.33 + 0.05 * milky
        bb.inputs["Transmission Weight"].default_value = 1.0
        lp_ = nt.nodes.new("ShaderNodeLightPath")
        tr_ = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx_ = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp_.outputs["Is Shadow Ray"], mx_.inputs[0])
        nt.links.new(bb.outputs[0], mx_.inputs[1])
        nt.links.new(tr_.outputs[0], mx_.inputs[2])
        nt.links.new(mx_.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        if milky:
            vs = nt.nodes.new("ShaderNodeVolumePrincipled")
            vs.inputs["Density"].default_value = 6.0 * milky
            vs.inputs["Color"].default_value = (0.92, 0.98, 1.0, 1)
            nt.links.new(vs.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
        return m

    for kind, tint, milky in (("plain", (0.9, 0.97, 1.0), 0.0), ("salty", (0.82, 0.98, 0.95), 0.6)):
        x = TANK_X[kind]
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=TANK_R, depth=TANK_H, location=(x, gy, TABLE_Z + TANK_H / 2))
        tko = bpy.context.active_object
        tko.name = "tank_" + kind
        tko.data.materials.append(glass)
        for p in tko.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        # remove the top cap so it's an open jar
        import bmesh as bm_
        bmm = bm_.new()
        bmm.from_mesh(tko.data)
        top = [f for f in bmm.faces if f.calc_center_median().z > TANK_H / 2 - 1e-4]
        bm_.ops.delete(bmm, geom=top, context="FACES")
        bmm.to_mesh(tko.data)
        bmm.free()
        cyl("tank_water_" + kind, (x, gy, TANK_Z + WATER_IN / 2), TANK_R - 0.0065, WATER_IN,
            tank_water("tw_" + kind, tint, milky), verts=40)
        D["egg_" + kind] = sphere("egg_" + kind, (x, gy, TABLE_Z + 0.6), EGG[0],
                                  principled("egg", (0.96, 0.9, 0.8), 0.45)[0], (1, 1, EGG[1] / EGG[0]))
    # salt bag + spilled crystals + spoon next to the salty tank
    box("salt_bag", (gx + 0.33, gy + 0.08, TABLE_Z + 0.09), (0.11, 0.07, 0.18), white)
    cu = bpy.data.curves.new("salt_txt", "FONT")
    cu.body = "SALT"
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 0.045
    to = bpy.data.objects.new("salt_txt", cu)
    coll.objects.link(to)
    to.location = (gx + 0.33, gy + 0.08 - 0.036, TABLE_Z + 0.11)
    to.rotation_euler = (math.pi / 2, 0, 0)
    to.data.materials.append(blue)
    for k in range(40):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0, 0.08)
        box("crystal", (gx + 0.3 + r * math.cos(a), gy - 0.06 + r * math.sin(a) * 0.6, TABLE_Z + 0.004), (0.008, 0.008, 0.008),
            white, rot=(rnd.random(), rnd.random(), rnd.random()))
    for k in range(30):                                # undissolved crystals on the salty tank's floor
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0, TANK_R - 0.02)
        box("crystal", (TANK_X["salty"] + r * math.cos(a), gy + r * math.sin(a), TANK_Z + 0.004), (0.007, 0.007, 0.007),
            white, rot=(rnd.random(), rnd.random(), rnd.random()))
    return D


def update(D, st):
    D["water_t"].outputs[0].default_value = st["t"] * 0.18
    for kind in ("plain", "salty"):
        o = D["egg_" + kind]
        o.location.z = st["egg_" + kind]
        o.rotation_euler = (st.get("egg_rot_" + kind, 0.0), 0.0, 0.0)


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
    sky.sun_elevation = math.radians(34)
    sky.sun_rotation = math.radians(-115)
    sky.altitude = 400
    sky.air_density = 1.0
    sky.aerosol_density = 0.6
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.28
    D["world"] = bg
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 5.0
    sun.angle = math.radians(1.2)
    sun.color = (1.0, 0.9, 0.76)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = Vector((0.45, 1.0, -0.62)).to_track_quat("-Z", "Y").to_euler()
    D["sun"] = so
