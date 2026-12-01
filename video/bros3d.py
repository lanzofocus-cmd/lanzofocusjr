"""TaleBros in 3D (Blender bpy): Rex, Theo and Jax built from simple rounded primitives, matching
talebros/trio_reference.png (big round heads, simple faces, signature accessories and colours).

    import bros3d as B
    rex = B.build_bro("rex", (0, 0, 0))
    B.key_expr(rex, frame, "smirk")       # brows / eyes / mouth
    B.walk(rex, f0, f1, (x0, y0), (x1, y1))
Every character is a hierarchy of empties (root -> hips/shoulders/head) so poses are just keyframed rotations.
Units: metres-ish; a bro is ~2.7 tall, head radius 0.55. Characters face -Y (towards a camera at -Y).
"""
import math

import bmesh
import bpy
from mathutils import Vector


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]  # sRGB -> linear
    return (*c, a)


_MATS = {}


def mat(name, color, rough=0.55, metal=0.0, emit=None, strength=0.0, coat=0.0):
    key = (name, color, rough, metal, emit, strength, coat)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    _MATS[key] = m
    return m


def _obj(mesh_op, name, mat_, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, **kw):
    mesh_op(**kw)
    o = bpy.context.active_object
    o.name = name
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    if mat_:
        o.data.materials.append(mat_)
    if smooth and hasattr(o.data, "polygons"):
        for p in o.data.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def sphere(name, m, parent=None, loc=(0, 0, 0), r=1.0, scale=(1, 1, 1), rot=(0, 0, 0), seg=32):
    return _obj(bpy.ops.mesh.primitive_uv_sphere_add, name, m, parent, loc, rot, scale, segments=seg,
                ring_count=seg // 2, radius=r)


def cyl(name, m, parent=None, loc=(0, 0, 0), r=0.1, depth=1.0, rot=(0, 0, 0), scale=(1, 1, 1), verts=32):
    return _obj(bpy.ops.mesh.primitive_cylinder_add, name, m, parent, loc, rot, scale, vertices=verts,
                radius=r, depth=depth)


def cone(name, m, parent=None, loc=(0, 0, 0), r1=0.2, r2=0.0, depth=0.5, rot=(0, 0, 0), scale=(1, 1, 1)):
    return _obj(bpy.ops.mesh.primitive_cone_add, name, m, parent, loc, rot, scale, vertices=24,
                radius1=r1, radius2=r2, depth=depth)


def torus(name, m, parent=None, loc=(0, 0, 0), R=0.5, r=0.05, rot=(0, 0, 0), scale=(1, 1, 1)):
    return _obj(bpy.ops.mesh.primitive_torus_add, name, m, parent, loc, rot, scale, major_radius=R,
                minor_radius=r, major_segments=48, minor_segments=12)


def box(name, m, parent=None, loc=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), bevel=0.05):
    o = _obj(bpy.ops.mesh.primitive_cube_add, name, m, parent, loc, rot, (size[0] / 2, size[1] / 2, size[2] / 2),
             smooth=False, size=1.0)
    o.scale = (size[0], size[1], size[2])
    if bevel:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        md = o.modifiers.new("bev", "BEVEL")
        md.width, md.segments = bevel, 3
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.shade_auto_smooth() if hasattr(o.data, "shade_auto_smooth") else None
    return o


def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.empty_display_size = 0.1
    if parent:
        o.parent = parent
    return o


