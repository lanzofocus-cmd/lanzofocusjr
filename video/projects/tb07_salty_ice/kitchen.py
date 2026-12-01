"""TaleBros #7: the 3D kitchen for "The ice that got colder".

Layout (metres, z up): the ISLAND is centred at the origin (top at ISLAND_Z); the bros stand behind it at y=BRO_Y
facing -Y (toward the cameras). On the island: a stainless mixing BOWL with the soda bottle and a thermometer.
Back wall at y=2.6 with a window (sunlight streams in), counters, cabinets, range + hood, fridge on the left.
Pure-python constants/helpers are shared with story.py; build() needs bpy.
"""
import math, random

ISLAND_Z = 0.92
BRO_Y = 0.8
BOWL = (0.0, -0.08, ISLAND_Z)          # bowl centre on the island top
BOWL_H, BOWL_R0, BOWL_R1 = 0.125, 0.085, 0.175   # depth, bottom radius, rim radius
BOTTLE = (0.0, -0.08)
THERMO = (0.115, -0.165)               # thermometer stands in the front-right of the bowl
T_LO, T_HI, Z_LO, Z_HI = -20.0, 30.0, 1.06, 1.26   # temperature scale on the tube
CUBE = 0.056


def temp_z(T):
    return Z_LO + (Z_HI - Z_LO) * (T - T_LO) / (T_HI - T_LO)


def bowl_r(z):
    return BOWL_R0 + (BOWL_R1 - BOWL_R0) * max(0.0, min(1.0, (z - BOWL[2]) / BOWL_H))


def cube_rest():
    """Rest pose of each ice cube in the bowl: (x, y, z, rx, ry, rz)."""
    rnd = random.Random(7)
    out = []
    bx, by, bz = BOWL
    for i in range(7):
        a = i / 7 * 2 * math.pi + 0.3
        if abs(math.atan2(THERMO[1] - by, THERMO[0] - bx) - a) % (2 * math.pi) < 0.35:
            a += 0.45
        r = 0.088
        out.append((bx + r * math.cos(a), by + r * math.sin(a), bz + 0.035, rnd.uniform(-.3, .3),
                    rnd.uniform(-.3, .3), rnd.uniform(0, 1.5)))
    for i in range(4):
        a = i / 4 * 2 * math.pi + 1.0
        r = 0.072
        out.append((bx + r * math.cos(a), by + r * math.sin(a), bz + 0.078, rnd.uniform(-.5, .5),
                    rnd.uniform(-.5, .5), rnd.uniform(0, 1.5)))
    return out


CUBES = cube_rest()


