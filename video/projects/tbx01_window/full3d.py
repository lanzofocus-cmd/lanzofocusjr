"""All-in-3D render: flat 2D bros as cards inside the 3D cabin, plus the animated cutaway.
full3d.py [--stills f1,f2,..] ; frames -> output/tbx01/v2/f####.png"""
import math, os, sys, random, bpy, cairo
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, ROOT]
import set3d as S, film as M, talebros as tb
OUT = os.path.join(ROOT, "output", "tbx01", "v2"); os.makedirs(OUT + "/spr", exist_ok=True)
NF = int(M.END * 30)
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, u)))
lerp = lambda a, b, u: a + (b - a) * u
L3 = lambda a, b, u: tuple(lerp(x, y, u) for x, y in zip(a, b))

def shot(t):
    k = ([x for x in M.order if M.T[x] <= t + 0.12] or ["j1"])[-1]
    return k, max(0.0, min(1.0, (t - M.T[k]) / M.D[k]))

# ---------------- bros: (x, y, feet z, height) and pose
POS = dict(theo=(-1.55, -1.05, -3.3, 2.15), jax=(-0.75, -0.65, -2.75, 2.3), rex=(1.35, -1.0, -3.3, 2.15))
def pose(who, t):
    k, u = shot(t)
    p = dict(talk=M.V.talk(who, t), blink=(t + len(who) * 0.7) % 3.1 < 0.1, bob=4 * math.sin(t * 3.4 + len(who)), expr="smile")
    if who == "jax":
        if k == "j1": p.update(expr="shock", la=25, ra=112 + 4 * math.sin(t * 16), re=-8, look=12, tilt=-4)
        elif k == "j2": p.update(expr="grin", la=20, ra=70 + 45 * ease(u * 1.3), re=0, look=12, lean=5 * ease(u))
        elif k == "j3": p.update(expr="grin" if u < .9 else "happy", la=20, ra=135, re=-35, tilt=6)
        else: p.update(expr="shock", la=20, ra=20, look=10)
    elif who == "theo":
        if k == "t1": p.update(expr="skeptical", arms="cross" if u > .55 else None, la=35, ra=150 if u < .55 else 20, re=20, look=14, lean=5 * ease(u * 3))
        elif k == "r1": p.update(expr="smile", la=20, ra=20, look=14, tilt=4 * math.sin(t * 9) * (u > .7))
        elif k == "j3": p.update(expr="skeptical", arms="cross", look=14)
        else: p.update(expr="shock" if k in ("j1", "j2") else "skeptical", la=20, ra=20, look=12)
    else:
        if k == "r1": p.update(expr="shock", la=60 + 30 * ease(u * 2), le=40, ra=60 + 30 * ease(u * 2), re=40, look=-10)
        elif k == "j3": p.update(expr="angry" if u > .5 else "shock", arms="cross" if u > .5 else None, la=20, ra=20, look=-14)
        else: p.update(expr="shock" if k in ("j1", "j2") else "smirk", la=20, ra=20, look=-12)
    return {a: b for a, b in p.items() if b is not None}

def sprite(who, t, path):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1100, 1300); c = cairo.Context(s)
    tb.draw_bro(c, who, dict(x=550, y=1250, s=2.1, **pose(who, t))); s.write_to_png(path)