def half_torus(name, m, parent, loc, R, r, rot=(0, 0, 0), keep="bottom"):
    """U-shaped smile: a torus with its top (or bottom) half removed, facing -Y."""
    o = torus(name, m, parent, loc, R, r, rot=(math.pi / 2, 0, 0) if rot == (0, 0, 0) else rot)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = [v for v in bm.verts if (v.co.y > R * 0.15 if keep == "bottom" else v.co.y < -R * 0.15)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    return o


SKIN = "#f6e6d3"
INKC = "#141214"
LOOK = {
    "rex": dict(top="#d8322a", top_sh="#a42019", hair="#3b2417", shoe="#3a2c24", sole="#d9a46a"),
    "theo": dict(top="#d9b98c", top_sh="#b39064", hair="#3a2619", shoe="#4a3022", sole="#2a1d16"),
    "jax": dict(top="#f6bb22", top_sh="#d4920f", hair="#3a2518", shoe="#f6bb22", sole="#f3efe6"),
}


def build_bro(who, loc=(0, 0, 0)):
    L = LOOK[who]
    skin = mat("skin", SKIN, 0.6)
    ink = mat("ink", INKC, 0.35, coat=0.6)
    top = mat(who + "_top", L["top"], 0.75)
    pants = mat("pants", "#2f2d33", 0.8)
    shoe = mat(who + "_shoe", L["shoe"], 0.5)
    sole = mat(who + "_sole", L["sole"], 0.6)
    hair = mat(who + "_hair", L["hair"], 0.7)
    white = mat("white", "#ffffff", 0.3)

    R = {}
    root = empty(who + "_root", loc=loc)
    R["root"] = root
    body = empty(who + "_body", root, (0, 0, 0))  # bob / lean pivot at the feet
    R["body"] = body

    # legs
    for sgn, side in ((-1, "L"), (1, "R")):
        hip = empty(f"{who}_hip{side}", body, (sgn * 0.16, 0, 0.82))
        cyl(f"{who}_leg{side}", pants, hip, (0, 0, -0.38), 0.12, 0.76)
        sphere(f"{who}_shoe{side}", shoe, hip, (0, -0.07, -0.8), 0.15, (1.05, 1.6, 0.62))
        cyl(f"{who}_sole{side}", sole, hip, (0, -0.07, -0.86), 0.15, 0.04, scale=(1.05, 1.6, 1))
        R["hip" + side] = hip

    # torso
    if who == "theo":
        cone(f"{who}_coat", top, body, (0, 0, 1.12), 0.5, 0.36, 1.1)
        sphere(f"{who}_chest", top, body, (0, 0, 1.55), 0.37, (1, 0.85, 0.45))
        box(f"{who}_sweater", mat("sweater", "#3a3036", 0.8), body, (0, -0.3, 1.45), (0.16, 0.06, 0.32), bevel=0.02)
        torus(f"{who}_scarf", mat("scarf", "#3d2b25", 0.85), body, (0, 0, 1.72), 0.27, 0.09, scale=(1, 0.9, 1))
        box(f"{who}_scarftail", mat("scarf", "#3d2b25", 0.85), body, (0.12, -0.3, 1.45), (0.14, 0.07, 0.42),
            rot=(0.1, 0, -0.15), bevel=0.04)
        torus(f"{who}_strap", mat("strap", "#6b4128", 0.7), body, (0, 0, 1.25), 0.42, 0.035,
              rot=(0, 0.7, 0), scale=(1, 0.8, 1))
    else:
        sphere(f"{who}_torso", top, body, (0, 0, 1.22), 0.45, (1, 0.78, 1.0))
        cyl(f"{who}_band", mat(who + "_band", L["top_sh"], 0.8), body, (0, 0, 0.86), 0.36, 0.12, scale=(1, 0.8, 1))
        torus(f"{who}_hood", mat(who + "_hood", L["top_sh"], 0.8), body, (0, 0.06, 1.66), 0.26, 0.09,
              scale=(1.1, 1, 1))
        box(f"{who}_pack", mat("pack", "#2b2a2f", 0.6), body, (0, 0.38, 1.28), (0.6, 0.26, 0.6), bevel=0.1)
        if who == "rex":
            cyl("rex_zip", mat("zip", "#a42019", 0.6), body, (0, -0.35, 1.2), 0.012, 0.62)
            for sgn in (-1, 1):
                box(f"rex_strap{sgn}", mat("pack", "#2b2a2f", 0.6), body, (sgn * 0.2, -0.3, 1.38), (0.07, 0.05, 0.42),
                    rot=(0.15, 0, 0), bevel=0.02)
        else:
            box("jax_pocket", mat("jax_pocket", L["top_sh"], 0.8), body, (0, -0.33, 1.02), (0.4, 0.06, 0.2), bevel=0.04)
            for sgn in (-1, 1):
                cyl(f"jax_string{sgn}", white, body, (sgn * 0.07, -0.34, 1.42), 0.012, 0.22)

    # arms: shoulder -> upper arm -> elbow -> forearm -> hand
    for sgn, side in ((-1, "L"), (1, "R")):
        sh = empty(f"{who}_shoulder{side}", body, (sgn * 0.42, 0, 1.55))
        sphere(f"{who}_shball{side}", top, sh, (0, 0, 0), 0.11)
        cyl(f"{who}_upper{side}", top, sh, (0, 0, -0.22), 0.095, 0.44)
        el = empty(f"{who}_elbow{side}", sh, (0, 0, -0.44))
        sphere(f"{who}_elball{side}", top, el, (0, 0, 0), 0.095)
        cyl(f"{who}_fore{side}", top, el, (0, 0, -0.18), 0.09, 0.36)
        cyl(f"{who}_cuff{side}", mat(who + "_band", L["top_sh"], 0.8), el, (0, 0, -0.36), 0.1, 0.06)
        hand = empty(f"{who}_hand{side}", el, (0, 0, -0.46))
        sphere(f"{who}_handball{side}", skin, hand, (0, 0, 0), 0.11)
        if who == "rex":  # white track stripes
            cyl(f"rex_stripeU{side}", white, sh, (sgn * 0.09, 0, -0.22), 0.016, 0.42)
            cyl(f"rex_stripeF{side}", white, el, (sgn * 0.085, 0, -0.18), 0.015, 0.34)
        R["sh" + side], R["el" + side], R["hand" + side] = sh, el, hand

    # head
    head = empty(f"{who}_head", body, (0, 0, 2.18))
    R["head"] = head
    sphere(f"{who}_skull", skin, head, (0, 0, 0), 0.55, seg=48)
    face(who, head, R, ink, white)
    if who == "rex":
        rex_head(head, hair, R)
    elif who == "theo":
        theo_head(head, hair, R, ink)
    else:
        jax_head(head, hair, R, ink)
    return R


def face(who, head, R, ink, white):
    for sgn, side in ((-1, "L"), (1, "R")):
        x = sgn * 0.19
        y = -math.sqrt(0.55 ** 2 - x ** 2 - 0.02 ** 2) + 0.02
        eye = sphere(f"{who}_eye{side}", ink, head, (x, y, 0.02), 0.07, (0.85, 0.5, 1.35), seg=24)
        sphere(f"{who}_glint{side}", white, eye, (-0.022, -0.055, 0.03), 0.02, seg=12)
        brow = box(f"{who}_brow{side}", ink, head, (x, y + 0.01, 0.17), (0.16, 0.05, 0.05), bevel=0.02)
        R["eye" + side], R["brow" + side] = eye, brow
    mz, my = -0.21, -0.522
    mouths = {}
    mouths["smile"] = half_torus(f"{who}_m_smile", ink, head, (0, my, mz + 0.02), 0.1, 0.018)
    mouths["smirk"] = half_torus(f"{who}_m_smirk", ink, head, (0.03, my, mz + 0.02), 0.09, 0.018)
    mouths["smirk"].rotation_euler = (math.pi / 2, 0.3, 0)
    mouths["flat"] = cyl(f"{who}_m_flat", ink, head, (0, my, mz), 0.016, 0.13, rot=(0, math.pi / 2, 0))
    mouths["frown"] = half_torus(f"{who}_m_frown", ink, head, (0, my, mz - 0.03), 0.07, 0.016, keep="top")
    o = sphere(f"{who}_m_o", mat("mouthdark", "#5a1a1a", 0.4), head, (0, my + 0.01, mz - 0.02), 0.07, (1, 0.5, 1.25))
    mouths["o"] = o
    # big open grin: dark half-disc with a white teeth band
    g = cyl(f"{who}_m_grin", mat("mouthdark", "#5a1a1a", 0.4), head, (0, my + 0.005, mz), 0.15, 0.06,
            rot=(math.pi / 2, 0, 0), scale=(1, 0.75, 1))
    bm = bmesh.new()
    bm.from_mesh(g.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0),
                           plane_no=(0, 1, 0), clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:])
    bm.to_mesh(g.data)
    bm.free()
    g.location.z = mz + 0.05
    box(f"{who}_teeth", white, g, (0, -0.0, 0.02), (0.24, 0.05, 0.04), bevel=0.012).scale = (1.05, 0.06, 0.6)
    mouths["grin"] = g
    R["mouths"] = mouths