def build(seed=7):
    import bpy
    from mathutils import Vector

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

    def noisy(name, col, col2, scale=8.0, rough=0.6, metal=0.0):
        m, b = principled(name, col, rough, metal)
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.68
        ramp.color_ramp.elements[0].color = (*col, 1)
        ramp.color_ramp.elements[1].color = (*col2, 1)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        return m

    def bricks(name, col, col2, mortar, sx, sy, rough=0.5, plank=False, coord="Object", axes="XZ"):
        """Tiles / planks via the brick texture on two object axes."""
        m, b = principled(name, col, rough)
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        com = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(tc.outputs[coord], sep.inputs[0])
        nt.links.new(sep.outputs[axes[0]], com.inputs["X"])
        nt.links.new(sep.outputs[axes[1]], com.inputs["Y"])
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Color1"].default_value = (*col, 1)
        br.inputs["Color2"].default_value = (*col2, 1)
        br.inputs["Mortar"].default_value = (*mortar, 1)
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = 0.004 if plank else 0.006
        br.inputs["Brick Width"].default_value = sx
        br.inputs["Row Height"].default_value = sy
        br.offset = 0.5 if not plank else 0.37
        nt.links.new(com.outputs[0], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        return m

    def emit(name, col, strength):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*col, 1)
        em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        return m, em

    # ---------------------------------------------------------- geometry helpers
    def finish(o, mat, bevel=0.0, smooth=False):
        if mat is not None:
            o.data.materials.append(mat)
        if bevel > 0:
            md = o.modifiers.new("bev", "BEVEL")
            md.width = bevel
            md.segments = 3
            md.limit_method = "ANGLE"
        if smooth:
            for p in o.data.polygons:
                p.use_smooth = True
        return o

    def box(name, c, s, mat, bevel=0.006):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.active_object
        o.name = name
        o.scale = s
        bpy.ops.object.transform_apply(scale=True)
        return finish(o, mat, bevel)

    def cyl(name, c, r, d, mat, verts=32, rot=(0, 0, 0), bevel=0.0, r2=None):
        if r2 is None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=c, rotation=rot)
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=c, rotation=rot)
        o = bpy.context.active_object
        o.name = name
        return finish(o, mat, bevel, smooth=True)

    def sphere(name, c, r, mat, scale=(1, 1, 1), sub=3):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r, location=c)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        return finish(o, mat, smooth=True)

    def lathe(name, prof, mat, loc, segs=48):
        """Surface of revolution from a (radius, z) profile."""
        import bmesh
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        rings = []
        for r, z in prof:
            ring = [bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                    for k in range(segs)]
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.location = loc
        return finish(o, mat, smooth=True)

    # ---------------------------------------------------------- materials
    wall = noisy("wall", (0.86, 0.80, 0.70), (0.82, 0.76, 0.66), 3, 0.9)
    ceil_m, _ = principled("ceiling", (0.92, 0.90, 0.86), 0.9)
    floor_m = bricks("floor", (0.42, 0.26, 0.15), (0.52, 0.34, 0.20), (0.20, 0.12, 0.07), 1.1, 0.16, 0.45,
                     plank=True, axes="XY")
    tile_m = bricks("tile", (0.90, 0.92, 0.90), (0.84, 0.88, 0.87), (0.62, 0.62, 0.60), 0.15, 0.075, 0.15)
    cab_m = noisy("cabinet", (0.11, 0.30, 0.33), (0.10, 0.27, 0.30), 4, 0.45)
    cab2_m = noisy("cabinet_up", (0.88, 0.86, 0.80), (0.84, 0.82, 0.76), 4, 0.4)
    quartz = noisy("quartz", (0.93, 0.92, 0.90), (0.80, 0.80, 0.80), 18, 0.18)
    steel, _ = principled("steel", (0.78, 0.78, 0.80), 0.22, 1.0)
    brass, _ = principled("brass", (0.80, 0.58, 0.28), 0.3, 1.0)
    black, _ = principled("black", (0.03, 0.03, 0.035), 0.25, 0.0)
    wood = noisy("wood", (0.55, 0.36, 0.20), (0.45, 0.28, 0.15), 6, 0.5)
    white, _ = principled("white", (0.9, 0.9, 0.88), 0.35)
    red_m, _ = principled("red", (0.75, 0.10, 0.07), 0.35)
    leaf, _ = principled("leaf", (0.12, 0.38, 0.10), 0.6)
    terracotta, _ = principled("terracotta", (0.66, 0.30, 0.17), 0.8)
    orange_m, _ = principled("orange", (0.95, 0.42, 0.04), 0.45)
    lemon_m, _ = principled("lemon", (0.95, 0.80, 0.10), 0.45)
    shade_m, _ = principled("shade", (0.08, 0.17, 0.18), 0.35, 0.6)
    bulb_m, _ = emit("bulb", (1.0, 0.82, 0.55), 18.0)

    # ---------------------------------------------------------- room shell
    X0, X1, Y0, Y1, ZC = -3.4, 3.4, -3.6, 2.6, 2.8
    box("floor", (0, (Y0 + Y1) / 2, -0.05), (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), floor_m, 0)
    box("ceiling", (0, (Y0 + Y1) / 2, ZC + 0.05), (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), ceil_m, 0)
    box("wall_l", (X0 - 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), wall, 0)
    box("wall_r", (X1 + 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), wall, 0)
    box("wall_f", (0, Y0 - 0.05, ZC / 2), (X1 - X0, 0.1, ZC), wall, 0)
    # back wall with a window opening x -0.85..0.85, z 1.12..2.1
    WX, WZ0, WZ1 = 0.85, 1.12, 2.1
    box("wall_b1", ((X0 - WX) / 2, Y1 + 0.05, ZC / 2), (-WX - X0, 0.1, ZC), wall, 0)
    box("wall_b2", ((X1 + WX) / 2, Y1 + 0.05, ZC / 2), (X1 - WX, 0.1, ZC), wall, 0)
    box("wall_b3", (0, Y1 + 0.05, WZ0 / 2), (2 * WX, 0.1, WZ0), wall, 0)
    box("wall_b4", (0, Y1 + 0.05, (WZ1 + ZC) / 2), (2 * WX, 0.1, ZC - WZ1), wall, 0)
    # tiled backsplash between the counter and the upper cabinets
    box("splash_l", ((X0 + 0.9 - WX) / 2 - 0.0, Y1 - 0.005, 1.2), (-WX - X0 - 0.9, 0.01, 0.6), tile_m, 0)
    box("splash_r", ((X1 + WX) / 2, Y1 - 0.005, 1.2), (X1 - WX, 0.01, 0.6), tile_m, 0)
    box("splash_w", (0, Y1 - 0.005, 1.0), (2 * WX, 0.01, 0.2), tile_m, 0)
    # window frame + mullions + sill
    for nm, c, s in (("wf_b", (0, Y1, WZ0), (2 * WX + 0.1, 0.16, 0.05)), ("wf_t", (0, Y1, WZ1), (2 * WX + 0.1, 0.16, 0.05)),
                     ("wf_l", (-WX, Y1, (WZ0 + WZ1) / 2), (0.05, 0.16, WZ1 - WZ0)),
                     ("wf_r", (WX, Y1, (WZ0 + WZ1) / 2), (0.05, 0.16, WZ1 - WZ0)),
                     ("wf_m", (0, Y1 + 0.03, (WZ0 + WZ1) / 2), (0.035, 0.05, WZ1 - WZ0)),
                     ("wf_h", (0, Y1 + 0.03, 1.62), (2 * WX, 0.05, 0.035))):
        box(nm, c, s, white, 0.004)
    box("sill", (0, Y1 - 0.08, WZ0 + 0.02), (2 * WX + 0.25, 0.22, 0.04), white, 0.006)
    # the view outside: a backdrop with sky, a far hill line and blurry trees
    bd = bpy.data.materials.new("outside")
    bd.use_nodes = True
    nt = bd.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 4
    nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.12
    nt.links.new(nz.outputs["Fac"], add.inputs[0])
    nt.links.new(sep.outputs["Z"], add.inputs[2])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.38, (0.20, 0.42, 0.14, 1)
    els[1].position, els[1].color = 0.95, (0.30, 0.55, 0.95, 1)
    e2 = els.new(0.47)
    e2.color = (0.30, 0.55, 0.20, 1)
    e3 = els.new(0.50)
    e3.color = (0.80, 0.88, 1.0, 1)
    nt.links.new(add.outputs[0], ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.2
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, Y1 + 2.5, 1.6), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.name = "outside"
    o.scale = (9, 5, 1)
    o.data.materials.append(bd)
    o.visible_shadow = False

    # ---------------------------------------------------------- back counter run, cabinets, sink, range, fridge
    CB0, CB1 = 2.0, Y1           # back counter depth range
    box("counter_b", (0.45, (CB0 + CB1) / 2, 0.45), (5.9, CB1 - CB0, 0.84), cab_m, 0.004)
    box("counter_b_top", (0.45, (CB0 + CB1) / 2 - 0.02, 0.88), (5.95, CB1 - CB0 + 0.06, 0.04), quartz, 0.004)
    box("kick_b", (0.45, CB0 + 0.06, 0.05), (5.9, 0.02, 0.1), black, 0)
    x = -2.5
    while x < 3.35:
        w = 0.58
        if not (-0.45 < x + w / 2 < 0.45):
            box("door", (x + w / 2, CB0 - 0.006, 0.47), (w - 0.03, 0.012, 0.68), cab_m, 0.004)
            box("handle", (x + w / 2, CB0 - 0.03, 0.74), (0.18, 0.015, 0.015), brass, 0.003)
        x += w
    # sink under the window
    box("sink", (0, 2.3, 0.86), (0.62, 0.42, 0.05), steel, 0.01)
    box("sink_in", (0, 2.3, 0.87), (0.56, 0.36, 0.04), black, 0.004)
    cyl("faucet", (0, 2.52, 1.05), 0.016, 0.34, steel)
    cyl("faucet_arm", (0, 2.42, 1.21), 0.014, 0.22, steel, rot=(math.radians(90), 0, 0))
    # range + hood on the right
    box("cooktop", (2.0, 2.3, 0.905), (0.7, 0.5, 0.012), black, 0.004)
    for dx, dy in ((-0.17, -0.1), (0.17, -0.1), (-0.17, 0.12), (0.17, 0.12)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.006, location=(2.0 + dx, 2.3 + dy, 0.913))
        finish(bpy.context.active_object, steel)
    cyl("pot", (2.17, 2.2, 0.99), 0.11, 0.16, steel, bevel=0.004)
    cyl("pot_lid", (2.17, 2.2, 1.075), 0.115, 0.012, steel)
    cyl("hood", (2.0, 2.35, 1.95), 0.5, 0.4, steel, verts=4, rot=(0, 0, math.radians(45)), r2=0.16)
    box("hood_chimney", (2.0, 2.45, 2.45), (0.3, 0.3, 0.7), steel, 0.004)
    # upper cabinets (left of the window, right of the hood)
    for x0_, x1_ in ((-2.45, -1.0), (1.0, 1.5), (2.5, 3.38)):
        box("upper", ((x0_ + x1_) / 2, Y1 - 0.18, 1.98), (x1_ - x0_, 0.36, 0.86), cab2_m, 0.004)
        n = max(1, round((x1_ - x0_) / 0.48))
        for k in range(n):
            cx = x0_ + (k + 0.5) * (x1_ - x0_) / n
            box("udoor", (cx, Y1 - 0.365, 1.98), ((x1_ - x0_) / n - 0.025, 0.01, 0.8), cab2_m, 0.004)
            box("uhandle", (cx + (0.15 if k % 2 else -0.15) * ((x1_ - x0_) / n / 0.48), Y1 - 0.385, 1.66),
                (0.015, 0.015, 0.14), brass, 0.003)
    # fridge on the left
    box("fridge", (-2.95, 2.15, 1.0), (0.85, 0.85, 2.0), steel, 0.02)
    box("fridge_gap", (-2.95, 1.72, 1.32), (0.84, 0.01, 0.012), black, 0)
    for z0_, z1_ in ((1.38, 1.95), (0.5, 1.2)):
        box("fridge_handle", (-2.64, 1.69, (z0_ + z1_) / 2), (0.025, 0.03, z1_ - z0_), steel, 0.008)
    # ---------------------------------------------------------- clutter on the back counter + sill
    cyl("kettle", (-1.45, 2.3, 1.0), 0.09, 0.2, red_m, bevel=0.01, r2=None)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.012, location=(-1.45, 2.3, 1.12),
                                     rotation=(math.radians(90), 0, 0))
    finish(bpy.context.active_object, black)
    box("toaster", (1.25, 2.33, 0.99), (0.28, 0.17, 0.18), white, 0.03)
    for i, (dx, h_) in enumerate(((0, 0.22), (0.15, 0.18), (0.29, 0.14))):
        cyl("jar", (-2.2 + dx, 2.45, 0.9 + h_ / 2), 0.06, h_, white if i != 1 else steel, bevel=0.005)
        cyl("jar_lid", (-2.2 + dx, 2.45, 0.9 + h_ + 0.01), 0.062, 0.02, wood, bevel=0.004)
    box("board_b", (-0.85, 2.35, 0.915), (0.4, 0.26, 0.025), wood, 0.008)
    for i in range(3):
        sphere("lemon", (-0.95 + i * 0.09, 2.33, 0.955), 0.035, lemon_m, (1, 1, 0.85))
    for i, dx in enumerate((-0.55, 0.0, 0.55)):
        cyl("pot_p", (dx, 2.5, WZ0 + 0.1), 0.065, 0.12, terracotta, r2=0.05)
        for k in range(7):
            a = k / 7 * 2 * math.pi + i
            sphere("leaf", (dx + 0.045 * math.cos(a), 2.5 + 0.045 * math.sin(a), WZ0 + 0.2 + 0.03 * (k % 3)), 0.05,
                   leaf, (1, 1, 1.3))
    # wall clock + picture
    cyl("clock", (X0 + 0.02, 0.3, 2.1), 0.2, 0.03, white, rot=(0, math.radians(90), 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.018, location=(X0 + 0.04, 0.3, 2.1),
                                     rotation=(0, math.radians(90), 0))
    finish(bpy.context.active_object, black)
    box("hand_h", (X0 + 0.05, 0.3, 2.14), (0.005, 0.012, 0.09), black, 0)
    box("hand_m", (X0 + 0.05, 0.36, 2.1), (0.005, 0.12, 0.01), black, 0)
    box("frame", (X1 - 0.02, -0.4, 1.7), (0.03, 0.7, 0.5), wood, 0.006)
    box("art", (X1 - 0.04, -0.4, 1.7), (0.01, 0.6, 0.4), noisy("art", (0.95, 0.6, 0.2), (0.2, 0.5, 0.7), 2, 0.6), 0)

    # ---------------------------------------------------------- the island
    IW, ID = 2.3, 0.95
    box("island", (0, 0, (ISLAND_Z - 0.05) / 2 + 0.02), (IW - 0.08, ID - 0.12, ISLAND_Z - 0.09), cab_m, 0.006)
    box("island_top", (0, 0, ISLAND_Z - 0.025), (IW, ID, 0.05), quartz, 0.008)
    box("island_kick", (0, -ID / 2 + 0.07, 0.05), (IW - 0.1, 0.02, 0.1), black, 0)
    for k in range(4):   # front panels facing the cameras
        cx = -IW / 2 + 0.04 + (k + 0.5) * (IW - 0.08) / 4
        box("ipanel", (cx, -ID / 2 + 0.055, 0.47), ((IW - 0.08) / 4 - 0.05, 0.012, 0.66), cab_m, 0.006)
        box("ipanel_in", (cx, -ID / 2 + 0.05, 0.47), ((IW - 0.08) / 4 - 0.16, 0.008, 0.52), cab_m, 0.004)
    # stools at the island's left end
    for dy in (-0.25, 0.25):
        cyl("stool_seat", (-1.45, dy, 0.68), 0.17, 0.05, wood, bevel=0.01)
        for k in range(4):
            a = k * math.pi / 2 + 0.6
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.014, depth=0.68,
                                                location=(-1.45 + 0.1 * math.cos(a), dy + 0.1 * math.sin(a), 0.33),
                                                rotation=(0.15 * math.sin(a), -0.15 * math.cos(a), 0))
            finish(bpy.context.active_object, black)
    # island clutter: fruit bowl (left), cutting board with a knife-free chopped lemon (right)
    lathe("fruitbowl", [(0.05, 0.0), (0.11, 0.02), (0.15, 0.07), (0.145, 0.075), (0.105, 0.03), (0.045, 0.008)], wood,
          (-0.82, -0.2, ISLAND_Z))
    for k, (dx, dy) in enumerate(((0, 0), (0.07, 0.04), (-0.06, 0.05), (0.02, -0.07), (-0.05, -0.04))):
        sphere("orange", (-0.82 + dx, -0.2 + dy, ISLAND_Z + 0.07 + (0.03 if k == 0 else 0)), 0.042, orange_m)
    box("board_i", (0.78, -0.22, ISLAND_Z + 0.012), (0.34, 0.22, 0.024), wood, 0.008)
    sphere("lemon_half", (0.74, -0.24, ISLAND_Z + 0.03), 0.035, lemon_m, (1, 1, 0.5))
    # pendant lamps above the island
    for dx in (-0.65, 0.0, 0.65):
        cyl("cord", (dx, 0, (2.0 + ZC) / 2), 0.004, ZC - 2.0, black, verts=8)
        lathe("shade", [(0.02, 0.2), (0.05, 0.18), (0.13, 0.04), (0.14, 0.0), (0.135, 0.0), (0.125, 0.04),
                        (0.045, 0.175), (0.015, 0.19)], shade_m, (dx, 0, 1.84))
        sphere("bulb", (dx, 0, 1.87), 0.045, bulb_m)

    # ---------------------------------------------------------- the science props (animated by update())
    D = {}
    bx, by, bz = BOWL
    # frosting stainless bowl: steel -> rough white frost by a noise mask driven by the "frost" value node
    bm_ = bpy.data.materials.new("bowl")
    bm_.use_nodes = True
    nt = bm_.node_tree
    b1 = nt.nodes["Principled BSDF"]
    b1.inputs["Base Color"].default_value = (0.85, 0.86, 0.88, 1)
    b1.inputs["Metallic"].default_value = 1.0
    b1.inputs["Roughness"].default_value = 0.16
    b2 = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b2.inputs["Base Color"].default_value = (0.93, 0.96, 1.0, 1)
    b2.inputs["Roughness"].default_value = 0.75
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 60
    nz.inputs["Detail"].default_value = 8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    geo = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], geo.inputs[0])
    hgt = nt.nodes.new("ShaderNodeMath")       # frost creeps up from the bottom: mask = noise + frost*1.6 - z*4
    hgt.operation = "MULTIPLY_ADD"
    hgt.inputs[1].default_value = -4.0
    frost_v = nt.nodes.new("ShaderNodeValue")
    frost_v.outputs[0].default_value = 0.0
    fr2 = nt.nodes.new("ShaderNodeMath")
    fr2.operation = "MULTIPLY"
    fr2.inputs[1].default_value = 1.6
    nt.links.new(frost_v.outputs[0], fr2.inputs[0])
    nt.links.new(geo.outputs["Z"], hgt.inputs[0])
    nt.links.new(fr2.outputs[0], hgt.inputs[2])
    s1 = nt.nodes.new("ShaderNodeMath")
    s1.operation = "ADD"
    nt.links.new(nz.outputs["Fac"], s1.inputs[0])
    nt.links.new(hgt.outputs[0], s1.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.85
    mr.inputs["From Max"].default_value = 1.0
    nt.links.new(s1.outputs[0], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs[0], mx.inputs[0])
    nt.links.new(b1.outputs[0], mx.inputs[1])
    nt.links.new(b2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    D["frost"] = frost_v
    prof = [(0.0, 0.0), (BOWL_R0 + 0.005, 0.0), (BOWL_R0 + 0.02, 0.006), (BOWL_R1 + 0.004, BOWL_H),
            (BOWL_R1 + 0.012, BOWL_H + 0.004), (BOWL_R1 + 0.008, BOWL_H + 0.009), (BOWL_R1 - 0.002, BOWL_H + 0.004),
            (BOWL_R0 + 0.01, 0.008), (0.0, 0.008)]
    lathe("bowl", prof, bm_, (bx, by, bz), 64)
    # meltwater: a disc that rises and widens with the bowl's slope
    water_m, wb = principled("water", (0.75, 0.86, 0.92), 0.05)
    wb.inputs["Transmission Weight"].default_value = 0.9
    wb.inputs["IOR"].default_value = 1.33
    cyl("water", (bx, by, bz + 0.012), 1.0, 0.004, water_m, verts=48)
    D["water"] = bpy.context.active_object
    # ice cubes: rounded, glassy, slightly blue
    ice_m, ib = principled("ice", (0.62, 0.84, 1.0), 0.18)
    ib.inputs["Transmission Weight"].default_value = 0.5
    try:
        ib.inputs["Coat Weight"].default_value = 0.6
    except KeyError:
        pass
    ib.inputs["IOR"].default_value = 1.31
    nzi = ice_m.node_tree.nodes.new("ShaderNodeTexNoise")
    nzi.inputs["Scale"].default_value = 40
    bmp = ice_m.node_tree.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.15
    ice_m.node_tree.links.new(nzi.outputs["Fac"], bmp.inputs["Height"])
    ice_m.node_tree.links.new(bmp.outputs["Normal"], ib.inputs["Normal"])
    # salt grains: tiny boxes on top of each cube; each grain carries a random 'order' in its UV.x,
    # and the shader shows it only while order < the 'salt' value node
    salt_m = bpy.data.materials.new("salt")
    salt_m.use_nodes = True
    nt = salt_m.node_tree
    sb = nt.nodes["Principled BSDF"]
    sb.inputs["Base Color"].default_value = (1, 1, 1, 1)
    sb.inputs["Roughness"].default_value = 0.35
    uv = nt.nodes.new("ShaderNodeUVMap")
    sepu = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs[0], sepu.inputs[0])
    salt_v = nt.nodes.new("ShaderNodeValue")
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    nt.links.new(sepu.outputs["X"], lt.inputs[0])
    nt.links.new(salt_v.outputs[0], lt.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lt.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(sb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    D["salt"] = salt_v
    import bmesh
    cubes = []
    for i, rest in enumerate(CUBES):
        bpy.ops.mesh.primitive_cube_add(size=CUBE, location=rest[:3])
        o = bpy.context.active_object
        o.name = f"ice{i}"
        finish(o, ice_m, 0.007)
        o.modifiers["bev"].segments = 4
        # grains
        me = bpy.data.meshes.new(f"salt{i}")
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        for g in range(34):
            gx, gy = rnd.uniform(-0.45, 0.45) * CUBE, rnd.uniform(-0.45, 0.45) * CUBE
            s = rnd.uniform(0.0025, 0.0042)
            order = rnd.random()
            res = bmesh.ops.create_cube(bm, size=s)
            rz = rnd.uniform(0, math.pi)
            for v in res["verts"]:
                x_, y_, z_ = v.co
                v.co = (gx + x_ * math.cos(rz) - y_ * math.sin(rz), gy + x_ * math.sin(rz) + y_ * math.cos(rz),
                        CUBE / 2 + z_ + 0.001)
            for f in {f for v in res["verts"] for f in v.link_faces}:
                for lp in f.loops:
                    lp[uvl].uv = (order, 0)
        bm.to_mesh(me)
        bm.free()
        g_o = bpy.data.objects.new(f"salt{i}", me)
        coll.objects.link(g_o)
        g_o.data.materials.append(salt_m)
        g_o.parent = o
        cubes.append(o)
    D["cubes"] = cubes
    # thermometer: glass tube, red column scaled to the temperature, tick rings, a blue ring at 0 C
    glass_m, gb = principled("glass", (0.95, 0.97, 1.0), 0.12)
    gb.inputs["Transmission Weight"].default_value = 1.0
    gb.inputs["IOR"].default_value = 1.12
    tx, ty = THERMO
    cyl("tube", (tx, ty, (bz + 0.03 + 1.30) / 2), 0.011, 1.30 - bz - 0.03, glass_m, verts=24)
    sphere("tube_cap", (tx, ty, 1.30), 0.011, glass_m)
    col_m, colem = emit("thermo_red", (0.95, 0.08, 0.05), 2.5)
    sphere("bulb_red", (tx, ty, bz + 0.03), 0.013, col_m)
    cyl("column", (tx, ty, 0.5), 0.0045, 1.0, col_m, verts=16)
    D["column"] = bpy.context.active_object
    tick_m, _ = principled("tick", (0.05, 0.05, 0.06), 0.4)
    blue_m, _ = emit("zero_ring", (0.2, 0.65, 1.0), 4.0)
    for T in range(-20, 31, 10):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0118, minor_radius=0.0016 if T else 0.0024,
                                         location=(tx, ty, temp_z(T)))
        finish(bpy.context.active_object, blue_m if T == 0 else tick_m)
    cyl("thermo_clip", (tx, ty, 1.215), 0.016, 0.03, steel)
    # the soda bottle (amber cola glass, red label, red cap)
    bottle_m, bb = principled("bottle", (0.30, 0.12, 0.04), 0.05)
    bb.inputs["Transmission Weight"].default_value = 0.7
    prof = [(0.0, 0.0), (0.03, 0.0), (0.033, 0.01), (0.033, 0.13), (0.03, 0.16), (0.016, 0.205), (0.0135, 0.235),
            (0.0145, 0.24), (0.0, 0.24)]
    bot = lathe("bottle", prof, bottle_m, (BOTTLE[0], BOTTLE[1], bz + 0.009), 40)
    lab = cyl("label", (BOTTLE[0], BOTTLE[1], bz + 0.009 + 0.075), 0.0337, 0.06, red_m, verts=40)
    cap = cyl("cap", (BOTTLE[0], BOTTLE[1], bz + 0.009 + 0.245), 0.0155, 0.014, red_m, verts=24)
    D["bottle"] = [bot, lab, cap]
    # soda puddles after the spray
    soda_m, sdb = principled("soda", (0.22, 0.08, 0.02), 0.04)
    pud = []
    for (px, py, pz, r) in ((-0.45, -0.1, ISLAND_Z + 0.001, 0.16), (-0.75, 0.25, ISLAND_Z + 0.001, 0.12),
                            (0.3, 0.2, ISLAND_Z + 0.001, 0.1), (-0.6, -0.75, 0.002, 0.3), (-0.2, 0.9, 0.002, 0.25)):
        cyl("puddle", (px, py, pz), r, 0.002, soda_m, verts=32)
        p = bpy.context.active_object
        p.scale = (1.0, 0.75 + rnd.random() * 0.3, 1)
        pud.append((p, p.scale.copy()))
    D["puddles"] = pud
    return D


def update(D, st):
    """Apply the bowl state (story.bowl_state) for this frame."""
    D["frost"].outputs[0].default_value = st["frost"]
    D["salt"].outputs[0].default_value = st["salt"]
    bx, by, bz = BOWL
    melt = st["melt"]
    for i, o in enumerate(D["cubes"]):
        p = st["cubes"][i]
        if p is None:
            o.hide_render = True
            for ch in o.children:
                ch.hide_render = True
            continue
        o.hide_render = False
        for ch in o.children:
            ch.hide_render = False
        (x, y, z), (rx, ry, rz) = p
        s = 1.0 - 0.48 * melt * (0.8 + 0.4 * ((i * 37) % 10) / 10)
        o.location = (x, y, z - (1 - s) * CUBE * 0.5)
        o.rotation_euler = (rx, ry, rz)
        o.scale = (s, s, s * (1 - 0.15 * melt))
    wz = bz + 0.012 + st["water"]
    r = bowl_r(wz) - 0.004
    D["water"].location = (bx, by, wz)
    D["water"].scale = (r, r, 1)
    D["water"].hide_render = st["water"] <= 0.0005
    top = temp_z(st["temp"])
    zb = bz + 0.03
    D["column"].location = (THERMO[0], THERMO[1], (zb + top) / 2)
    D["column"].scale = (1, 1, top - zb)
    for o in D["bottle"]:
        o.hide_render = not st["bottle"]
    for p, sc in D["puddles"]:
        k = st["puddle"]
        p.hide_render = k <= 0.01
        p.scale = (sc[0] * max(k, 0.01), sc[1] * max(k, 0.01), 1)


def lights(scene):
    import bpy
    from mathutils import Vector
    w = bpy.data.worlds.new("room")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.95, 0.88, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.35

    def add(name, kind, loc, energy, col=(1, 1, 1), size=1.0, aim=None, size_y=None):
        L = bpy.data.lights.new(name, kind)
        L.energy = energy
        L.color = col
        if kind == "AREA":
            L.shape = "RECTANGLE"
            L.size = size
            L.size_y = size_y or size
        o = bpy.data.objects.new(name, L)
        bpy.context.collection.objects.link(o)
        o.location = loc
        if aim is not None:
            d = Vector(aim) - Vector(loc)
            o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return o

    # sunlight through the window: low, so it rakes across the island and the bros cast shadows toward camera
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.5
    sun.angle = math.radians(2.0)
    sun.color = (1.0, 0.90, 0.74)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    d = Vector((-0.25, -1.0, -0.47))
    so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    add("ceiling_soft", "AREA", (0, 0.2, 2.75), 220, (1.0, 0.93, 0.84), 2.6, (0, 0.2, 0), 1.8)
    add("fill_front", "AREA", (0.3, -3.2, 2.0), 160, (0.92, 0.95, 1.0), 2.0, (0, 0.6, 1.1), 1.2)
    add("window_glow", "AREA", (0, 2.5, 1.6), 90, (0.85, 0.92, 1.0), 1.6, (0, 0, 1.0), 1.0)
    for dx in (-0.65, 0.0, 0.65):
        add("pendant", "POINT", (dx, 0, 1.86), 12, (1.0, 0.8, 0.55)).data.shadow_soft_size = 0.04
