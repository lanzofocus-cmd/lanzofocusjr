"""3D sets: cabin wall with window, and the window cutaway (three panes pulling apart)."""
import math, os, sys, bpy
from mathutils import Vector
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "tbx01"))

def mat(name, col, rough=0.5, alpha=1.0, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = [(int(col[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [1]
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    return m

def squircle(a, b, n=48, p=3.2):
    f = lambda v: math.copysign(abs(v) ** (2 / p), v)
    return [(a * f(math.cos(2 * math.pi * i / n)), b * f(math.sin(2 * math.pi * i / n))) for i in range(n)]

def prism(name, pts, depth, m, y=0.0, hole=None, bevel=0.02):
    """Extruded shape in the XZ plane; `hole` = same-length inner outline makes a frame."""
    n = len(pts); V = []; F = []
    loops = [pts] + ([hole] if hole else [])
    for d in (-depth / 2, depth / 2):
        for lp in loops:
            V += [(x, y + d, z) for x, z in lp]
    k = len(loops) * n
    for i in range(n):
        j = (i + 1) % n
        if hole:
            F += [(i, j, n + j, n + i), (k + i, k + n + i, k + n + j, k + j),
                  (i, k + i, k + j, j), (n + i, n + j, k + n + j, k + n + i)]
        else:
            F.append((i, k + i, k + j, j))
    if not hole:
        F += [tuple(range(n)), tuple(reversed(range(k, 2 * n)))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "ANGLE"
    return o

def reset(world):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.use_denoising = True
    s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = world; bg.inputs["Strength"].default_value = 0.7
    return s

def light(loc, e, col=(1, 1, 1), size=2.0):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.color = col; l.size = size
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()

def camera(s, loc, tgt, lens):
    c = bpy.data.cameras.new("c"); c.lens = lens; c.sensor_fit = "VERTICAL"; c.sensor_height = 24
    o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o
    o.location = loc; o.rotation_euler = (Vector(tgt) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o

def render(s, path, pct, samples):
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.resolution_percentage = pct; s.cycles.samples = samples
    s.render.filepath = path; bpy.ops.render.render(write_still=True)

def cabin():
    s = reset((0.25, 0.3, 0.4, 1))
    wall = mat("wall", "d9d4c8", 0.55); trim = mat("trim", "b9b4aa", 0.4); seat = mat("seat", "24406e", 0.8)
    prism("wall", squircle(4.0, 5.0, 96, 12), 0.4, wall, 0.0, squircle(0.82, 1.12, 96))
    prism("trim", squircle(0.98, 1.3, 96), 0.12, trim, -0.24, squircle(0.82, 1.12, 96))
    prism("pane", squircle(0.82, 1.12), 0.02, mat("glass", "bfe0ff", 0.05, 0.12), 0.1, bevel=0)
    dot = prism("hole", squircle(0.035, 0.035, 24, 2), 0.02, mat("h", "101820", 0.3), 0.07, bevel=0); dot.location.z = -0.86
    sky = mat("sky", "5aa7f0", 1, emit=0.9); cloud = mat("cloud", "ffffff", 1, emit=0.85)
    prism("sky", squircle(9, 9, 32, 8), 0.02, sky, 6.0, bevel=0)
    for i in range(46):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.35 + 0.25 * (i % 3),
            location=(-4 + (i * 1.37) % 8, 4.2 + (i % 4) * 0.35, -2.3 + (i % 5) * 0.16))
        bpy.context.object.data.materials.append(cloud); bpy.ops.object.shade_smooth()
    for x in (-1.75, 1.75):
        o = prism("seat", squircle(0.55, 1.5, 48, 4), 0.45, seat, -0.75, bevel=0.1); o.location = (x, 0, -2.1)
    prism("bin", squircle(3.5, 0.45, 48, 6), 0.7, wall, -0.45, bevel=0.1).location.z = 2.65
    prism("floor", squircle(4, 0.2, 32, 8), 3.0, mat("fl", "2b2f3a", 0.9), -1.5).location.z = -3.3
    light((-2.5, -3, 2), 120, (1, 0.93, 0.82)); light((2.8, -2, 0), 45, (0.7, 0.82, 1)); light((0, 1.5, 0.5), 60, size=1.0)
    for name, loc, tgt, lens in (("wide", (1.1, -7.2, 0.1), (0, 0, -0.65), 29), ("close", (-0.45, -2.7, -0.55), (0, 0, -0.62), 36)):
        camera(s, loc, tgt, lens); render(s, os.path.join(OUT, name + ".png"), 100, 24)

def cutaway(nf=90):
    s = reset((0.012, 0.02, 0.05, 1))
    panes = []
    for i, (name, col) in enumerate((("inner", "cfd8e0"), ("middle", "7fd0ff"), ("outer", "b9a7ff"))):
        o = prism(name, squircle(0.82, 1.12, 64), 0.07, mat(name, col, 0.08, 0.3, 0.06), 0.0, bevel=0.015)
        r = prism(name + "r", squircle(0.86, 1.16, 64), 0.09, mat(name + "r", col, 0.3, emit=0.5), 0.0, squircle(0.81, 1.11, 64), 0.01)
        r.parent = o; panes.append(o)
    h = prism("hole", squircle(0.055, 0.055, 24, 2), 0.09, mat("h", "ffd23a", 0.3, emit=4), 0.0, bevel=0); h.location.z = -0.8; h.parent = panes[1]
    light((-3, -3, 2), 160, (1, 0.9, 0.8)); light((3, -1, 1), 120, (0.5, 0.7, 1)); light((0, 3, -1), 90, (0.8, 0.6, 1))
    cam = camera(s, (0, -5, 0), (0, 0, 0), 42)
    for f in range(nf):
        u = min(1, f / (nf * 0.7)); u = u * u * (3 - 2 * u)
        for i, p in enumerate(panes):
            p.location.y = (i - 1) * (0.09 + 0.95 * u)
        a = math.radians(52 * u + 4 + 6 * f / nf)
        cam.location = (math.sin(a) * (6.2 + 3.6 * u), -math.cos(a) * (6.2 + 3.6 * u), 1.2 * u)
        cam.rotation_euler = (-cam.location + Vector((0, 0, -0.1))).to_track_quat("-Z", "Y").to_euler()
        render(s, os.path.join(OUT, f"cut{f:03d}.png"), 50, 10)

os.makedirs(OUT, exist_ok=True)
if "--cut" not in sys.argv:
    cabin()
if "--stills" not in sys.argv:
    cutaway()