def rex_head(head, hair, R):
    spikes = [(-0.32, 0.0, 0.42, -0.6, 0.0), (-0.12, -0.05, 0.53, -0.25, 0.05), (0.12, -0.05, 0.53, 0.25, 0.05),
              (0.32, 0.0, 0.42, 0.6, 0.0), (-0.2, 0.25, 0.47, -0.4, 0.4), (0.2, 0.25, 0.47, 0.4, 0.4),
              (0.0, 0.32, 0.45, 0.0, 0.6), (-0.42, 0.18, 0.25, -0.9, 0.3), (0.42, 0.18, 0.25, 0.9, 0.3),
              (0.0, 0.12, 0.55, 0.0, 0.2)]
    sphere("rex_hairbase", hair, head, (0, 0.06, 0.12), 0.555, (1, 1, 0.98))
    for i, (x, y, z, ry, rx) in enumerate(spikes):
        cone(f"rex_spike{i}", hair, head, (x, y, z), 0.17, 0.0, 0.42, rot=(rx, ry, 0))
    # headband
    torus("rex_headband", mat("rex_red", "#d8322a", 0.6), head, (0, 0, 0.34), 0.53, 0.065, scale=(1, 1, 1.3))
    for i, rz in enumerate((-0.4, 0.3)):
        box(f"rex_knot{i}", mat("rex_red", "#d8322a", 0.6), head, (0.46, 0.3, 0.3), (0.08, 0.3, 0.1),
            rot=(rz, 0, 0.6), bevel=0.03)
    # goggles on top
    gm = mat("goggle_frame", "#5f6066", 0.25, metal=0.8)
    lens = mat("goggle_lens", "#20262e", 0.05, coat=1.0)
    strap = mat("ink", INKC, 0.35, coat=0.6)
    torus("rex_gstrap", strap, head, (0, 0.06, 0.42), 0.5, 0.035, rot=(-0.3, 0, 0))
    for sgn in (-1, 1):
        g = torus(f"rex_goggle{sgn}", gm, head, (sgn * 0.17, -0.34, 0.52), 0.13, 0.045, rot=(math.radians(60), 0, 0))
        cyl(f"rex_lens{sgn}", lens, g, (0, 0, 0), 0.115, 0.04)
    cyl("rex_gbridge", gm, head, (0, -0.36, 0.52), 0.03, 0.12, rot=(0, math.pi / 2, 0))


