"""TaleBros #8: the 3D engineering workshop for "The corner that kept cracking".

Layout (metres, z up): the WORKBENCH is centred at the origin (top at BENCH_Z); the bros stand behind it at y=BRO_Y
facing -Y (toward the cameras): Theo (left), Rex (middle), Jax (right). On the bench: the load TEST RIG (right of
centre) with a steel L-bracket bolted to its column and a hydraulic ram that pushes down on the bracket's free end;
two HOLOGRAM projectors (left) that show the stress simulation of a sharp-cornered and a rounded-corner bracket;
a pile of cracked brackets (right), a CAD monitor, tools. Brick back wall with a big steel window, pegboard, shelves,
drill press, tool chest, fluorescent lamps. Pure-python constants/helpers are shared with story.py; build() needs bpy.
"""
import math, random

BENCH_Z = 0.92
BRO_Y = 0.8
T_BR, L_BR, W_BR, R_FIL = 0.022, 0.14, 0.05, 0.032    # bracket: plate thickness, leg length, width, fillet radius
BR = (0.25, -0.05, 1.05)                              # rig bracket: outer corner (vertical leg up, foot along +x)
CORNER = (BR[0] + T_BR, BR[1], BR[2] + T_BR)          # the inner corner (where it cracks)
RAM_X = BR[0] + L_BR - 0.022
PAD_UP, PAD_DOWN = 1.215, BR[2] + T_BR                # ram pad bottom height: retracted / touching the bracket
HS = 1.6                                              # hologram scale
HOLO = {"sharp": (-0.74, -0.14, 1.03), "round": (-0.30, -0.14, 1.03)}   # hologram bracket outer corners
HT, HL = T_BR * HS, L_BR * HS


def holo_corner(kind):
    x, y, z = HOLO[kind]
    if kind == "sharp":
        return (x + HT, y, z + HT)
    r = R_FIL * HS * (1 - 1 / math.sqrt(2))
    return (x + HT + r, y, z + HT + r)


def profile(R, L=L_BR, t=T_BR, n=14):
    """L-bracket outline in the XZ plane (outer corner at the origin); R = inner fillet radius (0 = sharp)."""
    pts = [(0.0, 0.0), (L, 0.0), (L, t)]
    if R <= 0:
        pts.append((t, t))
    else:
        cx, cz = t + R, t + R
        for k in range(n + 1):
            a = math.radians(270 - 90 * k / n)
            pts.append((cx + R * math.cos(a), cz + R * math.sin(a)))
    pts += [(t, L), (0.0, L)]
    return pts