def card(who):
    x, y, z, h = POS[who]
    H = h * 1300 / 1050; W = H * 1100 / 1300; base = -H * 50 / 1300
    me = bpy.data.meshes.new(who)
    me.from_pydata([(-W/2, 0, base), (W/2, 0, base), (W/2, 0, base + H), (-W/2, 0, base + H)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new().data
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv[i].uv = c
    o = bpy.data.objects.new(who, me); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z)
    m = bpy.data.materials.new(who); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.extension = "CLIP"
    em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(tx.outputs["Alpha"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    me.materials.append(m)
    return o, tx

def cabin_cam(t):
    k, u = shot(t); e = ease(u)
    if k == "j1": return L3((-1.3, -5.6, -0.4), (-0.7, -3.9, -0.55), ease(u * 1.6)), (-0.45, -0.3, -0.9), 36
    if k == "j2": return L3((0.9, -3.8, -0.7), (0.45, -3.2, -0.8), e), (-0.35, -0.4, -0.9), 37
    if k == "t1": return L3((-0.3, -4.6, -1.5), (-1.1, -3.9, -1.6), e), (-1.25, -0.9, -1.85), 36
    if k == "r1": return L3((0.2, -4.2, -2.0), (0.9, -3.6, -1.7), e), (1.15, -0.9, -1.85), 35
    v = ease((t - M.T["j3"]) / 2.2)
    return L3((-0.9, -4.4, -1.1), (0.0, -8.6, -0.6), v), L3((-0.6, -0.6, -1.2), (0, -0.5, -1.25), v), 34

def setup(s):
    s.view_settings.view_transform = "Standard"
    s.render.use_persistent_data = True

def cabin(frames):
    S.render = lambda *a: None
    S.cabin()
    s = bpy.context.scene; setup(s)
    for o in s.collection.objects:
        if o.type == "LIGHT": o.data.energy *= 0.62
    for x in (-3.1, 3.1):   # near seat backs for depth
        o = S.prism("fg", S.squircle(0.6, 1.15, 48, 4), 0.35, S.mat("fg", "1d3459", 0.8), -2.4, bevel=0.1); o.location = (x, 0, -3.0)
    S.light((-1.5, -1.6, 1.8), 40, (1, 0.85, 0.65), 0.8)
    cards = {w: card(w) for w in POS}
    cam = s.camera; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 0.7
    imgs = {}
    for f in frames:
        t = f / 30; k = shot(t)[0]
        for w, (o, tx) in cards.items():
            p = OUT + f"/spr/{w}.png"; sprite(w, t, p)
            if w not in imgs: imgs[w] = bpy.data.images.load(p); tx.image = imgs[w]
            else: imgs[w].reload()
        loc, tgt, lens = cabin_cam(t)
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance = (Vector(tgt) - cam.location).length
        S.render(s, "", 0, 0) if False else None
        render(s, f)

def render(s, f):
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.resolution_percentage = 67; s.cycles.samples = 12
    s.render.filepath = OUT + f"/f{f:04d}.png"; bpy.ops.render.render(write_still=True)

def cutaway(frames):
    s = S.reset((0.012, 0.022, 0.055, 1)); setup(s)
    X = (-1.0, 0.0, 1.0); panes = []   # along Y: inner (near cabin) -> outer
    for i, (n, col, th) in enumerate((("inner", "c9d2dc", .05), ("middle", "6fc8ff", .07), ("outer", "a996ff", .13))):
        o = S.prism(n, S.squircle(0.82, 1.12, 64), th, S.mat(n, col, 0.08, 0.22, 0.05), 0, bevel=0.012)
        S.prism(n + "r", S.squircle(0.87, 1.17, 64), th + .03, S.mat(n + "r", col, 0.25, emit=0.35), 0, S.squircle(0.81, 1.11, 64), .012).parent = o
        panes.append(o)
    ring = S.prism("ring", S.squircle(.12, .12, 32, 2), .11, S.mat("y", "ffd23a", .3, emit=1.6), 0, S.squircle(.065, .065, 32, 2), 0)
    ring.location.z = -0.78; ring.parent = panes[1]
    def ball(r, m):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r); o = bpy.context.object; o.data.materials.append(m); return o
    air = [ball(0.035, S.mat("air", "ffe27a", .4, emit=3)) for _ in range(26)]
    arrows = []
    for x, z in ((-.4, .45), (.4, .45), (0, 0), (-.4, -.35), (.4, -.35)):
        m = S.mat("ar", "ff6a3d", .4, emit=2)
        bpy.ops.mesh.primitive_cone_add(radius1=.09, depth=.2, rotation=(-math.pi / 2, 0, 0)); head = bpy.context.object; head.data.materials.append(m)
        bpy.ops.mesh.primitive_cylinder_add(radius=.032, depth=.26, rotation=(math.pi / 2, 0, 0)); st = bpy.context.object; st.data.materials.append(m)
        st.parent = head; st.matrix_parent_inverse.identity(); st.rotation_euler = (0, 0, 0); st.location = (0, 0, -.22)
        arrows.append((head, x, z))
    S.light((-3, -3, 2.5), 170, (1, .88, .75)); S.light((3, 0, 1), 130, (.45, .65, 1)); S.light((0, 3.5, -1), 100, (.8, .6, 1))
    cam = S.camera(s, (0, -6, 0), (0, 0, 0), 42)
    rnd = random.Random(4); R = [(rnd.random(), rnd.uniform(-.55, .55), rnd.uniform(-.8, .7)) for _ in air]
    n1, n2, n3 = M.T["n1"], M.T["n2"], M.T["n3"]
    for f in frames:
        t = f / 30
        op = ease((t - n1 - 0.9) / 2.0)
        for i, p in enumerate(panes): p.location.y = (i - 1) * lerp(0.09, 1.05, op)
        yo, ym = panes[2].location.y, panes[1].location.y
        for i, (o, (ph, rx, rz)) in enumerate(zip(air, R)):   # cabin air -> through the hole -> gap
            a = (t * 0.55 + i / len(air)) % 1.0
            on = t > n2 - 0.2
            if a < .5:
                v = ease(a * 2); pos = L3((rx * .9, ym - 0.95, -0.78 + rz * .35), (0, ym, -0.78), v)
            else:
                v = ease(a * 2 - 1); pos = L3((0, ym, -0.78), (rx, yo - 0.12, -0.78 + (rz + .8) * .9), v)
            o.location = pos; o.hide_render = not on
        push = ease((t - n1 - 2.6) / .5)
        for j, (h, x, z) in enumerate(arrows):
            h.location = (x, yo - 0.3 - 0.12 * abs(math.sin(t * 5 + j)), z); h.scale = (push,) * 3
            h.children[0].hide_render = h.hide_render = not (push > 0 and t < n3)
        # camera: orbit out, push to the hole, pull back
        a0 = lerp(8, 58, op) + 5 * math.sin(t * .5); d = lerp(6.0, 8.6, op); tgt = Vector((0, 0, -0.05)); elev = lerp(0, 1.1, op)
        z = ease((t - n2 + .1) / .9) * (1 - ease((t - n2 - 3.4) / 1.1))
        a0 = lerp(a0, 36, z); d = lerp(d, 4.3, z); tgt = tgt.lerp(Vector((0, ym, -0.7)), z); elev = lerp(elev, .35, z)
        if t > n3: a0 = lerp(a0, 66, ease((t - n3) / 2.5))
        a = math.radians(a0)
        cam.location = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, elev))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        render(s, f)

args = sys.argv[1:]
frames = [int(x) for x in args[args.index("--stills") + 1].split(",")] if "--stills" in args else range(NF)
frames = [f for f in frames if "--stills" in args or not os.path.exists(OUT + f"/f{f:04d}.png")]
cut = [f for f in frames if shot(f / 30)[0] in ("n1", "n2", "n3")]
cab = [f for f in frames if f not in set(cut)]
if cut: cutaway(cut)
if cab: cabin(cab)