def theo_head(head, hair, R, ink):
    sphere("theo_hairbase", hair, head, (0, 0.08, 0.1), 0.565, (1.05, 1.02, 1.0))
    tufts = [(-0.35, -0.25, 0.32), (-0.12, -0.38, 0.33), (0.12, -0.38, 0.34), (0.35, -0.25, 0.3),
             (-0.48, -0.05, 0.15), (0.48, -0.05, 0.14), (-0.3, 0.2, 0.45), (0.3, 0.2, 0.45), (0.0, 0.05, 0.56),
             (-0.5, 0.15, -0.05), (0.5, 0.15, -0.05)]
    for i, (x, y, z) in enumerate(tufts):
        v = Vector((x, y, z)).normalized()
        rx = math.atan2(-v.y, v.z) if abs(v.z) > 0.1 else 0
        cone(f"theo_tuft{i}", hair, head, (x, y, z), 0.2, 0.02, 0.32,
             rot=(math.acos(max(-1, min(1, v.z))) * (-1 if v.y > 0 else 1) * 0.6, math.atan2(v.x, 0.6) * 0.9, 0))
        del rx
    # glasses
    gl = mat("ink", INKC, 0.35, coat=0.6)
    for sgn in (-1, 1):
        torus(f"theo_glass{sgn}", gl, head, (sgn * 0.19, -0.535, 0.03), 0.13, 0.018, rot=(math.pi / 2, 0, 0))
        cyl(f"theo_arm{sgn}", gl, head, (sgn * 0.42, -0.32, 0.05), 0.014, 0.42, rot=(math.pi / 2, 0, sgn * 0.5))
    cyl("theo_bridge", gl, head, (0, -0.55, 0.05), 0.014, 0.12, rot=(0, math.pi / 2, 0))
    # pencil tucked in the hair
    p = empty("theo_pencil", head, (0.32, -0.15, 0.5))
    p.rotation_euler = (0.3, 0.9, 0)
    cyl("theo_pencilbody", mat("pencil", "#f6c42a", 0.5), p, (0, 0, 0), 0.04, 0.42, verts=6)
    cone("theo_penciltip", mat("wood", "#f2d6ae", 0.6), p, (0, 0, -0.27), 0.04, 0.0, 0.12, rot=(math.pi, 0, 0))
    cyl("theo_eraser", mat("eraser", "#ee8c96", 0.6), p, (0, 0, 0.24), 0.042, 0.07)