def build(seed=8):
    import bpy
    import bmesh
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
    concrete = noisy("concrete", (0.42, 0.42, 0.41), (0.33, 0.33, 0.33), 5, 0.75)
    brick_m = bricks("brick", (0.50, 0.20, 0.13), (0.42, 0.16, 0.11), (0.62, 0.60, 0.56), 0.24, 0.07, 0.85)
    block_m = bricks("block", (0.70, 0.73, 0.74), (0.66, 0.69, 0.70), (0.58, 0.60, 0.60), 0.4, 0.2, 0.8)
    ceil_m, _ = principled("ceiling", (0.55, 0.56, 0.58), 0.8)
    steel, _ = principled("steel", (0.62, 0.63, 0.65), 0.3, 1.0)
    dark_steel, _ = principled("dark_steel", (0.18, 0.19, 0.21), 0.4, 0.9)
    rig_paint, _ = principled("rig_paint", (0.85, 0.22, 0.01), 0.45)      # safety-orange test frame
    blue_paint, _ = principled("blue_paint", (0.10, 0.25, 0.55), 0.4)
    red_paint, _ = principled("red_paint", (0.70, 0.07, 0.05), 0.35)
    black, _ = principled("black", (0.03, 0.03, 0.035), 0.35)
    white, _ = principled("white", (0.92, 0.92, 0.90), 0.4)
    wood = noisy("wood", (0.62, 0.42, 0.24), (0.50, 0.32, 0.17), 7, 0.5)
    ply = noisy("ply", (0.72, 0.58, 0.40), (0.64, 0.50, 0.33), 10, 0.7)
    peg = noisy("pegboard", (0.55, 0.40, 0.26), (0.50, 0.36, 0.23), 30, 0.8)
    cardboard = noisy("cardboard", (0.62, 0.45, 0.27), (0.55, 0.39, 0.22), 9, 0.85)
    yellow_m, _ = principled("yellow", (0.95, 0.70, 0.05), 0.4)
    green_m, _ = principled("green", (0.15, 0.45, 0.20), 0.5)
    rubber, _ = principled("rubber", (0.05, 0.05, 0.05), 0.8)
    marker, _ = principled("marker", (0.08, 0.15, 0.55), 0.5)
    marker_r, _ = principled("marker_r", (0.75, 0.08, 0.06), 0.5)
    tube_m, tube_em = emit("tube", (0.92, 0.96, 1.0), 14.0)
    screen_m = bpy.data.materials.new("cad_screen")
    screen_m.use_nodes = True
    nt = screen_m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br_ = nt.nodes.new("ShaderNodeTexBrick")           # blueprint grid
    br_.inputs["Color1"].default_value = (0.05, 0.22, 0.55, 1)
    br_.inputs["Color2"].default_value = (0.05, 0.22, 0.55, 1)
    br_.inputs["Mortar"].default_value = (0.5, 0.8, 1.0, 1)
    br_.inputs["Scale"].default_value = 14
    br_.inputs["Mortar Size"].default_value = 0.012
    br_.offset = 0.0
    nt.links.new(tc.outputs["UV"], br_.inputs["Vector"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.0
    nt.links.new(br_.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])

    # ---------------------------------------------------------- room shell
    X0, X1, Y0, Y1, ZC = -3.6, 3.6, -3.8, 2.7, 3.3
    box("floor", (0, (Y0 + Y1) / 2, -0.05), (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), concrete, 0)
    box("ceiling", (0, (Y0 + Y1) / 2, ZC + 0.05), (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), ceil_m, 0)
    box("wall_l", (X0 - 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), block_m, 0)
    box("wall_r", (X1 + 0.05, (Y0 + Y1) / 2, ZC / 2), (0.1, Y1 - Y0, ZC), block_m, 0)
    box("wall_f", (0, Y0 - 0.05, ZC / 2), (X1 - X0, 0.1, ZC), block_m, 0)
    # brick back wall with a wide steel-framed window x -1.3..1.3, z 1.25..2.75
    WX, WZ0, WZ1 = 1.3, 1.25, 2.75
    box("wall_b1", ((X0 - WX) / 2, Y1 + 0.05, ZC / 2), (-WX - X0, 0.1, ZC), brick_m, 0)
    box("wall_b2", ((X1 + WX) / 2, Y1 + 0.05, ZC / 2), (X1 - WX, 0.1, ZC), brick_m, 0)
    box("wall_b3", (0, Y1 + 0.05, WZ0 / 2), (2 * WX, 0.1, WZ0), brick_m, 0)
    box("wall_b4", (0, Y1 + 0.05, (WZ1 + ZC) / 2), (2 * WX, 0.1, ZC - WZ1), brick_m, 0)
    for k in range(7):                                     # steel window grid
        x = -WX + k * (2 * WX) / 6
        box("mull", (x, Y1 + 0.02, (WZ0 + WZ1) / 2), (0.04, 0.06, WZ1 - WZ0), dark_steel, 0.003)
    for k in range(5):
        z = WZ0 + k * (WZ1 - WZ0) / 4
        box("tran", (0, Y1 + 0.02, z), (2 * WX, 0.06, 0.04), dark_steel, 0.003)
    box("sill", (0, Y1 - 0.06, WZ0 - 0.02), (2 * WX + 0.2, 0.16, 0.05), concrete, 0.006)
    # the view outside: sky + far industrial skyline
    bd = bpy.data.materials.new("outside")
    bd.use_nodes = True
    nt = bd.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4.0
    nz.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.1
    nt.links.new(nz.outputs["Fac"], add.inputs[0])
    nt.links.new(sep.outputs["Z"], add.inputs[2])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.40, (0.30, 0.32, 0.36, 1)
    els[1].position, els[1].color = 0.95, (0.45, 0.65, 0.95, 1)
    e2 = els.new(0.50)
    e2.color = (0.40, 0.42, 0.46, 1)
    e3 = els.new(0.53)
    e3.color = (0.95, 0.85, 0.70, 1)
    nt.links.new(add.outputs[0], ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.4
    out_em = em
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, Y1 + 3.0, 2.0), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.name = "outside"
    o.scale = (12, 6, 1)
    o.data.materials.append(bd)
    o.visible_shadow = False
    # exposed ceiling beams + ducts
    for y in (-2.0, -0.5, 1.0, 2.4):
        box("beam", (0, y, ZC - 0.12), (X1 - X0, 0.14, 0.24), dark_steel, 0.004)
    cyl("duct", (-2.2, 0.0, ZC - 0.4), 0.18, Y1 - Y0, steel, rot=(math.radians(90), 0, 0))

    # ---------------------------------------------------------- back wall: pegboard + tools, whiteboard, shelves
    box("pegboard", (-2.1, Y1 - 0.03, 1.55), (1.9, 0.03, 1.0), peg, 0.004)
    for i in range(6):                                       # wrenches (graduated)
        x = -2.85 + i * 0.09
        ln = 0.18 + i * 0.03
        box("wrench", (x, Y1 - 0.06, 1.62), (0.022, 0.012, ln), steel, 0.004)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.008, location=(x, Y1 - 0.06, 1.62 + ln / 2 + 0.015),
                                         rotation=(math.radians(90), 0, 0))
        finish(bpy.context.active_object, steel)
    for i, (x, col) in enumerate(((-2.18, red_paint), (-2.02, yellow_m), (-1.86, blue_paint))):   # screwdrivers
        cyl("sd_handle", (x, Y1 - 0.06, 1.78), 0.016, 0.1, col)
        cyl("sd_shaft", (x, Y1 - 0.06, 1.66), 0.004, 0.16, steel, verts=8)
    box("hammer_h", (-1.6, Y1 - 0.06, 1.6), (0.03, 0.025, 0.32), wood, 0.006)
    box("hammer_head", (-1.6, Y1 - 0.06, 1.77), (0.14, 0.035, 0.04), dark_steel, 0.006)
    box("saw", (-1.38, Y1 - 0.055, 1.48), (0.12, 0.008, 0.4), steel, 0.002)
    box("saw_h", (-1.38, Y1 - 0.06, 1.72), (0.1, 0.03, 0.09), red_paint, 0.01)
    cyl("tape", (-2.6, Y1 - 0.07, 1.3), 0.05, 0.04, yellow_m, rot=(math.radians(90), 0, 0), bevel=0.006)
    box("clamp", (-2.3, Y1 - 0.06, 1.3), (0.2, 0.02, 0.025), blue_paint, 0.004)
    box("clamp2", (-2.3, Y1 - 0.06, 1.22), (0.02, 0.02, 0.18), steel, 0.004)
    # whiteboard with the failed design sketched + tally of failures
    box("wb", (1.95, Y1 - 0.03, 1.75), (1.2, 0.03, 0.8), white, 0.006)
    box("wb_frame", (1.95, Y1 - 0.02, 1.75), (1.24, 0.02, 0.84), steel, 0.004)
    for (cx, cz, sx, sz) in ((1.55, 1.9, 0.02, 0.3), (1.69, 1.76, 0.3, 0.02)):     # the L sketch
        box("sk", (cx, Y1 - 0.048, cz), (sx, 0.004, sz), marker, 0)
    for k in range(7):                                       # tally marks
        x = 2.05 + k * 0.05 + (0.03 if k > 4 else 0)
        box("tally", (x, Y1 - 0.048, 1.9), (0.012, 0.004, 0.14), marker_r, 0)
    box("tally_x", (2.16, Y1 - 0.048, 1.9), (0.26, 0.004, 0.012), marker_r, 0).rotation_euler = (0, math.radians(-25), 0)
    box("wb_tray", (1.95, Y1 - 0.07, 1.33), (1.0, 0.06, 0.02), steel, 0.003)
    # metal shelving unit on the right with boxes and cans
    for dx in (2.75, 3.45):
        for dy in (Y1 - 0.5, Y1 - 0.06):
            box("shelf_post", (dx, dy, 1.0), (0.04, 0.04, 2.0), blue_paint, 0.004)
    for z in (0.15, 0.7, 1.25, 1.8):
        box("shelf", (3.1, Y1 - 0.28, z), (0.74, 0.48, 0.025), steel, 0.004)
        x = 2.82
        while x < 3.35:
            w = rnd.uniform(0.12, 0.22)
            if rnd.random() < 0.65:
                h = rnd.uniform(0.12, 0.3)
                box("crate", (x + w / 2, Y1 - 0.28, z + 0.013 + h / 2), (w - 0.02, 0.36, h), cardboard, 0.006)
            else:
                cyl("can", (x + w / 2, Y1 - 0.3, z + 0.1), 0.06, 0.18, rnd.choice((red_paint, blue_paint, white)),
                    bevel=0.004)
            x += w
    # drill press (back right)
    box("dp_base", (1.2, 2.25, 0.05), (0.4, 0.5, 0.1), dark_steel, 0.01)
    cyl("dp_col", (1.2, 2.4, 0.95), 0.04, 1.8, steel)
    box("dp_head", (1.2, 2.25, 1.75), (0.28, 0.5, 0.3), green_m, 0.03)
    box("dp_motor", (1.2, 2.5, 1.95), (0.22, 0.24, 0.2), green_m, 0.03)
    cyl("dp_chuck", (1.2, 2.08, 1.52), 0.03, 0.14, steel)
    cyl("dp_table", (1.2, 2.1, 1.05), 0.17, 0.03, dark_steel)
    for k in range(3):
        a = k * 2 * math.pi / 3
        cyl("dp_lever", (1.36 + 0.08 * math.cos(a), 2.2, 1.7 + 0.08 * math.sin(a)), 0.008, 0.18, steel,
            rot=(0, math.radians(90) - a, 0), verts=8)
    # red rolling tool chest (back left)
    box("chest", (-0.95, 2.35, 0.55), (0.75, 0.48, 1.0), red_paint, 0.01)
    for k in range(6):
        z = 0.2 + k * 0.15
        box("drawer", (-0.95, 2.105, z), (0.7, 0.012, 0.13), red_paint, 0.004)
        box("dhandle", (-0.95, 2.09, z + 0.04), (0.4, 0.015, 0.012), steel, 0.003)
    for dx in (-1.25, -0.65):
        cyl("caster", (dx, 2.2, 0.03), 0.03, 0.04, rubber, rot=(0, math.radians(90), 0))
    # metal stock leaning on the left wall + a broom
    for k in range(6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.012 + 0.004 * (k % 2), depth=2.0,
                                            location=(X0 + 0.15 + 0.02 * k, 1.2 + 0.05 * k, 1.0),
                                            rotation=(0.0, 0.12, 0.0))
        finish(bpy.context.active_object, steel)

    # ---------------------------------------------------------- the workbench
    IW, ID = 2.5, 0.92
    box("bench_top", (0, 0, BENCH_Z - 0.03), (IW, ID, 0.06), wood, 0.006)
    for dx in (-IW / 2 + 0.08, IW / 2 - 0.08):
        for dy in (-ID / 2 + 0.07, ID / 2 - 0.07):
            box("leg", (dx, dy, (BENCH_Z - 0.06) / 2), (0.06, 0.06, BENCH_Z - 0.06), dark_steel, 0.004)
    box("bench_shelf", (0, 0, 0.22), (IW - 0.1, ID - 0.1, 0.03), ply, 0.004)
    box("apron", (0, -ID / 2 + 0.03, BENCH_Z - 0.1), (IW - 0.04, 0.03, 0.1), dark_steel, 0.003)
    for k in range(4):                                       # boxes on the lower shelf
        box("bin", (-0.9 + k * 0.6, -0.05, 0.33), (0.4, 0.5, 0.2), (blue_paint, cardboard, red_paint, cardboard)[k], 0.01)
    # vise on the right end
    box("vise_base", (1.05, -0.2, BENCH_Z + 0.03), (0.16, 0.2, 0.06), blue_paint, 0.008)
    box("vise_jaw1", (1.05, -0.27, BENCH_Z + 0.11), (0.18, 0.05, 0.1), blue_paint, 0.008)
    box("vise_jaw2", (1.05, -0.14, BENCH_Z + 0.11), (0.18, 0.05, 0.1), blue_paint, 0.008)
    cyl("vise_screw", (1.05, -0.38, BENCH_Z + 0.1), 0.01, 0.2, steel, rot=(math.radians(90), 0, 0))
    cyl("vise_bar", (1.05, -0.48, BENCH_Z + 0.1), 0.007, 0.2, steel, rot=(0, math.radians(90), 0))
    # CAD monitor at the back-left, keyboard
    box("mon_stand", (-1.08, 0.3, BENCH_Z + 0.12), (0.05, 0.05, 0.24), dark_steel, 0.004)
    box("mon_foot", (-1.08, 0.3, BENCH_Z + 0.01), (0.2, 0.16, 0.02), dark_steel, 0.004)
    box("mon", (-1.08, 0.27, BENCH_Z + 0.36), (0.40, 0.03, 0.28), black, 0.008)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.08, 0.252, BENCH_Z + 0.36), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.scale = (0.37, 0.25, 1)
    o.data.materials.append(screen_m)
    box("kbd", (-0.95, 0.05, BENCH_Z + 0.012), (0.36, 0.12, 0.02), dark_steel, 0.004)
    # clutter: calipers, bolt tray, mug, safety glasses, pencil + notepad
    box("notepad", (-0.45, 0.22, BENCH_Z + 0.004), (0.15, 0.21, 0.008), white, 0.002)
    box("caliper", (0.0, -0.3, BENCH_Z + 0.004), (0.2, 0.025, 0.006), steel, 0.002)
    box("bolt_tray", (-0.05, 0.25, BENCH_Z + 0.02), (0.2, 0.12, 0.04), dark_steel, 0.004)
    for k in range(9):
        cyl("bolt", (-0.12 + (k % 3) * 0.06, 0.22 + (k // 3) * 0.03, BENCH_Z + 0.042), 0.008, 0.012, steel, verts=6)
    lathe("mug", [(0.0, 0.0), (0.038, 0.0), (0.04, 0.1), (0.036, 0.1), (0.034, 0.008), (0.0, 0.008)], white,
          (1.0, 0.25, BENCH_Z))
    # fluorescent fixtures above the bench (hung on chains)
    for dx in (-0.75, 0.75):
        box("fix", (dx, 0.0, 2.55), (1.2, 0.18, 0.06), white, 0.008)
        cyl("tube1", (dx, -0.04, 2.51), 0.014, 1.1, tube_m, rot=(0, math.radians(90), 0), verts=12)
        cyl("tube2", (dx, 0.04, 2.51), 0.014, 1.1, tube_m, rot=(0, math.radians(90), 0), verts=12)
        for ex in (-0.5, 0.5):
            cyl("chain", (dx + ex, 0, (2.58 + ZC - 0.24) / 2), 0.005, ZC - 0.24 - 2.58, steel, verts=6)

    # ---------------------------------------------------------- the test rig (animated ram + bracket)
    D = {"emitters": [(tube_em, 14.0), (out_em, 2.4)]}
    bx, by, bz = BR
    box("rig_base", (0.34, by, BENCH_Z + 0.02), (0.36, 0.2, 0.04), rig_paint, 0.006)
    box("rig_col", (bx - 0.025, by, (BENCH_Z + 1.47) / 2), (0.05, 0.1, 1.47 - BENCH_Z), rig_paint, 0.006)
    box("rig_col2", (0.49, by, (BENCH_Z + 1.47) / 2), (0.04, 0.08, 1.47 - BENCH_Z), rig_paint, 0.006)
    box("rig_beam", (0.36, by, 1.47), (0.32, 0.1, 0.05), rig_paint, 0.006)
    box("mount_plate", (bx - 0.004, by, bz + 0.08), (0.008, 0.08, 0.18), dark_steel, 0.002)
    cyl("ram_body", (RAM_X, by, 1.38), 0.032, 0.14, steel, bevel=0.004)
    cyl("ram_cap", (RAM_X, by, 1.452), 0.036, 0.02, dark_steel)
    cyl("ram_rod", (RAM_X, by, 0.5), 0.012, 1.0, steel)
    D["rod"] = bpy.context.active_object
    cyl("ram_pad", (RAM_X, by, 1.2), 0.024, 0.014, dark_steel, bevel=0.002)
    D["pad"] = bpy.context.active_object
    # hydraulic hose: a few segments arcing from the ram body to the control box
    hose = [(RAM_X + 0.03, by, 1.42), (0.5, by + 0.04, 1.44), (0.58, by + 0.08, 1.3), (0.62, by + 0.1, 1.05), (0.62, by + 0.1, BENCH_Z + 0.08)]
    for a, b in zip(hose, hose[1:]):
        a, b = Vector(a), Vector(b)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.008, depth=(b - a).length, location=(a + b) / 2)
        o = bpy.context.active_object
        o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        finish(o, rubber, smooth=True)
    box("ctrl", (0.62, by + 0.1, BENCH_Z + 0.06), (0.12, 0.12, 0.12), dark_steel, 0.01)
    cyl("ctrl_btn", (0.62, by + 0.035, BENCH_Z + 0.08), 0.02, 0.02, red_paint, rot=(math.radians(90), 0, 0))
    cyl("gauge", (0.49, by - 0.045, 1.32), 0.035, 0.015, white, rot=(math.radians(90), 0, 0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.005, location=(0.49, by - 0.053, 1.32),
                                     rotation=(math.radians(90), 0, 0))
    finish(bpy.context.active_object, steel)
    box("gauge_needle", (0.49, by - 0.055, 1.33), (0.004, 0.002, 0.026), marker_r, 0)
    D["needle"] = bpy.context.active_object

    def l_mesh(name, R, scale=1.0):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        prof = [(x * scale, z * scale) for x, z in profile(R)]
        w = W_BR * scale
        f = [bm.verts.new((x, -w / 2, z)) for x, z in prof]
        b = [bm.verts.new((x, w / 2, z)) for x, z in prof]
        bm.faces.new(f[::-1])
        bm.faces.new(b)
        n = len(prof)
        for k in range(n):
            bm.faces.new((f[k], f[(k + 1) % n], b[(k + 1) % n], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        return me

    def crack_mesh(name, scale=1.0, width=W_BR):
        """Jagged dark wedge from the inner corner along local +X (rotated into the plate by the caller)."""
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        L_ = 0.034 * scale
        zz = [(0, 0.0022), (0.25, 0.0016), (0.45, 0.0019), (0.7, 0.001), (1.0, 0.0)]
        jig = [0, 0.0015, -0.0012, 0.0012, 0]
        top = [(u * L_, jig[i] * scale + h * scale) for i, (u, h) in enumerate(zz)]
        bot = [(u * L_, jig[i] * scale - h * scale) for i, (u, h) in enumerate(zz)]
        poly_ = top + bot[::-1][1:-1]
        w = width * scale / 2 + 0.0015
        f = [bm.verts.new((x, -w, z)) for x, z in poly_]
        b = [bm.verts.new((x, w, z)) for x, z in poly_]
        bm.faces.new(f[::-1])
        bm.faces.new(b)
        n = len(poly_)
        for k in range(n):
            bm.faces.new((f[k], f[(k + 1) % n], b[(k + 1) % n], b[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        return me

    def obj(name, me, mat, loc, rot=(0, 0, 0), bevel=0.0):
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.location = loc
        o.rotation_euler = rot
        return finish(o, mat, bevel)

    bracket_m, bkb = principled("bracket", (0.70, 0.71, 0.73), 0.32, 1.0)
    nzb = bracket_m.node_tree.nodes.new("ShaderNodeTexNoise")
    nzb.inputs["Scale"].default_value = 300
    bmpb = bracket_m.node_tree.nodes.new("ShaderNodeBump")
    bmpb.inputs["Strength"].default_value = 0.02
    bracket_m.node_tree.links.new(nzb.outputs["Fac"], bmpb.inputs["Height"])
    bracket_m.node_tree.links.new(bmpb.outputs["Normal"], bkb.inputs["Normal"])
    crack_m, _ = principled("crack", (0.01, 0.01, 0.01), 0.9)
    me_sharp, me_round, me_crack = l_mesh("br_sharp", 0), l_mesh("br_round", R_FIL), crack_mesh("crack")
    rig_s = obj("rig_sharp", me_sharp, bracket_m, BR, bevel=0.0015)
    rig_r = obj("rig_round", me_round, bracket_m, BR, bevel=0.0015)
    for o in (rig_s, rig_r):
        o.modifiers["bev"].angle_limit = math.radians(50)
    crack = obj("rig_crack", me_crack, crack_m, (T_BR, 0, T_BR), (0, math.radians(135), 0))
    crack.parent = rig_s
    D["rig_sharp"], D["rig_round"], D["rig_crack"] = rig_s, rig_r, crack
    for k, (bx_, by_) in enumerate(((0.12, 0.0), (-0.12, 0.0))):       # bolts through the vertical leg into the column
        cyl("bolt_h", (bx + T_BR + 0.004, by + by_ * 0.15, bz + 0.07 + 0.04 * k), 0.008, 0.008, dark_steel, verts=6,
            rot=(0, math.radians(90), 0))
    # the pile of cracked brackets (right side of the bench, in front of Jax)
    for k, (px, py, rz, up) in enumerate(((0.80, -0.22, 0.4, 0), (0.95, -0.12, -0.9, 0), (0.88, -0.30, 2.0, 0),
                                          (0.98, -0.28, 1.1, 1), (0.72, -0.05, -0.3, 0))):
        rot = (math.radians(90), 0, rz) if not up else (0, 0, rz)
        z = BENCH_Z + (W_BR / 2 if not up else 0.0) + 0.001
        o = obj(f"pile{k}", me_sharp, bracket_m, (px, py, z), rot, bevel=0.0015)
        if k == 4:
            o.location.z += W_BR * 0.9
            o.rotation_euler = (math.radians(90), math.radians(15), rz)
        c = obj(f"pile_crack{k}", me_crack, crack_m, (T_BR, 0, T_BR), (0, math.radians(135), 0))
        c.parent = o
        c.scale = (1.0, 1.0, 1.0)

    # ---------------------------------------------------------- hologram projectors + stress-field brackets
    def holo_mat(name, kind, peak, s):
        """Emission heat map of the stress field: d = distance to the inner corner (sharp) or to the fillet arc
        (rounded); stress = load * (peak * exp(-d/s) + 0.33 * exp(-d/0.2)); blue -> green -> yellow -> red."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
        L = nt.links.new

        def math_(op, a=None, b=None, va=0.0, vb=0.0):
            n = nt.nodes.new("ShaderNodeMath")
            n.operation = op
            n.inputs[0].default_value = va
            n.inputs[1].default_value = vb
            if a is not None:
                L(a, n.inputs[0])
            if b is not None:
                L(b, n.inputs[1])
            return n.outputs[0]

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        L(tc.outputs["Object"], sp.inputs[0])
        if kind == "sharp":
            cx = cz = HT
            R = 0.0
        else:
            cx = cz = HT + R_FIL * HS
            R = R_FIL * HS
        dx = math_("SUBTRACT", sp.outputs["X"], None, vb=cx)
        dz = math_("SUBTRACT", sp.outputs["Z"], None, vb=cz)
        r2 = math_("ADD", math_("MULTIPLY", dx, dx), math_("MULTIPLY", dz, dz))
        d = math_("MAXIMUM", math_("SUBTRACT", math_("SQRT", r2), None, vb=R), None, vb=0.0)
        e1 = math_("EXPONENT", math_("MULTIPLY", d, None, vb=-1.0 / s))
        e2 = math_("EXPONENT", math_("MULTIPLY", d, None, vb=-1.0 / 0.2))
        st = math_("MULTIPLY_ADD", e1, None, vb=peak)
        nt.nodes[st.node.name].inputs[2].default_value = 0.0
        L(math_("MULTIPLY", e2, None, vb=0.33), st.node.inputs[2])
        load = nt.nodes.new("ShaderNodeValue")
        load.name = "load"
        val = math_("MULTIPLY", st, load.outputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        els = ramp.color_ramp.elements
        els[0].position, els[0].color = 0.0, (0.03, 0.18, 1.0, 1)
        els[1].position, els[1].color = 1.0, (1.0, 0.06, 0.03, 1)
        for pos, col in ((0.28, (0.0, 0.85, 0.9, 1)), (0.48, (0.2, 1.0, 0.25, 1)), (0.66, (1.0, 0.92, 0.1, 1)),
                         (0.82, (1.0, 0.45, 0.02, 1))):
            e = els.new(pos)
            e.color = col
        L(val, ramp.inputs["Fac"])
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.25
        rim = nt.nodes.new("ShaderNodeMix")
        rim.data_type = "RGBA"
        rim.blend_type = "ADD"
        L(lw.outputs["Fresnel"], rim.inputs["Factor"])
        L(ramp.outputs["Color"], rim.inputs[6])
        rim.inputs[7].default_value = (0.25, 0.5, 0.7, 1)
        em = nt.nodes.new("ShaderNodeEmission")
        L(rim.outputs[2], em.inputs["Color"])
        on = nt.nodes.new("ShaderNodeValue")
        on.name = "on"
        L(math_("MULTIPLY", on.outputs[0], None, vb=1.1), em.inputs["Strength"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        L(math_("MINIMUM", on.outputs[0], None, vb=1.0), mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(em.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs["Surface"])
        return m, load, on

    beam_m = bpy.data.materials.new("holo_beam")       # faint light cone from the projector
    beam_m.use_nodes = True
    nt = beam_m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.3, 0.75, 1.0, 1)
    em.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    beam_on = nt.nodes.new("ShaderNodeValue")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.12
    nt.links.new(beam_on.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    ring_m, ring_em = emit("holo_ring", (0.3, 0.8, 1.0), 0.0)
    D["holo"] = {}
    D["beam_on"], D["ring_em"] = beam_on, ring_em
    for kind, (hx, hy, hz) in HOLO.items():
        cxp = hx + HL / 2
        cyl("proj", (cxp, hy, BENCH_Z + 0.02), 0.14, 0.04, dark_steel, bevel=0.006)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.006, location=(cxp, hy, BENCH_Z + 0.042))
        finish(bpy.context.active_object, ring_m)
        cyl("proj_lens", (cxp, hy, BENCH_Z + 0.042), 0.05, 0.004, ring_m)
        b = cyl("beam", (cxp, hy, (BENCH_Z + 0.05 + hz + HL * 0.55) / 2), 0.05, hz + HL * 0.55 - BENCH_Z - 0.05, beam_m,
                r2=0.2, verts=32)
        b.rotation_euler = (math.pi, 0, 0)
        b.visible_shadow = False
        b.visible_diffuse = False
        b.visible_glossy = False
        if kind == "sharp":
            m, load, on = holo_mat("holo_sharp", kind, 1.0, 0.022 * HS)
        else:
            m, load, on = holo_mat("holo_round", kind, 0.3, 0.08 * HS)
        o = obj("holo_" + kind, l_mesh("hm_" + kind, R_FIL if kind == "round" else 0, HS), m, (hx, hy, hz))
        o.visible_shadow = False
        # a hatched "wall" plate the vertical leg is fixed to
        w = box("holo_wall_" + kind, (hx - 0.006, hy, hz + HL * 0.5), (0.008, W_BR * HS * 1.5, HL * 1.25), m, 0)
        w.visible_shadow = False
        D["holo"][kind] = dict(obj=o, wall=w, load=load, on=on)
    hcr = obj("holo_crack", crack_mesh("hcrack", HS), crack_m, (HT, 0, HT), (0, math.radians(135), 0))
    hcr.parent = D["holo"]["sharp"]["obj"]
    D["holo_crack"] = hcr
    return D


def update(D, st):
    """Apply the workshop state (story.shop_state) for this frame."""
    pad = st["pad"]
    by = BR[1]
    D["pad"].location = (RAM_X, by, pad + 0.007)
    top = 1.31
    D["rod"].location = (RAM_X, by, (top + pad + 0.014) / 2)
    D["rod"].scale = (1, 1, max(0.01, top - pad - 0.014))
    D["needle"].rotation_euler = (0, math.radians(-120 + 240 * st["gauge"]), 0)
    rs = st["rig"] == "sharp"
    D["rig_sharp"].hide_render = not rs
    D["rig_round"].hide_render = rs
    c = st["crack"]
    D["rig_crack"].hide_render = (not rs) or c <= 0.01
    D["rig_crack"].scale = (max(c, 0.01), 1, 1)
    for kind, h in D["holo"].items():
        on = st["holo_on"]
        h["on"].outputs[0].default_value = on
        h["load"].outputs[0].default_value = st["load_" + kind]
        h["obj"].hide_render = on <= 0.01
        h["wall"].hide_render = on <= 0.01
    D["beam_on"].outputs[0].default_value = st["holo_on"]
    D["ring_em"].inputs["Strength"].default_value = 6.0 * st["holo_on"]
    hc = st["holo_crack"]
    D["holo_crack"].hide_render = hc <= 0.01 or st["holo_on"] <= 0.01
    D["holo_crack"].scale = (max(hc, 0.01), 1, 1)
    dim = st["dim"]
    for o, e in D.get("lights", []):
        o.data.energy = e * (1 - 0.88 * dim)
    for node, e in D["emitters"]:
        node.inputs["Strength"].default_value = e * (1 - 0.85 * dim)
    for o in D.get("holo_lights", []):
        o.data.energy = 6.0 * st["holo_on"]
    if "world" in D:
        D["world"].inputs["Strength"].default_value = 0.3 * (1 - 0.85 * dim)


def lights(scene, D):
    import bpy
    from mathutils import Vector
    w = bpy.data.worlds.new("shop")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.85, 0.88, 0.95, 1)
    bg.inputs["Strength"].default_value = 0.3
    D["world"] = bg
    D["lights"] = []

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
        D["lights"].append((o, energy))
        return o

    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.5
    sun.angle = math.radians(2.0)
    sun.color = (1.0, 0.88, 0.70)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = Vector((0.3, -1.0, -0.55)).to_track_quat("-Z", "Y").to_euler()
    D["lights"].append((so, 3.5))
    for dx in (-0.75, 0.75):                                  # the fluorescent fixtures
        add("fluor", "AREA", (dx, 0.0, 2.48), 160, (0.92, 0.96, 1.0), 1.1, (dx, 0.0, 0.0), 0.12)
    add("fill_front", "AREA", (0.3, -3.3, 2.1), 170, (0.95, 0.96, 1.0), 2.2, (0, 0.6, 1.1), 1.2)
    add("window_glow", "AREA", (0, 2.55, 2.0), 140, (0.85, 0.92, 1.0), 2.4, (0, 0, 1.0), 1.4)
    add("rim_r", "AREA", (2.2, 1.6, 2.2), 70, (1.0, 0.85, 0.7), 1.0, (0.3, 0.6, 1.2))
    # hologram glow (constant; the room dims around it)
    for kind, (hx, hy, hz) in HOLO.items():
        L = bpy.data.lights.new("holo_l", "POINT")
        L.energy = 0.0
        L.color = (0.4, 0.8, 1.0)
        L.shadow_soft_size = 0.15
        o = bpy.data.objects.new("holo_l", L)
        bpy.context.collection.objects.link(o)
        o.location = (hx + HL / 2, hy - 0.05, hz + HL / 2)
        D.setdefault("holo_lights", []).append(o)