def jax_head(head, hair, R, ink):
    for sgn in (-1, 1):
        sphere(f"jax_hairside{sgn}", hair, head, (sgn * 0.45, 0.05, 0.08), 0.2, (0.6, 1, 1))
    capm = mat("jax_cap", "#f6bb22", 0.55)
    cap = sphere("jax_capdome", capm, head, (0, 0, 0.1), 0.575, (1, 1, 0.92))
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.1),
                           plane_no=(0, 0, -1), clear_outer=True)
    bm.to_mesh(cap.data)
    bm.free()
    cyl("jax_brim", capm, head, (0, 0.62, 0.2), 0.36, 0.05, rot=(-0.12, 0, 0), scale=(0.9, 0.7, 1))
    sphere("jax_capbutton", capm, head, (0, 0, 0.64), 0.06)
    # snapback opening at the front
    cyl("jax_snap", mat("ink", INKC, 0.35, coat=0.6), head, (0, -0.5, 0.2), 0.12, 0.06, rot=(math.pi / 2, 0, 0),
        scale=(1, 0.6, 1))
    # bandage on the cheek (viewer's left)
    box("jax_bandage", mat("bandage", "#e9c29c", 0.7), head, (-0.27, -0.47, -0.12), (0.2, 0.04, 0.09),
        rot=(0.3, 0.5, 0.4), bevel=0.02)
    # headphones around the neck
    hp = mat("headphones", "#222226", 0.35, coat=0.5)
    torus("jax_hpband", hp, head, (0, -0.02, -0.55), 0.3, 0.045, rot=(0.25, 0, 0))
    for sgn in (-1, 1):
        cyl(f"jax_cup{sgn}", hp, head, (sgn * 0.33, -0.05, -0.55), 0.14, 0.1, rot=(0, math.pi / 2, 0))
    bolt = cone("jax_bolt", mat("bolt", "#f6c42a", 0.4, emit="#f6c42a", strength=0.5), head,
                (0.39, -0.05, -0.55), 0.06, 0.0, 0.03, rot=(0, math.pi / 2, 0))
    bolt.scale = (1.6, 0.6, 1)


# ------------------------------------------------------------------ animation helpers
def key(o, path, f, value, interp=None):
    setattr(o, path, value) if not isinstance(value, (int, float)) else None
    if path in ("rotation_euler", "location", "scale"):
        setattr(o, path, value)
        o.keyframe_insert(path, frame=f)
    else:
        setattr(o, path, value)
        o.keyframe_insert(path, frame=f)
    if interp:
        ad = o.animation_data
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if abs(kp.co[0] - f) < 0.01:
                        kp.interpolation = interp


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return action.fcurves
    out = []  # Blender 5 layered actions
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def rot(o, f, x=0.0, y=0.0, z=0.0):
    key(o, "rotation_euler", f, (math.radians(x), math.radians(y), math.radians(z)))


def loc(o, f, v):
    key(o, "location", f, tuple(v))


def show(o, f, visible):
    o.hide_render = not visible
    o.keyframe_insert("hide_render", frame=f)
    o.hide_viewport = not visible
    o.keyframe_insert("hide_viewport", frame=f)


EXPR = {  # brow (z offset, tilt deg), eye scale z, mouth
    "smirk": ((0.0, -12), 0.75, "smirk"),
    "skeptical": ((0.02, 8), 0.8, "flat"),
    "grin": ((0.04, 0), 1.0, "grin"),
    "happy": ((0.05, 0), 0.25, "grin"),
    "shock": ((0.08, 0), 1.25, "o"),
    "neutral": ((0.0, 0), 1.0, "smile"),
    "smile": ((0.02, 0), 1.0, "smile"),
    "deadpan": ((-0.02, 0), 0.5, "flat"),
    "disappointed": ((-0.01, 14), 0.55, "frown"),
    "unimpressed": ((-0.03, -6), 0.45, "flat"),
}


def key_expr(R, f, expr, look=(0.0, 0.0)):
    (bz, tilt), eye_z, mouth = EXPR[expr]
    for sgn, side in ((-1, "L"), (1, "R")):
        b = R["brow" + side]
        base = R.setdefault("_brow0" + side, b.location.copy())
        t = tilt
        if expr == "skeptical":  # one brow up
            t, bz2 = (0, 0.0) if sgn < 0 else (-10, 0.06)
        else:
            bz2 = bz
        loc(b, f, (base.x, base.y, base.z + bz2))
        rot(b, f, 0, sgn * t, 0)
        e = R["eye" + side]
        e0 = R.setdefault("_eye0" + side, (e.location.copy(), tuple(e.scale)))
        key(e, "scale", f, (e0[1][0], e0[1][1], e0[1][2] * eye_z))
        loc(e, f, (e0[0].x + look[0], e0[0].y, e0[0].z + look[1]))
    for name, o in R["mouths"].items():
        show(o, f, name == mouth)


def blink(R, f):
    for side in ("L", "R"):
        e = R["eye" + side]
        s = tuple(e.scale)
        e.keyframe_insert("scale", frame=f - 2)
        key(e, "scale", f, (s[0], s[1], s[2] * 0.1))
        key(e, "scale", f + 2, s)


def walk(R, f0, f1, p0, p1, face_deg=None, step=7, swing=26, bob=0.06):
    """Walk from p0 to p1 (x, y) between frames f0..f1 with a leg/arm cycle."""
    root = R["root"]
    loc(root, f0, (p0[0], p0[1], 0))
    loc(root, f1, (p1[0], p1[1], 0))
    if face_deg is not None:
        rot(root, f0, 0, 0, face_deg)
        rot(root, f1, 0, 0, face_deg)
    n = max(1, int((f1 - f0) / step))
    for i in range(n + 1):
        f = f0 + (f1 - f0) * i / n
        s = swing if i % 2 == 0 else -swing
        if i == 0 or i == n:
            s = 0
        rot(R["hipL"], f, s, 0, 0)
        rot(R["hipR"], f, -s, 0, 0)
        rot(R["shL"], f, -s * 0.8, 6, 0)
        rot(R["shR"], f, s * 0.8, -6, 0)
        loc(R["body"], f, (0, 0, 0))
        if 0 < i < n:
            loc(R["body"], f + (f1 - f0) / n / 2, (0, 0, bob))
